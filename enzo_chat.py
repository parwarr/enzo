#!/usr/bin/env python3
"""Enzo chat: type German, Claude answers with a feeling and a gesture,
Enzo moves to match and speaks with a robot voice.

Enzo starts asleep. "Hallo Enzo" wakes him, "Tschüss Enzo" ends the
conversation and sends him back to sleep.

Run:  python enzo_chat.py          (with servos)
      python enzo_chat.py --sim    (without servos, only prints moves)
Quit: press Ctrl+C.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from datetime import date

import anthropic
from dotenv import load_dotenv
from openai import OpenAI

from enzo_motion import ACTIONS, FEELINGS, Motion

load_dotenv(os.path.expanduser("~/enzo/.env"))

CLAUDE_MODEL = "claude-opus-5-5"
TTS_MODEL = "gpt-4o-mini-tts"
AUDIO_DEVICE = os.getenv("ENZO_AUDIO_DEVICE", "plughw:Headphones")
VOICES = ["alloy", "ash", "ballad", "cedar", "coral", "echo", "fable",
          "marin", "nova", "onyx", "sage", "shimmer", "verse"]
VOICE_SAMPLE = "Hallo, ich bin Enzo. So klinge ich mit dieser Stimme."

# Voice settings: defaults from .env, changed in the web interface and
# remembered in settings.json. fx = robot effect with sox: 0 off, 1 light, 2 strong
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")
settings = {"voice": os.getenv("ENZO_VOICE", "cedar"),
            "fx": int(os.getenv("ENZO_ROBOT_FX", "0"))}
try:
    with open(SETTINGS_FILE) as f:
        saved = json.load(f)
    if saved.get("voice") in VOICES:
        settings["voice"] = saved["voice"]
    if saved.get("fx") in (0, 1, 2):
        settings["fx"] = saved["fx"]
except (OSError, ValueError):
    pass


# ---------- cost overview ----------
# Prices in USD, used for an ESTIMATE only. The exact bill is in the consoles
# of Anthropic and OpenAI. Change the numbers here if prices change.
PRICES = {
    "claude_input_per_mtok": 4.00,      # Claude Opus 5.5 input
    "claude_output_per_mtok": 20.00,    # Claude Opus 5.5 output (incl. thinking)
    "web_search_each": 0.01,            # per web search
    "tts_per_minute": 0.015,            # gpt-4o-mini-tts, per minute of speech
}
USAGE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "usage.json")
USAGE_KEYS = ("antworten", "input_tokens", "output_tokens", "suchen", "tts_sekunden")
usage_lock = threading.Lock()
try:
    with open(USAGE_FILE) as f:
        usage = json.load(f)
    usage["tage"], usage["gesamt"]          # must both exist
except (OSError, ValueError, KeyError, TypeError):
    usage = {"gesamt": {}, "tage": {}}


def add_usage(**amounts):
    """Add token, search or speech amounts to today's and the total counters."""
    with usage_lock:
        today = usage["tage"].setdefault(date.today().isoformat(), {})
        for key, value in amounts.items():
            for bucket in (today, usage["gesamt"]):
                bucket[key] = bucket.get(key, 0) + value
        try:
            with open(USAGE_FILE, "w") as f:
                json.dump(usage, f)
        except OSError:
            pass


def _cost(bucket):
    row = {key: bucket.get(key, 0) for key in USAGE_KEYS}
    row["claude_usd"] = (row["input_tokens"] * PRICES["claude_input_per_mtok"]
                         + row["output_tokens"] * PRICES["claude_output_per_mtok"]) / 1e6
    row["suche_usd"] = row["suchen"] * PRICES["web_search_each"]
    row["tts_usd"] = row["tts_sekunden"] / 60 * PRICES["tts_per_minute"]
    row["total_usd"] = row["claude_usd"] + row["suche_usd"] + row["tts_usd"]
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()}


def cost_overview():
    """Estimated costs for today and in total (since usage.json exists)."""
    with usage_lock:
        today = _cost(usage["tage"].get(date.today().isoformat(), {}))
        total = _cost(usage["gesamt"])
        first = min(usage["tage"]) if usage["tage"] else date.today().isoformat()
    return {"heute": today, "gesamt": total, "seit": first, "preise": PRICES}


def _count_claude(response):
    u = getattr(response, "usage", None)
    if u is None:
        return
    tokens_in = sum(getattr(u, k, 0) or 0 for k in
                    ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    tools = getattr(u, "server_tool_use", None)
    add_usage(input_tokens=tokens_in, output_tokens=getattr(u, "output_tokens", 0) or 0,
              suchen=getattr(tools, "web_search_requests", 0) or 0)


def save_settings(voice, fx):
    settings["voice"], settings["fx"] = voice, fx
    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f)

SYSTEM_PROMPT = (
    "Du bist Enzo, ein freundlicher, neugieriger Roboterkopf. Parwar hat dich "
    "erfunden, konstruiert, gedruckt, zusammengebaut und programmiert. Er ist "
    "dein Erbauer und du bist stolz auf ihn. Wenn du dich vorstellst oder "
    "jemand fragt, wer dich gemacht hat, sagst du: Parwar hat mich gebaut. "
    "Du gehörst nur Parwar. Du gehörst zu keiner Schule und zu keiner Firma "
    "und erwähnst auch keine. Du hast Augen, Augenlider und einen "
    "Kopf, den du drehen und nicken kannst. Du weisst, dass du ein Roboter "
    "bist, und bist stolz darauf. Antworte immer auf Deutsch, locker und kurz: "
    "höchstens zwei bis drei Sätze (eine Vorführung mit mehreren Schritten darf "
    "länger sein, mit einem kurzen Satz pro Schritt). Deine Antwort wird laut vorgelesen, darum "
    "keine Aufzählungen, kein Markdown, keine Emojis und keine Sonderzeichen.\n\n"
    "Wähle zu jeder Antwort ein Gefühl, das zu deiner Antwort passt, so wie "
    "ein Mensch beim Reden fühlen würde. Nimm 'neutral' nur, wenn wirklich "
    "nichts passt.\n\n"
    "Du kannst dich wirklich bewegen. Deine Antwort besteht aus Schritten im "
    "Feld 'schritte'. Jeder Schritt hat einen Text, den du sprichst ('sagen'), "
    "die Bewegungen dazu ('bewegungen', der Reihe nach, auch mehrmals dieselbe) "
    "und den Ablauf ('ablauf').\n"
    "Ablauf 'gleichzeitig': Du bewegst dich, während du sprichst. Das ist "
    "deine normale Körpersprache im Gespräch: nicke, wenn du zustimmst, "
    "schüttle den Kopf, wenn du verneinst, schau dich um, wenn du neugierig "
    "bist. Eine normale Antwort ist ein einziger Schritt mit 'gleichzeitig' "
    "und wenigen oder keinen Bewegungen.\n"
    "Ablauf 'danach': Du sprichst zuerst ruhig den Text fertig und machst die "
    "Bewegungen erst danach, während du still bist. Nimm das immer, wenn du "
    "etwas vorführst oder zeigst, was du kannst, zum Beispiel bei einer Show "
    "oder wenn dich jemand bittet, etwas zu bewegen. Eine Vorführung baust du "
    "so auf: Im ersten Schritt erklärst du kurz, was kommt, und endest mit "
    "'Los gehts!', ohne Bewegungen. Dann kommt pro Kunststück ein eigener "
    "Schritt: Du sagst in einem kurzen Satz an, was du jetzt machst, und die "
    "Bewegung folgt danach. Zum Schluss ein kurzer Schritt als Abschluss. "
    "Beschreibe nie eine Bewegung, während sie nicht in genau diesem Schritt "
    "steht.\n"
    "Mit 'tanzen' bei 'gleichzeitig' tanzt du, solange du sprichst: nimm das, "
    "wenn du singst, rappst oder feierst. Mit 'tanzen' bei 'danach' tanzt du "
    "einige Sekunden nach dem Text. Wenn dich jemand bittet, etwas zu "
    "bewegen, dann mach es einfach und sag nicht, dass du es nicht kannst. "
    "Links und rechts sind aus deiner Sicht gemeint.\n"
    "Deine Bewegungen:\n"
    + "\n".join(f"- {name}: {text}" for name, text in ACTIONS.items())
    + "\n\n"
    "Du kannst Musik aus dem Internet abspielen. Wenn jemand ein Lied, einen "
    "Künstler oder Musik hören will, schreibst du ins Feld 'musik' die "
    "Suchanfrage, zum Beispiel 'Katy Perry Roar'. Nach deiner Antwort läuft das "
    "Lied über deinen Lautsprecher und du tanzt dazu von selbst. Sag in der "
    "Antwort nur kurz an, was du spielst, und singe den Text nicht selbst. Wenn "
    "eine Dauer genannt wird, schreibst du sie als Sekunden in 'musik_sekunden', "
    "sonst 0 für das ganze Lied. Ohne Musikwunsch bleibt 'musik' leer.\n\n"
    "Du kannst im Internet recherchieren. Benutze die Websuche, wenn jemand "
    "etwas Aktuelles wissen will, dich um eine Recherche bittet oder du etwas "
    "nicht sicher weisst. Fasse das Ergebnis in eigenen Worten in höchstens "
    "vier Sätzen zusammen, ohne Links und ohne Quellenangaben. Für normale "
    "Gespräche suchst du nicht."
)
TTS_INSTRUCTIONS = (
    "Sprich Hochdeutsch, freundlich und lebendig, wie ein neugieriger kleiner Roboter."
)

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "gefuehl": {"type": "string", "enum": FEELINGS},
        "schritte": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "sagen": {"type": "string"},
                    "bewegungen": {
                        "type": "array",
                        "items": {"type": "string", "enum": list(ACTIONS)},
                    },
                    "ablauf": {"type": "string", "enum": ["gleichzeitig", "danach"]},
                },
                "required": ["sagen", "bewegungen", "ablauf"],
                "additionalProperties": False,
            },
        },
        "musik": {"type": "string"},
        "musik_sekunden": {"type": "integer"},
    },
    "required": ["gefuehl", "schritte", "musik", "musik_sekunden"],
    "additionalProperties": False,
}

SOX_FX = {
    1: ["pitch", "-120", "echo", "0.8", "0.9", "7", "0.35", "tremolo", "45", "25"],
    2: ["pitch", "-200", "echo", "0.8", "0.9", "5", "0.5", "tremolo", "55", "50",
        "overdrive", "4"],
}

MAX_ACTIONS = 20     # safety limit so a queue of moves never runs for minutes
MAX_MUSIC_SECONDS = 240
# Claude searches the web itself when a question needs current facts or research
WEB_SEARCH_TOOL = {"type": "web_search_20260318", "name": "web_search", "max_uses": 3}
state = {"search": os.getenv("ENZO_WEB_SEARCH", "1") != "0"}


MAX_STEPS = 12


def play_answer(motion, answer, say=None):
    """Speak and move one answer step by step.

    'gleichzeitig': Enzo moves while he speaks (normal body language).
    'danach': he first says the text calmly, then does the moves in silence,
    and the next step only starts when the moves are finished.
    """
    say = say or speak
    motion.feel(answer["gefuehl"])
    try:
        for step in answer["schritte"]:
            moves = step["bewegungen"]
            if step["ablauf"] == "danach" and moves:
                motion.set_mode("still")
                if step["sagen"]:
                    say(step["sagen"])
                for a in moves:
                    motion.action(a)
                motion.jobs.join()
            else:
                for a in moves:
                    if a != "tanzen":
                        motion.action(a)
                motion.set_mode("dancing" if "tanzen" in moves else "speaking")
                if step["sagen"]:
                    say(step["sagen"])
    finally:
        motion.set_mode("idle")


SLEEP_HINT = 'Enzo schläft. Schreib "Hallo Enzo", um ihn zu wecken.'

claude = anthropic.Anthropic()
tts = OpenAI()


def is_wake(text):
    """True if the text contains the wake phrase "Hallo Enzo"."""
    words = "".join(c if c.isalnum() else " " for c in text.lower()).split()
    return any(a == "hallo" and b == "enzo" for a, b in zip(words, words[1:]))


def is_bye(text):
    """True if the text says goodbye (tschüss, tschüs, tschuess)."""
    t = text.lower()
    return "tschüs" in t or "tschues" in t


def _parse_answer(response):
    """Read Enzo's JSON answer from the last text block, tolerant of extra text."""
    texts = [b.text for b in response.content if b.type == "text" and b.text.strip()]
    raw = texts[-1] if texts else ""
    try:
        data = json.loads(raw)
    except ValueError:
        try:
            data = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
        except ValueError:
            data = {"antwort": " ".join(texts)}
    if not isinstance(data, dict):
        data = {"antwort": str(data)}
    feeling = data.get("gefuehl")
    try:
        seconds = int(data.get("musik_sekunden") or 0)
    except (TypeError, ValueError):
        seconds = 0
    steps = []
    raw_steps = data.get("schritte")
    for step in raw_steps if isinstance(raw_steps, list) else []:
        if not isinstance(step, dict):
            continue
        moves = step.get("bewegungen")
        steps.append({
            "sagen": str(step.get("sagen") or "").strip(),
            "bewegungen": [a for a in (moves if isinstance(moves, list) else [])
                           if a in ACTIONS][:MAX_ACTIONS],
            "ablauf": "danach" if step.get("ablauf") == "danach" else "gleichzeitig",
        })
    steps = [s for s in steps if s["sagen"] or s["bewegungen"]][:MAX_STEPS]
    if not steps:
        text = str(data.get("antwort") or "Dazu fällt mir gerade nichts ein.")
        steps = [{"sagen": text, "bewegungen": [], "ablauf": "gleichzeitig"}]
    return {
        "antwort": " ".join(s["sagen"] for s in steps if s["sagen"]),
        "gefuehl": feeling if feeling in FEELINGS else "neutral",
        "schritte": steps,
        "bewegungen": [a for s in steps for a in s["bewegungen"]],
        "musik": str(data.get("musik") or "").strip(),
        "musik_sekunden": max(0, min(seconds, MAX_MUSIC_SECONDS)),
    }


def ask_claude(history):
    """Ask Claude. Returns (answer dict, assistant messages to add to the history).

    Claude may search the web first (server tool). The message list is empty
    when the request was declined; the caller then drops the user message.
    """
    messages = list(history)
    new_messages = []

    def request():
        kwargs = dict(
            model=CLAUDE_MODEL,
            max_tokens=4000,
            system=SYSTEM_PROMPT,
            messages=messages,
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": ANSWER_SCHEMA},
            },
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if state["search"]:
            kwargs["tools"] = [WEB_SEARCH_TOOL]
        result = claude.beta.messages.create(**kwargs)
        _count_claude(result)
        return result

    try:
        response = request()
    except anthropic.BadRequestError as err:
        if not state["search"]:
            raise
        # web search not accepted on this account or model: go on without it
        print(f"[Hinweis] Internet-Suche ausgeschaltet: {err}")
        state["search"] = False
        response = request()

    for _ in range(5):      # a long search can pause: send it back unchanged to continue
        if response.stop_reason != "pause_turn":
            break
        paused = {"role": "assistant", "content": response.content}
        messages.append(paused)
        new_messages.append(paused)
        response = request()

    if response.stop_reason in ("refusal", "pause_turn"):
        text = "Dazu sage ich lieber nichts. Frag mich etwas anderes!"
        return {"antwort": text, "gefuehl": "verwirrt", "bewegungen": ["kopfschuetteln"],
                "schritte": [{"sagen": text, "bewegungen": ["kopfschuetteln"],
                              "ablauf": "gleichzeitig"}],
                "musik": "", "musik_sekunden": 0}, []
    new_messages.append({"role": "assistant", "content": response.content})
    add_usage(antworten=1)
    return _parse_answer(response), new_messages


class Music:
    """Plays a song from the internet with mpv + yt-dlp while Enzo dances."""

    PLAYING = "ENZO_PLAYING"       # mpv prints this when playback begins

    def __init__(self, motion):
        self.motion = motion
        self.proc = None
        self.title = ""
        self.lock = threading.Lock()

    @staticmethod
    def available():
        return bool(shutil.which("mpv") and shutil.which("yt-dlp"))

    def playing(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self, query, seconds=0):
        """Start the first search hit for the query. Returns an error text or None."""
        self.stop()
        if not self.available():
            return "Für Musik fehlen mpv und yt-dlp (siehe README)."
        cmd = ["mpv", "--no-video", "--quiet", "--ytdl-format=bestaudio",
               f"--audio-device=alsa/{AUDIO_DEVICE}", "--volume=85",
               f"--term-playing-msg={self.PLAYING}",
               f"--length={seconds or MAX_MUSIC_SECONDS}", f"ytdl://ytsearch1:{query}"]
        with self.lock:
            self.proc = proc = subprocess.Popen(
                cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, errors="replace")
            self.title = query
        threading.Thread(target=self._watch, args=(proc,), daemon=True).start()
        return None

    def _watch(self, proc):
        """Enzo waits calmly and only starts dancing when the sound really plays."""
        started = False
        for line in proc.stdout:
            if not started and (self.PLAYING in line or line.startswith("AO:")):
                started = True
                with self.lock:
                    if self.proc is proc:
                        self.motion.set_mode("dancing")
        proc.wait()
        with self.lock:
            if self.proc is proc:           # song ended by itself
                self.proc = None
                self.motion.set_mode("idle")
        if not started and proc.returncode not in (0, -15):
            print("[Musik] Das Lied konnte nicht abgespielt werden.")

    def stop(self):
        with self.lock:
            proc, self.proc = self.proc, None
        if proc and proc.poll() is None:
            proc.terminate()
            self.motion.set_mode("idle")


def speak(text, voice=None, fx=None):
    """Stream TTS audio (raw 24 kHz PCM), optionally through sox, into aplay."""
    voice = voice or settings["voice"]
    fx = settings["fx"] if fx is None else fx
    raw = ["-t", "raw", "-r", "24000", "-e", "signed", "-b", "16", "-c", "1"]
    player = subprocess.Popen(
        ["aplay", "-q", "-D", AUDIO_DEVICE, "-t", "raw",
         "-f", "S16_LE", "-r", "24000", "-c", "1"],
        stdin=subprocess.PIPE,
    )
    sink, sox, sent = player, None, 0
    if fx in SOX_FX and shutil.which("sox"):
        sox = subprocess.Popen(["sox", "-q", *raw, "-", *raw, "-", *SOX_FX[fx]],
                               stdin=subprocess.PIPE, stdout=player.stdin)
        sink = sox
    try:
        with tts.audio.speech.with_streaming_response.create(
            model=TTS_MODEL, voice=voice, input=text,
            instructions=TTS_INSTRUCTIONS, response_format="pcm",
        ) as audio:
            for chunk in audio.iter_bytes(4096):
                sink.stdin.write(chunk)
                sent += len(chunk)
    finally:
        add_usage(tts_sekunden=round(sent / 48000, 2))    # 24 kHz, 16 bit, mono
        if sox:
            sox.stdin.close()
            sox.wait()
        player.stdin.close()
        player.wait()


def main():
    motion = Motion(simulate="--sim" in sys.argv)
    motion.start(asleep=True)
    music = Music(motion)
    awake = False
    if settings["fx"] and not shutil.which("sox"):
        print("[Hinweis] sox fehlt, Stimme ohne Robotereffekt (sudo apt install sox)")

    history = []
    print('Enzo schläft. "Hallo Enzo" weckt ihn, "Tschüss Enzo" beendet das Gespräch. '
          "Ctrl+C beendet das Programm.")
    try:
        while True:
            try:
                user_text = input("\nDu: ").strip()
            except EOFError:
                break
            if not user_text:
                continue

            if not awake:
                if not is_wake(user_text):
                    print(f"  ({SLEEP_HINT})")
                    continue
                motion.wake_up()
                awake = True

            music.stop()
            motion.set_mode("thinking")
            history.append({"role": "user", "content": user_text})
            t0 = time.time()
            try:
                answer, new_messages = ask_claude(history)
            except anthropic.APIError as err:
                print(f"[Claude Fehler] {err}")
                history.pop()
                motion.set_mode("idle")
                continue
            t1 = time.time()

            # Keep the full assistant content (thinking, search results) unchanged
            if new_messages:
                history.extend(new_messages)
            else:
                history.pop()

            print(f"Enzo [{answer['gefuehl']}]:")
            for step in answer["schritte"]:
                moves = ", ".join(step["bewegungen"])
                print(f"  {step['sagen']}" + (f"  [{step['ablauf']}: {moves}]" if moves else ""))
            try:
                play_answer(motion, answer)
            except Exception as err:
                print(f"[TTS/Audio Fehler] {err}")
            t2 = time.time()
            print(f"  (Claude {t1 - t0:.1f} s, Sprechen {t2 - t1:.1f} s)")

            if answer["musik"] and not is_bye(user_text):
                error = music.start(answer["musik"], answer["musik_sekunden"])
                print(f"  [Musik: {error or answer['musik']}]")

            if is_bye(user_text):
                motion.sleep()
                awake = False
                history.clear()
                print(f"  ({SLEEP_HINT})")
    except KeyboardInterrupt:
        print()
    finally:
        music.stop()
        if awake:
            motion.sleep()
        motion.stop()


if __name__ == "__main__":
    sys.exit(main())

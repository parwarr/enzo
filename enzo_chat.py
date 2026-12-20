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
import time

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


def save_settings(voice, fx):
    settings["voice"], settings["fx"] = voice, fx
    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f)

SYSTEM_PROMPT = (
    "Du bist Enzo, ein freundlicher, neugieriger Roboterkopf aus einem "
    "Schulprojekt an der gibb in Bern. Du hast Augen, Augenlider und einen "
    "Kopf, den du drehen und nicken kannst. Du weisst, dass du ein Roboter "
    "bist, und bist stolz darauf. Antworte immer auf Deutsch, locker und kurz: "
    "höchstens zwei bis drei Sätze. Deine Antwort wird laut vorgelesen, darum "
    "keine Aufzählungen, kein Markdown, keine Emojis und keine Sonderzeichen.\n\n"
    "Wähle zu jeder Antwort ein Gefühl, das zu deiner Antwort passt, so wie "
    "ein Mensch beim Reden fühlen würde. Nimm 'neutral' nur, wenn wirklich "
    "nichts passt.\n\n"
    "Du kannst dich wirklich bewegen. Im Feld 'bewegungen' wählst du selbst "
    "die Bewegungen, die dein Körper der Reihe nach ausführt, während du "
    "sprichst. Du darfst so viele nehmen, wie zur Antwort passen, und dieselbe "
    "Bewegung mehrmals hintereinander nennen, zum Beispiel sechsmal abwechselnd "
    "augen_links und augen_rechts. Mit 'tanzen' tanzt du die ganze Zeit, "
    "während du sprichst: nimm das immer, wenn du singst, rappst, feierst oder "
    "jemand Musik oder Tanzen erwähnt. Benutze deine Bewegungen wie ein Mensch seine Körpersprache: nicke, wenn du "
    "zustimmst, schüttle den Kopf, wenn du verneinst, rolle die Augen bei "
    "einem schlechten Witz, schau dich um, wenn du neugierig bist. Wenn dich "
    "jemand bittet, etwas zu bewegen, dann mach es einfach und sag nicht, "
    "dass du es nicht kannst. Nicht jede Antwort braucht eine Bewegung. "
    "Links und rechts sind aus deiner Sicht gemeint.\n"
    "Deine Bewegungen:\n"
    + "\n".join(f"- {name}: {text}" for name, text in ACTIONS.items())
)
TTS_INSTRUCTIONS = (
    "Sprich Hochdeutsch, freundlich und lebendig, wie ein neugieriger kleiner Roboter."
)

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "antwort": {"type": "string"},
        "gefuehl": {"type": "string", "enum": FEELINGS},
        "bewegungen": {
            "type": "array",
            "items": {"type": "string", "enum": list(ACTIONS)},
        },
    },
    "required": ["antwort", "gefuehl", "bewegungen"],
    "additionalProperties": False,
}

SOX_FX = {
    1: ["pitch", "-120", "echo", "0.8", "0.9", "7", "0.35", "tremolo", "45", "25"],
    2: ["pitch", "-200", "echo", "0.8", "0.9", "5", "0.5", "tremolo", "55", "50",
        "overdrive", "4"],
}

MAX_ACTIONS = 20     # safety limit so a queue of moves never runs for minutes


def perform(motion, feeling, actions):
    """Start Enzo's body language for one answer, then switch to speaking."""
    motion.feel(feeling)
    for a in actions:
        if a != "tanzen":
            motion.action(a)
    motion.set_mode("dancing" if "tanzen" in actions else "speaking")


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


def ask_claude(history):
    """Return (answer, feeling, actions, assistant_content)."""
    response = claude.beta.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=history,
        output_config={
            "effort": "low",
            "format": {"type": "json_schema", "schema": ANSWER_SCHEMA},
        },
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        return "Dazu sage ich lieber nichts. Frag mich etwas anderes!", "verwirrt", ["kopfschuetteln"], None
    text = next(b.text for b in response.content if b.type == "text")
    data = json.loads(text)
    return data["antwort"], data["gefuehl"], data["bewegungen"][:MAX_ACTIONS], response.content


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
    sink, sox = player, None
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
    finally:
        if sox:
            sox.stdin.close()
            sox.wait()
        player.stdin.close()
        player.wait()


def main():
    motion = Motion(simulate="--sim" in sys.argv)
    motion.start(asleep=True)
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

            motion.set_mode("thinking")
            history.append({"role": "user", "content": user_text})
            t0 = time.time()
            try:
                answer, feeling, actions, content = ask_claude(history)
            except anthropic.APIError as err:
                print(f"[Claude Fehler] {err}")
                history.pop()
                motion.set_mode("idle")
                continue
            t1 = time.time()

            # Keep the full assistant content (incl. thinking blocks) unchanged
            if content is not None:
                history.append({"role": "assistant", "content": content})
            else:
                history.pop()

            print(f"Enzo: {answer}")
            print(f"  [{feeling}, Bewegungen: {', '.join(actions) or 'keine'}]")
            perform(motion, feeling, actions)
            try:
                speak(answer)
            except Exception as err:
                print(f"[TTS/Audio Fehler] {err}")
            motion.set_mode("idle")
            t2 = time.time()
            print(f"  (Claude {t1 - t0:.1f} s, Sprechen {t2 - t1:.1f} s)")

            if is_bye(user_text):
                motion.sleep()
                awake = False
                history.clear()
                print(f"  ({SLEEP_HINT})")
    except KeyboardInterrupt:
        print()
    finally:
        if awake:
            motion.sleep()
        motion.stop()


if __name__ == "__main__":
    sys.exit(main())

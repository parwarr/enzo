#!/usr/bin/env python3
"""Enzo's ears: microphone, wake word and speech recognition.

Asleep:  only the offline recogniser (vosk) listens, and only for "Hallo Enzo".
         No audio leaves the Pi.
Awake:   vosk finds the start and the end of a sentence. Only that one
         recording goes to OpenAI, which returns the exact text.
Enzo does not listen while he thinks or speaks, so he never hears himself.

The microphone is found by itself, also when it is plugged in later.

Test without Enzo:  python enzo_ears.py          (shows what the Pi understands)
                    python enzo_ears.py --stt    (also sends sentences to OpenAI)
"""
import difflib
import glob
import json
import os
import subprocess
import sys
import threading
import time

import enzo_chat

RATE = 16000
CHUNK = 4000                    # bytes per read = 1/8 second
SECOND = RATE * 2               # bytes per second (16 bit mono)
MAX_SENTENCE = 20 * SECOND      # longest recording sent to OpenAI
MIN_SENTENCE = SECOND // 2      # shorter recordings are noise
SLEEP_AFTER_MIN = float(os.getenv("ENZO_SLEEP_AFTER_MIN", "5"))   # 0 = never

# How the offline recogniser may write the wake phrase. Only phrases whose
# words the model knows are used. Add your own with ENZO_WAKE_WORDS in .env.
WAKE_PHRASES = [p.strip().lower() for p in os.getenv(
    "ENZO_WAKE_WORDS", "hallo enzo, hallo enso, hallo lorenzo").split(",") if p.strip()]
OTHER_PHRASES = ["tschüss enzo", "tschüss", "stopp", "stop", "hallo"]


def find_model():
    """Folder of the vosk model: ENZO_VOSK_MODEL or a folder vosk-model* next to the code."""
    candidates = [os.getenv("ENZO_VOSK_MODEL", "")]
    for base in (enzo_chat.HERE, os.path.expanduser("~")):
        candidates += sorted(glob.glob(os.path.join(base, "vosk-model*")))
    for path in candidates:
        if path and os.path.isdir(path):
            return path
    return None


def sounds_like_wake(text):
    """True for "hallo enzo" and close misspellings like "hallo enzio" or "hallo ends"."""
    words = text.lower().split()
    for first, second in zip(words, words[1:]):
        if first == "hallo" and (
                second.startswith("enz")
                or difflib.SequenceMatcher(None, second, "enzo").ratio() >= 0.6):
            return True
    return False


class Ears(threading.Thread):
    """Background thread that listens and calls back into the program.

    awake(), busy(), music()  tell the ears what Enzo is doing right now
    on_text(text)             a sentence was understood (also "Hallo Enzo")
    on_stop()                 "Stopp" was heard while music plays
    on_error(key)             speech recognition failed ("offline" or "fehler")
    on_idle()                 nobody spoke for SLEEP_AFTER_MIN minutes
    """

    def __init__(self, awake, busy, music, on_text, on_stop, on_error, on_idle,
                 upload=True):
        super().__init__(daemon=True)
        self.awake, self.busy, self.music = awake, busy, music
        self.on_text, self.on_stop = on_text, on_stop
        self.on_error, self.on_idle = on_error, on_idle
        self.upload = upload            # False: test mode, nothing goes to OpenAI
        self.status = "startet"
        self.running = True
        self.model = None
        self.grammar = None

    # ---------- setup ----------
    def _load(self):
        try:
            import vosk
        except ImportError:
            self.status = "aus (vosk ist nicht installiert, siehe README)"
            return False
        path = find_model()
        if not path:
            self.status = "aus (Sprachmodell fehlt, siehe README)"
            return False
        self.status = "lädt das Sprachmodell"
        vosk.SetLogLevel(-1)
        self.vosk = vosk
        self.model = vosk.Model(path)
        known = [p for p in WAKE_PHRASES if self._knows(p)]
        if known:
            # small fixed word list: much more reliable than free recognition
            phrases = known + [p for p in OTHER_PHRASES if self._knows(p)]
            self.grammar = json.dumps(phrases + ["[unk]"], ensure_ascii=False)
            print(f"[Ohren] Weckwort: {', '.join(known)}")
        else:
            print('[Ohren] Das Sprachmodell kennt das Wort "enzo" nicht. '
                  "Ich höre frei zu und vergleiche nach Klang.")
        return True

    def _knows(self, phrase):
        return all(self.model.vosk_model_find_word(w) >= 0 for w in phrase.split())

    def _recogniser(self, wake):
        if wake and self.grammar:
            return self.vosk.KaldiRecognizer(self.model, RATE, self.grammar)
        return self.vosk.KaldiRecognizer(self.model, RATE)

    # ---------- main loop ----------
    def run(self):
        if not self._load():
            print(f"[Ohren] {self.status}")
            return
        while self.running:
            device = enzo_chat.mic_device()
            if not device:
                self.status = "kein Mikrofon angeschlossen"
                time.sleep(3)
                continue
            mic = subprocess.Popen(
                ["arecord", "-q", "-D", device, "-f", "S16_LE", "-r", str(RATE),
                 "-c", "1", "-t", "raw"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            try:
                self._listen(mic.stdout)
            except Exception as err:        # never let the ears die for good
                print(f"[Ohren] Fehler: {err}")
            finally:
                mic.kill()
                mic.wait()
            self.status = "Mikrofon getrennt, suche neu"
            time.sleep(2)

    def stop(self):
        self.running = False

    def _listen(self, stream):
        wake_rec = self._recogniser(wake=True)
        free_rec = self._recogniser(wake=False)
        sentence = bytearray()
        speaking = False
        fresh = True                    # start again with empty recognisers
        last_mode = None
        last_voice = time.time()
        while self.running:
            chunk = stream.read(CHUNK)
            if not chunk:
                return                  # microphone unplugged
            if self.busy():
                self.status = "Pause, Enzo ist dran"
                fresh = True
                continue
            awake = self.awake()
            mode = "sentence" if awake and not self.music() else "wake"
            if fresh or mode != last_mode:
                wake_rec.Reset()
                free_rec.Reset()
                sentence.clear()
                speaking = False
                if fresh:
                    last_voice = time.time()
                fresh, last_mode = False, mode

            if mode == "wake":
                self.status = ('Musik läuft, hört auf "Stopp"' if awake
                               else 'wartet auf "Hallo Enzo"')
                if wake_rec.AcceptWaveform(chunk):
                    text = json.loads(wake_rec.Result()).get("text", "")
                    if text.replace("[unk]", "").strip():
                        fresh = self._command(text, awake)
                continue

            # awake: collect one sentence
            sentence += chunk
            done = free_rec.AcceptWaveform(chunk)
            if not done and len(sentence) >= MAX_SENTENCE:
                done = True
            if done:
                text = json.loads(free_rec.Result()).get("text", "")
                audio = bytes(sentence)
                sentence.clear()
                speaking = False
                if text.strip() and len(audio) >= MIN_SENTENCE:
                    self._question(audio, text)
                    fresh = True
                continue
            if json.loads(free_rec.PartialResult()).get("partial", ""):
                speaking = True
                last_voice = time.time()
                self.status = "hört dir zu"
            else:
                self.status = "wach, wartet auf deine Frage"
                if not speaking and len(sentence) > SECOND:
                    del sentence[:-SECOND]      # keep one second before the voice starts
                if SLEEP_AFTER_MIN and time.time() - last_voice > SLEEP_AFTER_MIN * 60:
                    self.on_idle()
                    fresh = True

    def _command(self, text, awake):
        """A short command heard offline. Returns True when something happened."""
        words = text.split()
        if not awake:
            if any(p in text for p in WAKE_PHRASES) or sounds_like_wake(text):
                self.on_text("Hallo Enzo")
                return True
            return False
        # awake with music: the microphone hears the song, so only short commands count
        if "tschüss" in words:
            self.on_text("Tschüss Enzo")
            return True
        if "stopp" in words or "stop" in words or "hallo" in words:
            self.on_stop()
            return True
        return False

    def _question(self, audio, rough_text):
        if not self.upload:
            self.on_text(rough_text)
            return
        self.status = "versteht deine Frage"
        try:
            text = enzo_chat.transcribe(audio, RATE)
        except enzo_chat.openai.APIConnectionError:
            self.on_error("offline")
            return
        except Exception as err:
            print(f"[Ohren] Spracherkennung: {err}")
            self.on_error("fehler")
            return
        if len(text) >= 2:
            self.on_text(text)


def main():
    """Microphone test: shows what is understood. Enzo himself does not run."""
    state = {"awake": False}

    def heard(text):
        if not state["awake"]:
            state["awake"] = True
            print('>>> Weckwort erkannt. Enzo wäre jetzt wach. Sag etwas oder "Tschüss Enzo".')
            return
        print(f"Verstanden: {text}")
        if enzo_chat.is_bye(text):
            state["awake"] = False
            print(">>> Enzo würde jetzt einschlafen.")

    ears = Ears(awake=lambda: state["awake"], busy=lambda: False, music=lambda: False,
                on_text=heard, on_stop=lambda: None,
                on_error=lambda key: print(f"Fehler: {key}"),
                on_idle=lambda: state.update(awake=False),
                upload="--stt" in sys.argv)
    print(f"Mikrofon: {enzo_chat.mic_device() or 'keines gefunden'}")
    print(f"Sprachmodell: {find_model() or 'keines gefunden'}")
    print('Sag "Hallo Enzo". Ctrl+C beendet den Test.')
    ears.start()
    last = ""
    try:
        while ears.is_alive():
            if ears.status != last:
                last = ears.status
                print(f"  [{last}]")
            time.sleep(0.2)
    except KeyboardInterrupt:
        print()
    ears.stop()


if __name__ == "__main__":
    main()

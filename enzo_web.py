#!/usr/bin/env python3
"""Enzo main program: web interface, microphone and conversation.

Talk to Enzo ("Hallo Enzo") or type in the browser. Both use the same
conversation and the same protocol.

Run:  python enzo_web.py          (with servos)
      python enzo_web.py --sim    (without servos)
Open: http://parwar.local:5000
"""
import collections
import itertools
import json
import signal
import sys
import threading
import time

import anthropic
from flask import Flask, jsonify, request

import enzo_chat
from enzo_chat import (SLEEP_HINT, Music, Stopped, ask_claude, is_bye, is_wake,
                       play_answer, speak)
from enzo_ears import Ears
from enzo_motion import ACTIONS, FEELINGS, Motion

app = Flask(__name__)
motion = Motion(simulate="--sim" in sys.argv)
music = Music(motion)
history = []
chat_lock = threading.Lock()      # one conversation turn at a time
state = {"awake": False}          # Enzo starts asleep, "Hallo Enzo" wakes him
events = collections.deque(maxlen=300)    # conversation protocol shown in the browser
event_ids = itertools.count(1)


def log(cls, text):
    """Add a line to the protocol. cls: du, enzo or info."""
    events.append({"id": next(event_ids), "cls": cls, "text": text})
    print(text)


# The page is stored with [[ ]] instead of angle brackets and converted on load

PAGE = """[[!doctype html]]
[[html lang="de"]][[head]][[meta charset="utf-8"]]
[[meta name="viewport" content="width=device-width, initial-scale=1"]]
[[title]]Enzo[[/title]]
[[style]]
  body { font-family: system-ui, sans-serif; max-width: 720px; margin: 0 auto;
         padding: 16px; background: #14161a; color: #eee; }
  h1 { margin: 0 0 4px; } h2 { font-size: 1rem; margin: 20px 0 8px; color: #f66; }
  #log { background: #1e2127; border-radius: 10px; padding: 12px; height: 260px;
         overflow-y: auto; }
  .du { color: #8cf; } .enzo { color: #fff; } .info { color: #888; font-size: .85rem; }
  form { display: flex; gap: 8px; margin-top: 8px; }
  input { flex: 1; padding: 12px; border-radius: 8px; border: 0; font-size: 1rem; }
  button { padding: 10px 14px; border-radius: 8px; border: 0; background: #e33;
           color: #fff; font-size: .95rem; cursor: pointer; }
  button.grey { background: #3a3f48; } button:disabled { opacity: .5; }
  button { transition: transform .08s, background .15s, box-shadow .15s; }
  button:active { transform: scale(.94); }
  button.busy { background: #f5a623 !important; color: #000; box-shadow: 0 0 0 3px #f5a62355; }
  button.done { background: #2e9e4f !important; }
  #status { margin-top: 6px; padding: 8px 12px; border-radius: 8px; background: #1e2127;
            color: #ccc; font-size: .95rem; }
  #status.busy { background: #f5a623; color: #000; } #status.done { background: #2e9e4f; color: #fff; }
  #status.err { background: #b00; color: #fff; }
  button.sel { outline: 3px solid #2e9e4f; }
  button.pick { background: #2b6cb0; }
  .hint { color: #888; font-size: .85rem; margin: 0 0 8px; }
  .row { display: flex; flex-wrap: wrap; gap: 8px; }
  #top { display: flex; gap: 12px; align-items: stretch; }
  #top div.col { flex: 1; }
  #stop { font-size: 1.2rem; font-weight: bold; padding: 0 26px; background: #c00; }
  #mic { margin-top: 6px; }
[[/style]][[/head]][[body]]
[[h1]]Enzo[[/h1]]
[[div id="top"]][[div class="col"]][[div class="info" id="status"]][[/div]]
[[div class="info" id="mic"]][[/div]][[/div]]
[[button id="stop" onclick="press(this, '/api/stop', 'Stopp')"]]STOPP[[/button]][[/div]]
[[h2]]Gespräch[[/h2]]
[[div id="log"]][[/div]]
[[form id="f"]][[input id="t" placeholder="Hallo Enzo ..." autocomplete="off" autofocus]]
[[button id="send"]]Senden[[/button]][[/form]]
[[h2]]Gefühle[[/h2]][[div class="row" id="feel"]][[/div]]
[[h2]]Bewegungen[[/h2]][[div class="row" id="act"]][[/div]]
[[h2]]Stimme[[/h2]]
[[p class="hint"]]Auf eine Stimme tippen: Enzo spricht eine Probe. Grün umrandet ist die
gespeicherte Stimme.[[/p]]
[[div class="row" id="voices"]][[/div]]
[[p class="hint" style="margin-top:12px"]]Roboter-Effekt[[/p]]
[[div class="row" id="fx"]][[/div]]
[[div class="row" style="margin-top:12px"]]
[[button id="savevoice" onclick="saveVoice(this)"]]Diese Stimme speichern[[/button]][[/div]]
[[h2]]Lautsprecher[[/h2]]
[[p class="hint"]]Auf einen Ausgang tippen: Enzo spricht dort einen Testsatz und merkt sich
den Ausgang. Grün umrandet ist der gewählte Ausgang.[[/p]]
[[div class="row" id="outs"]][[/div]]
[[h2]]System[[/h2]][[div class="row"]]
[[button class="grey" onclick="press(this, '/api/wake', 'Enzo wacht auf')"]]Aufwachen[[/button]]
[[button class="grey" onclick="press(this, '/api/sleep', 'Enzo schläft ein')"]]Schlafen[[/button]]
[[button class="grey" onclick="press(this, '/api/reset', 'Gespräch neu gestartet')"]]Gespräch neu starten[[/button]]
[[button class="grey" onclick="press(this, '/api/music/stop', 'Musik gestoppt')"]]Musik stoppen[[/button]][[/div]]
[[script]]
const FEEL = %FEEL%, ACT = %ACT%;
const log = document.getElementById('log'), statusEl = document.getElementById('status');
function line(cls, text) { const d = document.createElement('div'); d.className = cls;
  d.textContent = text; log.appendChild(d); log.scrollTop = log.scrollHeight; }
async function post(url, body) {
  const r = await fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'},
                              body: JSON.stringify(body || {})});
  return r.json();
}
let awake = %AWAKE%;
const HINT = %HINT%;
function setStatus(text, cls) { statusEl.textContent = text; statusEl.className = cls || ''; }
function rest() { setStatus(awake ? 'Enzo ist wach. "Tschüss Enzo" beendet das Gespräch.' : HINT); }
rest();
let pending = 0, chatBusy = false, since = 0, polling = false;
// The protocol comes from Enzo, so typed and spoken sentences both show up here
async function poll() {
  if (polling) return;
  polling = true;
  try {
    const d = await (await fetch('/api/state?since=' + since)).json();
    for (const e of d.events) { line(e.cls, e.text); since = e.id; }
    awake = d.wach;
    document.getElementById('mic').textContent = 'Mikrofon: ' + d.mikrofon;
    if (pending === 0 && !chatBusy && !voiceBusy) {
      if (d.beschaeftigt) setStatus('Enzo denkt nach und spricht ...', 'busy');
      else if (statusEl.className === 'busy' || statusEl.className === '') rest();
    }
  } catch (err) {}
  polling = false;
}
setInterval(poll, 1000); poll();
// Button turns orange while Enzo moves and green when he is done
async function press(b, url, label) {
  b.classList.remove('done'); b.classList.add('busy'); pending++;
  setStatus(label + ' ...', 'busy');
  try {
    const d = await post(url);
    b.classList.remove('busy');
    if (d.wach !== undefined) awake = d.wach;
    if (d.error) { setStatus(d.error, 'err'); }
    else { b.classList.add('done'); setTimeout(() =]] b.classList.remove('done'), 900);
           setStatus(label + ': fertig', 'done'); }
  } catch (err) { b.classList.remove('busy'); setStatus('Keine Verbindung zu Enzo', 'err'); }
  pending--;
  if (pending === 0) setTimeout(() =]] { if (pending === 0 && statusEl.className === 'done')
    rest(); }, 1500);
}
for (const f of FEEL) { const b = document.createElement('button'); b.textContent = f;
  b.onclick = () =]] press(b, '/api/feel/' + f, 'Gefühl ' + f);
  document.getElementById('feel').appendChild(b); }
for (const a in ACT) { const b = document.createElement('button'); b.className = 'grey';
  b.textContent = a.replaceAll('_', ' '); b.title = ACT[a];
  b.onclick = () =]] press(b, '/api/action/' + a, 'Enzo ' + ACT[a]);
  document.getElementById('act').appendChild(b); }
// ----- voice: tap = preview on Enzo's speaker, save = use it from now on -----
const VOICES = %VOICES%, FXNAMES = ['aus', 'leicht', 'stark'];
let savedVoice = %VOICE%, savedFx = %FX%, pickVoice = savedVoice, pickFx = savedFx;
let voiceBusy = false;
function drawVoice() {
  for (const b of document.querySelectorAll('#voices button')) {
    b.className = 'grey' + (b.dataset.v === pickVoice ? ' pick' : '') +
                  (b.dataset.v === savedVoice ? ' sel' : ''); }
  for (const b of document.querySelectorAll('#fx button')) {
    b.className = 'grey' + (+b.dataset.fx === pickFx ? ' pick' : '') +
                  (+b.dataset.fx === savedFx ? ' sel' : ''); }
  document.getElementById('savevoice').disabled =
    (pickVoice === savedVoice && pickFx === savedFx);
}
async function preview(b) {
  if (voiceBusy) return;
  voiceBusy = true; drawVoice(); b.classList.add('busy');
  setStatus('Probe: ' + pickVoice + ', Effekt ' + FXNAMES[pickFx] + ' ...', 'busy');
  try {
    const d = await post('/api/voice/preview', {voice: pickVoice, fx: pickFx});
    if (d.error) setStatus('Fehler: ' + d.error, 'err');
    else setStatus('Probe fertig. Zum Behalten "Diese Stimme speichern" drücken.', 'done');
  } catch (err) { setStatus('Keine Verbindung zu Enzo', 'err'); }
  voiceBusy = false; drawVoice();
}
async function saveVoice(b) {
  const d = await post('/api/voice', {voice: pickVoice, fx: pickFx});
  if (d.error) { setStatus('Fehler: ' + d.error, 'err'); return; }
  savedVoice = d.voice; savedFx = d.fx; drawVoice();
  setStatus('Gespeichert: Enzo spricht jetzt mit ' + savedVoice + '.', 'done');
}
for (const v of VOICES) { const b = document.createElement('button'); b.textContent = v;
  b.dataset.v = v; b.onclick = () =]] { if (!voiceBusy) { pickVoice = v; preview(b); } };
  document.getElementById('voices').appendChild(b); }
FXNAMES.forEach((n, i) =]] { const b = document.createElement('button'); b.textContent = n;
  b.dataset.fx = i; b.onclick = () =]] { if (!voiceBusy) { pickFx = i; preview(b); } };
  document.getElementById('fx').appendChild(b); });
drawVoice();

// ----- speaker: tap = test sentence there and remember it -----
async function loadOuts(d) {
  if (!d) d = await (await fetch('/api/audio')).json();
  const box = document.getElementById('outs'); box.textContent = '';
  const all = [{id: 'auto', name: 'Automatisch'}].concat(d.ausgaenge);
  for (const o of all) { const b = document.createElement('button');
    b.className = 'grey' + (o.id === d.gewaehlt ? ' sel' : '');
    b.textContent = o.name; b.title = o.id;
    b.onclick = async () =]] { b.classList.add('busy');
      setStatus('Test auf ' + o.name + ' ...', 'busy');
      try { const r = await post('/api/audio', {output: o.id});
        if (r.error) setStatus('Fehler: ' + r.error, 'err');
        else { setStatus('Gespeichert: ' + o.name, 'done'); }
        loadOuts(r.ausgaenge ? r : null);
      } catch (err) { setStatus('Keine Verbindung zu Enzo', 'err'); } };
    box.appendChild(b); }
}
loadOuts();

document.getElementById('f').onsubmit = async (e) =]] {
  e.preventDefault();
  const t = document.getElementById('t'), send = document.getElementById('send');
  const text = t.value.trim(); if (!text) return;
  t.value = ''; send.disabled = true; chatBusy = true;
  setStatus('Enzo denkt nach und spricht ...', 'busy');
  setTimeout(poll, 300);
  try {
    const d = await post('/api/chat', {text});
    if (d.schlaeft) line('info', HINT);
  } catch (err) { line('info', 'Fehler: ' + err); }
  chatBusy = false; await poll(); rest(); send.disabled = false; t.focus();
};
[[/script]][[/body]][[/html]]""".replace("[[", "<").replace("]]", ">")


def asleep_answer():
    """Buttons do nothing while Enzo sleeps."""
    return jsonify(error=SLEEP_HINT, wach=False), 409


@app.get("/")
def index():
    return (PAGE.replace("%FEEL%", json.dumps(FEELINGS[1:]))
                .replace("%ACT%", json.dumps(ACTIONS, ensure_ascii=False))
                .replace("%AWAKE%", json.dumps(state["awake"]))
                .replace("%VOICES%", json.dumps(enzo_chat.VOICES))
                .replace("%VOICE%", json.dumps(enzo_chat.settings["voice"]))
                .replace("%FX%", json.dumps(enzo_chat.settings["fx"]))
                .replace("%HINT%", json.dumps(SLEEP_HINT, ensure_ascii=False)))


def say_fallback(key):
    """Fixed sentence from the Pi itself, for when the cloud does not answer."""
    motion.set_mode("speaking")
    try:
        text = enzo_chat.say_fallback(key)
    except Stopped:
        return
    except Exception as err:
        text = enzo_chat.FALLBACKS[key]
        log("info", f"Audio: {err}")
    finally:
        motion.set_mode("idle")
    log("enzo", f"Enzo: {text}")


def go_to_sleep():
    music.stop()
    motion.sleep()
    state["awake"] = False
    history.clear()


def run_turn(text, spoken=False):
    """One turn of the conversation, typed in the browser or heard by the microphone."""
    with chat_lock:
        enzo_chat.cancel.clear()
        if not state["awake"]:
            if not is_wake(text):
                return {"schlaeft": True, "wach": False}
            motion.wake_up()
            state["awake"] = True
        log("du", ("Du (gesprochen): " if spoken else "Du: ") + text)
        music.stop()
        motion.set_mode("thinking")
        history.append({"role": "user", "content": text})
        t0 = time.time()
        try:
            answer, new_messages = ask_claude(history)
        except anthropic.APIError as err:
            history.pop()
            motion.set_mode("idle")
            log("info", f"Claude antwortet nicht: {err}")
            offline = isinstance(err, anthropic.APIConnectionError)
            say_fallback("offline" if offline else "fehler")
            return {"error": str(err), "wach": state["awake"]}
        t1 = time.time()
        if enzo_chat.cancel.is_set():       # stop button while Claude was thinking
            history.clear()
            motion.set_mode("idle")
            return {"gestoppt": True, "wach": state["awake"]}
        if new_messages:
            history.extend(new_messages)
        else:
            history.pop()
        for step in answer["schritte"]:
            if step["sagen"]:
                log("enzo", f"Enzo: {step['sagen']}")
            if step["bewegungen"]:
                log("info", ("danach: " if step["ablauf"] == "danach" else "dabei: ")
                    + ", ".join(step["bewegungen"]))
        try:
            play_answer(motion, answer, say=speak)
        except Stopped:
            history.clear()
            return {"gestoppt": True, "wach": state["awake"]}
        except Exception as err:      # audio or TTS problem, the text is in the protocol
            log("info", f"Sprachausgabe: {err}")
        t2 = time.time()
        log("info", f"[{answer['gefuehl']}] (Claude {t1 - t0:.1f} s, Antwort {t2 - t1:.1f} s)")
        if is_bye(text):
            # goodbye: end the conversation and sleep until the next "Hallo Enzo"
            go_to_sleep()
            log("info", "Enzo ist eingeschlafen. Das Gespräch ist beendet.")
        elif answer["musik"]:
            error = music.start(answer["musik"], answer["musik_sekunden"])
            log("info", f"Musik: {error}" if error else
                f"♪ Enzo lädt und spielt: {answer['musik']} "
                '(stoppen: "Stopp" sagen, Knopf "Musik stoppen" oder neue Nachricht)')
    return {"antwort": answer["antwort"], "wach": state["awake"]}


def idle_sleep():
    """Nobody spoke for a while: sleep, so that no more audio is sent to the cloud."""
    with chat_lock:
        if state["awake"] and not music.playing():
            go_to_sleep()
            log("info", "Enzo ist eingeschlafen, weil lange niemand gesprochen hat.")


def heard_error(key):
    with chat_lock:
        enzo_chat.cancel.clear()
        log("info", "Die Spracherkennung ist nicht erreichbar.")
        say_fallback(key)


ears = Ears(awake=lambda: state["awake"], busy=chat_lock.locked, music=music.playing,
            on_text=lambda text: run_turn(text, spoken=True), on_stop=music.stop,
            on_error=heard_error, on_idle=idle_sleep)


@app.post("/api/chat")
def chat():
    text = (request.get_json(silent=True) or {}).get("text", "").strip()
    if not text:
        return jsonify(error="Kein Text"), 400
    return jsonify(run_turn(text))


@app.get("/api/state")
def get_state():
    since = request.args.get("since", 0, type=int)
    return jsonify(wach=state["awake"], mikrofon=ears.status,
                   beschaeftigt=chat_lock.locked(), musik=music.playing(),
                   events=[e for e in list(events) if e["id"] > since])


@app.post("/api/stop")
def stop_all():
    """Stop button: silence, no movement, conversation over. Enzo goes to sleep."""
    enzo_chat.stop_speaking()
    music.stop()
    motion.abort()
    if state["awake"]:
        motion.sleep(wait=False)
    state["awake"] = False
    history.clear()
    log("info", "Stopp gedrückt. Enzo ist still und schläft.")
    return jsonify(ok=True, wach=False)


def audio_info():
    return {"gewaehlt": enzo_chat.settings["output"], "aktiv": enzo_chat.output_device(),
            "ausgaenge": enzo_chat.output_devices()}


@app.get("/api/audio")
def audio_get():
    return jsonify(audio_info())


@app.post("/api/audio")
def audio_set():
    output = (request.get_json(silent=True) or {}).get("output")
    if output != "auto" and output not in [d["id"] for d in enzo_chat.output_devices()]:
        return jsonify(error="Unbekannter Ausgang"), 400
    enzo_chat.save_settings(output=output)
    with chat_lock:
        enzo_chat.cancel.clear()
        try:
            speak("Test. Hörst du mich auf diesem Lautsprecher?")
        except Stopped:
            pass
        except Exception as err:
            return jsonify(error=str(err), **audio_info()), 502
    return jsonify(ok=True, **audio_info())


@app.post("/api/music/stop")
def music_stop():
    music.stop()
    return jsonify(ok=True)


@app.post("/api/feel/<name>")
def feel(name):
    if name not in FEELINGS:
        return jsonify(error="Unbekanntes Gefühl"), 404
    if not state["awake"]:
        return asleep_answer()
    motion.feel(name)
    motion.jobs.join()            # answer only when Enzo has finished the move
    return jsonify(ok=True)


@app.post("/api/action/<name>")
def action(name):
    if name not in ACTIONS:
        return jsonify(error="Unbekannte Bewegung"), 404
    if not state["awake"]:
        return asleep_answer()
    motion.action(name)
    motion.jobs.join()
    return jsonify(ok=True)


def read_voice():
    data = request.get_json(silent=True) or {}
    voice, fx = data.get("voice"), data.get("fx")
    if voice not in enzo_chat.VOICES or fx not in (0, 1, 2):
        return None, None
    return voice, fx


@app.post("/api/voice/preview")
def voice_preview():
    voice, fx = read_voice()
    if voice is None:
        return jsonify(error="Unbekannte Stimme"), 400
    with chat_lock:               # never two voices at the same time
        enzo_chat.cancel.clear()
        try:
            speak(enzo_chat.VOICE_SAMPLE, voice=voice, fx=fx)
        except Stopped:
            pass
        except Exception as err:
            return jsonify(error=str(err)), 502
    return jsonify(ok=True)


@app.post("/api/voice")
def voice_save():
    voice, fx = read_voice()
    if voice is None:
        return jsonify(error="Unbekannte Stimme"), 400
    enzo_chat.save_settings(voice=voice, fx=fx)
    threading.Thread(target=enzo_chat.prepare_fallbacks, daemon=True).start()
    return jsonify(ok=True, voice=voice, fx=fx)


@app.post("/api/wake")
def wake():
    motion.wake_up()
    state["awake"] = True
    motion.jobs.join()
    return jsonify(ok=True, wach=True)


@app.post("/api/sleep")
def sleep():
    go_to_sleep()
    return jsonify(ok=True, wach=False)


@app.post("/api/reset")
def reset():
    with chat_lock:
        history.clear()
    return jsonify(ok=True)


def terminate(signum, frame):
    raise KeyboardInterrupt       # systemd stop: leave through the clean-up below


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, terminate)
    motion.start(asleep=True)
    ears.start()
    threading.Thread(target=enzo_chat.prepare_fallbacks, daemon=True).start()
    print("Enzo Webinterface: http://parwar.local:5000")
    try:
        app.run(host="0.0.0.0", port=5000, threaded=True)
    except KeyboardInterrupt:
        pass
    finally:
        ears.stop()
        enzo_chat.stop_speaking()
        music.stop()
        if state["awake"]:
            motion.sleep()
        motion.stop()

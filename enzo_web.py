#!/usr/bin/env python3
"""Enzo web interface: chat and control Enzo from the browser.

Run:  python enzo_web.py          (with servos)
      python enzo_web.py --sim    (without servos)
Open: http://parwar.local:5000
"""
import sys
import threading
import time

import anthropic
from flask import Flask, jsonify, request

from enzo_chat import SLEEP_HINT, ask_claude, is_bye, is_wake, speak
from enzo_motion import ACTIONS, FEELINGS, Motion

app = Flask(__name__)
motion = Motion(simulate="--sim" in sys.argv)
history = []
chat_lock = threading.Lock()      # one conversation turn at a time
state = {"awake": False}          # Enzo starts asleep, "Hallo Enzo" wakes him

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
  .row { display: flex; flex-wrap: wrap; gap: 8px; }
[[/style]][[/head]][[body]]
[[h1]]Enzo[[/h1]][[div class="info" id="status"]][[/div]]
[[h2]]Gespräch[[/h2]]
[[div id="log"]][[/div]]
[[form id="f"]][[input id="t" placeholder="Hallo Enzo ..." autocomplete="off" autofocus]]
[[button id="send"]]Senden[[/button]][[/form]]
[[h2]]Gefühle[[/h2]][[div class="row" id="feel"]][[/div]]
[[h2]]Bewegungen[[/h2]][[div class="row" id="act"]][[/div]]
[[h2]]System[[/h2]][[div class="row"]]
[[button class="grey" onclick="press(this, '/api/wake', 'Enzo wacht auf')"]]Aufwachen[[/button]]
[[button class="grey" onclick="press(this, '/api/sleep', 'Enzo schläft ein')"]]Schlafen[[/button]]
[[button class="grey" onclick="press(this, '/api/reset', 'Gespräch neu gestartet')"]]Gespräch neu starten[[/button]][[/div]]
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
let pending = 0;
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
document.getElementById('f').onsubmit = async (e) =]] {
  e.preventDefault();
  const t = document.getElementById('t'), send = document.getElementById('send');
  const text = t.value.trim(); if (!text) return;
  t.value = ''; send.disabled = true; line('du', 'Du: ' + text);
  setStatus('Enzo denkt nach und spricht ...', 'busy');
  try {
    const d = await post('/api/chat', {text});
    if (d.wach !== undefined) awake = d.wach;
    if (d.error) line('info', 'Fehler: ' + d.error);
    else if (d.schlaeft) line('info', HINT);
    else { line('enzo', 'Enzo: ' + d.antwort);
      line('info', '[' + d.gefuehl + '] ' + (d.bewegungen.join(', ') || 'keine Bewegung') +
           ' (Claude ' + d.claude_s + ' s, Sprechen ' + d.sprechen_s + ' s)');
      if (!d.wach) line('info', 'Enzo ist eingeschlafen. Das Gespräch ist beendet.'); }
  } catch (err) { line('info', 'Fehler: ' + err); }
  rest(); send.disabled = false; t.focus();
};
[[/script]][[/body]][[/html]]""".replace("[[", "<").replace("]]", ">")


def asleep_answer():
    """Buttons do nothing while Enzo sleeps."""
    return jsonify(error=SLEEP_HINT, wach=False), 409


@app.get("/")
def index():
    import json
    return (PAGE.replace("%FEEL%", json.dumps(FEELINGS[1:]))
                .replace("%ACT%", json.dumps(ACTIONS, ensure_ascii=False))
                .replace("%AWAKE%", json.dumps(state["awake"]))
                .replace("%HINT%", json.dumps(SLEEP_HINT, ensure_ascii=False)))


@app.post("/api/chat")
def chat():
    text = (request.get_json(silent=True) or {}).get("text", "").strip()
    if not text:
        return jsonify(error="Kein Text"), 400
    with chat_lock:
        if not state["awake"]:
            if not is_wake(text):
                return jsonify(schlaeft=True, wach=False)
            motion.wake_up()
            state["awake"] = True
        motion.set_mode("thinking")
        history.append({"role": "user", "content": text})
        t0 = time.time()
        try:
            answer, feeling, actions, content = ask_claude(history)
        except anthropic.APIError as err:
            history.pop()
            motion.set_mode("idle")
            return jsonify(error=f"Claude: {err}"), 502
        t1 = time.time()
        if content is not None:
            history.append({"role": "assistant", "content": content})
        else:
            history.pop()
        motion.feel(feeling)
        for a in actions:
            motion.action(a)
        motion.set_mode("speaking")
        audio_error = None
        try:
            speak(answer)
        except Exception as err:      # audio or TTS problem, still return the text
            audio_error = str(err)
        motion.set_mode("idle")
        t2 = time.time()
        if is_bye(text):
            # goodbye: end the conversation and sleep until the next "Hallo Enzo"
            motion.sleep()
            state["awake"] = False
            history.clear()
    print(f"Du: {text}\nEnzo: {answer}\n  [{feeling}, {actions}]")
    return jsonify(antwort=answer, gefuehl=feeling, bewegungen=actions,
                   claude_s=round(t1 - t0, 1), sprechen_s=round(t2 - t1, 1),
                   audio_fehler=audio_error, wach=state["awake"])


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


@app.post("/api/wake")
def wake():
    motion.wake_up()
    state["awake"] = True
    motion.jobs.join()
    return jsonify(ok=True, wach=True)


@app.post("/api/sleep")
def sleep():
    motion.sleep()
    state["awake"] = False
    with chat_lock:
        history.clear()
    return jsonify(ok=True, wach=False)


@app.post("/api/reset")
def reset():
    with chat_lock:
        history.clear()
    return jsonify(ok=True)


if __name__ == "__main__":
    motion.start(asleep=True)
    print("Enzo Webinterface: http://parwar.local:5000")
    try:
        app.run(host="0.0.0.0", port=5000, threaded=True)
    finally:
        if state["awake"]:
            motion.sleep()
        motion.stop()

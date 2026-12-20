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

import enzo_chat
from enzo_chat import SLEEP_HINT, Music, ask_claude, is_bye, is_wake, play_answer, speak
from enzo_motion import ACTIONS, FEELINGS, Motion

app = Flask(__name__)
motion = Motion(simulate="--sim" in sys.argv)
music = Music(motion)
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
  button.sel { outline: 3px solid #2e9e4f; }
  button.pick { background: #2b6cb0; }
  .hint { color: #888; font-size: .85rem; margin: 0 0 8px; }
  table { border-collapse: collapse; width: 100%; background: #1e2127; border-radius: 10px; }
  td, th { padding: 7px 10px; text-align: right; font-size: .92rem; }
  td:first-child, th:first-child { text-align: left; } th { color: #f66; }
  tr.sum td { border-top: 1px solid #444; font-weight: bold; }
  .row { display: flex; flex-wrap: wrap; gap: 8px; }
[[/style]][[/head]][[body]]
[[h1]]Enzo[[/h1]][[div class="info" id="status"]][[/div]]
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
[[h2]]Kosten (Schätzung)[[/h2]]
[[table id="costs"]][[/table]]
[[p class="hint" id="costnote"]][[/p]]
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
// ----- costs -----
const usd = (v) =]] '$' + v.toFixed(v [[ 1 ? 3 : 2);
async function loadCosts() {
  try {
    const d = await (await fetch('/api/costs')).json(), h = d.heute, g = d.gesamt;
    const rows = [
      ['', 'Heute', 'Gesamt'],
      ['Antworten von Enzo', h.antworten, g.antworten],
      ['Claude (' + Math.round(g.input_tokens / 1000) + 'k rein, ' +
        Math.round(g.output_tokens / 1000) + 'k raus)', usd(h.claude_usd), usd(g.claude_usd)],
      ['Internet-Suchen (' + g.suchen + ')', usd(h.suche_usd), usd(g.suche_usd)],
      ['Stimme (' + (g.tts_sekunden / 60).toFixed(1) + ' min)', usd(h.tts_usd), usd(g.tts_usd)],
      ['Total', usd(h.total_usd), usd(g.total_usd)] ];
    const t = document.getElementById('costs'); t.textContent = '';
    rows.forEach((r, i) =]] { const tr = document.createElement('tr');
      if (i === rows.length - 1) tr.className = 'sum';
      r.forEach((c) =]] { const cell = document.createElement(i ? 'td' : 'th');
        cell.textContent = c; tr.appendChild(cell); });
      t.appendChild(tr); });
    document.getElementById('costnote').textContent = 'Gezählt seit ' + d.seit +
      ' auf diesem Pi. Geschätzt aus Tokens und Sprechzeit, die genaue Rechnung steht' +
      ' in den Konsolen von Anthropic und OpenAI.';
  } catch (err) {}
}
loadCosts();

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
    loadCosts();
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
    else { for (const s of d.schritte) {
        if (s.sagen) line('enzo', 'Enzo: ' + s.sagen);
        if (s.bewegungen.length) line('info', (s.ablauf === 'danach' ? 'danach: ' : 'dabei: ') +
                                              s.bewegungen.join(', ')); }
      line('info', '[' + d.gefuehl + '] (Claude ' + d.claude_s + ' s, Antwort ' + d.sprechen_s + ' s)');
      if (d.musik) line('info', '♪ Enzo lädt und spielt: ' + d.musik + ' (stoppen: Knopf "Musik stoppen" oder neue Nachricht)');
      if (d.musik_fehler) line('info', 'Musik: ' + d.musik_fehler);
      if (!d.wach) line('info', 'Enzo ist eingeschlafen. Das Gespräch ist beendet.'); }
  } catch (err) { line('info', 'Fehler: ' + err); }
  rest(); send.disabled = false; t.focus(); loadCosts();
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
                .replace("%VOICES%", json.dumps(enzo_chat.VOICES))
                .replace("%VOICE%", json.dumps(enzo_chat.settings["voice"]))
                .replace("%FX%", json.dumps(enzo_chat.settings["fx"]))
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
        music.stop()
        motion.set_mode("thinking")
        history.append({"role": "user", "content": text})
        t0 = time.time()
        try:
            answer, new_messages = ask_claude(history)
        except anthropic.APIError as err:
            history.pop()
            motion.set_mode("idle")
            return jsonify(error=f"Claude: {err}"), 502
        t1 = time.time()
        if new_messages:
            history.extend(new_messages)
        else:
            history.pop()
        audio_error = None
        try:
            play_answer(motion, answer, say=speak)
        except Exception as err:      # audio or TTS problem, still return the text
            audio_error = str(err)
        t2 = time.time()
        music_error = None
        if is_bye(text):
            # goodbye: end the conversation and sleep until the next "Hallo Enzo"
            motion.sleep()
            state["awake"] = False
            history.clear()
        elif answer["musik"]:
            music_error = music.start(answer["musik"], answer["musik_sekunden"])
    print(f"Du: {text}\nEnzo: {answer['antwort']}\n  [{answer['gefuehl']}, {answer['bewegungen']}]")
    return jsonify(antwort=answer["antwort"], gefuehl=answer["gefuehl"],
                   bewegungen=answer["bewegungen"], schritte=answer["schritte"],
                   musik=answer["musik"] if not music_error else "",
                   musik_fehler=music_error,
                   claude_s=round(t1 - t0, 1), sprechen_s=round(t2 - t1, 1),
                   audio_fehler=audio_error, wach=state["awake"])


@app.get("/api/costs")
def costs():
    return jsonify(enzo_chat.cost_overview())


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
        try:
            speak(enzo_chat.VOICE_SAMPLE, voice=voice, fx=fx)
        except Exception as err:
            return jsonify(error=str(err)), 502
    return jsonify(ok=True)


@app.post("/api/voice")
def voice_save():
    voice, fx = read_voice()
    if voice is None:
        return jsonify(error="Unbekannte Stimme"), 400
    enzo_chat.save_settings(voice, fx)
    return jsonify(ok=True, voice=voice, fx=fx)


@app.post("/api/wake")
def wake():
    motion.wake_up()
    state["awake"] = True
    motion.jobs.join()
    return jsonify(ok=True, wach=True)


@app.post("/api/sleep")
def sleep():
    music.stop()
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
        music.stop()
        if state["awake"]:
            motion.sleep()
        motion.stop()

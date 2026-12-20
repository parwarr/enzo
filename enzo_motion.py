#!/usr/bin/env python3
"""Enzo body language: a background thread that keeps Enzo alive.

Only the worker thread talks to the servo HAT. The chat sets a mode
(idle / thinking / speaking) and queues a feeling or a gesture.
The two MG996R (ch4 turn, ch5 nod) never move at the same time.
"""
import math
import queue
import random
import threading
import time

# Calibration measured during the build
YAW, PITCH, LIDS, TURN, NOD = 0, 1, 2, 4, 5
MID = {YAW: 105, PITCH: 90, LIDS: 100, TURN: 90, NOD: 90}
YAW_RANGE = 28          # eyes left/right
PITCH_RANGE = 45        # eyes up/down
LID_OPEN, LID_HALF, LID_CLOSED = 100, 72, 50
TURN_RANGE = 25
NOD_DOWN, NOD_UP = 15, -5

# Flip to -1 if a direction is the wrong way round on the real head
YAW_LEFT = 1            # +1: bigger angle = eyes look to Enzo's left
PITCH_UP = 1            # +1: bigger angle = eyes look up
TURN_LEFT = 1           # +1: bigger angle = head turns to Enzo's left

FEELINGS = ["neutral", "freudig", "neugierig", "nachdenklich",
            "erschrocken", "verwirrt", "traurig", "muede"]
GESTURES = ["keine", "ja", "nein"]
# Moves Enzo can choose himself during a conversation (and buttons in the web UI)
ACTIONS = {
    "augen_links": "schaut mit den Augen nach links",
    "augen_rechts": "schaut mit den Augen nach rechts",
    "augen_hoch": "schaut nach oben",
    "augen_runter": "schaut nach unten",
    "augen_hin_und_her": "bewegt die Augen schnell nach links und rechts",
    "augen_rollen": "rollt die Augen einmal im Kreis",
    "blinzeln": "blinzelt zweimal",
    "augen_zu": "schliesst die Augen kurz",
    "staunen": "reisst die Augen auf und hebt den Kopf",
    "kopf_links": "dreht den Kopf nach links",
    "kopf_rechts": "dreht den Kopf nach rechts",
    "kopf_hoch": "hebt den Kopf",
    "kopf_runter": "senkt den Kopf",
    "nicken": "nickt (ja)",
    "kopfschuetteln": "schüttelt den Kopf (nein)",
    "umschauen": "schaut sich im Raum um",
    "tanzen": "tanzt im Takt mit Kopf und Augen, solange er spricht oder singt",
}


class Motion:
    def __init__(self, simulate=False):
        self.simulate = simulate
        self.kit = None
        if not simulate:
            from adafruit_servokit import ServoKit
            self.kit = ServoKit(channels=16)
            for ch in MID:
                self.kit.servo[ch].set_pulse_width_range(500, 2500)
        self.pos = {}
        self.mode = "idle"
        self.lid_rest = LID_OPEN
        self.asleep = False
        self._life = False      # True while the life loop moves (can be interrupted)
        self._abort = False     # True after the stop button: end the running move
        self.jobs = queue.Queue()
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)

    # ---------- public API (called from the chat) ----------
    def start(self, asleep=False):
        # Set one servo after the other (power budget)
        pose = dict(MID)
        if asleep:
            # sleeping pose: lids closed, eyes down, head lowered
            pose[LIDS] = LID_CLOSED
            pose[PITCH] = MID[PITCH] - PITCH_UP * 0.4 * PITCH_RANGE
            pose[NOD] = MID[NOD] + 10
            self.asleep = True
        for ch, a in pose.items():
            self._set(ch, a)
            time.sleep(0.3)
        self.thread.start()

    def set_mode(self, mode):
        self.mode = mode

    def feel(self, feeling):
        if feeling in FEELINGS and feeling != "neutral":
            self.jobs.put(("feel", feeling))

    def gesture(self, name):
        if name in ("ja", "nein"):
            self.jobs.put(("gesture", name))

    def action(self, name):
        if name in ACTIONS:
            self.jobs.put(("action", name))

    def wake_up(self):
        self.jobs.put(("wake", None))

    def sleep(self, wait=True):
        self.jobs.put(("sleep", None))
        if wait:
            self.jobs.join()

    def abort(self):
        """Stop button: drop all waiting moves and end the running one at once."""
        self._abort = True
        try:
            while True:
                self.jobs.get_nowait()
                self.jobs.task_done()
        except queue.Empty:
            pass
        self.mode = "idle"

    def stop(self):
        self.running = False
        self.thread.join(timeout=3)

    # ---------- low level ----------
    def _set(self, ch, angle):
        angle = max(0, min(180, angle))
        if self.kit:
            self.kit.servo[ch].angle = angle
        self.pos[ch] = angle

    def _move(self, targets, dur=0.4):
        """Eased move of several servos. ch4 and ch5 are split into two moves."""
        if TURN in targets and NOD in targets:
            nod = targets.pop(NOD)
            self._move(targets, dur)
            targets = {NOD: nod}
        steps = max(1, int(dur / 0.02))
        start = {ch: self.pos.get(ch, a) for ch, a in targets.items()}
        for i in range(1, steps + 1):
            k = (1 - math.cos(math.pi * i / steps)) / 2
            for ch, a in targets.items():
                self._set(ch, start[ch] + (a - start[ch]) * k)
            time.sleep(0.02)
            if self._abort or (self._life and not self.jobs.empty()):
                return            # stop button, or a button or the chat wants to move
        if self.simulate:
            print("  [motion]", {ch: round(a) for ch, a in targets.items()})

    def _pause(self, seconds):
        """Hold a pose. Ends early when the stop button is pressed."""
        end = time.time() + seconds
        while time.time() < end and not self._abort:
            time.sleep(0.02)

    def _eyes(self, x=0.0, y=0.0, dur=0.25):
        """x, y from -1 to 1. x>0 = left, y>0 = up."""
        self._move({YAW: MID[YAW] + YAW_LEFT * x * YAW_RANGE,
                    PITCH: MID[PITCH] + PITCH_UP * y * PITCH_RANGE}, dur)

    def _blink(self):
        rest = self.pos.get(LIDS, self.lid_rest)
        self._move({LIDS: LID_CLOSED}, 0.08)
        time.sleep(0.04)
        self._move({LIDS: rest}, 0.14)

    def _turn(self, x, dur=0.6):
        self._move({TURN: MID[TURN] + TURN_LEFT * x * TURN_RANGE}, dur)

    def _nod(self, amount, dur=0.4):
        self._move({NOD: MID[NOD] + amount}, dur)

    # ---------- feelings and gestures ----------
    def _do_feel(self, f):
        if f == "freudig":
            self.lid_rest = LID_OPEN
            self._move({LIDS: LID_OPEN}, 0.15)
            self._eyes(0, 0.2)
            self._nod(-4, 0.25); self._nod(3, 0.25); self._nod(0, 0.3)
        elif f == "neugierig":
            self.lid_rest = LID_OPEN
            side = random.choice([-1, 1])
            self._eyes(0.6 * side, 0.1, 0.2)
            self._turn(0.4 * side, 0.6)
            self._move({LIDS: LID_OPEN}, 0.1)
        elif f == "nachdenklich":
            self.lid_rest = 88
            self._eyes(0.5 * random.choice([-1, 1]), 0.7, 0.4)
            self._move({LIDS: 88}, 0.3)
            self._turn(0.15, 0.8)
        elif f == "erschrocken":
            self.lid_rest = LID_OPEN
            self._move({LIDS: LID_OPEN}, 0.05)
            self._eyes(0, 0.3, 0.08)
            self._nod(NOD_UP, 0.15)
            self._pause(0.4)
            self._nod(0, 0.6)
        elif f == "verwirrt":
            self.lid_rest = 90
            for x in (0.7, -0.7, 0.5, 0):
                self._eyes(x, 0.2, 0.15)
                self._pause(0.1)
            self._turn(0.25, 0.4); self._turn(-0.2, 0.5); self._turn(0, 0.4)
        elif f == "traurig":
            self.lid_rest = 75
            self._move({LIDS: 75}, 0.5)
            self._eyes(0, -0.6, 0.6)
            self._nod(10, 0.9)
        elif f == "muede":
            self.lid_rest = 68
            self._move({LIDS: 60}, 0.6)
            self._pause(0.3)
            self._move({LIDS: 68}, 0.4)
            self._eyes(0, -0.3, 0.6)

    def _do_gesture(self, g):
        if g == "ja":
            for _ in range(2):
                self._nod(NOD_DOWN * 0.8, 0.3)
                self._nod(NOD_UP, 0.3)
            self._nod(0, 0.3)
        elif g == "nein":
            for x in (0.6, -0.6, 0.6, -0.6):
                self._turn(x, 0.3)
            self._turn(0, 0.3)

    def _do_action(self, a):
        hold = 0.7
        if a == "augen_links":
            self._eyes(0.9, 0, 0.25); self._pause(hold)
        elif a == "augen_rechts":
            self._eyes(-0.9, 0, 0.25); self._pause(hold)
        elif a == "augen_hoch":
            self._eyes(0, 0.9, 0.25); self._pause(hold)
        elif a == "augen_runter":
            self._eyes(0, -0.8, 0.25); self._pause(hold)
        elif a == "augen_hin_und_her":
            for _ in range(3):
                self._eyes(0.9, 0, 0.12)
                self._eyes(-0.9, 0, 0.12)
            self._eyes(0, 0, 0.15)
        elif a == "augen_rollen":
            for i in range(17):
                w = 2 * math.pi * i / 16
                self._eyes(0.8 * math.sin(w), 0.8 * math.cos(w), 0.06)
            self._eyes(0, 0, 0.15)
        elif a == "blinzeln":
            self._blink(); self._pause(0.15); self._blink()
        elif a == "augen_zu":
            self._move({LIDS: LID_CLOSED}, 0.3); self._pause(1.0)
            self._move({LIDS: self.lid_rest}, 0.4)
        elif a == "staunen":
            self._move({LIDS: LID_OPEN}, 0.05)
            self._eyes(0, 0.4, 0.1)
            self._nod(NOD_UP, 0.2); self._pause(0.8)
            self._nod(0, 0.6)
        elif a == "kopf_links":
            self._eyes(0.5, 0, 0.15); self._turn(0.9, 0.6); self._pause(hold)
        elif a == "kopf_rechts":
            self._eyes(-0.5, 0, 0.15); self._turn(-0.9, 0.6); self._pause(hold)
        elif a == "kopf_hoch":
            self._nod(NOD_UP, 0.5); self._pause(hold)
        elif a == "kopf_runter":
            self._nod(12, 0.6); self._pause(hold)
        elif a == "nicken":
            self._do_gesture("ja")
        elif a == "kopfschuetteln":
            self._do_gesture("nein")
        elif a == "tanzen":
            for i in range(12):           # button in the web UI: a short dance
                self._dance_step(i)
            self._relax()
        elif a == "umschauen":
            self._eyes(0.7, 0.1, 0.2); self._turn(0.8, 1.0); self._pause(0.6)
            self._eyes(-0.7, 0.1, 0.3); self._turn(-0.8, 1.6); self._pause(0.6)
            self._eyes(0, 0, 0.3); self._turn(0, 1.0)

    def _dance_step(self, i):
        """One beat of the dance. Turn and nod alternate, never together."""
        beat = i % 4
        if beat == 0:
            self._eyes(0.7, 0.2, 0.1)
            self._turn(0.7, 0.35)
        elif beat == 2:
            self._eyes(-0.7, 0.2, 0.1)
            self._turn(-0.7, 0.35)
        else:
            self._nod(9, 0.18)
            self._nod(-3, 0.18)
            if i % 8 == 7:
                self._blink()

    def _relax(self):
        """Slowly back to neutral after an answer."""
        self.lid_rest = LID_OPEN
        self._move({LIDS: LID_OPEN, YAW: MID[YAW], PITCH: MID[PITCH]}, 0.6)
        self._turn(0, 0.8)
        self._nod(0, 0.8)

    # ---------- the life loop ----------
    def _run(self):
        next_blink = time.time() + 2
        next_look = time.time() + 1
        next_head = time.time() + 1.5
        last_mode = self.mode
        beat = 0
        while self.running:
            try:
                kind, arg = self.jobs.get(timeout=0.05)
                self._life = False
                self._abort = False
                if kind == "feel":
                    self._do_feel(arg)
                elif kind == "gesture":
                    self._do_gesture(arg)
                elif kind == "action":
                    self._do_action(arg)
                elif kind == "wake":
                    self.asleep = False
                    self._move({LIDS: LID_CLOSED, NOD: MID[NOD] + 10}, 0.5)
                    self._pause(0.5)
                    self._move({LIDS: LID_HALF}, 0.6)
                    self._blink(); self._blink()
                    self._move({LIDS: LID_OPEN}, 0.3)
                    self._nod(0, 0.8)
                    self._eyes(0.5, 0); self._eyes(-0.5, 0, 0.4); self._eyes(0, 0)
                elif kind == "sleep":
                    self._relax()
                    self._move({LIDS: LID_HALF}, 0.8)
                    self._eyes(0, -0.4, 0.8)
                    self._move({LIDS: LID_CLOSED}, 0.8)
                    self._nod(10, 1.2)
                    self.asleep = True
                self.jobs.task_done()
                # hold the pose for a moment so the move is clearly visible
                hold = time.time() + 1.2
                next_look = max(next_look, hold)
                next_head = max(next_head, hold)
                next_blink = max(next_blink, time.time() + 0.6)
                continue
            except queue.Empty:
                self._abort = False
            if self.asleep:
                continue          # no blinking or looking around while asleep

            now = time.time()
            mode = self.mode
            self._life = True
            if mode != last_mode:
                if mode == "thinking":
                    # look up to the side, as if thinking
                    self._eyes(random.choice([-0.5, 0.5]), 0.6, 0.35)
                elif mode == "idle" and last_mode in ("speaking", "dancing"):
                    self._relax()
                last_mode = mode

            if mode == "still":
                # announcing the next trick: only blink, no other movement
                if now >= next_blink:
                    self._blink()
                    next_blink = now + random.uniform(2, 4)
                self._life = False
                continue

            if mode == "dancing":
                self._dance_step(beat)
                beat += 1
                self._life = False
                continue

            if now >= next_blink:
                self._blink()
                if random.random() < 0.15:
                    self._pause(0.15); self._blink()      # double blink
                gap = {"speaking": (1.5, 3.5), "thinking": (3, 6)}.get(mode, (2.5, 6))
                next_blink = now + random.uniform(*gap)

            if now >= next_look:
                if mode == "speaking":
                    self._eyes(random.uniform(-0.25, 0.25), random.uniform(-0.15, 0.2), 0.15)
                    next_look = now + random.uniform(0.6, 1.6)
                elif mode == "thinking":
                    self._eyes(random.uniform(-0.6, 0.6), random.uniform(0.4, 0.8), 0.3)
                    next_look = now + random.uniform(1.0, 2.0)
                else:
                    self._eyes(random.uniform(-0.6, 0.6), random.uniform(-0.3, 0.3), 0.3)
                    next_look = now + random.uniform(1.5, 4.0)

            if now >= next_head:
                if mode == "speaking":
                    # small head movement while talking, one servo at a time
                    if random.random() < 0.5:
                        self._turn(random.uniform(-0.5, 0.5), 0.7)
                    else:
                        self._nod(random.uniform(-5, 10), 0.5)
                    next_head = now + random.uniform(0.8, 1.8)
                elif mode == "idle":
                    if random.random() < 0.7:
                        self._turn(random.uniform(-0.5, 0.5), 1.2)
                    else:
                        self._nod(random.uniform(-4, 8), 1.0)
                    next_head = now + random.uniform(3, 6)
                else:
                    # thinking: slow head tilt to the side
                    self._turn(random.uniform(-0.35, 0.35), 1.2)
                    next_head = now + random.uniform(2, 3.5)
            self._life = False


if __name__ == "__main__":
    # Quick demo without the chat: python enzo_motion.py
    import sys
    m = Motion(simulate="--sim" in sys.argv)
    m.start()
    m.wake_up()
    time.sleep(4)
    for f in FEELINGS[1:]:
        print("Gefühl:", f)
        m.feel(f)
        m.set_mode("speaking")
        time.sleep(4)
        m.set_mode("idle")
        time.sleep(2)
    m.gesture("ja"); time.sleep(3)
    m.gesture("nein"); time.sleep(3)
    m.sleep()
    m.stop()

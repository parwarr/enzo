import time, math
from adafruit_servokit import ServoKit
kit = ServoKit(channels=16)
yaw, pitch, lid = kit.servo[0], kit.servo[1], kit.servo[2]
turn, nod = kit.servo[4], kit.servo[5]
ALL = (yaw, pitch, lid, turn, nod)
for s in ALL:
    s.set_pulse_width_range(500, 2500)
Y_MID, Y_W = 105, 28
P_MID, P_W = 90, 45
OPEN, CLOSED = 100, 50
T_MID, T_W = 90, 25
N_MID, N_DOWN, N_UP = 90, 15, 5
pos = {}
def move(targets, steps=30, pause=0.012):
    start = {s: pos.get(s, t) for s, t in targets.items()}
    for i in range(1, steps + 1):
        for s, t in targets.items():
            a = start[s] + (t - start[s]) * (1 - math.cos(math.pi * i / steps)) / 2
            s.angle = a
            pos[s] = a
        time.sleep(pause)
def blink():
    move({lid: CLOSED}, 8, 0.01)
    move({lid: OPEN}, 8, 0.01)
def head(s, t):
    move({s: t}, 40, 0.015)
print("Start")
for s, a in ((yaw, Y_MID), (pitch, P_MID), (lid, OPEN)):
    s.angle = a; pos[s] = a
time.sleep(0.3)
turn.angle = T_MID; pos[turn] = T_MID; time.sleep(0.5)
nod.angle = N_MID; pos[nod] = N_MID; time.sleep(0.5)
print("Aufwachen"); blink(); time.sleep(0.3); blink()
print("Umschauen")
move({yaw: Y_MID - Y_W}); head(turn, T_MID - T_W); time.sleep(0.6)
move({yaw: Y_MID + Y_W}); head(turn, T_MID + T_W); time.sleep(0.6)
move({yaw: Y_MID}); head(turn, T_MID); blink()
print("Hoch und runter")
move({pitch: P_MID + P_W}); head(nod, N_MID - N_UP); time.sleep(0.6)
move({pitch: P_MID - P_W}); head(nod, N_MID + N_DOWN); time.sleep(0.6)
move({pitch: P_MID}); head(nod, N_MID); blink()
print("Nein")
for i in range(2):
    head(turn, T_MID - 20); head(turn, T_MID + 20)
head(turn, T_MID); time.sleep(0.4)
print("Ja")
for i in range(2):
    head(nod, N_MID + N_DOWN); head(nod, N_MID - N_UP)
head(nod, N_MID); blink(); time.sleep(0.3); blink()
for s in ALL:
    s.angle = None
print("Enzo fertig!")

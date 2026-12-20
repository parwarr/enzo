import time, math
from adafruit_servokit import ServoKit
kit = ServoKit(channels=16)
yaw, pitch, lid = kit.servo[0], kit.servo[1], kit.servo[2]
for s in (yaw, pitch, lid):
    s.set_pulse_width_range(500, 2500)
Y_MID, Y_W = 105, 28
P_MID, P_W = 90, 45
OPEN, CLOSED = 100, 50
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
for s, a in ((yaw, Y_MID), (pitch, P_MID), (lid, OPEN)):
    s.angle = a
    pos[s] = a
time.sleep(0.5)
move({yaw: Y_MID - Y_W}); time.sleep(0.5)
move({yaw: Y_MID + Y_W}); time.sleep(0.5)
move({yaw: Y_MID}); blink(); time.sleep(0.4)
move({pitch: P_MID + P_W}); time.sleep(0.5)
move({pitch: P_MID - P_W}); time.sleep(0.5)
move({pitch: P_MID}); blink(); time.sleep(0.4)
move({yaw: Y_MID - Y_W, pitch: P_MID + P_W}); time.sleep(0.4)
move({yaw: Y_MID + Y_W, pitch: P_MID + P_W}); time.sleep(0.4)
move({yaw: Y_MID + Y_W, pitch: P_MID - P_W}); time.sleep(0.4)
move({yaw: Y_MID - Y_W, pitch: P_MID - P_W}); time.sleep(0.4)
move({yaw: Y_MID, pitch: P_MID}); blink(); time.sleep(0.3); blink()
for s in (yaw, pitch, lid):
    s.angle = None
print("Alles OK!")

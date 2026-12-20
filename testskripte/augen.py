import time
from adafruit_servokit import ServoKit
kit = ServoKit(channels=16)
eyes, lid = kit.servo[0], kit.servo[2]
for s in (eyes, lid):
    s.set_pulse_width_range(500, 2500)
MID, W = 105, 28
OPEN, CLOSED = 100, 50
def ramp(s, a, b, pause=0.01):
    step = 1 if b > a else -1
    for x in range(a, b + step, step):
        s.angle = x
        time.sleep(pause)
def blink():
    ramp(lid, OPEN, CLOSED, 0.004)
    ramp(lid, CLOSED, OPEN, 0.004)
eyes.angle = MID
lid.angle = OPEN
time.sleep(0.5)
ramp(eyes, MID, MID - W); time.sleep(0.6)
ramp(eyes, MID - W, MID + W); time.sleep(0.6)
ramp(eyes, MID + W, MID); time.sleep(0.4)
blink(); time.sleep(0.3); blink()
eyes.angle = None
lid.angle = None
print("Augen OK!")

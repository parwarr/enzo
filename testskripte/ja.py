import time
from adafruit_servokit import ServoKit
kit = ServoKit(channels=16)
s = kit.servo[5]
s.set_pulse_width_range(500, 2500)
MID, DOWN, UP, NODS = 90, 15, 5, 2

def ramp(a, b, pause=0.01):
    step = 1 if b > a else -1
    for x in range(a, b + step, step):
        s.angle = x
        time.sleep(pause)

s.angle = MID
time.sleep(0.3)
for i in range(NODS):
    ramp(MID, MID + DOWN)
    ramp(MID + DOWN, MID - UP)
    ramp(MID - UP, MID)
time.sleep(0.3)
s.angle = None
print("Ja!")

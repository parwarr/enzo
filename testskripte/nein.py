import time
from adafruit_servokit import ServoKit
kit = ServoKit(channels=16)
s = kit.servo[4]
s.set_pulse_width_range(500, 2500)
MID, W, SHAKES = 90, 25, 3

def ramp(a, b, pause=0.008):
    step = 1 if b > a else -1
    for x in range(a, b + step, step):
        s.angle = x
        time.sleep(pause)

s.angle = MID
time.sleep(0.3)
ramp(MID, MID - W)
for i in range(SHAKES):
    ramp(MID - W, MID + W)
    ramp(MID + W, MID - W)
ramp(MID - W, MID)
time.sleep(0.3)
s.angle = None
print("Nein!")

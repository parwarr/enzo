import sys, time
from adafruit_servokit import ServoKit

kit = ServoKit(channels=16)
s = kit.servo[2]
s.set_pulse_width_range(500, 2500)
w = int(sys.argv[1]) if len(sys.argv) > 1 else 10

def ramp(a, b):
    step = 1 if b > a else -1
    for x in range(a, b + step, step):
        s.angle = x
        time.sleep(0.03)

ramp(90, 90 - w); time.sleep(0.5)
ramp(90 - w, 90 + w); time.sleep(0.5)
ramp(90 + w, 90)
s.angle = None
print("lid test", w, "OK")

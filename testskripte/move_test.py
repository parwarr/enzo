import sys, time
from adafruit_servokit import ServoKit

ch = int(sys.argv[1])
w = int(sys.argv[2]) if len(sys.argv) > 2 else 20
kit = ServoKit(channels=16)
s = kit.servo[ch]
s.set_pulse_width_range(500, 2500)

def ramp(a, b):
    step = 1 if b > a else -1
    for x in range(a, b + step, step):
        s.angle = x
        time.sleep(0.03)

s.angle = 90; time.sleep(0.5)
ramp(90, 90 - w); time.sleep(0.5)
ramp(90 - w, 90 + w); time.sleep(0.5)
ramp(90 + w, 90)
s.angle = None
print("Kanal", ch, "Weg", w, "OK")

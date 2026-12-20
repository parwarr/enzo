# sweep_one.py - slowly sweep one channel around center: python sweep_one.py 0
import sys, time
from adafruit_servokit import ServoKit

ch = int(sys.argv[1])
kit = ServoKit(channels=16, address=0x40)
kit.servo[ch].set_pulse_width_range(500, 2500)

def ramp(start, end, step=2, delay=0.02):
    d = 1 if end > start else -1
    for a in range(start, end + d, step * d):
        kit.servo[ch].angle = a
        time.sleep(delay)

ramp(90, 60); ramp(60, 120); ramp(120, 90)
kit.servo[ch].angle = None  # release the servo
print(f"channel {ch} OK")

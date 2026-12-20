import sys
from adafruit_servokit import ServoKit
kit = ServoKit(channels=16)
s = kit.servo[0]
s.set_pulse_width_range(500, 2500)
s.angle = int(sys.argv[1])
print("Augen auf", sys.argv[1])

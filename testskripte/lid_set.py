import sys
from adafruit_servokit import ServoKit
kit = ServoKit(channels=16)
kit.servo[2].set_pulse_width_range(500, 2500)
kit.servo[2].angle = int(sys.argv[1])
print("Kanal 2 auf", sys.argv[1])

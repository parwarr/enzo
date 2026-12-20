import time
from adafruit_servokit import ServoKit
kit = ServoKit(channels=16)
lid = kit.servo[2]
lid.set_pulse_width_range(500, 2500)
OPEN, CLOSED = 100, 50

def blink():
    lid.angle = CLOSED
    time.sleep(0.15)
    lid.angle = OPEN

lid.angle = OPEN
time.sleep(1)
for i in range(3):
    blink()
    time.sleep(1.5)
lid.angle = None
print("blink OK")

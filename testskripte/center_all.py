# center_all.py - move every Enzo servo to 90 degrees and hold
import time
from adafruit_servokit import ServoKit

CHANNELS = [0, 1, 2, 4, 5]   # channel 3 (mouth) not used
kit = ServoKit(channels=16, address=0x40)
for ch in CHANNELS:
    kit.servo[ch].set_pulse_width_range(500, 2500)
for ch in CHANNELS:
    kit.servo[ch].angle = 90
    print(f"channel {ch} -> 90")
    time.sleep(0.5)  # one at a time, the MG996Rs never start together
print("All centered. Press Ctrl+C to stop.")
while True:
    time.sleep(1)

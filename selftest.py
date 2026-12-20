#!/usr/bin/env python3
# Enzo self test: HAT, .env, internet, then every servo one by one.
import math, os, socket, time

results = []

def check(name, ok, info=""):
    results.append((name, ok))
    print(("  OK    " if ok else "  FEHLER") + "  " + name + ("  (" + info + ")" if info else ""))

print("\n=== Enzo Selbsttest ===\n")

# 1. HAT on I2C
try:
    from adafruit_servokit import ServoKit
    kit = ServoKit(channels=16)
    check("Servo-HAT an Adresse 0x40", True)
except Exception as e:
    check("Servo-HAT an Adresse 0x40", False, str(e))
    kit = None

# 2. API keys present (values are never printed)
env = os.path.expanduser("~/enzo/.env")
text = open(env).read() if os.path.exists(env) else ""
check(".env vorhanden", bool(text))
check("ANTHROPIC_API_KEY gesetzt", "ANTHROPIC_API_KEY=" in text)
check("OPENAI_API_KEY gesetzt", "OPENAI_API_KEY=" in text)

# 3. Internet
try:
    socket.create_connection(("api.anthropic.com", 443), timeout=5).close()
    check("Internet erreichbar", True)
except Exception as e:
    check("Internet erreichbar", False, str(e))

# 4. Servos: channel, name, middle, test positions
SERVOS = [
    (2, "Lider (zu und auf)",          100, [50, 100]),
    (0, "Augen links und rechts",      105, [77, 133, 105]),
    (1, "Augen hoch und runter",        90, [45, 135, 90]),
    (4, "Kopf drehen",                  90, [65, 115, 90]),
    (5, "Kopf nicken",                  90, [105, 85, 90]),
]
pos = {}

def move(ch, target, steps=40, pause=0.015):
    s = kit.servo[ch]
    start = pos.get(ch, target)
    for i in range(1, steps + 1):
        a = start + (target - start) * (1 - math.cos(math.pi * i / steps)) / 2
        s.angle = a
        time.sleep(pause)
    pos[ch] = target

if kit:
    for ch, name, mid, _ in SERVOS:
        kit.servo[ch].set_pulse_width_range(500, 2500)
    print("\nAlle Servos auf die Mitte ...")
    for ch, name, mid, _ in SERVOS:      # one after the other, never ch4+ch5 together
        kit.servo[ch].angle = mid
        pos[ch] = mid
        time.sleep(0.5)

    for ch, name, mid, steps in SERVOS:
        input("\nKanal %d: %s. Enter druecken zum Starten ..." % (ch, name))
        for t in steps:
            move(ch, t)
            time.sleep(0.4)
        move(ch, mid)
        a = input("  Hat es sich richtig bewegt? (j/n): ").strip().lower()
        check("Kanal %d %s" % (ch, name), a.startswith("j"))

    print("\nAlles zurueck auf die Mitte ...")
    for ch, name, mid, _ in SERVOS:
        move(ch, mid)

print("\n=== Zusammenfassung ===")
bad = [n for n, ok in results if not ok]
print("%d von %d Tests OK" % (len(results) - len(bad), len(results)))
for n in bad:
    print("  FEHLER: " + n)
if not bad:
    print("Enzo ist bereit!")

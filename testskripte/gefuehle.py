import sys, time, random, math
from adafruit_servokit import ServoKit
kit = ServoKit(channels=16)
yaw, pitch, lid = kit.servo[0], kit.servo[1], kit.servo[2]
turn, nod = kit.servo[4], kit.servo[5]
ALL = (yaw, pitch, lid, turn, nod)
for s in ALL:
    s.set_pulse_width_range(500, 2500)
Y_MID, Y_W = 105, 28
P_MID, P_W = 90, 45
OPEN, CLOSED, HALF = 100, 50, 72
T_MID, T_W = 90, 25
N_MID, N_DOWN, N_UP = 90, 15, 5
pos = {}
def move(targets, steps=30, pause=0.012):
    start = {s: pos.get(s, t) for s, t in targets.items()}
    for i in range(1, steps + 1):
        for s, t in targets.items():
            a = start[s] + (t - start[s]) * (1 - math.cos(math.pi * i / steps)) / 2
            s.angle = a
            pos[s] = a
        time.sleep(pause)
def head(s, t, steps=40, pause=0.015):
    move({s: t}, steps, pause)
def blink():
    move({lid: CLOSED}, 8, 0.01)
    move({lid: pos.get(lid, OPEN) if False else OPEN}, 8, 0.01)
def start(lid_pos=OPEN):
    for s, a in ((yaw, Y_MID), (pitch, P_MID), (lid, lid_pos)):
        s.angle = a; pos[s] = a
    time.sleep(0.3)
    turn.angle = T_MID; pos[turn] = T_MID; time.sleep(0.4)
    nod.angle = N_MID; pos[nod] = N_MID; time.sleep(0.4)

def schlafen():
    move({lid: HALF}, 40, 0.03); time.sleep(0.6)
    move({lid: OPEN}, 15, 0.02); time.sleep(0.4)
    move({lid: HALF}, 40, 0.03); head(nod, N_MID + N_DOWN, 60, 0.03)
    move({pitch: P_MID - P_W, lid: CLOSED}, 50, 0.03)
def aufwachen():
    move({lid: CLOSED}); move({pitch: P_MID - P_W})
    pos[nod] = N_MID + N_DOWN; nod.angle = N_MID + N_DOWN; time.sleep(0.5)
    move({lid: HALF}, 30, 0.03); time.sleep(0.5)
    move({lid: CLOSED}, 10); move({lid: OPEN}, 20, 0.02)
    head(nod, N_MID, 50, 0.02); move({pitch: P_MID})
    blink(); time.sleep(0.2); blink()
def neugierig():
    move({yaw: Y_MID - Y_W}, 15); time.sleep(0.3)
    head(turn, T_MID - T_W); move({yaw: Y_MID}, 20); time.sleep(0.5)
    move({pitch: P_MID + P_W}); head(nod, N_MID - N_UP); time.sleep(0.8)
    blink(); move({pitch: P_MID}); head(nod, N_MID); head(turn, T_MID)
def erschrocken():
    move({lid: OPEN, pitch: P_MID + P_W}, 5, 0.005)
    head(nod, N_MID - N_UP, 10, 0.01); time.sleep(0.8)
    blink(); blink(); time.sleep(0.3)
    move({pitch: P_MID}, 30, 0.02); head(nod, N_MID, 40, 0.02)
def verwirrt():
    for i in range(3):
        move({yaw: Y_MID - Y_W}, 12); move({yaw: Y_MID + Y_W}, 12)
    move({yaw: Y_MID}); head(turn, T_MID - 12); time.sleep(0.4)
    head(turn, T_MID + 12); blink(); head(turn, T_MID)
def idle(seconds=30):
    end = time.time() + seconds
    while time.time() < end:
        r = random.random()
        if r < 0.3:
            blink()
        elif r < 0.7:
            move({yaw: random.randint(Y_MID - Y_W, Y_MID + Y_W),
                  pitch: random.randint(P_MID - P_W // 2, P_MID + P_W // 2)}, 20)
        elif r < 0.85:
            head(turn, random.randint(T_MID - 15, T_MID + 15), 50, 0.02)
        else:
            head(nod, random.randint(N_MID - 3, N_MID + 8), 40, 0.02)
        time.sleep(random.uniform(0.6, 2.0))
    move({yaw: Y_MID, pitch: P_MID}); head(turn, T_MID); head(nod, N_MID)

moves = {"schlafen": schlafen, "aufwachen": aufwachen, "neugierig": neugierig,
         "erschrocken": erschrocken, "verwirrt": verwirrt, "idle": idle}
name = sys.argv[1] if len(sys.argv) > 1 else ""
if name not in moves:
    print("Bitte waehlen:", ", ".join(moves)); sys.exit()
start(CLOSED if name == "aufwachen" else OPEN)
moves[name]()
for s in ALL:
    s.angle = None
print("Fertig:", name)

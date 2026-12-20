# Enzo

Enzo ist ein Roboterkopf auf einem Raspberry Pi 3. Er bewegt Augen, Lider und Kopf, antwortet mit Claude und spricht über OpenAI TTS. IoT-Projekt an der gibb Bern (HF Informatik).

## Hardware

- Raspberry Pi 3 mit Waveshare Servo HAT (PCA9685, I2C-Adresse 0x40), 9 V / 5 A an VIN
- Kanal 0: Augen links/rechts (SG90)
- Kanal 1: Augen hoch/runter (SG90)
- Kanal 2: Lider (SG90)
- Kanal 4: Kopf drehen (MG996R)
- Kanal 5: Kopf nicken (MG996R)

Die zwei grossen Servos (Kanal 4 und 5) bewegen sich nie gleichzeitig.

## Dateien

| Datei | Aufgabe |
|---|---|
| `enzo_motion.py` | Bewegungen: Blinzeln, Blicke, Gefühle und 17 einzelne Bewegungen |
| `enzo_chat.py` | Chat im Terminal: Claude wählt Antwort, Gefühl und Bewegungen |
| `enzo_web.py` | Webinterface mit Chat und Knöpfen (Port 5000) |
| `selftest.py` | Prüft HAT, Schlüssel, Internet und jeden Servo |

## Installation

```bash
sudo raspi-config        # Interface Options, I2C einschalten
sudo apt install -y sox mpv   # sox: Stimmeffekt, mpv: Musik abspielen
git clone https://github.com/parwarr/enzo.git ~/enzo
cd ~/enzo
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env                # eigene API-Schlüssel eintragen
```

Die Schlüssel stehen nur in `.env` auf dem Pi. Die Datei wird nicht ins Repository geladen.

## Starten

```bash
cd ~/enzo && source venv/bin/activate

python selftest.py       # alles prüfen
python enzo_web.py       # Webinterface: http://<name-des-pi>.local:5000
python enzo_chat.py      # oder: Chat im Terminal
python enzo_motion.py    # nur Bewegungen zeigen, ohne Chat
```

Enzo startet schlafend. Mit "Hallo Enzo" wacht er auf. Mit "Tschüss Enzo" endet das Gespräch und er schläft wieder ein, bis man ihn erneut weckt.

Enzo kann im Internet recherchieren (Websuche von Claude) und Lieder aus dem Internet abspielen (mpv mit yt-dlp). Zur Musik tanzt er. Die Musik stoppt mit dem Knopf "Musik stoppen" oder mit der nächsten Nachricht. Mit `ENZO_WEB_SEARCH=0` in `.env` ist die Websuche aus.

Mit `--sim` laufen `enzo_web.py`, `enzo_chat.py` und `enzo_motion.py` ohne Servos. Die Bewegungen werden dann nur im Terminal ausgegeben.

## Einstellungen

Die gemessenen Werte der Servos (Mitte und Bereich) stehen oben in `enzo_motion.py`. Stimme und Audio-Ausgang lassen sich in `.env` ändern, siehe `.env.example`.

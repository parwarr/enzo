# Enzo

Enzo ist ein Roboterkopf auf einem Raspberry Pi 3. Er hört auf das Weckwort «Hallo Enzo», versteht gesprochene Fragen, antwortet mit Claude, spricht über OpenAI TTS und bewegt dazu Augen, Lider und Kopf. Gebaut und programmiert von Parwar.

## Hardware

- Raspberry Pi 3 mit Waveshare Servo HAT (PCA9685, I2C-Adresse 0x40), 9 V / 5 A an VIN
- USB-Mikrofon und Lautsprecher (USB oder Kopfhörerbuchse), beide werden von selbst erkannt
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
| `enzo_chat.py` | Claude wählt Antwort, Gefühl und Bewegungen. Sprachausgabe, Spracherkennung, Ausweichsätze. Auch als Chat im Terminal |
| `enzo_ears.py` | Mikrofon: Weckwort offline mit vosk, danach Spracherkennung mit OpenAI |
| `enzo_web.py` | Hauptprogramm: Gespräch über Mikrofon oder Browser, Webinterface mit Protokoll, Stopp und Knöpfen (Port 5000) |
| `enzo.service` | Autostart beim Einschalten |
| `selftest.py` | Prüft HAT, Schlüssel, Internet und jeden Servo |

## Alles für den Nachbau

- [`video/enzo_bewegungen.mp4`](video/enzo_bewegungen.mp4): Video von Enzos Bewegungen (ohne Ton)
- [`3d-modelle/`](3d-modelle/): alle Druckteile als STL, das OpenSCAD-Modell und die Druckeinstellungen
- [`testskripte/`](testskripte/): die kleinen Skripte, mit denen jeder Servo beim Zusammenbau getestet und eingestellt wurde
- Die Dateien im Hauptordner sind die fertige Software von Enzo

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

# Sprachmodell für das Weckwort (läuft ohne Internet auf dem Pi)
wget https://alphacephei.com/vosk/models/vosk-model-small-de-0.15.zip
unzip vosk-model-small-de-0.15.zip && mv vosk-model-small-de-0.15 vosk-model
rm vosk-model-small-de-0.15.zip
```

Die Schlüssel stehen nur in `.env` auf dem Pi. Die Datei wird nicht ins Repository geladen.

## Starten

```bash
cd ~/enzo && source venv/bin/activate

python selftest.py       # alles prüfen
python enzo_web.py       # Enzo starten: Mikrofon und Webinterface http://<name-des-pi>.local:5000
python enzo_ears.py      # nur das Mikrofon testen: zeigt, was der Pi versteht
python enzo_chat.py      # oder: Chat im Terminal, ohne Mikrofon
python enzo_motion.py    # nur Bewegungen zeigen, ohne Chat
```

Enzo startet schlafend. Mit "Hallo Enzo" wacht er auf, gesprochen oder im Browser getippt. Mit "Tschüss Enzo" endet das Gespräch und er schläft wieder ein, bis man ihn erneut weckt. Nach fünf Minuten Ruhe schläft er von selbst ein.

Solange Enzo schläft, verlässt kein Ton den Pi. Das Weckwort erkennt vosk direkt auf dem Pi. Erst wenn Enzo wach ist, geht jeweils ein gesprochener Satz zur Spracherkennung von OpenAI. Während Enzo denkt oder spricht, hört er nicht zu.

Der rote Knopf STOPP im Webinterface beendet sofort Sprache, Musik und Bewegung und legt Enzo schlafen. Fällt das Internet aus, sagt Enzo einen festen Satz, der auf dem Pi gespeichert ist.

## Autostart

```bash
sudo cp ~/enzo/enzo.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now enzo
```

Danach startet Enzo bei jedem Einschalten von selbst. `sudo systemctl stop enzo` hält ihn an, `journalctl -u enzo -f` zeigt, was er gerade macht.

Enzo kann im Internet recherchieren (Websuche von Claude) und Lieder aus dem Internet abspielen (mpv mit yt-dlp). Zur Musik tanzt er. Die Musik stoppt mit dem Wort "Stopp", dem Knopf "Musik stoppen" oder mit der nächsten Nachricht. Mit `ENZO_WEB_SEARCH=0` in `.env` ist die Websuche aus.

Mit `--sim` laufen `enzo_web.py`, `enzo_chat.py` und `enzo_motion.py` ohne Servos. Die Bewegungen werden dann nur im Terminal ausgegeben.

## Einstellungen

Die gemessenen Werte der Servos (Mitte und Bereich) stehen oben in `enzo_motion.py`. Stimme und Lautsprecher wählt man im Webinterface. Weitere Einstellungen stehen in `.env.example`.

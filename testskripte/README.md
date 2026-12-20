# Testskripte

Mit diesen kleinen Skripten habe ich beim Zusammenbau jeden Servo einzeln getestet und eingestellt. Sie brauchen nur den Servo-HAT, kein Internet und keine Schlüssel.

```bash
cd ~/enzo && source venv/bin/activate
python testskripte/sweep_one.py 0
```

| Skript | Aufruf | Was es macht |
|---|---|---|
| `sweep_one.py` | `sweep_one.py <kanal>` | Dreht einen Servo langsam von 90 auf 60, auf 120 und zurück |
| `center_all.py` | `center_all.py` | Stellt alle Servos nacheinander auf 90 Grad und hält sie, Ende mit Ctrl+C |
| `move_test.py` | `move_test.py <kanal> <weg>` | Bewegt einen Servo um den Weg nach beiden Seiten |
| `lid_test.py` | `lid_test.py <weg>` | Bewegt die Lider (Kanal 2) um den Weg |
| `lid_set.py` | `lid_set.py <winkel>` | Stellt die Lider auf einen Winkel, um die Grenzen zu finden |
| `blink.py` | `blink.py` | Enzo blinzelt |
| `eye_set.py` | `eye_set.py <winkel>` | Stellt die Augen (Kanal 0) auf einen Winkel, um die Mitte zu finden |
| `augen.py` | `augen.py` | Augen nach links und rechts, danach blinzeln |
| `augen_alles.py` | `augen_alles.py` | Augen in alle Richtungen mit Blinzeln |
| `ja.py` | `ja.py` | Enzo nickt |
| `nein.py` | `nein.py` | Enzo schüttelt den Kopf |
| `enzo_demo.py` | `enzo_demo.py` | Alle fünf Servos nacheinander |
| `gefuehle.py` | `gefuehle.py <gefühl>` | Zeigt ein Gefühl: schlafen, aufwachen, neugierig, erschrocken, verwirrt, idle |

Die zwei grossen Servos (Kanal 4 und 5) bewegen sich in keinem Skript gleichzeitig. Den ganzen Enzo prüft `selftest.py` im Hauptordner.

# Enzo: Druckteile (Version 2, kantiger Roboterkopf)

Stand 11.12.2026. Kopfschale, Maske, Sockel und Deckel drucken ohne Stützen. Der Kopf ist eine kantige Box, hinten offen. Vorne sitzt die menschliche Gesichtsmaske. Eine Robotermaske liegt als Alternative in `stl/optional/`.

## Einstellungen (Bambu Studio, PLA, Düse 0.4)

- Normal: 2 Wände, 15 % Füllung (Gyroid).
- 09 Halsträger und 10 Drehteller tragen den Kopf: 3 Wände, 25 % Füllung.
- 0.28 mm „Draft“: 02 Kopfschale, 09 Halsträger, 12 Sockel, 13 Sockeldeckel, 14 Gesichtsmaske.
- 0.20 mm „Standard“: alle anderen Teile. Sie haben Servo-Ausschnitte, Achslöcher oder das Lager.
- Stützen nur bei 03 Augenrahmen (unter dem oberen Ohr) und 04 Augenlider, wie bisher.
- Ausrichtung: so laden, wie die STL liegt. Nichts drehen.

## Druckzeiten (Schätzung)

Geschätzt mit PrusaSlicer und Bambu-ähnlichen Geschwindigkeiten. „Alt“ mit den alten Einstellungen (3 Wände, 20 %, Halsteile 40 %, alles 0.2 mm). Bambu Studio zeigt vielleicht etwas andere Zeiten.

| Teil | Alt | Neu |
|---|---|---|
| 01 Gesicht (Frontplatte) | 1:29 | 1:24 |
| 02 Kopfschale | 3:20 (mit Stützen) | 1:15 |
| 03 Augenrahmen | 1:41 | 1:34 |
| 04 Augenlider | 0:28 | 0:28 |
| 05 Augapfel (2x) | 0:15 | 0:13 |
| 06 Augenstiel (2x) | 0:04 | 0:04 |
| 07 Spurstange | 0:01 | 0:01 |
| 08 Kiefer | 0:23 | 0:23 |
| 09 Halsträger | 3:39 | 1:23 |
| 10 Drehteller mit Gabel | 2:46 | 2:03 |
| 11 Hornadapter | 0:12 | 0:11 |
| 12 Sockel | 4:30 | 1:39 |
| 13 Sockeldeckel | 2:45 | 1:28 |
| 14 Gesichtsmaske | 1:42 | 1:15 |
| **Total** | **23:21** | **13:28** |

Material: etwa 720 g vorher, jetzt etwa 475 g. Mit der Robotermaske statt der Gesichtsmaske sind es etwa 40 Minuten weniger.

## Was sich geändert hat

- **02 Kopfschale:** kantige Box, hinten offen, 2 mm Wände. Druck mit der Vorderkante auf dem Bett, keine Stützen.
- **14 Gesichtsmaske:** die menschliche Maske von vorher (Augenhöhlen, Nase, Brauen, Lippen), jetzt mit einer flachen Grundplatte über die ganze Front der Box. Druck mit der Rückseite auf dem Bett, keine Stützen.
- **15 Robotermaske (optional):** Visier, Mund-Gitter, Ohren, Antenne. Passt an die gleichen 4 Schrauben. Nur drucken, wenn du sie willst.
- **01 Gesicht:** gleiche Mechanik wie vorher, nur die Aussenform ist jetzt ein Achteck. Die 4 Schraubenlöcher liegen in den Ecken.
- **09 Halsträger:** innen hohl (oben offen). Der Kopfboden schliesst ihn.
- **10 Drehteller:** zwei Fenster im Teller, sonst gleich.
- **12 Sockel:** 48 mm statt 70 mm hoch. Der Pi liegt jetzt neben dem Dreh-Servo (USB/Ethernet nach hinten). Fenster links und hinten, Knopfloch vorne.
- **13 Sockeldeckel:** 3 mm statt 5 mm, Fenster links, rechts und hinten. Der Dreh-Servo liegt um 180° gedreht (Körper nach links).
- Unverändert: 00 Passtest, 03 bis 08, 11. Die Toleranzen sind gleich wie im Passtest.

## Schrauben

- Maske + Gesicht an Kopfschale: 4x M3x12 (Linsenkopf) in den Ecken.
- Alles andere wie in der Bauanleitung.

## Geprüft

Kollisionen gerechnet für Augen ±25°/±10°, Lider 75°, Kiefer 15°, Nicken ±20°, Drehen ±60°. Nur Berührflächen, keine Überschneidung.

## Ordner

- `stl/`: die Druckteile 00 bis 14, `stl/optional/` die Robotermaske
- `quelle/enzo.scad`: das ganze Modell in OpenSCAD, daraus entstehen alle STL
- `bilder/`: Ansichten vom Modell

Der Mund (08 Kiefer) und der Taster sind im fertigen Enzo nicht eingebaut.

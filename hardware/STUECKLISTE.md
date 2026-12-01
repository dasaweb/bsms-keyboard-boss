# Stückliste Controllerplatine Rev 1

Stand 2026-12-01. Die Liste der Bauteile auf der Platine stammt aus dem Schaltplan (`kicad-cli sch export bom`). Teil B enthält Zubehör, das nicht im Schaltplan steht. Alle Bauteile sind bedrahtet (THT).

„z. B.“ heißt: Das ist ein Beispiel für einen passenden Typ, kein geprüfter Bestelllink. Vor der Bestellung Maße und Raster mit dem Footprint vergleichen.

## A. Bauteile auf der Platine

| Ref | Anz. | Bauteil | Wert / Typ | Bauform (Footprint) | Bemerkung |
|---|---|---|---|---|---|
| A1 | 1 | Mikrocontroller-Modul | Raspberry Pi Pico 2 W (RP2350, WLAN/BT) | 2 × 20 Pins, 2,54 mm | Steckt auf 2 Buchsenleisten (Teil B). Pico 2 **WH** hat die Stiftleisten schon angelötet. |
| U1–U4 | 4 | Schieberegister | 74HCT595 (z. B. TI SN74HCT595N) | DIP-16 | **HCT**, nicht HC (3,3-V-Eingänge). In Sockeln (Teil B). |
| U6 | 1 | Hochsetzer 5 V → 12 V | Pololu U3V40F12 (Pololu #4016) | 6 Pins, 2,54 mm | Stiftleiste liegt bei. Pins von oben: EN, VIN, VIN, GND, GND, VOUT. |
| J9 | 1 | USB-C-Breakout | Adafruit 4090 (Downstream, 5,1k an CC) | 8 Pins, 2,54 mm | Auf Buchsenleiste + 2 Abstandshalter (Teil B), Buchse liegt im Rückwand-Ausschnitt. |
| J1 | 1 | Wannenstecker 2 × 32 | 64-polig, 2,54 mm, **gewinkelt**, mit Auswurfhebeln | IDC_2x32 Latch horizontal | Tipp: den alten J3 (3M 3764) vom Controllerboard auslöten und weiterverwenden. Pin 1 rechts. |
| J3 | 1 | DIN-Buchse 5-polig 180°, gewinkelt, Platinenmontage | CUI (Same Sky) SDS-50J | eigener Footprint `bsms:CUI_SDS-50J` | MIDI OUT direkt auf der Platine, Öffnung durch die Rückwand (Loch an der Stelle des alten SW1 aufbohren). Maße am gekauften Teil prüfen. |
| J4 | 1 | Stiftwanne JST XH, 4-polig | B4B-XH-A | 2,5 mm | Encoder-Kabel: 1 GND (rot), 2 A, 3 +5 V, 4 B |
| J2 | 1 | Stiftleiste 1 × 4 | 2,54 mm, gerade | | Qwiic/I²C: GND, 3V3, SDA, SCL (optional) |
| J10 | – | Lötpunkte für 3 Drähte | | 1 × 4, 2,54 mm | Nicht bestücken, Drähte zu Pico TP2 (D−), TP3 (D+), TP6 (BOOTSEL); 4 = GND (TP1) |
| SW1, SW2 | 2 | Taster | 6 × 6 mm, THT | SW_PUSH_6mm | RESET, BOOT |
| BZ1 | 1 | Summer, **aktiv**, 5 V | Ø 12 mm, Raster 7,6 mm | Buzzer_12x9.5RM7.6 | aktiver Typ (eigene Elektronik), nicht „passiv/Magnet“ |
| Q1 | 1 | NPN-Transistor | BC337 (z. B. BC337-40) | TO-92 | Summer |
| D1 | 1 | Diode | 1N4148 | DO-35 | Freilauf am Summer |
| F1 | 1 | Polyfuse (rückstellend) | Bourns MF-RG300 (3 A Haltestrom) | radial | USB-VBUS |
| R1–R8, R18–R20 | 11 | Widerstand | 1 kΩ, 0,25 W | axial, 10,16 mm | |
| R9–R13, R21 | 6 | Widerstand | 10 kΩ | axial | |
| R14, R15 | 2 | Widerstand | 4,7 kΩ | axial | I²C-Pull-ups |
| R16 | 1 | Widerstand | 33 Ω | axial | MIDI |
| R17 | 1 | Widerstand | 10 Ω | axial | MIDI |
| R22 | 1 | Widerstand | 15 kΩ | axial | 5-V-Messung |
| C1, C3–C7 | 6 | Keramik-Kondensator | 100 nF, ≥ 16 V | Scheibe, Raster 5 mm | |
| C2, C8 | 2 | Elko | 220 µF / 25 V | radial, Ø 8 mm, Raster 3,5 mm | an VS (12 V) |
| C11 | 1 | Elko | 100 µF / 10 V | radial, Ø 6,3 mm, Raster 2,5 mm | an +5V |
| C9 | 1 | Elko | 33 µF / 10 V | radial, Ø 5 mm, Raster 2 mm | Eingang Hochsetzer |
| TP1–TP3, TP5 | – | Testpads | | | Nicht bestücken (P02, P26, P52, Reserve-Ausgang) |
| H1–H4 | – | Befestigungslöcher | | | Keine Bauteile |

## B. Zubehör (nicht im Schaltplan)

| Anz. | Teil | Wofür |
|---|---|---|
| 4 | IC-Fassung DIP-16 (Präzision) | U1–U4 |
| 2 | Buchsenleiste 1 × 20, 2,54 mm | Pico steckbar |
| 2 | Stiftleiste 1 × 20 (falls Pico ohne „H“) | an den Pico löten |
| 1 | Buchsenleiste 1 × 8, 2,54 mm, 8,5 mm hoch | unter dem USB-C-Breakout |
| 2 | Abstandshalter M2, 11 mm, Innengewinde beidseitig | USB-C-Breakout halten (Steckkräfte) |
| 4 | Schraube M2 × 4 | Abstandshalter |
| 1 | JST-XH-Gehäuse XHP-4, Crimpkontakte SXH-001T-P0.6 | Encoder-Kabel |
| – | dünne Litze (z. B. 0,14 mm²) | Drähte zu den Pico-Testpunkten |
| 2 | Schraube M3 (+ ggf. Mutter) | Befestigung unten (wie beim alten Board) |
| 1 | Abdeckplatte für den Rückwand-Ausschnitt (3D-Druck) | wird in FreeCAD gezeichnet |
| 2 | Schraube M3 + Mutter | Abdeckplatte an der Rückwand |

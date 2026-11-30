"""Erzeugt Platinenkontur, Befestigungslöcher und Lagemarken der Zielplatine Rev 1.

Aufruf (aus WSL, mit KiCads eigenem Python):
  K=/mnt/c/Users/wbd/AppData/Local/Programs/KiCad/9.0/bin
  "$K/python.exe" "$(wslpath -w hardware/make_outline.py)" "$(wslpath -w hardware/bsms-controller/bsms-controller.kicad_pcb)"

Achtung: Das Skript schreibt die .kicad_pcb komplett neu. Nur verwenden, solange noch keine
Bauteile platziert sind. Danach Maße direkt in KiCad ändern.

Bezug wie im Foto des alten Controllerboards: Bestückungsseite oben, Hinterkante
(D-Sub, Rückwand) oben, Vorderkante (Wannenstecker J3) unten. Alle Maße in mm,
relativ zur linken hinteren Ecke. Quelle: CLAUDE.md, „Zielplatine Rev 1 / Mechanik“.
Messschieber-Werte vom Nutzer 2026-11-30 (Messblatt M1-M20); „(offen)“ = noch zu klären.
"""
import os
import sys

import pcbnew

try:  # KiCad-Asserts sonst als Windows-Dialog, der das Skript anhält
    import wx
    wx.DisableAsserts()
except Exception:
    pass

# --- Maße -------------------------------------------------------------------
BREITE = 109.0            # Nutzer
LAENGE = 168.0            # Nutzer
BEF_RAND = 9.0            # Befestigung unten: Abstand zum linken/rechten Rand (Nutzer)
BEF_HINTEN = 86.5         # Befestigung unten: Abstand zur Hinterkante (Nutzer)
DSUB_ABSTAND = 47.0       # M2, Lochmitte zu Lochmitte (DB25-Norm 47,04)
DSUB_HINTEN = 9.5         # M1, D-Sub-Löcher zur Hinterkante
DSUB_LOCH = "MountingHole_2.2mm_M2"  # M3: Ø 2 mm gemessen (offen: wirklich 2 mm?)
MIDI_X = 93.0             # M4, Mitte des alten Tasters SW1, künftig MIDI-DIN
AUSSCHNITT_B = 54.5       # M13, Breite des D-Sub-Ausschnitts (Höhe 14,6, Unterkante 8 über Platine)
AKKU_TIEFE = 80.0 - 2.0   # M16 ab Rückwand minus Spalt M10 = ab Hinterkante der Platine
AKKU_BREITE = 90.0        # M17, mittig (Nutzer)
RASTER = 2.54

ORIGIN = (40.0, 20.0)     # Lage der linken hinteren Ecke auf dem Blatt

FP_LIB = os.path.join(os.path.dirname(sys.executable), "..", "share", "kicad",
                      "footprints", "MountingHole.pretty")


def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(ORIGIN[0] + x), pcbnew.FromMM(ORIGIN[1] + y))


def linie(board, layer, a, b, breite=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(mm(*a))
    s.SetEnd(mm(*b))
    s.SetLayer(layer)
    s.SetWidth(pcbnew.FromMM(breite))
    board.Add(s)


def rechteck(board, layer, a, b, breite=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_RECT)
    s.SetStart(mm(*a))
    s.SetEnd(mm(*b))
    s.SetLayer(layer)
    s.SetWidth(pcbnew.FromMM(breite))
    board.Add(s)


def kreis(board, layer, mitte, radius, breite=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(mm(*mitte))
    s.SetEnd(mm(mitte[0] + radius, mitte[1]))
    s.SetLayer(layer)
    s.SetWidth(pcbnew.FromMM(breite))
    board.Add(s)


def text(board, layer, pos, inhalt, groesse=1.2):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(inhalt)
    t.SetPosition(mm(*pos))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(groesse), pcbnew.FromMM(groesse)))
    t.SetTextThickness(pcbnew.FromMM(groesse * 0.15))
    board.Add(t)


def loch(board, ref, name, pos, wert):
    fp = pcbnew.FootprintLoad(FP_LIB, name)
    if fp is None:
        sys.exit("Footprint nicht gefunden: " + name)
    fp.SetReference(ref)
    fp.SetValue(wert)
    fp.SetPosition(mm(*pos))
    board.Add(fp)


def main():
    ziel = sys.argv[1]
    board = pcbnew.NewBoard(ziel)
    kommentar = pcbnew.Cmts_User

    # Kontur
    rechteck(board, pcbnew.Edge_Cuts, (0, 0), (BREITE, LAENGE), 0.1)

    # Befestigung unten (wie altes Board, Pads mit Ring -> später GND)
    loch(board, "H1", "MountingHole_3.2mm_M3_Pad", (BEF_RAND, BEF_HINTEN), "M3 Boden")
    loch(board, "H2", "MountingHole_3.2mm_M3_Pad", (BREITE - BEF_RAND, BEF_HINTEN), "M3 Boden")

    # Hinten: Löcher der alten D-Sub-Verschraubung (Halter/Winkel zur Rückwand)
    mitte = BREITE / 2
    loch(board, "H3", DSUB_LOCH, (mitte - DSUB_ABSTAND / 2, DSUB_HINTEN), "Halter Rückwand")
    loch(board, "H4", DSUB_LOCH, (mitte + DSUB_ABSTAND / 2, DSUB_HINTEN), "Halter Rückwand")

    # Marke: MIDI-DIN an der Stelle des alten Tasters SW1
    kreis(board, kommentar, (MIDI_X, 0), 8.0)
    text(board, kommentar, (MIDI_X - 6.0, 17.0), "MIDI-DIN (altes SW1)")

    # Marke: Bereich der Rückwand-Abdeckplatte (D-Sub-Ausschnitt)
    rechteck(board, kommentar, (mitte - AUSSCHNITT_B / 2, 0), (mitte + AUSSCHNITT_B / 2, 6))
    text(board, kommentar, (mitte, 4.5), "Ausschnitt 54,5 x 14,6, 8 über Platine: USB-C, 12 V, Ein/Aus", 1.0)

    # Marke: freier Raum hinten (Höhe 26 über der Platine, M11)
    rechteck(board, kommentar, (mitte - AKKU_BREITE / 2, 0), (mitte + AKKU_BREITE / 2, AKKU_TIEFE))
    text(board, kommentar, (mitte, AKKU_TIEFE - 3.0), "freier Raum 90 x 78, bis 26 über der Platine", 1.0)

    # Marke: J3 gewinkelt, bündig an der Vorderkante, mittig, Pin 1 rechts
    breite_feld = 31 * RASTER
    rechteck(board, kommentar, (mitte - breite_feld / 2, LAENGE - 12.0), (mitte + breite_feld / 2, LAENGE))
    text(board, kommentar, (mitte, LAENGE - 15.0), "J3 2x32 gewinkelt, Öffnung nach vorn, mittig; Pin 1 rechts")

    # Maßketten als Hilfslinien
    text(board, kommentar, (mitte, -3.0), "Hinterkante (Rückwand)")
    text(board, kommentar, (mitte, LAENGE + 3.0), "Vorderkante (Flachbandkabel zum Display-Board)")
    linie(board, kommentar, (0, BEF_HINTEN), (BREITE, BEF_HINTEN), 0.05)
    text(board, kommentar, (mitte, BEF_HINTEN - 2.0), "86,5 mm von hinten", 1.0)

    ds = board.GetDesignSettings()
    ds.SetAuxOrigin(mm(0, 0))
    ds.SetGridOrigin(mm(0, 0))

    board.Save(ziel)
    print("geschrieben:", ziel)


if __name__ == "__main__":
    main()

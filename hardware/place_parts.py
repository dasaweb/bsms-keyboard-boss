"""Holt alle Bauteile aus der Netzliste auf die Platine und platziert sie grob (Rev 1).

Aufruf (aus WSL, mit KiCads Python; vorher Kontur und Netzliste erzeugen):
  K=/mnt/c/Users/wbd/AppData/Local/Programs/KiCad/9.0/bin
  "$K/kicad-cli.exe" sch export netlist -o bsms.net hardware/bsms-controller/bsms-controller.kicad_sch
  "$K/python.exe" "$(wslpath -w hardware/place_parts.py)" <board.kicad_pcb> <bsms.net>

Achtung: Ersetzt alle Bauteile (auch H1-H4 aus make_outline.py). Nur für die Grobplatzierung,
solange noch nichts geroutet ist. Danach in KiCad weiterarbeiten
(Änderungen am Schaltplan dann mit „Platine aus Schaltplan aktualisieren“, F8).

Koordinaten wie in make_outline.py: mm ab der linken hinteren Ecke, y nach vorn.
"""
import os
import sys

import pcbnew

try:  # KiCad-Asserts sonst als Windows-Dialog, der das Skript anhält
    import wx
    wx.DisableAsserts()
except Exception:
    pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kicadlib as k  # noqa: E402

ORIGIN = (40.0, 20.0)
FPBASE = os.path.join(os.path.dirname(sys.executable), "..", "share", "kicad", "footprints")


def R(x, y):
    return (x, y, 0)


# Referenz -> (x, y, Drehung in Grad, CCW). Bezug ist Pad 1 bzw. der Ursprung des Footprints.
PLACE = {
    # Befestigung (wie make_outline.py)
    "H1": (9.0, 86.5, 0), "H2": (100.0, 86.5, 0), "H3": (31.0, 9.5, 0), "H4": (78.0, 9.5, 0),
    # vorne: Wannenstecker, Öffnung nach vorn, Pin 1 rechts, mittig
    "J1": (93.87, 152.4, 270),
    # hinten: USB-C-Breakout (Mitte, bündig) und MIDI-Buchse (an der Stelle des alten SW1, Front bündig mit der Kante)
    "J9": (54.5, 11.43, 0), "J3": (93.0, 12.5, 180),
    "R16": (86.0, 22.0, 0), "R17": (86.0, 26.0, 0),
    "J2": (14.0, 10.0, 90),
    # Versorgung hinten (Hochsetzer U6 mit mindestens 4 mm Luft rundum)
    "F1": (40.0, 22.0, 0), "C11": (50.0, 24.0, 0),
    "U6": (62.0, 34.0, 0), "C9": (54.0, 40.0, 0), "C8": (84.0, 36.0, 0),
    "R21": (14.0, 22.0, 0), "R22": (14.0, 26.0, 0), "C7": (14.0, 31.0, 0),
    # Pico mittig (waagerecht, Antenne links bei x = 27,5, Micro-USB rechts)
    "A1": (78.25, 48.0, 270),
    "J10": (86.0, 47.0, 0), "SW1": (90.0, 53.0, 0), "SW2": (90.0, 63.0, 0),
    # Encoder links
    "J4": (10.0, 46.0, 270), "R18": (12.0, 60.0, 0), "R19": (12.0, 64.0, 0),
    # Summer rechts
    "BZ1": (84.0, 80.0, 0), "Q1": (74.5, 86.0, 0), "R20": (60.0, 90.0, 0), "D1": (99.0, 72.0, 270),
    # Schieberegister mit Abstand zum Stecker
    "U1": (46.0, 108.5, 0), "U2": (59.0, 108.5, 0), "U3": (72.0, 108.5, 0), "U4": (85.0, 108.5, 0),
    "C3": (46.0, 103.0, 0), "C4": (59.0, 103.0, 0), "C5": (72.0, 103.0, 0), "C6": (85.0, 103.0, 0),
    "TP5": (99.0, 118.0, 0),
    "C1": (14.0, 128.0, 0), "C2": (26.0, 128.0, 0),
    "TP1": (20.0, 112.0, 0), "TP2": (26.0, 112.0, 0), "TP3": (32.0, 112.0, 0),
}
# Widerstände (Eingänge und Pull-ups) links unter dem Pico, 3 Spalten x 5 Reihen
_grid = ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15"]
for i, ref in enumerate(_grid):
    col, row = divmod(i, 5)
    PLACE[ref] = (16.0 + col * 14.5, 80.0 + row * 4.0, 0)


def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(ORIGIN[0] + x), pcbnew.FromMM(ORIGIN[1] + y))


def main():
    board_file, net_file = sys.argv[1], sys.argv[2]
    board = pcbnew.LoadBoard(board_file)
    for fp in list(board.GetFootprints()):
        board.Delete(fp)

    t = k.parse(open(net_file, encoding="utf-8").read())
    comps = k.findall(k.find(t, "components"), "comp")
    netmap = {}
    for n in k.findall(k.find(t, "nets"), "net"):
        name = str(k.find(n, "name")[1])
        for nd in k.findall(n, "node"):
            netmap.setdefault(str(k.find(nd, "ref")[1]), {})[str(k.find(nd, "pin")[1])] = name

    nets = {}

    def net(name):
        if name not in nets:
            ni = pcbnew.NETINFO_ITEM(board, name)
            board.Add(ni)
            nets[name] = ni
        return nets[name]

    missing = []
    for c in comps:
        ref = str(k.find(c, "ref")[1])
        if ref.startswith("#"):
            continue
        fpid = str(k.find(c, "footprint")[1])
        lib, name = fpid.split(":")
        base = os.path.dirname(os.path.abspath(board_file)) if lib == "bsms" else FPBASE
        fp = pcbnew.FootprintLoad(os.path.join(base, lib + ".pretty"), name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(str(k.find(c, "value")[1]))
        sp = k.find(c, "sheetpath")
        ts = k.find(c, "tstamps")
        path = str(k.find(sp, "tstamps")[1]) + str(ts[1])
        fp.SetPath(pcbnew.KIID_PATH(path))
        if ref in PLACE:
            x, y, rot = PLACE[ref]
        else:
            missing.append(ref)
            x, y, rot = 120.0, 10.0 + 6 * len(missing), 0
        fp.SetPosition(mm(x, y))
        fp.SetOrientationDegrees(rot)
        if ref.startswith("TP"):
            fp.SetExcludedFromBOM(False)  # wie im Schaltplan (Testpads stehen in der Stückliste)
        board.Add(fp)
        for pad in fp.Pads():
            n = netmap.get(ref, {}).get(pad.GetNumber())
            if n:
                pad.SetNet(net(n))
    board.BuildConnectivity()
    board.Save(board_file)
    print("platziert:", len(comps), "Bauteile; ohne Platz (neben der Platine):", missing)


if __name__ == "__main__":
    main()

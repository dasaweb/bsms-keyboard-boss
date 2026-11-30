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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kicadlib as k  # noqa: E402

ORIGIN = (40.0, 20.0)
FPBASE = os.path.join(os.path.dirname(sys.executable), "..", "share", "kicad", "footprints")


def R(x, y):
    return (x, y, 0)


# Referenz -> (x, y, Drehung in Grad, CCW). Bezug ist Pad 1 bzw. der Ursprung des Footprints.
PLACE = {
    # Befestigung (wie make_outline.py): unten M3 mit GND-Ring, hinten M2 für den Halter zur Rückwand
    "H1": (9.0, 86.5, 0), "H2": (100.0, 86.5, 0), "H3": (31.0, 9.5, 0), "H4": (78.0, 9.5, 0),
    # vorne: Wannenstecker, Öffnung nach vorn, Pin 1 rechts, mittig
    "J1": (93.87, 152.4, 270),
    # Akku: 3 Halter quer, hinten
    "BT1": (54.5, 23.0, 0), "BT2": (54.5, 45.0, 0), "BT3": (54.5, 67.0, 0),
    # hinterer Streifen: Kabel zur Abdeckplatte (Lader, 12 V, Schalter), Qwiic, MIDI
    "J2": (12.0, 6.0, 90), "J6": (37.0, 6.5, 0), "J7": (47.0, 6.5, 0), "J8": (57.0, 6.5, 0),
    "J3": (86.0, 6.5, 0),
    # rechts neben dem Akku: MIDI-Widerstände, BMS
    "R16": (101.5, 15.0, 270), "R17": (105.0, 15.0, 270), "J5": (103.5, 32.0, 270),
    # Encoder-Kabel links neben dem Akku
    "J4": (5.0, 40.0, 270),
    # Pico waagerecht, Antenne am linken Rand, USB rechts
    "A1": (51.2, 100.33, 270),
    # Versorgung rechts vorne
    "D2": (60.0, 91.0, 0), "D3": (60.0, 97.0, 0), "D4": (60.0, 103.0, 0),
    "U5": (84.0, 88.0, 0), "C9": (92.0, 92.0, 0), "C10": (92.0, 100.0, 0), "D1": (107.0, 92.0, 270),
    "F1": (58.5, 110.0, 0), "C8": (69.0, 111.0, 0), "C11": (79.0, 111.0, 0),
    # Summer
    "BZ1": (95.5, 112.0, 0), "Q1": (88.0, 118.0, 0), "R20": (95.0, 121.0, 0),
    # Schieberegister vor dem Stecker
    "U1": (56.0, 128.5, 0), "U2": (67.0, 128.5, 0), "U3": (78.0, 128.5, 0), "U4": (89.0, 128.5, 0),
    "C3": (56.0, 124.0, 0), "C4": (67.0, 124.0, 0), "C5": (78.0, 124.0, 0), "C6": (89.0, 124.0, 0),
    "TP4": (106.0, 128.0, 0), "TP5": (106.0, 132.0, 0),
    "C1": (101.0, 135.0, 90), "C2": (101.5, 141.0, 0),
    # Testpads unbekannte Adern
    "TP1": (48.0, 136.0, 0), "TP2": (48.0, 141.0, 0), "TP3": (48.0, 146.0, 0),
}
# Widerstände/C7 links unter dem Pico im Raster (3 Spalten)
_grid = ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R18", "R19", "R13", "R14", "R15",
         "R9", "R10", "R11", "R12", "R21", "R22", "C7"]
for i, ref in enumerate(_grid):
    col, row = divmod(i, 7)
    PLACE[ref] = (3.0 + col * 14.5, 124.0 + row * 4.0, 0)
PLACE["C7"] = (32.0, 148.0, 0)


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
        fp = pcbnew.FootprintLoad(os.path.join(FPBASE, lib + ".pretty"), name)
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

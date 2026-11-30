"""Leiterbahnen mit Freerouting (KiCad-Python, zwei Schritte).

  export <board.kicad_pcb> <out.dsn>   Sperrfläche unter der Pico-Antenne anlegen, Specctra-DSN schreiben
  export-keep <...>                    wie export, vorhandene Bahnen bleiben (Nachrouten)
  import <board.kicad_pcb> <in.ses>    Freerouting-Ergebnis einlesen, GND-Flächen oben und unten, füllen, speichern

Ablauf (aus WSL):
  K=/mnt/c/Users/wbd/AppData/Local/Programs/KiCad/9.0/bin
  "$K/python.exe" route.py export board.kicad_pcb board.dsn
  ~/tools/freerouting/cli/freerouting-cli -de board.dsn -do board.ses -mp 30
  "$K/python.exe" route.py import board.kicad_pcb board.ses

Koordinaten wie in make_outline.py (mm ab linker hinterer Ecke, y nach vorn).
"""
import sys

import pcbnew

try:  # KiCad-Asserts sonst als Windows-Dialog, der das Skript anhält
    import wx
    wx.DisableAsserts()
except Exception:
    pass

ORIGIN = (40.0, 20.0)
BREITE, LAENGE = 109.0, 168.0
# Pico 2 W: Antenne am linken Platinenrand (Pico waagerecht, Pinreihen bei y 52,33 und 70,11 mm).
# Datenblatt Kap. 2.2.1: Freifläche 14 x 9 mm, mittig zwischen den Pinreihen am Antennenende.
ANTENNE = (0.0, 54.2, 9.5, 68.2)
RAND = 0.7                          # Sperrstreifen am Platinenrand (Router kennt den Randabstand sonst nicht)


def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(ORIGIN[0] + x), pcbnew.FromMM(ORIGIN[1] + y))


def rect_outline(zone, x0, y0, x1, y1):
    o = zone.Outline()
    o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(mm(x, y))


def remove_zones(board, name):
    i = 0
    while i < board.GetAreaCount():
        z = board.GetArea(i)
        if z.GetZoneName() == name:
            board.Delete(z)
        else:
            i += 1


def keepout(board):
    remove_zones(board, "Antenne")
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName("Antenne")
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    rect_outline(z, *ANTENNE)
    board.Add(z)


def edge_keepout(board):
    remove_zones(board, "Rand")
    for (x0, y0, x1, y1) in ((0, 0, BREITE, RAND), (0, LAENGE - RAND, BREITE, LAENGE),
                             (0, 0, RAND, LAENGE), (BREITE - RAND, 0, BREITE, LAENGE)):
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetZoneName("Rand")
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        ls.AddLayer(pcbnew.B_Cu)
        z.SetLayerSet(ls)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowCopperPour(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        rect_outline(z, x0, y0, x1, y1)
        board.Add(z)


def gnd_zones(board):
    remove_zones(board, "GND")
    gnd = board.FindNet("GND")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetZoneName("GND")
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetLocalClearance(pcbnew.FromMM(0.3))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetThermalReliefGap(pcbnew.FromMM(0.5))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        rect_outline(z, 0.3, 0.3, BREITE - 0.3, LAENGE - 0.3)
        board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def main():
    mode, board_file, other = sys.argv[1], sys.argv[2], sys.argv[3]
    board = pcbnew.LoadBoard(board_file)
    if mode in ("export", "export-keep"):
        if mode == "export":          # "export-keep" behält vorhandene Bahnen (nur Rest nachrouten)
            for t in list(board.GetTracks()):
                board.Delete(t)
        remove_zones(board, "GND")
        keepout(board)
        edge_keepout(board)
        board.Save(board_file)
        ok = pcbnew.ExportSpecctraDSN(board, other)
        print("DSN geschrieben:", ok)
    elif mode == "import":
        ok = pcbnew.ImportSpecctraSES(board, other)
        print("SES eingelesen:", ok, "Bahnen/Vias:", len(board.GetTracks()))
        gnd_zones(board)
        board.Save(board_file)
        print("gespeichert mit GND-Flächen")


if __name__ == "__main__":
    main()

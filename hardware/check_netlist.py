"""Prüft die von KiCad exportierte Netzliste gegen die Tabellen in make_schematic.py.

Aufruf: python3 hardware/check_netlist.py <netzliste.net>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kicadlib as k  # noqa: E402
import make_schematic as m  # noqa: E402

t = k.parse(open(sys.argv[1], encoding="utf-8").read())
pinnet = {}
for n in k.findall(k.find(t, "nets"), "net"):
    name = k.find(n, "name")[1].lstrip("/")
    for nd in k.findall(n, "node"):
        pinnet[(k.find(nd, "ref")[1], k.find(nd, "pin")[1])] = name
fehler = 0
for p, net in m.J1_NETS.items():
    if pinnet.get(("J1", str(p))) != net:
        print("J1 Pin", p, "ist", pinnet.get(("J1", str(p))), "soll", net); fehler += 1
for num, p in k.pins(k.get_symbol("MCU_Module:RaspberryPi_Pico")).items():
    soll = m.PICO.get(p[0])
    if soll and soll != "NC" and pinnet.get(("A1", num)) != soll:
        print("A1 Pin", num, p[0], "ist", pinnet.get(("A1", num)), "soll", soll); fehler += 1
for i, outs in enumerate(m.SR_OUT):
    u = "U%d" % (i + 1)
    ist = [pinnet.get((u, str(p))) for p in (15, 1, 2, 3, 4, 5, 6, 7)]
    if ist != outs:
        print(u, "Ausgänge", ist); fehler += 1
pol = {("D1", "1"): "+5V", ("D1", "2"): "BUZ_C", ("D2", "2"): "BAT_F", ("D2", "1"): "SYS_IN",
       ("D3", "2"): "DC_IN", ("D3", "1"): "SYS_IN", ("D4", "2"): "5V_REG", ("D4", "1"): "+5V",
       ("C2", "1"): "SYS", ("C8", "1"): "SYS", ("C9", "1"): "SYS", ("C10", "1"): "5V_REG", ("C11", "1"): "+5V",
       ("BT1", "2"): "BAT_N", ("BT3", "1"): "BAT_P", ("Q1", "3"): "GND", ("Q1", "2"): "BUZ_B",
       ("U5", "1"): "SYS", ("U5", "3"): "5V_REG"}
for key, soll in pol.items():
    if pinnet.get(key) != soll:
        print(key, "ist", pinnet.get(key), "soll", soll); fehler += 1
print("Netzliste geprüft:", len(set(pinnet.values())), "Netze,", len(pinnet), "Pins,", fehler, "Fehler")
sys.exit(1 if fehler else 0)

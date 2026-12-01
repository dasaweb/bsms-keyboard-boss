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
pol = {("D1", "1"): "+5V", ("D1", "2"): "BUZ_C", ("F1", "1"): "VBUS_IN", ("F1", "2"): "+5V",
       ("C2", "1"): "VS", ("C8", "1"): "VS", ("C9", "1"): "+5V", ("C11", "1"): "+5V",
       ("Q1", "3"): "GND", ("Q1", "2"): "BUZ_B", ("U6", "6"): "VS", ("U6", "1"): "VS_EN", ("U6", "2"): "+5V", ("U6", "4"): "GND",
       ("J9", "1"): "GND", ("J9", "2"): "VBUS_IN", ("J9", "6"): "USB_DP", ("J9", "5"): "USB_DM",
       ("J10", "1"): "USB_DM", ("J10", "2"): "USB_DP", ("J10", "3"): "BOOTSEL",
       ("J3", "4"): "MIDI_SRC", ("J3", "5"): "MIDI_SINK", ("J3", "2"): "GND",
       ("A1", "40"): "+5V", ("A1", "39"): "+5V", ("A1", "30"): "RUN"}
for key, soll in pol.items():
    if pinnet.get(key) != soll:
        print(key, "ist", pinnet.get(key), "soll", soll); fehler += 1
print("Netzliste geprüft:", len(set(pinnet.values())), "Netze,", len(pinnet), "Pins,", fehler, "Fehler")
sys.exit(1 if fehler else 0)

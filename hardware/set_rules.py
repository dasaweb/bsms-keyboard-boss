"""Setzt Netzklassen (Leiterbahnbreiten) in der KiCad-Projektdatei.

Aufruf (WSL): python3 hardware/set_rules.py
Signal 0,3 mm / Abstand 0,25 mm, Versorgung 0,8 mm (VS, +5V, VBUS_IN), GND und +3V3 0,5 mm\n(GND verbinden zusätzlich die Masseflächen). Mindestbreite 0,15 mm für Engstellen an Pins.
Durchkontaktierungen 0,8/0,4 mm (handlötfreundlich, Standard bei jedem Fertiger).
"""
import json
import os

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bsms-controller", "bsms-controller.kicad_pro")
d = json.load(open(P, encoding="utf-8"))
ns = d["net_settings"]
base = dict(ns["classes"][0])


def cls(name, width, prio):
    c = dict(base)
    c.update({"name": name, "track_width": width, "clearance": 0.25, "via_diameter": 0.8, "via_drill": 0.4,
              "priority": prio})
    return c


default = cls("Default", 0.3, 2147483647)
power = cls("Power", 0.8, 0)
gnd = cls("GND", 0.5, 1)
p33 = cls("Supply3V3", 0.5, 2)
ns["classes"] = [default, power, gnd, p33]
ns["netclass_patterns"] = [{"netclass": "Power", "pattern": n} for n in ("+5V", "VS", "VBUS_IN")] + \
                          [{"netclass": "GND", "pattern": "GND"}, {"netclass": "Supply3V3", "pattern": "+3V3"}]
ds = d["board"]["design_settings"]
r = ds.setdefault("rules", {})
r.update({"min_clearance": 0.2, "min_track_width": 0.15, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3,
          "min_copper_edge_clearance": 0.5})
json.dump(d, open(P, "w", encoding="utf-8"), indent=2)
print("Netzklassen gesetzt:", [c["name"] for c in ns["classes"]])

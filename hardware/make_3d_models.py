"""Erzeugt die 3D-Modelle der Module für die eigenen Footprints (FreeCAD, headless).

Aufruf:  "/mnt/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" "$(wslpath -w hardware/make_3d_models.py)"

Koordinaten wie im KiCad-Footprint: Ursprung = Footprint-Ursprung, x nach rechts,
y nach hinten (= -y im Footprint), z nach oben ab Platinenoberseite.
"""
import os
import Part
from FreeCAD import Vector, Placement, Rotation

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bsms-controller", "3d")
TEILE = os.path.join(HERE, "teile")


def box(x0, y0, z0, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, Vector(x0, y0, z0))


def pins(xs, y, z0, z1, w=0.64):
    return [box(x - w / 2, y - w / 2, z0, w, w, z1 - z0) for x in xs]


# ---------------------------------------------------------------------------
# Adafruit 4090 USB-C-Breakout auf Buchsenleiste (8,5 mm) + Stiftleiste (2,5 mm)
# Footprint-Ursprung = Mitte der Stiftreihe, Pin 1 (GND) bei x = +8.89.
# Platine (Eagle): 20.32 x 13.97, Stiftreihe 2.54 vom vorderen Rand, USB-C am hinteren Rand.
xs = [8.89 - i * 2.54 for i in range(8)]
socket = box(-10.16, -1.27, 0, 20.32, 2.54, 8.5)            # Buchsenleiste 1x8
male_plastic = box(-10.16, -1.27, 8.5, 20.32, 2.54, 2.5)    # Kunststoff der Stiftleiste
z_b = 11.0                                                  # Unterseite Breakout
board = box(-10.16, -2.54, z_b, 20.32, 13.97, 1.6)
for hx in (-7.62, 7.62):
    board = board.cut(Part.makeCylinder(1.25, 2, Vector(hx, 8.89, z_b - 0.2)))
recept = box(-4.47, 11.43 - 7.35, z_b + 1.6, 8.94, 7.35, 3.26)  # USB-C-Buchse, Front bündig mit Kante
pin_parts = pins(xs, 0, -3.0, z_b + 1.6 + 0.8)
standoffs = [Part.makeCylinder(1.6, z_b, Vector(hx, 8.89, 0)) for hx in (-7.62, 7.62)]
ada = Part.makeCompound([socket, male_plastic, board, recept] + pin_parts + standoffs)
ada.exportStep(os.path.join(OUT, "Adafruit_4090_Stack.step"))

# ---------------------------------------------------------------------------
# Pololu U3V40F12 auf Stiftleiste (2,5 mm Kunststoff)
# Footprint-Ursprung = Pad 1 (EN); Pads bei x = 0..12.7, Platine nach hinten (+y im 3D).
pol = Part.Shape()
pol.read(os.path.join(TEILE, "pololu_u3v40f12", "step-up-voltage-regulator-u3v40fx.step"))
pol.translate(Vector(-1.27, -1.27, 2.5))   # Loch 1 (1.27/1.27) auf den Ursprung, 2,5 mm hoch
hdr = box(-1.27, -1.27, 0, 15.24, 2.54, 2.5)
ppins = pins([i * 2.54 for i in range(6)], 0, -3.0, 2.5 + 1.6 + 0.8)
pololu = Part.makeCompound([pol, hdr] + ppins)
pololu.exportStep(os.path.join(OUT, "Pololu_U3V40Fx_Stack.step"))
# ---------------------------------------------------------------------------
# CUI SDS-50J nach Datenblatt (hardware/teile/cui_sds-50j/sds-j.pdf, S. 3): Breite 20, Tiefe 15,8 max,
# Höhe 21,1, Buchsenmitte 10,0 über der Platine, Frontplatte 1,8 dick, Öffnung Ø 19 (Kragen).
# Footprint-Ursprung = Pin 2 (12,5 hinter der Front); Öffnung nach +y im Footprint = -y im 3D.
front = box(-10.0, -12.5, 0, 20.0, 1.8, 21.1)
rear = box(-10.0, -10.7, 0, 20.0, 14.0, 18.0)
body = front.fuse(rear)
body = body.cut(Part.makeCylinder(6.0, 8.0, Vector(0, -12.6, 10.0), Vector(0, 1, 0)))
din_pins = pins([7.5, 0, -7.5], 0, -3.5, 1.0) + pins([5.0, -5.0], 2.5, -3.5, 1.0) + pins([2.5, -2.5], -10.0, -3.5, 1.0)
din = Part.makeCompound([body] + din_pins)
din.exportStep(os.path.join(OUT, "CUI_SDS-50J_approx.step"))
print("3D-Modelle geschrieben:", os.listdir(OUT))

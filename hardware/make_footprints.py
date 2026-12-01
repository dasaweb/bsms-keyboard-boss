"""Schreibt die eigenen Footprints (bsms.pretty) und die Projekt-Bibliothekstabelle.

Aufruf (WSL): python3 hardware/make_footprints.py
Maße: Adafruit 4090 aus der Eagle-Datei (github.com/adafruit/Adafruit-USB-C-Downstream-Breakout),
Pololu U3V40Fx aus reg28a-drill.dxf und dem Pololu-STEP (hardware/teile/).
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(HERE, "bsms-controller")
LIB = os.path.join(PRJ, "bsms.pretty")


def rect(x0, y0, x1, y1, layer, w):
    return ('\t(fp_rect (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.2f) (type solid)) (fill no) (layer "%s"))\n'
            % (x0, y0, x1, y1, w, layer))


def text(kind, val, x, y, layer, hide=False):
    h = " (hide yes)" if hide else ""
    return ('\t(property "%s" "%s" (at %.3f %.3f 0) (layer "%s")%s (effects (font (size 1 1) (thickness 0.15))))\n'
            % (kind, val, x, y, layer, h))


def fptext(s, x, y, layer="F.Fab"):
    return '\t(fp_text user "%s" (at %.3f %.3f 0) (layer "%s") (effects (font (size 0.8 0.8) (thickness 0.12))))\n' % (s, x, y, layer)


def pad(num, x, y, shape="circle", size=1.7, drill=1.0):
    return ('\t(pad "%s" thru_hole %s (at %.3f %.3f) (size %.2f %.2f) (drill %.2f) (layers "*.Cu" "*.Mask"))\n'
            % (num, shape, x, y, size, size, drill))


def npth(x, y, d):
    return ('\t(pad "" np_thru_hole circle (at %.3f %.3f) (size %.2f %.2f) (drill %.2f) (layers "*.Cu" "*.Mask"))\n'
            % (x, y, d, d, d))


def write(name, descr, body, model):
    s = ('(footprint "%s"\n\t(version 20241229)\n\t(generator "bsms_make_footprints")\n\t(layer "F.Cu")\n'
         '\t(descr "%s")\n\t(attr through_hole)\n' % (name, descr))
    s += body
    s += ('\t(model "${KIPRJMOD}/3d/%s"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)\n)\n' % model)
    with open(os.path.join(LIB, name + ".kicad_mod"), "w", encoding="utf-8") as f:
        f.write(s)


os.makedirs(LIB, exist_ok=True)

# Adafruit 4090: Ursprung = Mitte der Stiftreihe; USB-C zeigt nach -y (hinten); Pin 1 = GND rechts
b = text("Reference", "REF**", 0, 4.2, "F.SilkS") + text("Value", "Adafruit 4090", 0, -5.5, "F.Fab")
b += rect(-10.16, -11.43, 10.16, 2.54, "F.Fab", 0.1)
b += rect(-10.41, -11.68, 10.41, 2.79, "F.CrtYd", 0.05)
b += rect(-10.36, -1.6, 10.36, 1.6, "F.SilkS", 0.12)
b += rect(-4.47, -11.43, 4.47, -4.08, "F.Fab", 0.1)
b += fptext("USB-C", 0, -9.5)
b += fptext("GND VBUS SBU2 CC1 D- D+ SBU1 CC2 (1..8 von rechts)", 0, -2.0)
names = ["GND", "VBUS", "SBU2", "CC1", "D-", "D+", "SBU1", "CC2"]
for i in range(8):
    b += pad(str(i + 1), 8.89 - i * 2.54, 0, "rect" if i == 0 else "circle")
for hx in (-7.62, 7.62):
    b += npth(hx, -8.89, 2.4)
write("Adafruit_4090_USB-C_Breakout",
      "Adafruit 4090 USB-C-Breakout (Downstream) auf 1x8-Buchsenleiste, 11 mm hoch, 2 x M2-Abstandshalter. Pin 1 = GND.",
      b, "Adafruit_4090_Stack.step")

# Pololu U3V40Fx: Ursprung = Pad 1 (EN); von oben: EN, VIN, VIN, GND, GND, VOUT
b = text("Reference", "REF**", 6.35, 3.0, "F.SilkS") + text("Value", "Pololu U3V40F12", 6.35, -7.0, "F.Fab")
b += rect(-1.27, -13.97, 13.97, 1.27, "F.Fab", 0.1)
b += rect(-1.52, -14.22, 14.22, 1.52, "F.CrtYd", 0.05)
b += rect(-1.42, -14.12, 14.12, 1.42, "F.SilkS", 0.12)
b += fptext("EN VIN VIN GND GND VOUT", 6.35, -2.5)
for i in range(6):
    b += pad(str(i + 1), i * 2.54, 0, "rect" if i == 0 else "circle")
write("Pololu_U3V40Fx", "Pololu U3V40Fx Hochsetzer (reg28a) auf 1x6-Stiftleiste. Pads: 1 EN, 2/3 VIN, 4/5 GND, 6 VOUT.",
      b, "Pololu_U3V40Fx_Stack.step")

# CUI SDS-50J (DIN-5 180°, gewinkelt, Platinenmontage). Geprüft gegen das Datenblatt (hardware/teile/cui_sds-50j,
# „Recommended PCB Layout“ S. 3): Pins 1-3 im 7,5-mm-Raster, 4/5 bei ±5 und 2,5 dahinter, Masselaschen E bei ±2,5
# und 10 vor der Pinreihe, Haltestifte Ø 2,4 bei ±7,5 und 5 vor der Pinreihe, Front 12,5 vor der Pinreihe.
# Ursprung = Pin 2 (Mitte). Öffnung zeigt nach +y; Schirmlaschen (an Pin 2 = GND) bei y = +10.
b = text("Reference", "REF**", 0, -5.0, "F.SilkS") + text("Value", "CUI SDS-50J", 0, 6.5, "F.Fab")
b += rect(-10.0, -3.3, 10.0, 12.5, "F.Fab", 0.1)
b += '\t(fp_line (start -10 10.7) (end 10 10.7) (stroke (width 0.1) (type solid)) (layer "F.Fab"))\n'
b += rect(-10.5, -3.8, 10.5, 13.0, "F.CrtYd", 0.05)
b += rect(-10.12, -3.42, 10.12, 12.62, "F.SilkS", 0.12)
b += fptext("MIDI (Öffnung)", 0, 11.6)
b += pad("1", 7.5, 0, "rect", 2.2, 1.3) + pad("2", 0, 0, "circle", 2.2, 1.3) + pad("3", -7.5, 0, "circle", 2.2, 1.3)
b += pad("4", 5.0, -2.5, "circle", 2.2, 1.3) + pad("5", -5.0, -2.5, "circle", 2.2, 1.3)
b += pad("2", -2.5, 10.0, "circle", 2.2, 1.3) + pad("2", 2.5, 10.0, "circle", 2.2, 1.3)
for hx in (-7.5, 7.5):
    b += npth(hx, 5.0, 2.4)
write("CUI_SDS-50J", "DIN-5 180 Grad Buchse gewinkelt (MIDI), CUI SDS-50J. Ursprung Pin 2, Öffnung nach +y.",
      b, "CUI_SDS-50J_approx.step")

with open(os.path.join(PRJ, "fp-lib-table"), "w", encoding="utf-8") as f:
    f.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "bsms") (type "KiCad") (uri "${KIPRJMOD}/bsms.pretty") (options "") (descr "Eigene Footprints BSMS"))\n)\n')
print("Footprints:", sorted(os.listdir(LIB)))

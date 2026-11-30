"""Erzeugt den Schaltplan der Zielplatine Rev 1 (KiCad 9) aus den Tabellen unten.

Aufruf (WSL, normales Python):  python3 hardware/make_schematic.py
Schreibt hardware/bsms-controller/*.kicad_sch neu (Hauptblatt + 4 Unterblätter).

Aufbau: Alle Verbindungen laufen über globale Labels direkt an den Pin-Enden, Drähte gibt es nicht.
Die UUIDs sind aus den Referenzen abgeleitet (uuid5). Ein neuer Lauf ändert sie also nicht,
und „Platine aus Schaltplan aktualisieren“ in KiCad findet die Bauteile wieder.

Achtung: Handänderungen im KiCad-Schaltplan gehen beim nächsten Lauf verloren.
Änderungen deshalb hier in den Tabellen machen. Wer lieber in KiCad weiterarbeitet,
lässt das Skript ab dann einfach liegen.
"""
import math
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kicadlib as k  # noqa: E402
from kicadlib import Q  # noqa: E402

PROJECT = "bsms-controller"
OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), PROJECT)
NS = uuid.UUID("6f1c2a52-6d3e-4c2b-9a51-0b5e0d1c7a10")
FPDIR = os.path.join(k.KICAD, "footprints")


def uid(*parts):
    return Q(str(uuid.uuid5(NS, "/".join(parts))))


ROOT_UUID = uid("root")

# --- Footprints (alle THT) ----------------------------------------------------
FP_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
FP_C = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
FP_CP8 = "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm"
FP_CP6 = "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm"
FP_CP5 = "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm"
FP_D5822 = "Diode_THT:D_DO-201AD_P15.24mm_Horizontal"
FP_D4148 = "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal"
FP_DIP16 = "Package_DIP:DIP-16_W7.62mm_Socket"
FP_PICO = "Module:RaspberryPi_Pico_Common_THT"
FP_J1 = "Connector_IDC:IDC-Header_2x32_P2.54mm_Latch_Horizontal"
FP_TP = "TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm"
FP_HDR4 = "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"
FP_BAT = "Battery:BatteryHolder_Keystone_1042_1x18650"
FP_FUSE = "Fuse:Fuse_Bourns_MF-RG300"
FP_BZ = "Buzzer_Beeper:Buzzer_12x9.5RM7.6"
FP_TO92 = "Package_TO_SOT_THT:TO-92_Inline"


def fp_xh(n):
    return "Connector_JST:JST_XH_B%dB-XH-A_1x%02d_P2.50mm_Vertical" % (n, n)


def g(v):
    """Auf das 1,27-mm-Raster runden."""
    return round(round(v / 1.27) * 1.27, 4)


class Sheet:
    def __init__(self, name, filename, title, page, sheet_uuid=None):
        self.name = name
        self.file = filename
        self.title = title
        self.page = page
        self.uuid = uid("sheetfile", filename)
        self.sheet_uuid = sheet_uuid  # UUID des Blattsymbols im Hauptblatt
        self.items = []
        self.libs = {}
        self.label_pts = set()
        self.nets = {}  # Netz -> Liste (ref, pin)

    @property
    def path(self):
        return "/" + ROOT_UUID + ("/" + self.sheet_uuid if self.sheet_uuid else "")

    # ---------------------------------------------------------------
    def part(self, ref, lib_id, value, fp, x, y, rot=0, nets=None, fields="auto", unit=1, bom=True):
        sym = k.get_symbol(lib_id)
        self.libs[lib_id] = sym
        x, y = g(x), g(y)
        pins = k.pins(sym, unit)
        if not fp:
            fp = next((str(p[2]) for p in k.findall(sym, "property") if p[1] == "Footprint"), "")
        if fp:
            lib, name = fp.split(":")
            if not os.path.exists(os.path.join(FPDIR, lib + ".pretty", name + ".kicad_mod")):
                sys.exit("Footprint fehlt: " + fp)
        nets = nets or {}
        for key in nets:
            if key not in pins and not any(p[0] == key for p in pins.values()):
                sys.exit("%s: Pin %s gibt es nicht" % (ref, key))

        node = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, rot], ["unit", unit],
                ["exclude_from_sim", "no"], ["in_bom", "yes" if bom else "no"], ["on_board", "yes"], ["dnp", "no"],
                ["uuid", uid(self.file, ref)]]
        two_pin = len(pins) == 2 and lib_id.startswith("Device:")
        horiz = False
        if two_pin:
            ends = [self._xf(x, y, rot, pp[1], pp[2]) for pp in pins.values()]
            horiz = abs(ends[0][1] - ends[1][1]) < 0.01
        for prop in k.findall(sym, "property"):
            pname = str(prop[1])
            if pname not in ("Reference", "Value", "Footprint", "Datasheet", "Description"):
                continue
            val = {"Reference": ref, "Value": value, "Footprint": fp}.get(pname, str(prop[2]))
            at = k.find(prop, "at")
            px, py = float(at[1]), float(at[2])
            hide = pname not in ("Reference", "Value") or (ref.startswith("#") and pname == "Reference")
            justify = None
            if two_pin and pname in ("Reference", "Value"):
                if horiz:
                    tx, ty = x, y + (-2.54 if pname == "Reference" else 2.54)
                else:
                    tx, ty = x + 2.54, y + (-1.27 if pname == "Reference" else 1.27)
                    justify = "left"
            else:
                tx, ty = self._xf(x, y, rot, px, py)
            fang = {90: 270, 270: 90}.get(rot, 0)  # Feldtext bleibt so waagerecht und lesbar
            eff = ["effects", ["font", ["size", 1.27, 1.27]]]
            if justify:
                eff.append(["justify", justify])
            if hide:
                eff.append(["hide", "yes"])
            node.append(["property", Q(pname), Q(val), ["at", round(tx, 4), round(ty, 4), fang], eff])
        for num in pins:
            node.append(["pin", Q(num), ["uuid", uid(self.file, ref, "pin", num)]])
        node.append(["instances", ["project", Q(PROJECT),
                                   ["path", Q(self.path), ["reference", Q(ref)], ["unit", unit]]]])
        self.items.append(node)

        # Labels bzw. Nicht-verbunden-Marken an den Pin-Enden
        for num, (pname, px, py, prot, ptype) in pins.items():
            net = nets.get(num, nets.get(pname))
            if net is None:
                continue
            ex, ey = self._xf(x, y, rot, px, py)
            if net == "NC":
                self.items.append(["no_connect", ["at", ex, ey], ["uuid", uid(self.file, ref, "nc", num)]])
                continue
            self.nets.setdefault(net, []).append((ref, num))
            key = (round(ex, 3), round(ey, 3), net)
            if key in self.label_pts:
                continue
            self.label_pts.add(key)
            ang = (prot + rot + 180) % 360
            self.label(net, ex, ey, ang, uid(self.file, ref, "lbl", num))

    @staticmethod
    def _xf(x, y, rot, px, py):
        sx, sy = px, -py
        t = math.radians(rot)
        rx = sx * math.cos(t) + sy * math.sin(t)
        ry = -sx * math.sin(t) + sy * math.cos(t)
        return round(x + rx, 4), round(y + ry, 4)

    def label(self, net, x, y, ang, u):
        just = "left" if ang in (0, 90) else "right"
        self.items.append(["global_label", Q(net), ["shape", "passive"], ["at", x, y, ang],
                           ["fields_autoplaced", "yes"],
                           ["effects", ["font", ["size", 1.27, 1.27]], ["justify", just]],
                           ["uuid", u],
                           ["property", Q("Intersheetrefs"), Q("${INTERSHEET_REFS}"), ["at", x, y, 0],
                            ["effects", ["font", ["size", 1.27, 1.27]], ["hide", "yes"]]]])

    def flag(self, net, x, y):
        self.flags = getattr(self, "flags", 0) + 1
        ref = "#FLG%02d" % self.flags
        self.part(ref, "power:PWR_FLAG", "PWR_FLAG", "", x, y, 0, {"1": net})

    def text(self, s, x, y, size=1.27, bold=False):
        font = ["font", ["size", size, size]]
        if bold:
            font.append(["bold", "yes"])
        self.items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", g(x), g(y), 0],
                           ["effects", font, ["justify", "left", "top"]],
                           ["uuid", uid(self.file, "text", s[:40], str(x), str(y))]])

    def write(self, extra=None):
        doc = ["kicad_sch", ["version", 20250114], ["generator", Q("eeschema")],
               ["generator_version", Q("9.0")], ["uuid", self.uuid], ["paper", Q("A3")],
               ["title_block", ["title", Q(self.title)], ["rev", Q("1")],
                ["company", Q("BSMS Keyboard Boss")],
                ["comment", 1, Q("Ersatz für das Controllerboard Z4P2845C, Pico 2 W")],
                ["comment", 2, Q("erzeugt von hardware/make_schematic.py")]],
               ["lib_symbols"] + list(self.libs.values())]
        doc += self.items
        if extra:
            doc += extra
        if self.sheet_uuid is None:
            doc.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
        doc.append(["embedded_fonts", "no"])
        with open(os.path.join(OUTDIR, self.file), "w", encoding="utf-8") as f:
            f.write(k.dump(doc) + "\n")


def R(sh, ref, val, x, y, a, b, rot=90, fp=FP_R):
    sh.part(ref, "Device:R", val, fp, x, y, rot, {"1": a, "2": b})


def C(sh, ref, val, x, y, plus, minus, fp=FP_C, pol=False):
    sh.part(ref, "Device:C_Polarized" if pol else "Device:C", val, fp, x, y, 0, {"1": plus, "2": minus})


# ============================================================================
# Blatt 2: Anschluss Display-Board
# ============================================================================
J1_NETS = {
    1: "GND", 2: "P02", 3: "GND", 4: "ROW7", 5: "GND", 6: "ROW6", 7: "GND", 8: "ROW5",
    9: "GND", 10: "ROW4", 11: "+5V", 12: "ROW3", 13: "+5V", 14: "ROW2", 15: "+5V", 16: "ROW1",
    17: "SYS", 18: "CE1", 19: "SYS", 20: "CE2", 21: "SYS", 22: "FL", 23: "SYS", 24: "A0",
    25: "A1", 26: "P26", 27: "A2", 28: "CH_OE", 29: "A3", 30: "D7", 31: "A4", 32: "D6",
    33: "D5", 34: "D4", 35: "D3", 36: "D2", 37: "D1", 38: "D0", 39: "RST", 40: "KCOL6",
    41: "KCOL5", 42: "KCOL4", 43: "KCOL3", 44: "KCOL2", 45: "KCOL1", 46: "LBUS1", 47: "LBUS2",
    48: "LBUS3", 49: "LBUS4", 50: "LBUS5", 51: "LBUS6", 52: "P52", 53: "RD", 54: "WR",
    55: "CH_CLR", 56: "CH_SRCLK", 57: "CH_RCLK", 58: "KEY_TPD", 59: "KEY_CHSEL", 60: "CH_DLED",
    61: "GND", 62: "GND", 63: "GND", 64: "GND",
}


def sheet_stecker(sh):
    sh.text("Anschluss Display-Board (Flachbandkabel, P01–P64)", 30, 20, 2.5, True)
    sh.text("J1 = gewinkelter 2×32-Wannenstecker mit Auswurfhebeln, bündig an der Vorderkante, mittig.\n"
            "Pin 1 (P01, rote Ader) rechts. Pin n = Ader Pn, siehe PINOUT.md.\n"
            "SYS = LED-Versorgung VS (TP2), 9–12,6 V. +5V = Logik und Displays (TP3).\n"
            "JU1 (P01–P09 ungerade) und JU2 (P61–P64) liegen beide auf GND.", 30, 27)
    sh.part("J1", "Connector_Generic:Conn_02x32_Odd_Even", "Display-Board 2x32", FP_J1, 110, 130, 0,
            {str(n): net for n, net in J1_NETS.items()})

    sh.text("Eingänge zum Pico: 1 kΩ in Serie\n(5-V-Signale, Schutz solange IOVDD fehlt)", 200, 60)
    ins = [("KCOL1", "GP8"), ("KCOL2", "GP9"), ("KCOL3", "GP10"), ("KCOL4", "GP11"), ("KCOL5", "GP12"),
           ("KCOL6", "GP13"), ("KEY_CHSEL", "GP14"), ("KEY_TPD", "GP15")]
    for i, (net, gp) in enumerate(ins):
        R(sh, "R%d" % (i + 1), "1k", 225, 76.2 + i * 7.62, net, net + "_R")

    sh.text("Pull-ups: Board bleibt dunkel und kein Display\nangewählt, solange die 595 hochohmig sind", 290, 60)
    for i, net in enumerate(["CH_OE", "CE1", "CE2", "WR"]):
        R(sh, "R%d" % (9 + i), "10k", 315, 76.2 + i * 7.62, "+5V", net)

    sh.text("Testpads für Adern unbekannter Funktion", 290, 115)
    for i, net in enumerate(["P02", "P26", "P52"]):
        sh.part("TP%d" % (i + 1), "Connector:TestPoint", net, FP_TP, 300 + i * 15.24, 132, 0, {"1": net})

    sh.text("Abblockung am Stecker", 290, 150)
    C(sh, "C1", "100n", 300, 165, "+5V", "GND")
    C(sh, "C2", "220µ/25V", 320, 165, "SYS", "GND", FP_CP8, pol=True)


# ============================================================================
# Blatt 3: Schieberegister 74HCT595 (Pegelwandler 3,3 V -> 5 V)
# ============================================================================
SR_OUT = [
    ["ROW1", "ROW2", "ROW3", "ROW4", "ROW5", "ROW6", "ROW7", "BUZ"],
    ["LBUS1", "LBUS2", "LBUS3", "LBUS4", "LBUS5", "LBUS6", "CH_OE", "CH_CLR"],
    ["CH_SRCLK", "CH_RCLK", "CH_DLED", "A0", "A1", "A2", "A3", "A4"],
    ["CE1", "CE2", "WR", "RD", "FL", "RST", "SPARE1", "SPARE2"],
]


def sheet_595(sh):
    sh.text("Schieberegister: 4 × 74HCT595 = 32 Ausgänge mit 5-V-Pegel", 30, 20, 2.5, True)
    sh.text("Daten vom Pico per SPI0: SR_DAT (GP19), SR_SCK (GP18), Übernahme SR_LATCH (GP22), /OE = SR_OE (GP27, 10k-Pull-up).\n"
            "Kette U1 → U2 → U3 → U4. Das erste geschobene Bit landet in U4.QH, das letzte in U1.QA.\n"
            "ROWn = Tasten-/LED-Zeile (HIGH aktiv), LBUSn = LED-Spalten, CH_* = Router-Kette des Display-Boards, A0–A4/CEx/WR/RD/FL/RST = Displays.",
            30, 27)
    outs = ["QA", "QB", "QC", "QD", "QE", "QF", "QG", "QH"]
    for i in range(4):
        x = 60 + i * 90
        ser = "SR_DAT" if i == 0 else "SR_C%d" % i
        qh2 = "SR_C%d" % (i + 1) if i < 3 else "NC"
        nets = {"SER": ser, "SRCLK": "SR_SCK", "RCLK": "SR_LATCH", "~{OE}": "SR_OE", "~{SRCLR}": "+5V",
                "VCC": "+5V", "GND": "GND", "QH'": qh2}
        nets.update(dict(zip(outs, SR_OUT[i])))
        sh.part("U%d" % (i + 1), "74xx:74HCT595", "74HCT595", FP_DIP16, x, 110, 0, nets)
        C(sh, "C%d" % (3 + i), "100n", x + 10.16, 150, "+5V", "GND")
    sh.text("Reserve-Ausgänge (5 V) auf Testpads", 300, 165)
    sh.part("TP4", "Connector:TestPoint", "SPARE1", FP_TP, 310, 180, 0, {"1": "SPARE1"})
    sh.part("TP5", "Connector:TestPoint", "SPARE2", FP_TP, 325.24, 180, 0, {"1": "SPARE2"})


# ============================================================================
# Blatt 4: Pico 2 W und Extras
# ============================================================================
PICO = {
    "GPIO0": "D0", "GPIO1": "D1", "GPIO2": "D2", "GPIO3": "D3", "GPIO4": "D4", "GPIO5": "D5",
    "GPIO6": "D6", "GPIO7": "D7", "GPIO8": "KCOL1_R", "GPIO9": "KCOL2_R", "GPIO10": "KCOL3_R",
    "GPIO11": "KCOL4_R", "GPIO12": "KCOL5_R", "GPIO13": "KCOL6_R", "GPIO14": "KEY_CHSEL_R",
    "GPIO15": "KEY_TPD_R", "GPIO16": "ENC_A_R", "GPIO17": "ENC_B_R", "GPIO18": "SR_SCK",
    "GPIO19": "SR_DAT", "GPIO20": "SDA", "GPIO21": "SCL", "GPIO22": "SR_LATCH",
    "GPIO26_ADC0": "MIDI_TX", "GPIO27_ADC1": "SR_OE", "GPIO28_ADC2": "VBAT_SENSE",
    "VSYS": "+5V", "3V3": "+3V3", "GND": "GND", "AGND": "GND",
    "VBUS": "NC", "3V3_EN": "NC", "RUN": "NC", "ADC_VREF": "NC",
}


def sheet_pico(sh):
    sh.text("Raspberry Pi Pico 2 W (RP2350, WLAN/BT) und Extras", 30, 20, 2.5, True)
    sh.text("Pico auf 2 × 20 Buchsenleisten. VSYS aus +5V; VBUS (USB) nicht verbunden.\n"
            "USB nur für Daten/Flashen über die Micro-USB-Buchse des Pico (Einbau-Verlängerung auf USB-C).\n"
            "Steckt nur USB, speist der Pico über seine Diode VBUS→VSYS die +5V-Schiene (D4 sperrt zum Regler hin).\n"
            "GP0–25 sind 5-V-tolerant (nur bei versorgtem Pico), GP26–28 nicht.", 30, 27)
    pins = k.pins(k.get_symbol("MCU_Module:RaspberryPi_Pico"))
    nets = {}
    for num, p in pins.items():
        if p[0] in PICO:
            nets[num] = PICO[p[0]]
    sh.part("A1", "MCU_Module:RaspberryPi_Pico", "Pico 2 W", FP_PICO, 95, 130, 0, nets)

    # /OE-Pull-up und I2C
    sh.text("Start: /OE der 595 hochohmig", 160, 60)
    R(sh, "R13", "10k", 175, 72.39, "+3V3", "SR_OE")
    sh.text("I²C / Qwiic (GND, 3V3, SDA, SCL)", 160, 85)
    R(sh, "R14", "4k7", 175, 97.79, "+3V3", "SDA")
    R(sh, "R15", "4k7", 175, 105.41, "+3V3", "SCL")
    sh.part("J2", "Connector_Generic:Conn_01x04", "Qwiic", FP_HDR4, 215, 100, 0,
            {"1": "GND", "2": "+3V3", "3": "SDA", "4": "SCL"})

    # Akkuspannung
    sh.text("Spannung SYS bzw. Akku: 12,6 V → 2,27 V", 160, 125)
    R(sh, "R21", "100k", 175, 137.16, "SYS", "VBAT_SENSE")
    R(sh, "R22", "22k", 175, 144.78, "VBAT_SENSE", "GND")
    C(sh, "C7", "100n", 205, 142, "VBAT_SENSE", "GND")

    # MIDI
    sh.text("MIDI-OUT (3,3-V-Beschaltung nach MIDI-Spezifikation)\n"
            "J3 per Kabel zur Einbau-DIN-Buchse im SW1-Loch:\n1 → DIN Pin 4, 2 → DIN Pin 2 (Schirm), 3 → DIN Pin 5", 250, 60)
    R(sh, "R16", "33", 265, 82.55, "+3V3", "MIDI_SRC")
    R(sh, "R17", "10", 265, 90.17, "MIDI_TX", "MIDI_SINK")
    sh.part("J3", "Connector_Generic:Conn_01x03", "MIDI-DIN", fp_xh(3), 305, 86.36, 0,
            {"1": "MIDI_SRC", "2": "GND", "3": "MIDI_SINK"})

    # Encoder
    sh.text("Encoder S1-256-BM6 (Kabel: grau, grau, grau, rot)\n"
            "Belegung von J4 nach dem Durchpiepsen der Adern festlegen.", 250, 110)
    R(sh, "R18", "1k", 265, 127, "ENC_A", "ENC_A_R")
    R(sh, "R19", "1k", 265, 134.62, "ENC_B", "ENC_B_R")
    sh.part("J4", "Connector_Generic:Conn_01x04", "Encoder", fp_xh(4), 305, 130, 0,
            {"1": "GND", "2": "ENC_A", "3": "+5V", "4": "ENC_B"})

    # Summer
    sh.text("Summer (aktiv, 5 V), geschaltet von 595-Bit BUZ", 250, 155)
    R(sh, "R20", "1k", 265, 185.42, "BUZ", "BUZ_B")
    sh.part("Q1", "Transistor_BJT:BC337", "BC337", FP_TO92, 300, 185.42, 0,
            {"B": "BUZ_B", "C": "BUZ_C", "E": "GND"})
    sh.part("BZ1", "Device:Buzzer", "Summer", FP_BZ, 330, 170.18, 0, {"1": "+5V", "2": "BUZ_C"})
    sh.part("D1", "Device:D", "1N4148", FP_D4148, 355, 170.18, 90, {"K": "+5V", "A": "BUZ_C"})


# ============================================================================
# Blatt 5: Versorgung und Akku
# ============================================================================
def sheet_power(sh):
    sh.text("Versorgung: Akku 3S (3 × 18650), Laden über USB-C-Modul, 12-V-Buchse, Ein/Aus, 5 V", 30, 20, 2.5, True)
    sh.text("BMS mit Low-Side-Schaltern: GND der Schaltung = P− des BMS, BAT_N (Minus der Zellen) geht nur ans BMS.\n"
            "Lademodul (IP2326, USB-C) an P+/P−. 12-V-Netzteil und Akku per Schottky-ODER auf SYS_IN.\n"
            "Ein/Aus schaltet SYS (Last), der Lader bleibt aktiv. SYS speist VS des Display-Boards direkt.\n"
            "D4 hinter dem 5-V-Regler verhindert Rückspeisung, wenn nur USB steckt.", 30, 27)

    sh.text("Akku: 3 Einzelhalter Keystone 1042 auf der Platine", 30, 55)
    sh.part("BT1", "Device:Battery_Cell", "18650", FP_BAT, 45, 80, 0, {"+": "BT_1", "-": "BAT_N"})
    sh.part("BT2", "Device:Battery_Cell", "18650", FP_BAT, 65, 80, 0, {"+": "BT_2", "-": "BT_1"})
    sh.part("BT3", "Device:Battery_Cell", "18650", FP_BAT, 85, 80, 0, {"+": "BAT_P", "-": "BT_2"})

    sh.text("BMS 3S mit Balancer (Modul)", 110, 55)
    sh.part("J5", "Connector_Generic:Conn_01x05", "BMS: B-,B1,B2,B+,P-", fp_xh(5), 125, 80, 0,
            {"1": "BAT_N", "2": "BT_1", "3": "BT_2", "4": "BAT_P", "5": "GND"})
    sh.text("Lademodul IP2326 (OUT+, OUT-)", 170, 55)
    sh.part("J6", "Connector_Generic:Conn_01x02", "Lader IP2326", fp_xh(2), 185, 78.74, 0,
            {"1": "BAT_P", "2": "GND"})
    sh.text("12-V-Buchse (Abdeckplatte)", 225, 55)
    sh.part("J7", "Connector_Generic:Conn_01x02", "DC 12V", fp_xh(2), 240, 78.74, 0, {"1": "DC_IN", "2": "GND"})

    sh.text("Sicherung und ODER-Dioden", 30, 105)
    sh.part("F1", "Device:Polyfuse", "MF-RG300", FP_FUSE, 50, 125, 90, {"1": "BAT_P", "2": "BAT_F"})
    sh.part("D2", "Device:D_Schottky", "1N5822", FP_D5822, 75, 125, 180, {"A": "BAT_F", "K": "SYS_IN"})
    sh.part("D3", "Device:D_Schottky", "1N5822", FP_D5822, 75, 137.16, 180, {"A": "DC_IN", "K": "SYS_IN"})

    sh.text("Ein/Aus (Kippschalter in der Abdeckplatte)", 110, 105)
    sh.part("J8", "Connector_Generic:Conn_01x02", "Schalter", fp_xh(2), 125, 128.27, 0, {"1": "SYS_IN", "2": "SYS"})
    C(sh, "C8", "220µ/25V", 150, 130, "SYS", "GND", FP_CP8, pol=True)

    sh.text("5 V: Traco TSR 2-2450 (2 A), Schottky gegen Rückspeisung", 180, 105)
    sh.part("U5", "Converter_DCDC:TSR2-2450", "TSR 2-2450", "", 205, 128.27, 0,
            {"Vin": "SYS", "GND": "GND", "Vout": "5V_REG"})
    C(sh, "C9", "10µ/25V", 188, 140, "SYS", "GND", FP_CP5, pol=True)
    C(sh, "C10", "22µ/10V", 222, 140, "5V_REG", "GND", FP_CP5, pol=True)
    sh.part("D4", "Device:D_Schottky", "1N5822", FP_D5822, 245, 125.73, 180, {"A": "5V_REG", "K": "+5V"})
    C(sh, "C11", "100µ/10V", 265, 130, "+5V", "GND", FP_CP6, pol=True)

    sh.text("Befestigung: H1/H2 unten (M3, Ring an GND), H3/H4 hinten (M2, Halter zur Rückwand)", 110, 160)
    sh.part("H1", "Mechanical:MountingHole_Pad", "M3 Boden", "MountingHole:MountingHole_3.2mm_M3_Pad", 120, 175, 0, {"1": "GND"}, bom=False)
    sh.part("H2", "Mechanical:MountingHole_Pad", "M3 Boden", "MountingHole:MountingHole_3.2mm_M3_Pad", 135, 175, 0, {"1": "GND"}, bom=False)
    sh.part("H3", "Mechanical:MountingHole", "M2 Rückwand", "MountingHole:MountingHole_2.2mm_M2", 150, 175, 0, bom=False)
    sh.part("H4", "Mechanical:MountingHole", "M2 Rückwand", "MountingHole:MountingHole_2.2mm_M2", 165, 175, 0, bom=False)

    sh.text("Versorgungs-Flags für den ERC", 30, 160)
    sh.flag("SYS", 40, 175)
    sh.flag("+5V", 55, 175)


# ============================================================================
def main():
    sheets = [
        Sheet("Stecker", "stecker.kicad_sch", "Anschluss Display-Board", 2, uid("sheet", "stecker")),
        Sheet("Schieberegister", "schieberegister.kicad_sch", "Schieberegister 74HCT595", 3, uid("sheet", "sr")),
        Sheet("Pico", "pico.kicad_sch", "Pico 2 W und Extras", 4, uid("sheet", "pico")),
        Sheet("Versorgung", "versorgung.kicad_sch", "Versorgung und Akku", 5, uid("sheet", "power")),
    ]
    for sh, fn in zip(sheets, [sheet_stecker, sheet_595, sheet_pico, sheet_power]):
        fn(sh)
        sh.write()

    root = Sheet("Root", PROJECT + ".kicad_sch", "BSMS Keyboard Controller Rev 1", 1)
    root.uuid = ROOT_UUID
    root.text("BSMS Keyboard Controller Rev 1", 30, 20, 3.5, True)
    root.text("Ersatz für das Controllerboard der Bruker-BSMS/2-Tastatur. Raspberry Pi Pico 2 W, 4 × 74HCT595,\n"
              "Akku 3S (3 × 18650), MIDI-DIN, Summer, Qwiic. Platine 168 × 109 mm, alle Bauteile bedrahtet (THT).\n"
              "Signalnamen: siehe PINOUT.md, Abschnitt „Zielplatine Rev 1“.", 30, 30)
    blocks = []
    for i, sh in enumerate(sheets):
        x, y, w, h = 40 + (i % 2) * 120, 60 + (i // 2) * 60, 90, 35
        blocks.append(["sheet", ["at", x, y], ["size", w, h], ["exclude_from_sim", "no"], ["in_bom", "yes"],
                       ["on_board", "yes"], ["dnp", "no"], ["fields_autoplaced", "yes"],
                       ["stroke", ["width", 0.1524], ["type", "solid"]],
                       ["fill", ["color", 0, 0, 0, 0.0]],
                       ["uuid", sh.sheet_uuid],
                       ["property", Q("Sheetname"), Q(sh.name), ["at", x, y - 0.7116, 0],
                        ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "bottom"]]],
                       ["property", Q("Sheetfile"), Q(sh.file), ["at", x, y + h + 0.5884, 0],
                        ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "top"]]],
                       ["instances", ["project", Q(PROJECT), ["path", Q("/" + ROOT_UUID), ["page", Q(str(sh.page))]]]]])
        root.text(sh.title, x + 3, y + 5, 2)
    root.write(blocks)

    # Übersicht der Netze mit nur einem Anschluss (Tippfehler-Suche)
    count = {}
    for sh in sheets:
        for net, conns in sh.nets.items():
            count.setdefault(net, []).extend(conns)
    single = sorted(n for n, c in count.items() if len(c) < 2)
    print("Bauteile geschrieben. Netze:", len(count), " Netze mit nur einem Anschluss:", single)


if __name__ == "__main__":
    main()

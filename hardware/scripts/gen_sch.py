"""Generate hardware/kicad/watch_v1.kicad_sch (+ project symbol library) from design.py.

Run with any Python 3:   python gen_sch.py
Every pin gets a short wire stub and a net label, so the sheet reads like an
annotated netlist: two pins are connected when they carry the same label.
"""
import copy
import os
import uuid

from design import PARTS, POWER_NETS, SUPERMINI_PINS
from sexpr import Sym, dump, find, first, parse

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "..", "kicad")
KICAD_SYMBOLS = os.environ.get(
    "KICAD_SYMBOL_DIR",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\KiCad\10.0\share\kicad\symbols"),
)
PROJECT = "watch_v1"
NS = uuid.UUID("6f1d3c7e-52a4-4b7b-9a53-77a1c0de0001")
STUB = 5.08


def uid(*key):
    return str(uuid.uuid5(NS, "/".join(str(k) for k in key)))


ROOT_UUID = uid("root")
S = Sym


def font(size=1.27):
    return [S("effects"), [S("font"), [S("size"), size, size]]]


# --------------------------------------------------------------- custom symbol
def supermini_symbol():
    def prop(name, value, x, y, hide=False):
        node = [S("property"), name, value, [S("at"), x, y, 0]]
        if hide:
            node.append([S("hide"), S("yes")])
        node.append(font())
        return node

    pins = []
    for n in range(1, 17):
        left = n <= 8
        row = n - 1 if left else 16 - n
        pins.append([
            S("pin"), S("passive"), S("line"),
            [S("at"), -15.24 if left else 15.24, 8.89 - row * 2.54, 0 if left else 180],
            [S("length"), 2.54],
            [S("name"), SUPERMINI_PINS[str(n)], font()],
            [S("number"), str(n), font()],
        ])
    name = "ESP32-C3_SuperMini"
    return [
        S("symbol"), name,
        [S("exclude_from_sim"), S("no")], [S("in_bom"), S("yes")], [S("on_board"), S("yes")],
        prop("Reference", "U", 0, 15.24),
        prop("Value", name, 0, -15.24),
        prop("Footprint", "watch_v1:ESP32-C3_SuperMini", 0, -17.78, hide=True),
        prop("Datasheet", "https://www.espressif.com/sites/default/files/documentation/esp32-c3_datasheet_en.pdf", 0, -20.32, hide=True),
        prop("Description", "ESP32-C3 SuperMini module, 2x8 pins, 15.24 mm row spacing, USB-C", 0, -22.86, hide=True),
        [S("symbol"), name + "_0_1",
         [S("rectangle"), [S("start"), -12.7, 12.7], [S("end"), 12.7, -12.7],
          [S("stroke"), [S("width"), 0.254], [S("type"), S("default")]],
          [S("fill"), [S("type"), S("background")]]],
         [S("rectangle"), [S("start"), -3.81, 12.7], [S("end"), 3.81, 8.89],
          [S("stroke"), [S("width"), 0.254], [S("type"), S("default")]], [S("fill"), [S("type"), S("none")]]],
         [S("text"), "USB-C", [S("at"), 0, 10.795, 0], font()],
         [S("circle"), [S("center"), -11.43, 11.43], [S("radius"), 0.508],
          [S("stroke"), [S("width"), 0.254], [S("type"), S("default")]], [S("fill"), [S("type"), S("outline")]]],
         [S("text"), "seen from the component side", [S("at"), 0, -11.43, 0], font(1.0)]],
        [S("symbol"), name + "_1_1"] + pins,
    ]


def ws2812d_symbol():
    """WS2812D-F5: a 5 mm through-hole LED with its own colour chip.
    Legs: 1 DOUT, 2 VDD, 3 GND, 4 DIN."""
    def prop(name, value, x, y, hide=False):
        node = [S("property"), name, value, [S("at"), x, y, 0]]
        if hide:
            node.append([S("hide"), S("yes")])
        node.append(font())
        return node

    def pin(num, pname, x, y, ang, kind):
        return [S("pin"), S(kind), S("line"), [S("at"), x, y, ang], [S("length"), 2.54],
                [S("name"), pname, font()], [S("number"), num, font()]]

    name = "WS2812D-F5"
    return [
        S("symbol"), name,
        [S("exclude_from_sim"), S("no")], [S("in_bom"), S("yes")], [S("on_board"), S("yes")],
        prop("Reference", "D", 0, 8.89),
        prop("Value", name, 0, -8.89),
        prop("Footprint", "LED_THT:LED_D5.0mm-4_RGB", 0, -11.43, hide=True),
        prop("Datasheet", "~", 0, -13.97, hide=True),
        prop("Description", "5 mm through-hole addressable RGB LED, one data wire, 3.7-5.3 V", 0, -16.51, hide=True),
        [S("symbol"), name + "_0_1",
         [S("rectangle"), [S("start"), -7.62, 6.35], [S("end"), 7.62, -6.35],
          [S("stroke"), [S("width"), 0.254], [S("type"), S("default")]],
          [S("fill"), [S("type"), S("background")]]]],
        [S("symbol"), name + "_1_1",
         pin("4", "DIN", -10.16, 0, 0, "input"),
         pin("1", "DOUT", 10.16, 0, 180, "output"),
         pin("2", "VDD", 0, 8.89, 270, "power_in"),
         pin("3", "GND", 0, -8.89, 90, "power_in")],
    ]


PROJECT_SYMBOLS = {"ESP32-C3_SuperMini": supermini_symbol, "WS2812D-F5": ws2812d_symbol}


# ------------------------------------------------------------ library loading
_lib_cache = {}


def load_lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib == PROJECT:
        return PROJECT_SYMBOLS[name]()
    if lib not in _lib_cache:
        path = os.path.join(KICAD_SYMBOLS, lib + ".kicad_sym")
        _lib_cache[lib] = {s[1]: s for s in find(parse(open(path, encoding="utf-8").read()), "symbol")}
    node = copy.deepcopy(_lib_cache[lib][name])
    ext = first(node, "extends")
    if ext:  # flatten a derived symbol onto its parent
        parent = copy.deepcopy(_lib_cache[lib][ext[1]])
        parent[1] = name
        for sub in find(parent, "symbol"):
            sub[1] = name + sub[1][len(ext[1]):]
        child_props = {p[1]: p for p in find(node, "property")}
        parent[:] = [x for x in parent if not (isinstance(x, list) and x[0] == "property")]
        for p in child_props.values():
            parent.append(p)
        node = parent
    return node


def pin_names(lib_id):
    """{pin number: pin name} for a library symbol."""
    out = {}
    for sub in find(load_lib_symbol(lib_id), "symbol"):
        for p in find(sub, "pin"):
            out[first(p, "number")[1]] = first(p, "name")[1]
    return out


def symbol_field(lib_id, name):
    for p in find(load_lib_symbol(lib_id), "property"):
        if p[1] == name:
            return p[2]
    return ""


def symbol_pins(node):
    """{number: (x, y, angle, unit)} in symbol coordinates (y up)."""
    out = {}
    for sub in find(node, "symbol"):
        unit = int(sub[1].rsplit("_", 2)[1])
        for p in find(sub, "pin"):
            at = first(p, "at")
            out[first(p, "number")[1]] = (float(at[1]), float(at[2]), int(float(at[3])), unit)
    return out


# ------------------------------------------------------------------ placement
POS = {
    "U1": (63.5, 88.9),
    # screen + its power switch
    "J5": (330.2, 76.2), "R1": (162.56, 76.2), "Q1": (180.34, 76.2), "R2": (198.12, 76.2),
    "R3": (215.9, 76.2), "Q2": (236.22, 76.2), "C2": (256.54, 76.2), "R8": (276.86, 76.2), "C1": (297.18, 76.2),
    # party-mode LED + its power switch
    "R4": (162.56, 139.7), "Q3": (180.34, 139.7), "R5": (198.12, 139.7), "R6": (215.9, 139.7),
    "Q4": (236.22, 139.7), "C5": (256.54, 139.7), "R7": (276.86, 139.7), "D3": (304.8, 139.7),
    "R9": (162.56, 172.72),
    # haptic
    "R13": (299.72, 177.8), "R10": (312.42, 190.5), "Q5": (325.12, 177.8), "D2": (345.44, 182.88), "J3": (365.76, 177.8),
    "SW1": (48.26, 157.48), "SW2": (48.26, 177.8),
    "R18": (48.26, 220.98), "R19": (60.96, 220.98), "C3": (73.66, 220.98),
    "R21": (99.06, 220.98), "R20": (119.38, 220.98),
    "D1": (294.64, 220.98), "J2": (335.28, 220.98), "J1": (259.08, 259.08),
    "J4": (190.5, 220.98), "C4": (172.72, 220.98), "R22": (213.36, 220.98), "R23": (226.06, 220.98),
}
for i in range(6):
    POS[f"H{i + 1}"] = (101.6 + 12.7 * i, 259.08)
for i in range(3):
    POS[f"FID{i + 1}"] = (177.8 + 12.7 * i, 259.08)

TITLES = [
    (30.48, 55.88, "MCU: ESP32-C3 SuperMini (only GPIO0-10, 20, 21 exist)"),
    (149.86, 55.88, "Screen: 1.3 inch colour IPS, 240x240, ST7789 (7-pin module) - powered only while awake"),
    (149.86, 119.38, "Party-mode LED: WS2812B (5 x 5 mm) on the battery, powered only while awake"),
    (30.48, 147.32, "Buttons"),
    (30.48, 205.74, "Battery sense"),
    (88.9, 205.74, "Light sensor"),
    (165.1, 205.74, "Accessory port + I2C pull-ups"),
    (279.4, 205.74, "Power: Li-Po -> D1 -> 5V pin. TP4056 module (own USB port) on J2"),
    (243.84, 246.38, "DS3231 RTC module"),
    (292.1, 162.56, "Haptic motor"),
    (30.48, 256.54, "Power flags (ERC only)"),
    (96.52, 248.92, "Mounting holes (H5, H6: screen stand pegs) and fiducials"),
]

# How to find pin 1 on the real parts. Shown on the sheet next to each block.
NOTES = [
    (30.48, 111.76,
     "U1 pin numbers are the SuperMini's pads, seen from its\n"
     "component side with USB-C at the top: pads 1-8 run DOWN\n"
     "the left edge, pads 9-16 run UP the right edge (counted\n"
     "like a DIP chip). Pad 1 = GPIO5 (the square pad on the\n"
     "PCB), pad 16 = 5V. It is soldered to the BACK of the PCB,\n"
     "components facing away from the board, USB-C at the\n"
     "board's right-hand edge."),
    (149.86, 96.52,
     "J5 takes the screen module's own 7-pin header, in its printed order:\n"
     "GND VCC SCL SDA RES DC BLK. SCL/SDA here are SPI clock/data, not I2C.\n"
     "BLK is tied to the screen's VCC, so the backlight is on whenever the screen has power."),
    (149.86, 101.6 + 55.88,
     "Q1-Q5 (SOT-23): two legs on one side, one on the other. Pin 1 = B, pin 2 = E (the two-leg side),\n"
     "pin 3 = C (the single leg). MMBT3904 (NPN, marked 1A) and MMBT3906 (PNP, marked 2A) are both B-E-C."),
    (292.1, 152.4,
     "D3 pads (WS2812B): 1 VDD, 2 DOUT, 3 VSS (GND), 4 DIN.\nPad 1 is the corner with the cut mark. DOUT is left open."),
    (279.4, 241.3,
     "D1, D2: the band printed on the body is the cathode (K, pin 1)."),
    (165.1, 236.22,
     "J4 lies flat and faces out of the case's left side:\n"
     "row 1: 1 GND  3 SDA  5 AUX (3.3 V, awake)\n"
     "row 2: 2 3V3  4 SCL  6 AIN (audio in)"),
]

OUT_DIR_VEC = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}  # sheet direction away from body
LABEL_STYLE = {(-1, 0): (180, "right"), (1, 0): (0, "left"), (0, -1): (90, "left"), (0, 1): (270, "right")}


def r(v):
    return round(v, 4)


WATCH_NOTE = "Pins with the same label are connected. Generated from hardware/scripts/design.py - edit that and regenerate."


def build(parts=None, pos=None, titles=None, notes=None, power_nets=None, project=PROJECT,
          title="Watch V1 - ESP32-C3 SuperMini colour-screen watch (surface-mount)", rev="8", note=WATCH_NOTE,
          paper="A3", key="", flag_y=266.7):
    """Returns the sheet. The defaults draw the watch; the add-on boards pass their own
    parts (gen_pack_base_sch.py). `key` keeps their UUIDs apart from the watch's."""
    parts = PARTS if parts is None else parts
    pos = POS if pos is None else pos
    titles = TITLES if titles is None else titles
    notes = NOTES if notes is None else notes
    power_nets = POWER_NETS if power_nets is None else power_nets

    def uid(*k):
        return globals()["uid"](*((key,) + k if key else k))

    root = uid("root")
    items = []
    lib_symbols = {}

    def add_symbol(ref, lib_id, value, footprint, pins, x, y, in_bom=True):
        if lib_id not in lib_symbols:
            node = load_lib_symbol(lib_id)
            node[1] = lib_id
            lib_symbols[lib_id] = node
        lib = lib_symbols[lib_id]
        pin_geo = symbol_pins(lib)
        inst = [
            S("symbol"), [S("lib_id"), lib_id], [S("at"), x, y, 0], [S("unit"), 1],
            [S("exclude_from_sim"), S("no")], [S("in_bom"), S("yes" if in_bom else "no")],
            [S("on_board"), S("yes")], [S("dnp"), S("no")], [S("uuid"), uid("sym", ref)],
        ]
        overrides = {"Reference": ref, "Value": value, "Footprint": footprint}
        for p in find(lib, "property"):
            name = p[1]
            if name not in ("Reference", "Value", "Footprint", "Datasheet", "Description"):
                continue
            at = first(p, "at")
            node = [S("property"), name, overrides.get(name, p[2]),
                    [S("at"), r(x + float(at[1])), r(y - float(at[2])), int(float(at[3]))]]
            hidden = first(p, "hide") is not None or name in ("Footprint", "Datasheet", "Description")
            if hidden:
                node.append([S("hide"), S("yes")])
            eff = copy.deepcopy(first(p, "effects")) or font()
            eff[:] = [e for e in eff if not (isinstance(e, list) and e[0] == "hide") and e != "hide"]
            node.append(eff)
            inst.append(node)
        for num in pin_geo:
            inst.append([S("pin"), num, [S("uuid"), uid("pin", ref, num)]])
        inst.append([S("instances"), [S("project"), project,
                    [S("path"), "/" + root, [S("reference"), ref], [S("unit"), 1]]]])
        items.append(inst)

        for num, (px, py, ang, _unit) in pin_geo.items():
            ex, ey = r(x + px), r(y - py)
            if num not in pins:
                raise SystemExit(f"{ref}: pin {num} has no net")
            net = pins[num]
            if net is None:
                items.append([S("no_connect"), [S("at"), ex, ey], [S("uuid"), uid("nc", ref, num)]])
                continue
            dx, dy = OUT_DIR_VEC[ang]
            lx, ly = r(ex + dx * STUB), r(ey + dy * STUB)
            items.append([S("wire"), [S("pts"), [S("xy"), ex, ey], [S("xy"), lx, ly]],
                          [S("stroke"), [S("width"), 0], [S("type"), S("default")]],
                          [S("uuid"), uid("wire", ref, num)]])
            angle, just = LABEL_STYLE[(dx, dy)]
            eff = font()
            eff.append([S("justify"), S(just), S("bottom")])
            items.append([S("label"), net, [S("at"), lx, ly, angle], eff, [S("uuid"), uid("label", ref, num)]])

    for p in parts:
        x, y = pos[p["ref"]]
        add_symbol(p["ref"], p["symbol"], p["value"], p["footprint"], p["pins"], x, y,
                   in_bom=not p["ref"].startswith("H"))
    for i, net in enumerate(power_nets):
        add_symbol(f"#FLG0{i + 1}", "power:PWR_FLAG", "PWR_FLAG", "", {"1": net}, 48.26 + 20.32 * i, flag_y, in_bom=False)

    for x, y, text in titles:
        eff = [S("effects"), [S("font"), [S("size"), 2, 2], [S("bold"), S("yes")]],
               [S("justify"), S("left"), S("bottom")]]
        items.append([S("text"), text, [S("exclude_from_sim"), S("no")], [S("at"), x, y, 0], eff,
                      [S("uuid"), uid("text", text)]])
    for x, y, text in notes:
        items.append([S("text"), text, [S("exclude_from_sim"), S("no")], [S("at"), x, y, 0],
                      [S("effects"), [S("font"), [S("size"), 1.27, 1.27]], [S("justify"), S("left"), S("top")]],
                      [S("uuid"), uid("note", text[:24])]])
    items.append([S("text"), note, [S("exclude_from_sim"), S("no")], [S("at"), 30.48, 38.1, 0],
                  [S("effects"), [S("font"), [S("size"), 1.5, 1.5]], [S("justify"), S("left"), S("bottom")]],
                  [S("uuid"), uid("text", "note")]])

    sch = [
        S("kicad_sch"), [S("version"), 20250610], [S("generator"), "eeschema"], [S("generator_version"), "10.0"],
        [S("uuid"), root], [S("paper"), paper],
        [S("title_block"), [S("title"), title],
         [S("date"), "2026-11-12"], [S("rev"), rev]],
        [S("lib_symbols")] + list(lib_symbols.values()),
    ] + items + [
        [S("sheet_instances"), [S("path"), "/", [S("page"), "1"]]],
        [S("embedded_fonts"), S("no")],
    ]
    return sch


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, PROJECT + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump(build()) + "\n")
    lib = [S("kicad_symbol_lib"), [S("version"), 20241209], [S("generator"), "watch_v1_gen"],
           [S("generator_version"), "10.0"]] + [f() for f in PROJECT_SYMBOLS.values()]
    with open(os.path.join(OUT_DIR, PROJECT + ".kicad_sym"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump(lib) + "\n")
    with open(os.path.join(OUT_DIR, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as f:
        f.write('(sym_lib_table\n  (version 7)\n  (lib (name "watch_v1")(type "KiCad")'
                '(uri "${KIPRJMOD}/watch_v1.kicad_sym")(options "")(descr "Watch V1 project symbols"))\n)\n')
    with open(os.path.join(OUT_DIR, "fp-lib-table"), "w", encoding="utf-8", newline="\n") as f:
        f.write('(fp_lib_table\n  (version 7)\n  (lib (name "watch_v1")(type "KiCad")'
                '(uri "${KIPRJMOD}/watch_v1.pretty")(options "")(descr "Watch V1 project footprints"))\n)\n')
    print("wrote schematic with", len(PARTS), "parts")


if __name__ == "__main__":
    main()

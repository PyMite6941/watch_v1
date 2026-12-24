"""Generate hardware/kicad/watch_v1.kicad_pcb from design.py.

Must run with KiCad's bundled Python (it needs the pcbnew module):
    "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" gen_pcb.py [--out DIR]

It places every footprint, assigns nets and draws the outline, and writes
watch_v1.pads.json. Routing is a separate step, so the full build is:

    kicad-python gen_pcb.py     # place, export pad geometry
    kicad-python freeroute.py   # Freerouting -> watch_v1.ses (or: python route.py -> watch_v1.routes.json)
    kicad-python gen_pcb.py     # place again, this time with the tracks

The GitHub workflow .github/workflows/route-board.yml does all three in the cloud.
Routes are only applied when they were made for the current placement.

Board coordinates below are millimetres from the board's top-left corner,
looking at the TOP (display) side.
"""
import hashlib
import json
import os
import sys

import pcbnew

from design import PARTS, SUPERMINI_PINS, nets
from gen_sch import pin_names, symbol_field, uid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.abspath(os.path.join(HERE, "..", "kicad"))
if "--out" in sys.argv:
    OUT_DIR = os.path.abspath(sys.argv[sys.argv.index("--out") + 1])
FP_DIR = os.environ.get(
    "KICAD_FOOTPRINT_DIR",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\KiCad\10.0\share\kicad\footprints"),
)

BOARD_W, BOARD_H = 58.0, 44.0
OX, OY = 100.0, 100.0           # where the board sits on the KiCad page
HOLES = [(3, 3), (55, 3), (3, 41), (55, 41)]
POWER_NETS = ["GND", "+3V3", "VBUS", "VBAT", "MOTOR_N", "TFT_VCC", "LED_VDD"]

# The screen module (1.3" ST7789, 27.78 x 39.22 mm) sits portrait over the middle of the
# board, 4.5 mm up on the printed screen stand. Only the 0805 resistors and trimmed pin
# stubs go under it. Its outline on the board:
SCREEN = (15.11, 2.39, 42.89, 41.61)
UNDER_SCREEN_OK = ("R", "J5", "J1", "J2", "J3", "H")      # refs allowed inside SCREEN (top side)

TOP, BOT = "top", "bottom"
# ref: (side, rotation, x, y) where x, y is the top-left corner of the box around the pad centres.
# r8: every surface-mount part is on the TOP side, so one stencil and one reflow pass solder
# them all; the through-hole parts that stay (U1, J1-J5, SW1, SW2, R21) keep their r7 places.
PLACE = {
    "U1": (BOT, None, 37.86, 21.2),       # rotation chosen so the USB-C end faces the right edge
    "J5": (TOP, 90, 21.38, 3.85),         # screen header, pin 1 (GND) on the left
    # --- top-left strip: screen power switch, MODE button, accessory socket, light sensor
    "Q1": (TOP, 0, 6.6, 7.4),
    "C2": (TOP, 90, 12.95, 5.85),         # standing on edge (turned 90) so the 5 mm disc stays clear of the screen stand
    "Q2": (TOP, 0, 6.6, 11.4),           # SOT-23s moved up 0.6 and 1.5 mm: Q2's courtyard clears SW1
    "C1": (TOP, 90, 12.95, 11.35),
    "SW1": (TOP, 0, 4.0, 16.5),
    "C3": (TOP, 0, 1.6, 23.7),
    "C4": (TOP, 0, 7.0, 23.7),
    "J4": (TOP, 0, 9.78, 26.96),          # lies flat, opening faces the case's left side above the charger port
    "R21": (TOP, 0, 5.0, 36.2),           # light sensor, seen through the lid
    "D1": (TOP, 0, 10.65, 36.8),          # B5819W (SOD-123), centre (12.3, 36.8): clear of R21, J4 and the screen
    # --- top-right strip: party-mode LED under its dome, LED power switch, SET button, haptic driver
    "D3": (TOP, 0, 47.95, 8.85),          # WS2812B 5 x 5 mm (pads 4.9 x 3.3 mm apart), centre (50.4, 10.5): the lid's half-hexagon dome sits over it
    "Q3": (TOP, 0, 44.4, 17.0),
    "Q4": (TOP, 0, 50.0, 17.0),
    "C5": (TOP, 90, 56.0, 15.75),
    "SW2": (TOP, 0, 47.0, 26.5),
    "Q5": (TOP, 90, 45.5, 38.6),
    "D2": (TOP, 90, 49.6, 39.0),          # 0.7 mm right of r7: its courtyard clears Q5's
    # --- wire pads for the modules on the case floor (soldered from the bottom)
    "J1": (BOT, 90, 8.0, 2.0),            # DS3231 clock module
    "J2": (BOT, 90, 11.0, 41.0),          # TP4056 charger
    "J3": (BOT, 90, 19.8, 41.0),          # vibration motor
    "H5": (TOP, 0, 16.6, 30.0),           # screen stand pegs
    "H6": (TOP, 0, 41.6, 11.0),
    # --- fiducials for the stencil jig and a pick-and-place camera: three corners, not in a line
    "FID1": (TOP, 0, 2.5, 10.0),
    "FID2": (TOP, 0, 56.0, 7.5),
    "FID3": (TOP, 0, 43.5, 42.0),           # below the screen's outline, left of Q5
}
# Flat resistors under the screen, in three rows of up to six, 3 mm apart (pad 2 at the top).
# The vibration motor is glued to the case floor, so their pin stubs need no room under it.
RES_GRID = [
    ["R1", "R2", "R3", "R8", "R4", "R5"],
    ["R22", "R23", "R9", "R7", "R6", "R13"],
    [None, None, "R20", "R18", "R19", "R10"],
]
for row, refs in enumerate(RES_GRID):
    for col, ref in enumerate(refs):
        if ref:
            PLACE[ref] = (TOP, 90, 18.5 + 3.0 * col, 7.5 + 10.0 * row)
for i, (hx, hy) in enumerate(HOLES):
    PLACE[f"H{i + 1}"] = (TOP, 0, hx, hy)

SILK = [  # (text, x, y, side, size)
    ("WATCH V1 r8 SMD", 29.0, 42.6, BOT, 0.8),
    ("PCBWay", 29.0, 40.4, BOT, 1.0),                        # sponsor credit (PCBWay Future Innovators Program)
    ("MODE", 7.25, 14.9, TOP, 0.8),
    ("SET", 50.25, 33.0, TOP, 0.8),
    ("1", 21.38, 1.9, TOP, 0.8),                              # screen header pin 1 (GND)
    ("SCREEN", 29.0, 1.4, BOT, 0.8),
    ("1", 46.0, 8.85, TOP, 0.8),                               # LED pad 1 (VDD)
    ("1", 13.9, 26.96, TOP, 0.8),                             # accessory socket pin 1
    ("RTC 3V3 SDA SCL NC GND", 13.08, 4.0, BOT, 0.8),
    ("G BAT CHG", 13.54, 39.3, BOT, 0.8),
    ("+ -", 21.07, 42.9, BOT, 0.8),
    ("MOTOR", 26.2, 41.0, BOT, 0.8),
    ("USB-C THIS END >", 46.8, 18.6, BOT, 0.8),
    ("BATTERY UNDER HERE", 38.5, 10.7, BOT, 0.8),
]


def mm(v):
    return pcbnew.FromMM(float(v))


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


# ------------------------------------------------------- project footprint lib
def write_supermini_footprint():
    lib = os.path.join(OUT_DIR, "watch_v1.pretty")
    os.makedirs(lib, exist_ok=True)
    w, length = 18.0, 22.52
    hx, hy = w / 2, length / 2
    out = []
    out.append('(footprint "ESP32-C3_SuperMini"\n\t(version 20260206)\n\t(generator "watch_v1_gen")\n\t(layer "F.Cu")')
    out.append('\t(descr "ESP32-C3 SuperMini module, 2x8 pins, 2.54 mm pitch, 15.24 mm row spacing. Drawn from the module top, USB-C at the top.")')

    def text(kind, name, value, x, y, layer, size=1.0, rot=0, hide=False):
        head = f'(property "{name}" "{value}"' if kind == "property" else f'(fp_text user "{value}"'
        out.append(f'\t{head}\n\t\t(at {x} {y} {rot})\n\t\t(layer "{layer}")' + ("\n\t\t(hide yes)" if hide else "") +
                   f'\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t\t(thickness {0.15 if size >= 1 else 0.12})\n\t\t\t)\n\t\t)\n\t)')

    text("property", "Reference", "REF**", 0, -hy - 1.2, "F.SilkS")
    text("property", "Value", "ESP32-C3_SuperMini", 0, hy + 1.2, "F.Fab")
    out.append("\t(attr through_hole)")

    def rect(x1, y1, x2, y2, layer, width):
        out.append(f'\t(fp_rect\n\t\t(start {x1} {y1})\n\t\t(end {x2} {y2})\n\t\t(stroke\n\t\t\t(width {width})\n\t\t\t(type solid)\n\t\t)\n\t\t(fill no)\n\t\t(layer "{layer}")\n\t)')

    rect(-hx, -hy, hx, hy, "F.SilkS", 0.12)
    rect(-hx, -hy, hx, hy, "F.Fab", 0.1)
    rect(-4.5, -hy - 1.0, 4.5, -hy + 6.3, "F.SilkS", 0.12)       # USB-C connector
    rect(-hx - 0.25, -hy - 1.25, hx + 0.25, hy + 0.25, "F.CrtYd", 0.05)
    text("fp_text", "", "USB", 0, -hy + 3.0, "F.SilkS", 0.8)
    for n in range(1, 17):
        left = n <= 8
        row = n - 1 if left else 16 - n
        x = -7.62 if left else 7.62
        y = -8.89 + row * 2.54
        shape = "rect" if n == 1 else "circle"
        out.append(f'\t(pad "{n}" thru_hole {shape}\n\t\t(at {x} {y})\n\t\t(size 1.7 1.7)\n\t\t(drill 1)\n\t\t(layers "*.Cu" "*.Mask")\n\t\t(remove_unused_layers no)\n\t)')
        label = SUPERMINI_PINS[str(n)].replace("GPIO", "")
        text("fp_text", "", label, (x + 2.3) if left else (x - 2.3), y, "F.SilkS", 0.8)
    out.append("\t(embedded_fonts no)\n)\n")
    with open(os.path.join(lib, "ESP32-C3_SuperMini.kicad_mod"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out))
    return lib


def load_footprint(fpid, project_lib):
    lib, name = fpid.split(":")
    path = project_lib if lib == "watch_v1" else os.path.join(FP_DIR, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit(f"footprint not found: {fpid}")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def pad_box(fp):
    xs = [pcbnew.ToMM(p.GetPosition().x) - OX for p in fp.Pads()]
    ys = [pcbnew.ToMM(p.GetPosition().y) - OY for p in fp.Pads()]
    return min(xs), min(ys), max(xs), max(ys)


def pad_xy(fp, number):
    for p in fp.Pads():
        if p.GetNumber() == number:
            return pcbnew.ToMM(p.GetPosition().x) - OX, pcbnew.ToMM(p.GetPosition().y) - OY
    raise KeyError(number)


def put(fp, side, rot, x, y):
    fp.SetPosition(pt(0, 0))
    if side == BOT and fp.GetLayer() == pcbnew.F_Cu:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    x0, y0, _, _ = pad_box(fp)
    pos = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(pos.x + mm(x - x0), pos.y + mm(y - y0)))


def build():
    project_lib = write_supermini_footprint()
    board = pcbnew.BOARD()

    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    default = ds.m_NetSettings.GetDefaultNetclass()
    default.SetClearance(mm(0.2))
    default.SetTrackWidth(mm(0.3))
    default.SetViaDiameter(mm(0.7))
    default.SetViaDrill(mm(0.35))
    power = pcbnew.NETCLASS("Power")
    power.SetClearance(mm(0.2))
    power.SetTrackWidth(mm(0.4))
    power.SetViaDiameter(mm(0.8))
    power.SetViaDrill(mm(0.4))
    ds.m_NetSettings.SetNetclass("Power", power)
    for n in POWER_NETS:
        ds.m_NetSettings.SetNetclassPatternAssignment("/" + n, "Power")

    netinfo = {}
    for p in PARTS:                                           # pads left open on purpose get the name eeschema gives them
        for num, net in p["pins"].items():
            if net is None:
                pin = pin_names(p["symbol"]).get(num, "~")
                name = f"unconnected-({p['ref']}-{pin}-Pad{num})" if pin not in ("~", "") else f"unconnected-({p['ref']}-Pad{num})"
                ni = pcbnew.NETINFO_ITEM(board, name)
                board.Add(ni)
                netinfo[(p["ref"], num)] = ni
    for name in sorted(nets()):
        ni = pcbnew.NETINFO_ITEM(board, "/" + name)       # root-sheet label -> "/NAME", as eeschema names it
        board.Add(ni)
        netinfo[name] = ni

    fps = {}
    for p in PARTS:
        ref = p["ref"]
        fp = load_footprint(p["footprint"], project_lib)
        board.Add(fp)
        fp.SetReference(ref)
        fp.SetValue(p["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + uid("sym", ref)))
        side, rot, x, y = PLACE[ref]
        if ref == "U1":
            for rot in (90, 270):
                put(fp, side, rot, x, y)
                if pad_xy(fp, "1")[0] > pad_xy(fp, "8")[0]:      # pads 1 and 16 are at the USB end
                    break
        else:
            put(fp, side, rot, x, y)
        for pad in fp.Pads():
            net = p["pins"].get(pad.GetNumber())
            if net:
                pad.SetNet(netinfo[net])
            elif (ref, pad.GetNumber()) in netinfo:
                pad.SetNet(netinfo[(ref, pad.GetNumber())])
        for field in ("Description", "Datasheet"):            # keep the board's part data equal to the schematic's
            fp.SetField(field, symbol_field(p["symbol"], field))
        if ref.startswith("H"):
            fp.Reference().SetVisible(False)
        fps[ref] = fp

    # Fiducials need a bare ring of board around them (their pads ask for 0.6 mm clearance and a
    # 2 mm mask opening), and Freerouting does not see those: a small no-copper rule area
    # around each one is exported as a keepout, so the router leaves it clear.
    for ref in ("FID1", "FID2", "FID3"):
        x0, y0, x1, y1 = pad_box(fps[ref])           # a fiducial's one pad has no number
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        r = 1.6
        zone = pcbnew.ZONE(board)
        zone.SetIsRuleArea(True)
        zone.SetLayer(pcbnew.F_Cu)
        zone.SetDoNotAllowTracks(True)
        zone.SetDoNotAllowVias(True)
        for setter, value in (("SetDoNotAllowZoneFills", True), ("SetDoNotAllowCopperPour", True),
                              ("SetDoNotAllowPads", False), ("SetDoNotAllowFootprints", False)):
            if hasattr(zone, setter):
                getattr(zone, setter)(value)
        for dx, dy in ((-r, -r), (r, -r), (r, r), (-r, r)):
            zone.AppendCorner(pt(cx + dx, cy + dy), -1)
        zone.SetZoneName(f"{ref} keepout")
        board.Add(zone)

    for a, b in (((0, 0), (BOARD_W, 0)), ((BOARD_W, 0), (BOARD_W, BOARD_H)),
                 ((BOARD_W, BOARD_H), (0, BOARD_H)), ((0, BOARD_H), (0, 0))):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pt(*a))
        seg.SetEnd(pt(*b))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)

    silk = list(SILK)
    for text, x, y, side, size in silk:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text)
        t.SetPosition(pt(x, y))
        t.SetLayer(pcbnew.F_SilkS if side == TOP else pcbnew.B_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.15))
        if side == BOT:
            t.SetMirrored(True)
        board.Add(t)
    return board, fps


def check(fps):
    """Assert the things that would be expensive to get wrong."""
    ok = True

    def expect(cond, msg):
        nonlocal ok
        print(("  ok   " if cond else "  FAIL ") + msg)
        ok = ok and cond

    u1 = fps["U1"]
    expect(pad_xy(u1, "1")[0] > 55 and pad_xy(u1, "16")[0] > 55, "SuperMini USB-C end is at the right board edge")
    p1, p7 = pad_xy(fps["J5"], "1"), pad_xy(fps["J5"], "7")
    expect(abs(p1[0] - 21.38) < 0.01 and abs(p7[0] - 36.62) < 0.01 and abs(p1[1] - p7[1]) < 0.01,
           "screen header runs left to right along the top, pin 1 (GND) on the left")
    lx0, ly0, lx1, ly1 = pad_box(fps["D3"])
    expect(abs((lx0 + lx1) / 2 - 50.4) < 0.05 and abs((ly0 + ly1) / 2 - 10.5) < 0.05, "LED centre at (50.4, 10.5), under the dome")
    j4 = [pad_xy(fps["J4"], n) for n in "123456"]
    expect(max(x for x, _ in j4) < 12.5 and abs(j4[0][1] - 26.96) < 0.01, "accessory socket at the left edge, pin 1 at (12.32, 26.96)")
    for ref, fp in fps.items():
        x0, y0, x2, y2 = pad_box(fp)
        expect(x0 > 1.0 and y0 > 1.0 and x2 < BOARD_W - 1.0 and y2 < BOARD_H - 1.0, f"{ref} pads inside the outline")
        side = PLACE[ref][0]
        if side == TOP and not ref.startswith(UNDER_SCREEN_OK):
            sx0, sy0, sx1, sy1 = SCREEN
            inside = x2 > sx0 and x0 < sx1 and y2 > sy0 and y0 < sy1
            expect(not inside, f"{ref} is not under the screen")
            if ref == "D1":                              # the B5819W is 3.7 mm long with its leads, 1.6 mm wide
                cx = (x0 + x2) / 2
                half = 1.85 if x2 - x0 > y2 - y0 else 0.8
                expect(cx + half < sx0, f"{ref} body stays clear of the screen and its stand")
        if ref.startswith("R") and ref != "R21":
            expect(x2 < 35.5, f"{ref} clears the SuperMini's pins")
    return ok


def add_ses_routes(board, pads_path):
    """Import Freerouting's session file (freeroute.py), if it belongs to this placement.
    Returns a message, or None when there is no usable session file."""
    ses = os.path.join(OUT_DIR, "watch_v1.ses")
    meta = ses + ".json"
    if not (os.path.exists(ses) and os.path.exists(meta)):
        return None
    with open(meta, encoding="utf-8") as f:
        want = json.load(f)["pads_sha1"]
    with open(pads_path, "rb") as f:
        if hashlib.sha1(f.read()).hexdigest() != want:
            print("watch_v1.ses is for an older placement - run freeroute.py again")
            return None
    if not pcbnew.ImportSpecctraSES(board, ses):
        print("could not import watch_v1.ses")
        return None
    vias = sum(1 for t in board.GetTracks() if t.GetClass() == "PCB_VIA")
    return f"routed by Freerouting: {len(board.GetTracks()) - vias} track segments, {vias} vias"


def add_routes(board, pads_path):
    """Add the tracks from freeroute.py or route.py, if they belong to this placement."""
    msg = add_ses_routes(board, pads_path)
    if msg:
        return msg
    routes_path = os.path.join(OUT_DIR, "watch_v1.routes.json")
    if not os.path.exists(routes_path):
        return "no routes yet - push to main and the cloud workflow routes it (or run freeroute.py, then this script again)"
    with open(routes_path, encoding="utf-8") as f:
        routes = json.load(f)
    with open(pads_path, "rb") as f:
        if hashlib.sha1(f.read()).hexdigest() != routes["pads_sha1"]:
            return "routes are for an older placement - the cloud workflow reroutes it on the next push to main"
    for s in routes["tracks"]:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pt(s["x1"], s["y1"]))
        t.SetEnd(pt(s["x2"], s["y2"]))
        t.SetWidth(mm(s["width"]))
        t.SetLayer(pcbnew.F_Cu if s["layer"] == 0 else pcbnew.B_Cu)
        t.SetNet(board.FindNet("/" + s["net"]))
        board.Add(t)
    for v in routes["vias"]:
        via = pcbnew.PCB_VIA(board)
        via.SetViaType(pcbnew.VIATYPE_THROUGH)
        via.SetPosition(pt(v["x"], v["y"]))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        try:
            via.SetWidth(pcbnew.F_Cu, mm(routes["via"]["diameter"]))
        except TypeError:
            via.SetWidth(mm(routes["via"]["diameter"]))
        via.SetDrill(mm(routes["via"]["drill"]))
        via.SetNet(board.FindNet("/" + v["net"]))
        board.Add(via)
    return f"routed: {len(routes['tracks'])} track segments, {len(routes['vias'])} vias"


def dump_pads(board, path):  # unconnected pads are written with an empty net
    """Pad geometry for route.py, in board-relative millimetres."""
    pads = []
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        for pad in fp.Pads():
            box = pad.GetBoundingBox()
            pads.append(dict(
                ref=fp.GetReference(), num=pad.GetNumber(), net="" if pad.GetNetname().startswith("unconnected-") else pad.GetNetname().lstrip("/"),
                x=round(pcbnew.ToMM(pad.GetPosition().x) - OX, 4), y=round(pcbnew.ToMM(pad.GetPosition().y) - OY, 4),
                w=round(pcbnew.ToMM(box.GetWidth()), 4), h=round(pcbnew.ToMM(box.GetHeight()), 4),
                drill=round(pcbnew.ToMM(pad.GetDrillSize().x), 4),
                plated=pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dict(width=BOARD_W, height=BOARD_H, pads=pads), f, indent=1)


def write_project():
    path = os.path.join(OUT_DIR, "watch_v1.kicad_pro")
    with open(path, encoding="utf-8") as f:
        pro = json.load(f)
    base = dict(pro["net_settings"]["classes"][0])
    base.update(name="Default", clearance=0.2, track_width=0.3, via_diameter=0.7, via_drill=0.35)
    power = dict(base, name="Power", track_width=0.4, via_diameter=0.8, via_drill=0.4, priority=0)
    pro["net_settings"]["classes"] = [base, power]
    pro["net_settings"]["netclass_patterns"] = [{"netclass": "Power", "pattern": "/" + n} for n in POWER_NETS]
    rules = pro["board"].setdefault("design_settings", {}).setdefault("rules", {})
    rules.update(min_clearance=0.15, min_track_width=0.15, min_via_diameter=0.5, min_via_annular_width=0.05,
                 min_through_hole_diameter=0.3, min_hole_to_hole=0.25, min_copper_edge_clearance=0.3)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(pro, f, indent=2)
        f.write("\n")


def main():
    board, fps = build()
    good = check(fps)
    out = os.path.join(OUT_DIR, "watch_v1.kicad_pcb")
    pads_path = os.path.join(OUT_DIR, "watch_v1.pads.json")
    dump_pads(board, pads_path)
    print(add_routes(board, pads_path))
    pcbnew.SaveBoard(out, board)
    if os.path.exists(os.path.join(OUT_DIR, "watch_v1.kicad_pro")):
        write_project()
    print("saved", out, "footprints:", len(fps))
    if not good:
        raise SystemExit("placement checks failed")


if __name__ == "__main__":
    try:
        main()
        code = 0
    except SystemExit as e:
        print(e)
        code = 1
    sys.stdout.flush()
    os._exit(code)      # KiCad's Python can hang on a normal interpreter shutdown

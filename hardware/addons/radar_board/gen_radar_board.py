"""Generate the radar board: an Acconeer XM125 radar module on a small board of our own,
standing upright in the radar bay at the left end of the watch case.

Run with KiCad's Python (needs pcbnew; tested with KiCad 7, written to also run on 10):
    python3 gen_radar_board.py            # place, route (Freerouting), check, save
    python3 gen_radar_board.py --fab      # ...and export the factory files to fab/

Routing uses Freerouting (FREEROUTING_JAR, default /tmp/freerouting.jar) and Java.

Coordinates: millimetres from the board's top-left corner, looking at the FRONT side, the
side with the radar module, which faces out of the watch towards your elbow. "Up" on this
board is towards the watch's lid.

    ┌──────────────── 18 mm ────────────────┐
    │ ▮                                   ▮ │   front: the XM125 module (15 x 18.6 mm),
    │ ▮          ┌──────────┐             ▮ │   28 solder pads down its two long sides
    │ ▮          │  radar   │             ▮ │
    │ ▮          │  chip    │             ▮ │   back: 1.8 V regulator, 3 capacitors,
    │ ▮          └──────────┘             ▮ │   2 resistors, and two rows of pads:
    │ ▮                                   ▮ │     top row    "FLASH" - load the program once
    └───────────────────────────────────────┘     bottom row "WATCH" - 5 wires to socket J4

The XM125 footprint is Acconeer's recommended one (datasheet v1.2, figure 6.3): two rows of 14
pads, 0.95 x 2.4 mm, 1.27 mm apart, rows 12.09 mm apart inside and 16.89 mm outside. Pin
numbering follows the datasheet's figure 2.3 and SparkFun's open XM125 breakout (CC BY-SA 4.0).
The module is 18.6 x 15 mm and about 2.0 mm thick (1.0 mm board + 1.0 mm parts, figure 6.1).
The circuit follows SparkFun's breakout and Acconeer's datasheet: VIN = 3.3 V from the watch,
an RT9080 regulator makes the module's 1.8 V supply, I2C address pin left open (0x52).
"""
import os
import shutil
import subprocess
import sys
import zipfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "kicad")
FAB_DIR = os.path.join(HERE, "fab")
FP_DIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
JAR = os.environ.get("FREEROUTING_JAR", "/tmp/freerouting.jar")
CLI = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli") or "kicad-cli"

W, H = 18.0, 21.4                # fits the bay: 22.1 mm floor to roof inside
OX, OY = 100.0, 100.0
REV = "r1"
CX, CY = W / 2, H / 2           # module centre

# XM125 pins (Acconeer datasheet, table 1) -> our nets. Pins not listed stay unconnected.
XM_NETS = {1: "+3V3", 3: "+1V8", 5: "XM_TX", 6: "XM_RX", 14: "XM_RST", 15: "WAKE", 17: "SCL", 18: "SDA",
           26: "BOOT0", 28: "INT"}
for g in (2, 4, 7, 10, 13, 16, 19, 22, 27):
    XM_NETS[g] = "GND"

XM_ROW = 7.245                   # pad centre to module centre: Acconeer's footprint, rows 12.09 / 16.89 mm apart
PAD_PITCH = 2.5
FLASH_Y, WATCH_Y = 1.45, H - 1.45
ROW_X = [CX + (i - 2.5) * PAD_PITCH for i in range(6)]
FLASH = ["+3V3", "XM_TX", "XM_RX", "GND", "BOOT0", "INT"]      # top row: for loading the program
WATCH = ["XM_RST", "GND", "GND", "SDA", "SCL", "WAKE"]         # bottom row; the watch's 3V3 goes to the top row's 3V3 pad
FLASH_LBL = ["3V3", "TX", "RX", "G", "BT", "INT"]
WATCH_LBL = ["RS", "G", "G", "SDA", "SCL", "WU"]

# ref: (library footprint, value, {pad: net}, x, y, rotation) - all on the back
PARTS = {
    "U2": ("Package_TO_SOT_SMD:SOT-23-5", "RT9080-18GJ5", {"1": "+3V3", "2": "GND", "3": "+3V3", "4": None, "5": "+1V8"}, CX, 7.0, 0),
    "C1": ("Capacitor_SMD:C_0603_1608Metric", "10uF", {"1": "+3V3", "2": "GND"}, 6.1, 4.45, 180),
    "C2": ("Capacitor_SMD:C_0603_1608Metric", "22uF", {"1": "+1V8", "2": "GND"}, 12.6, 7.95, 0),
    "R2": ("Resistor_SMD:R_0603_1608Metric", "10k", {"1": "BOOT0", "2": "GND"}, 12.0, 3.9, 180),
    "C3": ("Capacitor_SMD:C_0603_1608Metric", "100nF", {"1": "XM_RST", "2": "GND"}, 3.7, 16.6, 0),
    "R1": ("Resistor_SMD:R_0603_1608Metric", "100k", {"1": "WAKE", "2": "GND"}, 15.4, 16.0, 0),
}


# Tracks, listed by hand (the board is small enough). Front ("F") tracks run under the module,
# where the solder mask covers them; they carry each signal from its module pad to a via next
# to where it is needed on the back ("B").
L, R = CX - XM_ROW, CX + XM_ROW       # pad columns
def pin_y(n):
    return CY - 8.255 + (n - 1) * 1.27 if n <= 14 else CY + 8.255 - (n - 15) * 1.27
S, P = 0.25, 0.4
VIAS = [("+3V3", 3.75, 2.445), ("+1V8", 3.7, 4.985), ("XM_TX", 5.25, 2.85), ("XM_RX", 7.75, 2.85),
        ("BOOT0", 12.75, 2.85), ("INT", 14.0, 3.0), ("SDA", 10.25, 18.55), ("SCL", 12.75, 18.55),
        ("WAKE", 14.3, 18.4), ("XM_RST", 3.7, 18.4),
        ("GND", 9.0, 4.6), ("GND", 9.0, 12.5), ("GND", 6.0, 13.5), ("GND", 12.5, 12.0), ("GND", 9.0, 16.5),
        ("GND", 3.45, 6.6), ("GND", 13.7, 4.0), ("GND", 13.8, 17.4)]
TRACKS = [
    ("+3V3", "F", P, [(L, pin_y(1)), (3.75, pin_y(1))]),
    ("+1V8", "F", P, [(L, pin_y(3)), (3.7, 4.985)]),
    ("XM_TX", "F", S, [(L, pin_y(5)), (4.75, pin_y(5)), (4.75, 3.5), (5.25, 2.85)]),
    ("XM_RX", "F", S, [(L, pin_y(6)), (5.6, pin_y(6)), (5.6, 3.9), (7.75, 2.85)]),
    ("BOOT0", "F", S, [(R, pin_y(26)), (12.75, pin_y(26)), (12.75, 2.85)]),
    ("INT", "F", S, [(R, pin_y(28)), (14.0, 3.0)]),
    ("SDA", "F", S, [(R, pin_y(18)), (10.25, pin_y(18)), (10.25, 18.55)]),
    ("SCL", "F", S, [(R, pin_y(17)), (12.75, pin_y(17)), (12.75, 18.55)]),
    ("WAKE", "F", S, [(R, pin_y(15)), (14.3, 18.4)]),
    ("XM_RST", "F", S, [(L, pin_y(14)), (3.7, 18.4)]),
    ("+3V3", "B", P, [(3.75, 2.445), (ROW_X[0], FLASH_Y)]),
    ("+3V3", "B", P, [(3.75, 2.445), (4.35, 3.6), (6.75, 3.6), (6.75, 7.95), (7.8625, 7.95)]),
    ("+3V3", "B", P, [(6.75, 6.05), (7.8625, 6.05)]),
    
    ("+1V8", "B", P, [(3.7, 4.985), (4.2, 5.6), (4.2, 8.9), (10.1375, 8.9), (10.1375, 7.95), (11.825, 7.95)]),
    ("XM_TX", "B", S, [(5.25, 2.85), (ROW_X[1], FLASH_Y)]),
    ("XM_RX", "B", S, [(7.75, 2.85), (ROW_X[2], FLASH_Y)]),
    ("BOOT0", "B", S, [(ROW_X[4], FLASH_Y), (12.75, 2.85), (12.825, 3.9)]),
    ("INT", "B", S, [(14.0, 3.0), (ROW_X[5], FLASH_Y)]),
    ("SDA", "B", S, [(10.25, 18.55), (ROW_X[3], WATCH_Y)]),
    ("SCL", "B", S, [(12.75, 18.55), (ROW_X[4], WATCH_Y)]),
    ("WAKE", "B", S, [(14.575, 16.0), (14.3, 18.4), (ROW_X[5], WATCH_Y)]),
    ("XM_RST", "B", S, [(2.925, 16.6), (2.925, 17.4), (3.7, 18.4), (ROW_X[0], WATCH_Y)]),
]


BOM = [   # for PCBWay's assembly form, or your own shopping list
    ("U1", "1", "XM125", "LGA-28 18.6x15mm", "XM125", "Acconeer", "front side; the radar module"),
    ("U2", "1", "1.8V 600mA LDO", "TSOT-23-5", "RT9080-18GJ5", "Richtek", "back; LCSC C426476; pin 4 not connected"),
    ("C1", "1", "10uF 10V X5R", "0603", "any", "", "back; 3.3 V"),
    ("C2", "1", "22uF 6.3V X5R", "0603", "any", "", "back; 1.8 V"),
    ("C3", "1", "100nF 16V X7R", "0603", "any", "", "back; reset"),
    ("R1", "1", "100k 1%", "0603", "any", "", "back; keeps WAKE_UP low while the watch sleeps"),
    ("R2", "1", "10k 1%", "0603", "any", "", "back; keeps BOOT0 low so the program starts"),
    ("J1,J2", "0", "wire pads", "", "", "", "no part: solder wires here"),
]


def mm(v):
    return pcbnew.FromMM(float(v))


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def flip_to_back(fp):
    try:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)      # KiCad 9/10
    except (AttributeError, TypeError):
        fp.Flip(fp.GetPosition(), False)                                 # KiCad 7/8


def add_pad(fp, num, x, y, w, h, layer_back, net=None):
    pad = pcbnew.PAD(fp)
    pad.SetNumber(str(num))
    pad.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
    pad.SetRoundRectRadiusRatio(0.2)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    pad.SetSize(pcbnew.VECTOR2I(mm(w), mm(h)))
    pad.SetPosition(pt(x, y))
    if layer_back:
        ls = pcbnew.LSET(); ls.AddLayer(pcbnew.B_Cu); ls.AddLayer(pcbnew.B_Mask)
    else:
        ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.F_Paste)
    pad.SetLayerSet(ls)
    fp.Add(pad)
    pad.SetPosition(pt(x, y))
    if hasattr(pad, "SetPos0"):                      # KiCad 7 keeps a position relative to the footprint too
        fpos = fp.GetPosition()
        pad.SetPos0(pcbnew.VECTOR2I(mm(OX + x) - fpos.x, mm(OY + y) - fpos.y))
    if net is not None:
        pad.SetNet(net)
    return pad


def line(board_or_fp, a, b, layer, width=0.12):
    if isinstance(board_or_fp, pcbnew.FOOTPRINT) and hasattr(pcbnew, "FP_SHAPE"):
        s = pcbnew.FP_SHAPE(board_or_fp)              # KiCad 7
    else:
        s = pcbnew.PCB_SHAPE(board_or_fp)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(*a)); s.SetEnd(pt(*b))
    s.SetLayer(layer); s.SetWidth(mm(width))
    board_or_fp.Add(s)


def text(board, s, x, y, layer, size=0.8, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(pt(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(0.12))
    t.SetMirrored(mirror)
    board.Add(t)


def build():
    board = pcbnew.BOARD()
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    try:
        nc = ds.m_NetSettings.GetDefaultNetclass()        # KiCad 8+
    except AttributeError:
        nc = ds.m_NetSettings.m_DefaultNetClass           # KiCad 7
    nc.SetClearance(mm(0.15))       # PCBWay's standard 6 mil
    nc.SetTrackWidth(mm(0.2))
    nc.SetViaDiameter(mm(0.6))
    nc.SetViaDrill(mm(0.3))
    ds.m_CopperEdgeClearance = mm(0.3)

    names = sorted({n for n in list(XM_NETS.values()) + FLASH + WATCH} |
                   {n for p in PARTS.values() for n in p[2].values() if n})
    nets = {}
    for n in names:
        nets[n] = pcbnew.NETINFO_ITEM(board, n)
        board.Add(nets[n])

    # The XM125, front side.
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference("U1"); fp.SetValue("XM125")
    fp.SetFPID(pcbnew.LIB_ID("watch_v1_radar", "Acconeer_XM125_HandSolder"))
    fp.SetPosition(pt(CX, CY))
    fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    board.Add(fp)
    for n in range(1, 29):
        if n <= 14:
            x, y = CX - XM_ROW, CY - 8.255 + (n - 1) * 1.27
        else:
            x, y = CX + XM_ROW, CY + 8.255 - (n - 15) * 1.27
        net = XM_NETS.get(n)
        add_pad(fp, n, x, y, 2.4, 0.95, False, nets[net] if net else None)
    bx, by = 7.6454, 9.2964
    for a, b in (((-bx, -by), (bx, -by)), ((bx, -by), (bx, by)), ((bx, by), (-bx, by)), ((-bx, by), (-bx, -by))):
        line(fp, (CX + a[0], CY + a[1]), (CX + b[0], CY + b[1]), pcbnew.F_Fab, 0.1)
    # the A121 radar chip: 7.8 mm from the pin-1 end, centred across (Acconeer datasheet, figure 6.1)
    for a, b in (((-2.75, -4.1), (2.75, -4.1)), ((2.75, -4.1), (2.75, 1.1)), ((2.75, 1.1), (-2.75, 1.1)), ((-2.75, 1.1), (-2.75, -4.1))):
        line(fp, (CX + a[0], CY + a[1]), (CX + b[0], CY + b[1]), pcbnew.F_Fab, 0.1)
    line(fp, (CX - bx - 0.4, CY - 8.255 - 0.9), (CX - bx + 1.0, CY - 8.255 - 0.9), pcbnew.F_SilkS, 0.15)  # pin 1 mark
    lib_dir = os.path.join(HERE, "watch_v1_radar.pretty")
    os.makedirs(lib_dir, exist_ok=True)
    try:
        pcbnew.FootprintSave(lib_dir, fp)
    except Exception as e:                            # the board file holds the footprint anyway
        print("note: footprint library not written:", e)

    # Back-side parts.
    for ref, (fpid, value, pins, x, y, rot) in PARTS.items():
        lib, name = fpid.split(":")
        part = pcbnew.FootprintLoad(os.path.join(FP_DIR, lib + ".pretty"), name)
        if part is None:
            raise SystemExit(f"footprint not found: {fpid}")
        part.SetFPID(pcbnew.LIB_ID(lib, name))
        part.SetReference(ref); part.SetValue(value)
        part.Reference().SetVisible(False); part.Value().SetVisible(False)
        board.Add(part)
        flip_to_back(part)
        part.SetOrientationDegrees(rot)
        part.SetPosition(pt(x, y))
        for pad in part.Pads():
            n = pins.get(pad.GetNumber())
            if n:
                pad.SetNet(nets[n])

    # Two rows of wire pads on the back.
    for ref, ylev, row, lbl in (("J2", FLASH_Y, FLASH, FLASH_LBL), ("J1", WATCH_Y, WATCH, WATCH_LBL)):
        jfp = pcbnew.FOOTPRINT(board)
        jfp.SetReference(ref); jfp.SetValue("wire pads")
        jfp.SetFPID(pcbnew.LIB_ID("watch_v1_radar", "WirePads_1x06_P2.5mm"))
        jfp.SetPosition(pt(CX, ylev))
        jfp.Reference().SetVisible(False); jfp.Value().SetVisible(False)
        board.Add(jfp)
        for i, (x, net) in enumerate(zip(ROW_X, row)):
            add_pad(jfp, i + 1, x, ylev, 1.5, 1.7, True, nets[net])
        jfp.SetLayer(pcbnew.B_Cu)
        for x, s in zip(ROW_X, lbl):
            text(board, s, x, ylev + (1.65 if ref == "J2" else -1.65), pcbnew.B_SilkS, 0.8, True)

    for net, layer, width, points in TRACKS:
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pt(x1, y1)); t.SetEnd(pt(x2, y2))
            t.SetWidth(mm(width))
            t.SetLayer(pcbnew.F_Cu if layer == "F" else pcbnew.B_Cu)
            t.SetNet(nets[net])
            board.Add(t)
    for net, x, y in VIAS:
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(pt(x, y))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        try:
            v.SetWidth(pcbnew.F_Cu, mm(0.6))
        except TypeError:
            v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(nets[net])
        board.Add(v)

    # Outline.
    for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
        line(board, a, b, pcbnew.Edge_Cuts, 0.1)

    # Ground pour on both sides.
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(nets["GND"])
        z.SetLocalClearance(mm(0.25))
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)     # solid: the module's pads are too close together for thermal spokes
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
            ol.Append(mm(OX + x), mm(OY + y))
        board.Add(z)

    text(board, "RADAR " + REV, CX, 4.6, pcbnew.B_SilkS, 0.8, True)
    text(board, "watch_v1  PCBWay", CX, 17.4, pcbnew.B_SilkS, 0.8, True)
    text(board, "WATCH J4", CX, 16.2, pcbnew.B_SilkS, 0.8, True)
    return board


def route(board, path):
    dsn, ses = path[:-10] + ".dsn", path[:-10] + ".ses"
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        raise SystemExit("could not export the board for Freerouting")
    java = shutil.which("java")
    if not java or not os.path.exists(JAR):
        raise SystemExit("needs Java and FREEROUTING_JAR to route")
    cmd = [java, "-Xmx1g", "-Djava.awt.headless=true", "-jar", JAR, "-de", dsn, "-do", ses, "-mp", "30", "-mt", "1"]
    subprocess.run(cmd, check=True, capture_output=True, timeout=900)
    if not pcbnew.ImportSpecctraSES(board, ses):
        raise SystemExit("could not read Freerouting's result")
    for f in (dsn, ses):
        os.remove(f)


def fill(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def drc(board, path):
    report = os.path.join(FAB_DIR, "radar_board_drc.rpt")
    os.makedirs(FAB_DIR, exist_ok=True)
    pcbnew.WriteDRCReport(board, report, pcbnew.EDA_UNITS_MILLIMETRES, True)
    text_ = open(report, encoding="utf-8").read()
    probs = [l for l in text_.splitlines() if l.startswith("[") and not l.startswith(("[silk", "[lib_footprint", "[text"))]
    unconnected = [l for l in text_.splitlines() if "unconnected" in l.lower() and l.startswith("**")]
    print(f"design-rule check: {len(probs)} problem(s)")
    for p in probs[:15]:
        print("   ", p)
    for u in unconnected:
        print("   ", u)
    return not probs


def fab(path):
    out = os.path.join(FAB_DIR, "gerbers")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    layers = "F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts"
    subprocess.run([CLI, "pcb", "export", "gerbers", path, "-o", out + os.sep, "--layers", layers,
                    "--subtract-soldermask"], check=True, capture_output=True)
    subprocess.run([CLI, "pcb", "export", "drill", path, "-o", out + os.sep, "--format", "excellon"],
                   check=True, capture_output=True)
    with zipfile.ZipFile(os.path.join(FAB_DIR, "radar_board_gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(os.listdir(out)):
            z.write(os.path.join(out, name), name)
    subprocess.run([CLI, "pcb", "export", "pos", path, "-o", os.path.join(FAB_DIR, "radar_board_cpl.csv"),
                    "--format", "csv", "--units", "mm", "--side", "both"], check=True, capture_output=True)
    with open(os.path.join(FAB_DIR, "radar_board_bom.csv"), "w", encoding="utf-8") as f:
        f.write("Designator,Quantity,Value,Package,Manufacturer Part Number,Manufacturer,Notes\n")
        for row in BOM:
            f.write(",".join(row) + "\n")
    print("ready to upload: fab/radar_board_gerbers.zip (+ radar_board_bom.csv, radar_board_cpl.csv)")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "radar_board.kicad_pcb")
    pcbnew.SaveBoard(path, build())
    board = pcbnew.LoadBoard(path)                   # filling zones on a freshly built board crashes KiCad 7
    board.BuildConnectivity()
    fill(board)
    pcbnew.SaveBoard(path, board)
    print("saved kicad/radar_board.kicad_pcb")
    clean = drc(board, path)
    if "--fab" in sys.argv and clean:
        fab(path)
    if not clean:
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main(); code = 0
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 1
        if not isinstance(e.code, int):
            print(e)
    sys.stdout.flush()
    os._exit(code)

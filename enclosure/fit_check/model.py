"""Watch V1 fit check: the case from enclosure.scad plus every part, as solids, then clash and gap checks.
All sizes in mm. Board r7. PCB coordinates: x right, y down from the board's top-left corner (as gen_pcb.py)."""
import json, math, sys, itertools
import numpy as np, trimesh
import manifold3d as mf
M = mf.Manifold
WALL, GAP, FLOOR, BELOW, PCB_T, ABOVE, LID_T = 2.0, 0.5, 1.6, 10.0, 1.6, 10.5, 1.6
Z_PCB = FLOOR + BELOW          # PCB underside
Z_TOP = Z_PCB + PCB_T          # PCB top
Z_WALL = Z_TOP + ABOVE         # lid underside
V = dict(a.split("=") for a in sys.argv[1:])   # variants: dip=, res=, smt=, ...
DIP_H = float(V.get("dip", 4.0)); RES_H = float(V.get("res", 8.5)); SM_PCB = float(V.get("smt", 1.0))
CELL = [float(v) for v in V.get("cell", "25,12,5").split(",")]
def mx(x): return WALL + GAP + x
def my(y): return WALL + GAP + 44 - y
def box(x0, y0, x1, y1, z0, z1):
    return M.cube([x1 - x0, y1 - y0, z1 - z0]).translate([mx(x0), my(y1), z0])
def cyl(cx, cy, d, z0, z1, n=48):
    return M.cylinder(z1 - z0, d / 2, d / 2, n).translate([mx(cx), my(cy), z0])
def top(z0, z1): return (Z_TOP + z0, Z_TOP + z1)            # heights above the PCB top
def bot(d0, d1): return (Z_PCB - d1, Z_PCB - d0)            # depths below the PCB underside
def floor(z0, z1): return (FLOOR + z0, FLOOR + z1)          # heights above the floor's top
def load(path):
    t = trimesh.load(path)
    return M(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))

P = {p["ref"]: p for p in json.load(open("parts.json"))}
def pads(ref): return [(x, y) for n, x, y, d in P[ref]["pads"] if d]
def fab(ref): return P[ref]["bbox"]["fab"]

solids = {}     # name -> (manifold, group)
def add(name, solid, group): solids[name] = (solid, group)

# ---- case (rendered from enclosure.scad in place)
add("case base", load("base.stl"), "case")
add("case lid", load("lid_asm.stl"), "case")
add("battery cover", load("cover_asm.stl"), "case")
add("LED dome", load("dome_asm.stl"), "case")
add("LED spacer", load("spacer_asm.stl"), "part")

# ---- PCB with its four holes
pcb = box(0, 0, 58, 44, Z_PCB, Z_TOP)
for hx, hy in [(3, 3), (55, 3), (3, 41), (55, 41)]:
    pcb = pcb - cyl(hx, hy, 2.2, Z_PCB - 1, Z_TOP + 1)
add("PCB", pcb, "pcb")

# ---- front (display side) parts, board r7
SM = (15.11, 2.39, 42.89, 41.61)                                   # screen module PCB outline (gen_pcb.py SCREEN)
STAND_H = float(V.get("stand", 4.5))
add("screen stand", load("stand_asm.stl"), "part")
add("screen module PCB", box(*SM, *top(STAND_H, STAND_H + 1.6)), "part")
# glass + backlight: 1.3" IPS panel, about 26 x 29.5 x 1.6 mm, centred on the module's lit area (estimate)
add("screen glass", box(29 - 13.0, 24.6 - 15.0, 29 + 13.0, 24.6 + 14.5, *top(STAND_H + 1.6, STAND_H + 3.3)), "part")
x0, y0, x1, y1 = fab("J5"); add("J5 screen header", box(x0, y0, x1, y1, *top(0, 2.5)), "part")
for sw in ("SW1", "SW2"):
    x0, y0, x1, y1 = fab(sw); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    add(f"{sw} button", box(x0, y0, x1, y1, *top(0, 3.5)).__add__(cyl(cx, cy, 3.5, *top(3.5, 13.0))), "part")
lx, ly = 50.4, 10.5                                                # WS2812D-F5 under the dome, top right
add("D3 RGB LED", cyl(lx, ly, 5.8, *top(3.0, 4.0)) + cyl(lx, ly, 5.0, *top(4.0, 11.6 - 2.5)) +
    M.sphere(2.5, 48).translate([mx(lx), my(ly), Z_TOP + 11.6 - 2.5]), "part")
x0, y0, x1, y1 = fab("R21"); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
add("R21 light sensor", box(cx - 2.55, cy - 2.15, cx + 2.55, cy + 2.15, *top(6.0, 8.0)) +
    cyl(cx - 1.7, cy, 0.5, *top(0, 6.0)) + cyl(cx + 1.7, cy, 0.5, *top(0, 6.0)), "part")
for r in [k for k in P if k.startswith("R") and k != "R21"]:
    (ax, ay), (bx, by) = pads(r)[:2]          # lying flat: 2.5 mm body between the bends, legs down into the holes
    if abs(ax - bx) < 0.1:
        s = box(ax - 1.25, min(ay, by) + 0.9, ax + 1.25, max(ay, by) - 0.9, *top(0, 2.5))
    else:
        s = box(min(ax, bx) + 0.9, ay - 1.25, max(ax, bx) - 0.9, ay + 1.25, *top(0, 2.5))
    add(f"{r} resistor", s, "part")
for c in ("C1", "C2", "C3", "C4", "C5"):
    (ax, ay), (bx, by) = pads(c)[:2]; cx, cy = (ax + bx) / 2, (ay + by) / 2
    hx, hy = (2.6, 1.3) if abs(ay - by) < 0.1 else (1.3, 2.6)     # 5 mm disc, 2.6 mm thick, standing on its legs
    add(f"{c} capacitor", box(cx - hx, cy - hy, cx + hx, cy + hy, *top(1.5, 7.5)), "part")
(ax, ay), (bx, by) = pads("D1")[:2]
add("D1 diode", cyl(ax, ay, 2.7, *top(0.5, 5.7)) + box(min(ax, bx) - .4, min(ay, by) - .4, max(ax, bx) + .4, max(ay, by) + .4, *top(7.0, 8.0)) + cyl(bx, by, 0.8, *top(0, 8.0)), "part")
(ax, ay), (bx, by) = pads("D2")[:2]
add("D2 diode", cyl(ax, ay, 1.9, *top(0.5, 4.5)) + box(min(ax, bx) - .3, min(ay, by) - .3, max(ax, bx) + .3, max(ay, by) + .3, *top(5.8, 6.5)) + cyl(bx, by, 0.6, *top(0, 6.5)), "part")
for q in ("Q1", "Q2", "Q3", "Q4", "Q5"):
    ps = pads(q); f = fab(q)
    if abs(ps[0][1] - ps[2][1]) < 0.1:          # pads in a row along x: flat face is the fab line at y = f[3]
        cx = sum(p[0] for p in ps) / 3; fy = f[3]; sgn = 1 if ps[0][1] < fy else -1
    else:                                       # pads in a column along y: flat face at x = f[0]
        cy = sum(p[1] for p in ps) / 3; fx = f[0]; sgn = 1 if ps[0][0] < fx else -1
        cut = box(fx - 3.8, cy - 3, fx, cy + 3, *top(2.5, 7.3)) if sgn > 0 else box(fx, cy - 3, fx + 3.8, cy + 3, *top(2.5, 7.3))
        body = cyl(fx, cy, 4.8, *top(2.5, 7.3)) ^ cut
    if abs(ps[0][1] - ps[2][1]) < 0.1:          # (row case) half a 4.8 mm disc on the pad side of the flat face
        cut = box(cx - 3, fy - 3.8, cx + 3, fy, *top(2.5, 7.3)) if sgn > 0 else box(cx - 3, fy, cx + 3, fy + 3.8, *top(2.5, 7.3))
        body = cyl(cx, fy, 4.8, *top(2.5, 7.3)) ^ cut
    add(f"{q} transistor", body, "part")
# J4: 2x3 right-angle socket lying flat, opening to the left wall; its legs bend down at x 9.8 and 12.3
add("J4 accessory socket", box(-0.3, 25.64, 8.31, 33.36, *top(0, 5.1)) + box(8.31, 26.2, 12.9, 32.8, *top(0, 4.4)), "part")

# trimmed legs under the board: every hole of a front part sticks out ~1.5 mm with its solder joint
stubs = None
for ref, p in P.items():
    if p["side"] != "top" or ref.startswith("H"): continue
    for n, x, y, d in p["pads"]:
        if d:
            s = cyl(x, y, 1.6, *bot(0, 1.5), 16)
            stubs = s if stubs is None else stubs + s
add("trimmed legs (under)", stubs, "part")

# ---- back parts
x0, y0, x1, y1 = fab("U1")
rows = sorted(set(round(y, 2) for x, y in pads("U1")))
hdr = None
for ry in rows:
    s = box(36.6, ry - 1.27, 56.9, ry + 1.27, *bot(0, 2.54)); hdr = s if hdr is None else hdr + s
add("U1 SuperMini headers", hdr, "part")
add("U1 SuperMini board", box(x0, y0, x1, y1, *bot(2.54, 2.54 + SM_PCB)), "part")
d = 2.54 + SM_PCB; ucy = (y0 + y1) / 2
add("U1 USB-C socket", box(x1 - 7.3 + 1.0, ucy - 4.47, x1 + 1.0, ucy + 4.47, *bot(d, d + 3.2)), "part")
add("U1 chips", box(x0 + 1.0, y0 + 1.5, x1 - 7.6, y1 - 1.5, *bot(d, d + 1.0)), "part")
for j in ("J1", "J2", "J3"):
    s = None
    for x, y in pads(j):
        c = cyl(x, y, 1.8, *bot(0, 1.5), 16); s = c if s is None else s + c
    add(f"{j} wire joints", s, "part")

# ---- parts wired on, lying on the floor
cy = 29.5
add("charger board", box(-0.5, cy - 8.75, 27.5, cy + 8.75, *floor(0, 1.2)), "part")
add("charger USB-C socket", box(-0.9, cy - 4.47, 6.6, cy + 4.47, *floor(1.2, 4.4)), "part")
add("charger chips", box(8, cy - 7.5, 23.5, cy + 7.5, *floor(1.2, 2.8)), "part")
add("charger wire joints", box(24.0, cy - 8.0, 27.5, cy + 8.0, *floor(1.2, 3.2)), "part")
L, W, H = CELL
BX, BY, BL, BW = 25.8, 4.4, 25.5, 12.6                              # inside of the battery bay (enclosure.scad)
bx0, by0 = BX + (BL - L) / 2, BY + (BW - W) / 2
add("battery (with foam)", box(bx0, by0, bx0 + L, by0 + W, *floor(0, H + 0.4)), "part")
add("DS3231 clock module", box(6.0, 1.0, 22.0, 15.0, *floor(0, 4.0)), "part")        # 16 x 14, socket removed
add("vibration motor", cyl(43.0, 29.0, 10.0, *floor(0, 3.0)), "part")             # under the SuperMini
add("battery plug", box(28.2, 20.0, 28.2 + 4.6, 20.0 + 13.0, *floor(0, 3.6)), "part")    # mated 1.25 mm 2-pin pair (enclosure.scad plug)

# ---- screws: M2 x 16 pan head, head seated in the counterbore
for hx, hy in [(3, 3), (55, 3), (3, 41), (55, 41)]:
    add(f"screw {hx},{hy}", cyl(hx, hy, 3.8, 2.5 - 1.6, 2.5) + cyl(hx, hy, 1.9, 2.5, 2.5 + 16), "screw")

if __name__ == "__main__":
    names = list(solids)
    clashes, tight = [], []
    allowed = {("PCB", "case base"), ("PCB", "case lid")}     # posts and bosses clamp the board
    for a, b in itertools.combinations(names, 2):
        sa, ga = solids[a]; sb, gb = solids[b]
        if ga == gb == "case": continue
        key = tuple(sorted((a, b)))
        if a.startswith("screw") or b.startswith("screw"):
            if {ga, gb} & {"part"}: pass
            else: continue                                     # screws go through PCB and case on purpose
        if key in allowed or (a == "PCB" and b.startswith(("trimmed", "U", "J", "D", "SW", "R", "C", "Q", "LED spacer", "screen stand"))) \
                or (b == "PCB" and a.startswith(("trimmed", "U", "J", "D", "SW", "R", "C", "Q", "LED spacer", "screen stand"))):
            continue
        if {a, b} == {"LED spacer", "D3 RGB LED"}: continue
        if {a, b} in ({"screen module PCB", "screen glass"}, {"screen module PCB", "screen stand"}): continue
        if {a, b} <= {"charger board", "charger USB-C socket", "charger chips", "charger wire joints"}: continue
        if a.startswith("U1") and b.startswith("U1"): continue
        if {a, b} == {"LED dome", "case lid"}: continue
        inter = (sa ^ sb).volume()
        if inter > 1e-3:
            clashes.append((round(inter, 3), a, b)); continue
        g = sa.min_gap(sb, 1.0)
        if g < 0.3: tight.append((round(g, 2), a, b))
    print(f"variant: {V}")
    print("CLASHES (parts overlap):"); [print("  ", c) for c in sorted(clashes, reverse=True)]
    print("TIGHT (< 0.3 mm apart):"); [print("  ", t) for t in sorted(tight)]

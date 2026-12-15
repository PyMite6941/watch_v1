"""Watch V1 fit check: the case from enclosure.scad plus every part, as solids, then clash and gap checks.
All sizes in mm. PCB coordinates: x right, y down from the board's top-left corner (as gen_pcb.py)."""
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

# ---- front (display side) parts
x0, y0, x1, y1 = fab("DS1"); add("DS1 display", box(x0, y0, x1, y1, *top(2.0, 10.0)), "part")   # 50.3 x 19 x 8, on a 2 mm spacer
for sw in ("SW1", "SW2"):
    x0, y0, x1, y1 = fab(sw); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    add(f"{sw} button", box(x0, y0, x1, y1, *top(0, 3.5)).__add__(cyl(cx, cy, 3.5, *top(3.5, 13.0))), "part")
add("D3 RGB LED", cyl(29, 29.5, 5.8, *top(3.0, 4.0)) + cyl(29, 29.5, 5.0, *top(4.0, 11.6 - 2.5)) +
    M.sphere(2.5, 48).translate([mx(29), my(29.5), Z_TOP + 11.6 - 2.5]), "part")
x0, y0, x1, y1 = fab("R21"); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
add("R21 light sensor", box(cx - 2.55, cy - 2.15, cx + 2.55, cy + 2.15, *top(6.0, 8.0)) +
    cyl(cx - 1.7, cy, 0.5, *top(0, 6.0)) + cyl(cx + 1.7, cy, 0.5, *top(0, 6.0)), "part")
for r in [k for k in P if k.startswith("R") and k != "R21"]:
    (ax, ay), (bx, by) = pads(r)[:2]          # pad 1 under the body, pad 2 the folded leg
    s = cyl(ax, ay, 2.5, *top(0.3, 6.6)) + cyl(bx, by, 0.6, *top(0, RES_H - 0.3))
    s = s + box(min(ax, bx) - 0.3, min(ay, by) - 0.3, max(ax, bx) + 0.3, max(ay, by) + 0.3, *top(RES_H - 0.9, RES_H))
    add(f"{r} resistor", s, "part")
for c in ("C1", "C2", "C3", "C4"):
    x0, y0, x1, y1 = fab(c); add(f"{c} capacitor", box(x0, y0, x1, y1, *top(1.5, 5.5)), "part")
(ax, ay), (bx, by) = pads("D1")[:2]
add("D1 diode", cyl(ax, ay, 2.7, *top(0.5, 5.7)) + box(ax - .4, ay - .4, bx + .4, by + .4, *top(7.0, 8.0)) + cyl(bx, by, 0.8, *top(0, 8.0)), "part")
(ax, ay), (bx, by) = pads("D2")[:2]
add("D2 diode", cyl(ax, ay, 1.9, *top(0.5, 4.5)) + box(ax - .3, ay - .3, bx + .3, by + .3, *top(5.8, 6.5)) + cyl(bx, by, 0.6, *top(0, 6.5)), "part")
for q in ("Q1", "Q2", "Q3", "Q4", "Q5"):
    ps = pads(q); cx = sum(p[0] for p in ps) / 3; fy = fab(q)[3]   # flat face line
    body = cyl(cx, fy, 4.8, *top(2.5, 7.3)) ^ box(cx - 3, fy - 3.8, cx + 3, fy, *top(2.5, 7.3))
    add(f"{q} transistor", body, "part")
x0, y0, x1, y1 = fab("J4"); add("J4 accessory socket", box(x0, y0, x1, y1, *top(0, 8.5)), "part")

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
for u in ("U2", "U3"):
    x0, y0, x1, y1 = fab(u); add(f"{u} chip", box(x0 + .5, y0, x1 - .5, y1, *bot(0.5, DIP_H)), "part")
x0, y0, x1, y1 = fab("U1")
rows = sorted(set(round(y, 2) for x, y in pads("U1")))
hdr = None
for ry in rows:
    s = box(36.6, ry - 1.27, 56.9, ry + 1.27, *bot(0, 2.54)); hdr = s if hdr is None else hdr + s
add("U1 SuperMini headers", hdr, "part")
add("U1 SuperMini board", box(x0, y0, x1, y1, *bot(2.54, 2.54 + SM_PCB)), "part")
d = 2.54 + SM_PCB
add("U1 USB-C socket", box(x1 - 7.3 + 1.0, 15.62 - 4.47, x1 + 1.0, 15.62 + 4.47, *bot(d, d + 3.2)), "part")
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
add("battery (with foam)", box(54.0 - L, 32.1 - W / 2, 54.0, 32.1 + W / 2, *floor(0, H + 0.4)), "part")
add("DS3231 clock module", box(19.0, 0.5, 35.0, 14.5, *floor(0, 4.0)), "part")      # 16 x 14, socket removed, battery up
add("vibration motor", cyl(10.0, 13.0, 10.0, *floor(0, 3.0)), "part")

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
        if key in allowed or (a == "PCB" and b.startswith(("trimmed", "U", "J", "D", "SW", "R", "C", "Q", "LED spacer"))) \
                or (b == "PCB" and a.startswith(("trimmed", "U", "J", "D", "SW", "R", "C", "Q", "LED spacer"))):
            continue
        if {a, b} == {"LED spacer", "D3 RGB LED"}: continue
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

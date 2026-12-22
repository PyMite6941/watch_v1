"""Exports the fit-check model for the 3D space viewer (enclosure/viewer/index.html).

Writes enclosure/viewer/model/:
  <part>.stl     every solid of the fit check, in place (mm, z up, case origin at the base's corner)
  free_space.stl the air left inside the case once every part is in
  model.json     the parts list, the clearance between every pair of parts that come within 3 mm,
                 and the free-space volumes
Run it from fit_check/build after run.sh has built the case (run.sh does this for you)."""
import json, os, re, sys, itertools, datetime
import numpy as np, trimesh, manifold3d as mf
import model
M = mf.Manifold
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "viewer", "model")
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.endswith((".stl", ".json")): os.remove(os.path.join(OUT, f))

def slug(s): return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
def save(solid, path):
    m = solid.to_mesh()
    trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts).export(path)
def colour(name, group):
    from render import colour as c
    r, g, b, a = c(name, group)
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255)), a

S = model.solids
parts = []
for name, (s, g) in S.items():
    if s.is_empty(): continue
    f = slug(name) + ".stl"; save(s, os.path.join(OUT, f))
    col, alpha = colour(name, g)
    bb = [round(v, 2) for v in s.bounding_box()]
    side = "case" if g == "case" else ("above the board" if bb[2] >= model.Z_TOP - 0.01 else
                                       "below the board" if bb[5] <= model.Z_PCB + 0.01 else "through the board")
    parts.append(dict(name=name, file=f, group=g, color=col, opacity=alpha, volume_mm3=round(s.volume(), 1), bbox=bb, where=side))

# ---- clearances: every pair that comes within 3 mm (the case's own pieces are left out)
CHARGER = {"charger board", "charger USB-C socket", "charger chips", "charger wire joints"}
def by_design(a, b):
    """Pairs that touch on purpose: parts standing on the board, the case clamping it, screws through it."""
    ga, gb = S[a][1], S[b][1]
    if "PCB" in (a, b) and ({ga, gb} & {"part", "case", "screw"}): return True
    if a.startswith("screw") or b.startswith("screw"): return "part" not in (ga, gb)
    if {a, b} in ({"LED spacer", "D3 RGB LED"}, {"LED dome", "case lid"}): return True
    if {a, b} <= CHARGER or (a.startswith("U1") and b.startswith("U1")): return True
    for x, y in ((a, b), (b, a)):                       # parts lying on the floor of the base
        if x == "case base" and S[y][0].bounding_box()[2] <= model.FLOOR + 0.01: return True
    return False
def close(a, b, d):
    A, B = a.bounding_box(), b.bounding_box()
    return all(A[i] - d <= B[i + 3] and B[i] - d <= A[i + 3] for i in range(3))
pairs = []
names = [p["name"] for p in parts]
for a, b in itertools.combinations(names, 2):
    sa, ga = S[a]; sb, gb = S[b]
    if ga == gb == "case" or not close(sa, sb, 3.0): continue
    inter = (sa ^ sb).volume()
    if inter > 1e-3:
        pairs.append(dict(a=a, b=b, gap=0.0, overlap_mm3=round(inter, 3), by_design=by_design(a, b))); continue
    g = sa.min_gap(sb, 3.0)
    if g < 3.0: pairs.append(dict(a=a, b=b, gap=round(g, 2), by_design=by_design(a, b)))

# ---- free space: the inside of the case minus everything in it
W, G, FL = model.WALL, model.GAP, model.FLOOR
inner = M.cube([58 + 2 * G, 44 + 2 * G, model.Z_WALL - FL]).translate([W, W, FL])
taken = None
for name, (s, g) in S.items():
    if s.is_empty(): continue
    taken = s if taken is None else taken + s
air = inner - taken
save(air, os.path.join(OUT, "free_space.stl"))
below = air ^ M.cube([200, 200, model.Z_PCB]).translate([-50, -50, 0])
above = air ^ M.cube([200, 200, 50]).translate([-50, -50, model.Z_TOP])

data = dict(
    made=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    units="mm", note="z = 0 is the bottom of the case. Board coordinates: x = model x - %.1f, y = %.1f - model y" % (W + G, W + G + 44),
    heights=dict(floor_top=FL, pcb_underside=model.Z_PCB, pcb_top=model.Z_TOP, lid_underside=model.Z_WALL),
    free_space=dict(inside_mm3=round(inner.volume(), 0), air_mm3=round(air.volume(), 0),
                    air_below_board_mm3=round(below.volume(), 0), air_above_board_mm3=round(above.volume(), 0)),
    parts=parts, pairs=sorted(pairs, key=lambda p: p["gap"]))
json.dump(data, open(os.path.join(OUT, "model.json"), "w"), indent=1)
print(f"viewer model: {len(parts)} parts, {len(pairs)} close pairs, air {data['free_space']['air_mm3']:.0f} mm3 -> {os.path.abspath(OUT)}")

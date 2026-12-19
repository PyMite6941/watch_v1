"""Snap dome check: the party-mode dome snaps on from outside and pulls off.
Checks it sits on the lid with no overlap, that its hooks catch under the skirts, how far it can move,
and draws it cut in half through the LED. Run after model.py has built the parts (run.sh does)."""
import os, subprocess
import numpy as np, trimesh, manifold3d as mf
import model
M = mf.Manifold
lid, dome = model.solids["case lid"][0], model.solids["LED dome"][0]
def moved(s, v): return s.translate(v)
def vol(a, b): return (a ^ b).volume()
print("dome and lid overlap, as fitted (mm3):", round(vol(lid, dome), 4))
# how far it can move before it meets the lid
def free(axis, sign):
    v = np.zeros(3)
    for step in np.arange(0.01, 1.0, 0.01):
        v[axis] = sign * step
        if vol(lid, moved(dome, list(v))) > 1e-3: return round(step - 0.01, 2)
    return None
names = {(2, 1): "lift (hooks catch)", (2, -1): "press down (foot on lid)", (0, 1): "slide right", (0, -1): "slide left",
         (1, 1): "slide back", (1, -1): "slide front"}
for (ax, sg), label in names.items():
    print(f"  free play, {label}: {free(ax, sg)} mm")
# the hooks: how far they reach under the skirts (overlap if the fingers did not bend, pushed straight down past the hole)
# picture: cut through the LED, looking from the front
cut_y = model.my(10.5)
half = M.cube([200, 200, 200]).translate([-50, cut_y, -50])
x0, x1 = model.mx(40.0), model.mx(60.0)
win = M.cube([x1 - x0, 200, 60]).translate([x0, -50, 0])
OUT = "render"; os.makedirs(OUT, exist_ok=True)
lines = []
COL = {"case lid": [0.55, 0.75, 0.95, 0.55], "LED dome": [1.0, 0.95, 0.6, 0.9], "case base": [0.55, 0.75, 0.95, 0.35]}
for i, (n, (s, g)) in enumerate(model.solids.items()):
    s2 = s ^ half ^ win
    if s2.is_empty(): continue
    m = s2.to_mesh(); f = f"{OUT}/snap_{i}.stl"
    trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts).export(f)
    col = COL.get(n, [0.9, 0.2, 0.2, 1] if n.startswith("D3") else [0.3, 0.3, 0.35, 1] if g != "pcb" else [0.1, 0.5, 0.2, 1])
    lines.append(f'color([{col[0]},{col[1]},{col[2]}],{col[3]}) import("{os.path.abspath(f)}");')
open(f"{OUT}/snap_cut.scad", "w").write("\n".join(lines))
subprocess.run(["xvfb-run", "-a", "openscad", "-q", "--preview", "--viewall", "--autocenter", "--imgsize=1200,900",
                "--colorscheme=Tomorrow", "--camera=0,0,0,90,0,0,0", "-o", f"{OUT}/snap_cut.png", f"{OUT}/snap_cut.scad"], check=True)
for f in os.listdir(OUT):
    if f.startswith("snap_") and f.endswith(".stl"): os.remove(f"{OUT}/{f}")
print("== picture:", os.path.abspath(f"{OUT}/snap_cut.png"))

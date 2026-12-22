"""Pictures of the fit check: the whole watch cut in half, the inside from above, and the screw hole before and after."""
import subprocess, os
import numpy as np, trimesh, manifold3d as mf
import model
M = mf.Manifold
OUT = "render"; os.makedirs(OUT, exist_ok=True)
COL = {"case base": [0.55, 0.75, 0.95, 0.35], "case lid": [0.55, 0.75, 0.95, 0.35], "LED dome": [0.9, 0.9, 1.0, 0.6], "battery cover": [0.95, 0.95, 1.0, 0.55]}
def colour(name, group):
    if name in COL: return COL[name]
    if group == "pcb": return [0.1, 0.5, 0.2, 1]
    if group == "screw": return [0.75, 0.75, 0.78, 1]
    if name.startswith("battery"): return [0.95, 0.55, 0.1, 1]
    if name.startswith("charger"): return [0.15, 0.3, 0.8, 1]
    if name.startswith("screen glass"): return [0.05, 0.05, 0.08, 1]
    if name.startswith("screen module"): return [0.1, 0.2, 0.55, 1]
    if name.startswith("screen stand"): return [0.95, 0.95, 1.0, 0.7]
    if name.startswith("DS3231"): return [0.6, 0.1, 0.5, 1]
    if name.startswith("vibration"): return [0.85, 0.8, 0.2, 1]
    if name.startswith("U1"): return [0.2, 0.2, 0.25, 1]
    if name.startswith("R") and "resistor" in name: return [0.8, 0.7, 0.5, 1]
    return [0.3, 0.3, 0.35, 1]
def save(solid, path):
    m = solid.to_mesh(); trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts).export(path)

def scene(tag, keep, camera, size="1400,1000"):
    """keep(name, group, solid) -> solid to draw, or None"""
    lines = []
    for i, (name, (s, g)) in enumerate(model.solids.items()):
        s2 = keep(name, g, s)
        if s2 is None or s2.is_empty(): continue
        f = f"{OUT}/{tag}_{i}.stl"; save(s2, f)
        c = colour(name, g)
        lines.append(f'color([{c[0]},{c[1]},{c[2]}],{c[3]}) import("{os.path.abspath(f)}");')
    scad = f"{OUT}/{tag}.scad"; open(scad, "w").write("\n".join(lines))
    subprocess.run(["xvfb-run", "-a", "openscad", "-q", "--preview", "--viewall", "--autocenter", "--imgsize=" + size,
                    "--colorscheme=Tomorrow", "--camera=" + camera, "-o", f"{OUT}/{tag}.png", scad], check=True)
    for f in os.listdir(OUT):
        if f.startswith(tag + "_"): os.remove(f"{OUT}/{f}")

BIG = 200
def halfspace_y(y_model, keep_back=True):      # keep everything behind a cut at model y
    return M.cube([BIG, BIG, BIG]).translate([-50, y_model, -50]) if keep_back else M.cube([BIG, BIG, BIG]).translate([-50, y_model - BIG, -50])

# 1. the whole watch cut through the battery and the charger (PCB y = 32), looking at the cut face
cut = halfspace_y(model.my(32.1))
scene("cutaway", lambda n, g, s: s ^ cut, "0,0,0,80,0,0,0")   # camera: move x,y,z, turn x,y,z, distance (0 = fit)
# 2. the inside from above, lid off

# 3. same, from an angle
scene("inside_angle", lambda n, g, s: None if n in ("case lid", "LED dome") else s, "0,0,0,55,0,25,0")

# 4. the floor level: the case base and what lies on its floor, board and everything above it left out
FLOOR_PARTS = ("case base", "charger", "battery", "DS3231", "vibration", "screw")
scene("floor_layout", lambda n, g, s: s if n.startswith(FLOOR_PARTS) else None, "0,0,0,40,0,20,0")

# 5. the base from underneath: the four screw holes must show as holes, not as a flat floor
save(model.solids["case base"][0], f"{OUT}/bottom_base.stl")
open(f"{OUT}/bottom.scad", "w").write(f'color([0.45,0.65,0.9]) import("{os.path.abspath(OUT)}/bottom_base.stl");')
subprocess.run(["xvfb-run", "-a", "openscad", "-q", "--preview", "--viewall", "--autocenter", "--imgsize=800,640",
                "--colorscheme=Tomorrow", "--camera=0,0,0,180,0,0,0", "-o", f"{OUT}/bottom.png", f"{OUT}/bottom.scad"], check=True)
os.remove(f"{OUT}/bottom_base.stl")

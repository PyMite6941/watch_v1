"""Pictures of the radar base with every part inside, the radar board included.
Run from enclosure/fit_check/build after RADAR=1 sh enclosure/fit_check/run.sh:
  for p in board module chip; do xvfb-run -a openscad -q -o ../radar_parts/radar_$p.stl ../radar_parts/$p.scad; done
  PYTHONPATH=.. python3 ../radar_render.py
"""
import os, subprocess
import render                      # builds model.solids and the normal pictures' helpers
from render import M, save, colour, OUT, BIG
import model, trimesh, numpy as np
def load(p):
    t = trimesh.load(p); return M(trimesh_mesh(t))
def trimesh_mesh(t):
    import manifold3d as mf
    return mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32))
RADAR = [("radar board", "../radar_parts/radar_board.stl", [0.1, 0.5, 0.2, 1]),
         ("radar module (XM125)", "../radar_parts/radar_module.stl", [0.75, 0.75, 0.78, 1]),
         ("radar chip", "../radar_parts/radar_chip.stl", [0.05, 0.05, 0.08, 1])]
def scene(tag, keep, camera, size="1400,1000"):
    lines = []
    items = [(n, s, colour(n, g)) for n, (s, g) in model.solids.items()]
    items += [(n, load(p), c) for n, p, c in RADAR]
    for i, (name, s, c) in enumerate(items):
        s2 = keep(name, s)
        if s2 is None or s2.is_empty(): continue
        f = f"{OUT}/{tag}_{i}.stl"; save(s2, f)
        lines.append(f'color([{c[0]},{c[1]},{c[2]}],{c[3]}) import("{os.path.abspath(f)}");')
    scad = f"{OUT}/{tag}.scad"; open(scad, "w").write("\n".join(lines))
    subprocess.run(["xvfb-run", "-a", "openscad", "-q", "--preview", "--viewall", "--autocenter", "--imgsize=" + size,
                    "--colorscheme=Tomorrow", "--camera=" + camera, "-o", f"{OUT}/{tag}.png", scad], check=True)
    for f in os.listdir(OUT):
        if f.startswith(tag + "_"): os.remove(f"{OUT}/{f}")
# lid off, seen from the left end, so the bay and the radar board show
scene("radar_inside", lambda n, s: None if n in ("case lid", "LED dome") else s, "0,0,0,55,0,-35,0")
# the whole watch, lid on, cut through the radar hole (base y 36.5), looking at the cut face
cut = M.cube([BIG, BIG, BIG]).translate([-50, 36.5, -50])
scene("radar_cut", lambda n, s: s ^ cut, "0,0,0,80,0,0,0")
# the left end from outside: the hole with the radar behind it
scene("radar_end", lambda n, s: s, "0,0,0,90,0,-90,0")

import trimesh, numpy as np, sys
def thickness(path, n=60000):
    m = trimesh.load(path)
    pts, fi = trimesh.sample.sample_surface_even(m, n, seed=1)
    nrm = m.face_normals[fi]
    origins = pts - nrm * 1e-3
    locs, ri, _ = m.ray.intersects_location(origins, -nrm, multiple_hits=False)
    d = np.full(len(pts), np.inf); d[ri] = np.linalg.norm(locs - origins[ri], axis=1)
    return m, pts, d
for path in sys.argv[1:]:
    m, pts, d = thickness(path)
    bodies = len(m.split(only_watertight=False))
    print(f"{path}: watertight={m.is_watertight} bodies={bodies} volume={m.volume/1000:.2f} cm3 bbox={np.round(m.extents,2)}")
    for lim in (0.5, 0.78):
        sel = d < lim
        if sel.any():
            p = pts[sel]
            # cluster roughly
            q = np.round(p / 3) * 3
            keys, cnt = np.unique(q, axis=0, return_counts=True)
            top = keys[np.argsort(-cnt)][:6]
            print(f"  thinner than {lim} mm: {sel.mean()*100:.1f}% of surface; min {d.min():.2f}; around (model xyz) {top.tolist()}")

//! forcesim: a small finite-element simulation of the Watch V1 case.
//!
//! It turns the case's STL files into tiny cubes (voxels), treats each cube as an 8-node
//! "brick" element of 8001 resin, applies a force (or a push) to one part of it, holds
//! another part still, and solves for how far every corner moves. From that it works out
//! the stress and strain in every cube. No libraries: just Rust's standard library.
//!
//! Run from the repository root, after `sh enclosure/fit_check/run.sh` has made the
//! assembled STL files in enclosure/fit_check/build:
//!     cargo run --release --manifest-path enclosure/forcesim/Cargo.toml -- all
//!     cargo run --release --manifest-path enclosure/forcesim/Cargo.toml -- verify
//! Cases: verify, dome_press, dome_pen, snap_finger, window_press, floor_press, lug_pull, all.

mod drop;
use std::collections::HashMap;
use std::fs;
use std::time::Instant;

// ---------------------------------------------------------------- material
// JLC3DP 8001 resin (their material page, read 19 Dec 2026)
pub const E: f64 = 2100.0; // flexural modulus, MPa (N/mm2)
const NU: f64 = 0.35; // Poisson's ratio: typical for a stiff resin (not on JLC3DP's page)
const FLEX_STRENGTH: f64 = 86.0; // MPa: what a bending part can take
const TENSILE_STRENGTH: f64 = 48.0; // MPa: what a part pulled straight can take
const ELONGATION: f64 = 0.12; // breaks at 12 % stretch

// ---------------------------------------------------------------- STL files
pub type V3 = [f64; 3];
pub fn load_stl(path: &str) -> Vec<[V3; 3]> {
    let data = fs::read(path).unwrap_or_else(|e| panic!("cannot read {path}: {e} (run enclosure/fit_check/run.sh first)"));
    let n = if data.len() >= 84 { u32::from_le_bytes([data[80], data[81], data[82], data[83]]) as usize } else { 0 };
    let mut tris = Vec::new();
    if data.len() == 84 + 50 * n && n > 0 {
        // binary STL: 50 bytes per triangle
        for t in 0..n {
            let o = 84 + 50 * t + 12; // skip the normal
            let f = |k: usize| f32::from_le_bytes([data[o + 4 * k], data[o + 4 * k + 1], data[o + 4 * k + 2], data[o + 4 * k + 3]]) as f64;
            tris.push([[f(0), f(1), f(2)], [f(3), f(4), f(5)], [f(6), f(7), f(8)]]);
        }
    } else {
        // ASCII STL: "vertex x y z" lines, three per facet
        let text = String::from_utf8_lossy(&data);
        let mut v: Vec<V3> = Vec::new();
        for line in text.lines() {
            let mut w = line.split_whitespace();
            if w.next() == Some("vertex") {
                let p: Vec<f64> = w.map(|s| s.parse().unwrap()).collect();
                v.push([p[0], p[1], p[2]]);
                if v.len() == 3 { tris.push([v[0], v[1], v[2]]); v.clear(); }
            }
        }
    }
    tris
}

// ---------------------------------------------------------------- voxels
/// A grid of h-sized cubes over a box; solid[i,j,k] is true where the cube's centre is inside the part.
pub struct Grid { o: V3, h: f64, n: [usize; 3], solid: Vec<bool> }
impl Grid {
    fn idx(&self, i: usize, j: usize, k: usize) -> usize { i + self.n[0] * (j + self.n[1] * k) }
}

/// Fills the grid by shooting a vertical ray through each column of cubes and counting how
/// many times it crosses the surface below each cube's centre: odd means inside.
pub fn voxelize(tris: &[[V3; 3]], lo: V3, hi: V3, h: f64) -> Grid {
    let n = [((hi[0] - lo[0]) / h).ceil() as usize, ((hi[1] - lo[1]) / h).ceil() as usize, ((hi[2] - lo[2]) / h).ceil() as usize];
    let mut g = Grid { o: lo, h, n, solid: vec![false; n[0] * n[1] * n[2]] };
    // sort triangles into 1 mm bins by their x-y footprint, so each ray only checks a few
    let bs = 1.0;
    let (bx, by) = (((hi[0] - lo[0]) / bs).ceil() as usize + 1, ((hi[1] - lo[1]) / bs).ceil() as usize + 1);
    let mut bins: Vec<Vec<usize>> = vec![Vec::new(); bx * by];
    for (t, tr) in tris.iter().enumerate() {
        let (mut x0, mut x1, mut y0, mut y1) = (f64::MAX, f64::MIN, f64::MAX, f64::MIN);
        for p in tr { x0 = x0.min(p[0]); x1 = x1.max(p[0]); y0 = y0.min(p[1]); y1 = y1.max(p[1]); }
        if x1 < lo[0] || x0 > hi[0] || y1 < lo[1] || y0 > hi[1] { continue; }
        let i0 = ((x0 - lo[0]) / bs).floor().max(0.0) as usize;
        let i1 = (((x1 - lo[0]) / bs).floor() as usize).min(bx - 1);
        let j0 = ((y0 - lo[1]) / bs).floor().max(0.0) as usize;
        let j1 = (((y1 - lo[1]) / bs).floor() as usize).min(by - 1);
        for j in j0..=j1 { for i in i0..=i1 { bins[i + bx * j].push(t); } }
    }
    let mut zs: Vec<f64> = Vec::new();
    for j in 0..n[1] {
        for i in 0..n[0] {
            // a tiny offset keeps the ray off triangle edges and corners
            let x = lo[0] + (i as f64 + 0.5) * h + 1.3e-5;
            let y = lo[1] + (j as f64 + 0.5) * h + 1.7e-5;
            let b = ((x - lo[0]) / bs) as usize + bx * (((y - lo[1]) / bs) as usize);
            zs.clear();
            for &t in &bins[b] {
                let [a, bb, c] = tris[t];
                let d = (bb[1] - c[1]) * (a[0] - c[0]) + (c[0] - bb[0]) * (a[1] - c[1]);
                if d.abs() < 1e-14 { continue; } // a vertical triangle: the ray runs along it
                let l1 = ((bb[1] - c[1]) * (x - c[0]) + (c[0] - bb[0]) * (y - c[1])) / d;
                let l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d;
                let l3 = 1.0 - l1 - l2;
                if l1 >= 0.0 && l2 >= 0.0 && l3 >= 0.0 { zs.push(l1 * a[2] + l2 * bb[2] + l3 * c[2]); }
            }
            zs.sort_by(|p, q| p.partial_cmp(q).unwrap());
            for k in 0..n[2] {
                let zc = lo[2] + (k as f64 + 0.5) * h;
                let below = zs.iter().take_while(|&&z| z < zc).count();
                if below % 2 == 1 { let id = g.idx(i, j, k); g.solid[id] = true; }
            }
        }
    }
    g
}

// ---------------------------------------------------------------- the brick element
// Corner order: (0,0,0) (1,0,0) (1,1,0) (0,1,0) (0,0,1) (1,0,1) (1,1,1) (0,1,1)
const CORNERS: [[usize; 3]; 8] = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]];

/// D: how stress follows from strain in an isotropic material (Hooke's law in 3D).
pub fn d_matrix() -> [[f64; 6]; 6] {
    let c = E / ((1.0 + NU) * (1.0 - 2.0 * NU));
    let mut d = [[0.0; 6]; 6];
    for i in 0..3 { for j in 0..3 { d[i][j] = c * if i == j { 1.0 - NU } else { NU }; } }
    for i in 3..6 { d[i][i] = c * (1.0 - 2.0 * NU) / 2.0; }
    d
}

/// B: strain from the 24 corner displacements, at natural point (xi, eta, zeta) of a cube of side h.
pub fn b_matrix(h: f64, p: [f64; 3]) -> [[f64; 24]; 6] {
    let mut b = [[0.0; 24]; 6];
    for (a, c) in CORNERS.iter().enumerate() {
        let s = [2.0 * c[0] as f64 - 1.0, 2.0 * c[1] as f64 - 1.0, 2.0 * c[2] as f64 - 1.0];
        // shape function N = (1 + s0 xi)(1 + s1 eta)(1 + s2 zeta) / 8, and its slopes in x, y, z
        let f = [(1.0 + s[0] * p[0]), (1.0 + s[1] * p[1]), (1.0 + s[2] * p[2])];
        let dn = [s[0] * f[1] * f[2] / 8.0 * 2.0 / h, s[1] * f[0] * f[2] / 8.0 * 2.0 / h, s[2] * f[0] * f[1] / 8.0 * 2.0 / h];
        let (x, y, z) = (3 * a, 3 * a + 1, 3 * a + 2);
        b[0][x] = dn[0]; b[1][y] = dn[1]; b[2][z] = dn[2];
        b[3][x] = dn[1]; b[3][y] = dn[0];
        b[4][y] = dn[2]; b[4][z] = dn[1];
        b[5][x] = dn[2]; b[5][z] = dn[0];
    }
    b
}

/// The element's 24 x 24 stiffness: the sum of B^T D B over 2 x 2 x 2 Gauss points.
fn element_stiffness(h: f64) -> Vec<f64> {
    let d = d_matrix();
    let g = 1.0 / 3f64.sqrt();
    let det = (h / 2.0).powi(3);
    let mut k = vec![0.0; 576];
    for &gx in &[-g, g] { for &gy in &[-g, g] { for &gz in &[-g, g] {
        let b = b_matrix(h, [gx, gy, gz]);
        let mut db = [[0.0; 24]; 6];
        for i in 0..6 { for j in 0..24 { for m in 0..6 { db[i][j] += d[i][m] * b[m][j]; } } }
        for i in 0..24 { for j in 0..24 {
            let mut s = 0.0; for m in 0..6 { s += b[m][i] * db[m][j]; }
            k[i * 24 + j] += s * det;
        } }
    } } }
    k
}

// ---------------------------------------------------------------- model and solver
pub struct Model {
    g: Grid,
    elems: Vec<[u32; 8]>,      // node numbers of each solid cube's corners
    nodes: Vec<V3>,            // node positions
    ke: Vec<f64>,
}
pub fn build(g: Grid) -> Model {
    let [nx, ny, _] = g.n;
    let mut map: HashMap<usize, u32> = HashMap::new();
    let (mut elems, mut nodes) = (Vec::new(), Vec::new());
    for k in 0..g.n[2] { for j in 0..ny { for i in 0..nx {
        if !g.solid[g.idx(i, j, k)] { continue; }
        let mut e = [0u32; 8];
        for (a, c) in CORNERS.iter().enumerate() {
            let (ii, jj, kk) = (i + c[0], j + c[1], k + c[2]);
            let key = ii + (nx + 1) * (jj + (ny + 1) * kk);
            let id = *map.entry(key).or_insert_with(|| {
                nodes.push([g.o[0] + ii as f64 * g.h, g.o[1] + jj as f64 * g.h, g.o[2] + kk as f64 * g.h]);
                (nodes.len() - 1) as u32
            });
            e[a] = id;
        }
        elems.push(e);
    } } }
    let ke = element_stiffness(g.h);
    Model { g, elems, nodes, ke }
}

/// y = K x, done element by element (the big matrix is never stored), on all CPU cores.
pub fn matvec(m: &Model, x: &[f64], y: &mut [f64]) {
    let threads = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(4);
    let chunk = (m.elems.len() + threads - 1) / threads;
    let parts: Vec<Vec<f64>> = std::thread::scope(|s| {
        let hs: Vec<_> = m.elems.chunks(chunk.max(1)).map(|es| {
            s.spawn(move || {
                let mut out = vec![0.0; x.len()];
                let mut ue = [0.0; 24];
                for e in es {
                    for a in 0..8 { for c in 0..3 { ue[3 * a + c] = x[3 * e[a] as usize + c]; } }
                    for i in 0..24 {
                        let row = &m.ke[i * 24..i * 24 + 24];
                        let mut s2 = 0.0; for j in 0..24 { s2 += row[j] * ue[j]; }
                        out[3 * e[i / 3] as usize + i % 3] += s2;
                    }
                }
                out
            })
        }).collect();
        hs.into_iter().map(|h| h.join().unwrap()).collect()
    });
    y.iter_mut().for_each(|v| *v = 0.0);
    for p in parts { for (a, b) in y.iter_mut().zip(p) { *a += b; } }
}

/// Solves K u = f with `fixed` degrees of freedom held at the values already in u
/// (conjugate gradients, with each row scaled by its diagonal: "Jacobi preconditioning").
fn solve(m: &Model, f: &[f64], fixed: &[bool], u: &mut [f64]) -> (usize, f64) {
    let n = f.len();
    let mut diag = vec![0.0; n];
    for e in &m.elems { for i in 0..24 { diag[3 * e[i / 3] as usize + i % 3] += m.ke[i * 25]; } }
    let mut ku = vec![0.0; n];
    matvec(m, u, &mut ku);
    let mut r: Vec<f64> = (0..n).map(|i| if fixed[i] { 0.0 } else { f[i] - ku[i] }).collect();
    let mut z: Vec<f64> = (0..n).map(|i| r[i] / diag[i]).collect();
    let mut p = z.clone();
    let mut rz: f64 = r.iter().zip(&z).map(|(a, b)| a * b).sum();
    let r0 = r.iter().map(|v| v * v).sum::<f64>().sqrt().max(1e-30);
    let mut ap = vec![0.0; n];
    for it in 0..60000 {
        matvec(m, &p, &mut ap);
        for i in 0..n { if fixed[i] { ap[i] = 0.0; } }
        let alpha = rz / p.iter().zip(&ap).map(|(a, b)| a * b).sum::<f64>();
        for i in 0..n { u[i] += alpha * p[i]; r[i] -= alpha * ap[i]; }
        let rn = r.iter().map(|v| v * v).sum::<f64>().sqrt();
        if rn / r0 < 1e-7 { return (it + 1, rn / r0); }
        for i in 0..n { z[i] = r[i] / diag[i]; }
        let rz2: f64 = r.iter().zip(&z).map(|(a, b)| a * b).sum();
        let beta = rz2 / rz; rz = rz2;
        for i in 0..n { p[i] = z[i] + beta * p[i]; }
    }
    (60000, f64::NAN)
}

/// Stress in each cube, at its centre: (von Mises, largest principal stress, largest principal strain).
/// The table uses the largest principal stress: resin breaks where it is pulled apart.
pub fn stresses(m: &Model, u: &[f64]) -> Vec<(f64, f64, f64)> {
    let b = b_matrix(m.g.h, [0.0, 0.0, 0.0]);
    let d = d_matrix();
    m.elems.iter().map(|e| {
        let mut eps = [0.0; 6];
        for i in 0..6 { for j in 0..24 { eps[i] += b[i][j] * u[3 * e[j / 3] as usize + j % 3]; } }
        let mut s = [0.0; 6];
        for i in 0..6 { for j in 0..6 { s[i] += d[i][j] * eps[j]; } }
        let vm = (0.5 * ((s[0] - s[1]).powi(2) + (s[1] - s[2]).powi(2) + (s[2] - s[0]).powi(2))
            + 3.0 * (s[3] * s[3] + s[4] * s[4] + s[5] * s[5])).sqrt();
        let sig1 = max_eig([[s[0], s[3], s[5]], [s[3], s[1], s[4]], [s[5], s[4], s[2]]]);
        let e1 = max_eig([[eps[0], eps[3] / 2.0, eps[5] / 2.0], [eps[3] / 2.0, eps[1], eps[4] / 2.0], [eps[5] / 2.0, eps[4] / 2.0, eps[2]]]);
        (vm, sig1, e1)
    }).collect()
}

/// Largest eigenvalue of a symmetric 3 x 3 matrix (the closed-form trigonometric method).
fn max_eig(a: [[f64; 3]; 3]) -> f64 {
    let p1 = a[0][1].powi(2) + a[0][2].powi(2) + a[1][2].powi(2);
    let q = (a[0][0] + a[1][1] + a[2][2]) / 3.0;
    if p1 < 1e-30 { return a[0][0].max(a[1][1]).max(a[2][2]); }
    let p2 = (a[0][0] - q).powi(2) + (a[1][1] - q).powi(2) + (a[2][2] - q).powi(2) + 2.0 * p1;
    let p = (p2 / 6.0).sqrt();
    let mut bm = [[0.0; 3]; 3];
    for i in 0..3 { for j in 0..3 { bm[i][j] = (a[i][j] - if i == j { q } else { 0.0 }) / p; } }
    let det = bm[0][0] * (bm[1][1] * bm[2][2] - bm[1][2] * bm[2][1]) - bm[0][1] * (bm[1][0] * bm[2][2] - bm[1][2] * bm[2][0])
        + bm[0][2] * (bm[1][0] * bm[2][1] - bm[1][1] * bm[2][0]);
    let phi = (det / 2.0).clamp(-1.0, 1.0).acos() / 3.0;
    q + 2.0 * p * phi.cos()
}

// ---------------------------------------------------------------- load cases
struct Case {
    name: &'static str,
    what: &'static str,
    stl: &'static str,
    lo: V3, hi: V3, h: f64,
    fix: Box<dyn Fn(V3) -> bool>,             // nodes held still (all three directions)
    load: Box<dyn Fn(V3) -> bool>,            // nodes that share the force
    force: V3,                                // total force, N (zero when the case pushes instead)
    push: Option<(usize, f64)>,               // or: move the load nodes this far (mm) in direction 0, 1 or 2
}
struct Outcome { name: &'static str, what: &'static str, elems: usize, dofs: usize, iters: usize, secs: f64,
                 max_disp: f64, s1_max: f64, s1_p999: f64, e1_max: f64, reaction: f64, force: f64 }

fn run(c: &Case) -> Outcome {
    let t0 = Instant::now();
    let tris = load_stl(c.stl);
    let m = build(voxelize(&tris, c.lo, c.hi, c.h));
    let n = 3 * m.nodes.len();
    let mut fixed = vec![false; n];
    let mut u = vec![0.0; n];
    let mut f = vec![0.0; n];
    let is_fix: Vec<bool> = m.nodes.iter().map(|&p| (c.fix)(p)).collect();
    let is_load: Vec<bool> = m.nodes.iter().map(|&p| (c.load)(p)).collect();
    let nload = is_load.iter().filter(|&&b| b).count();
    assert!(nload > 0, "{}: no nodes picked for the load", c.name);
    assert!(is_fix.iter().any(|&b| b) || c.push.is_some(), "{}: nothing held still", c.name);
    for i in 0..m.nodes.len() {
        if is_fix[i] { for d in 0..3 { fixed[3 * i + d] = true; } }
        if is_load[i] {
            match c.push {
                Some((d, v)) => { fixed[3 * i + d] = true; u[3 * i + d] = v; }
                None => for d in 0..3 { f[3 * i + d] += c.force[d] / nload as f64; },
            }
        }
    }
    let (iters, _res) = solve(&m, &f, &fixed, &mut u);
    // reaction on the pushed nodes = the force it takes to push them that far
    let mut reaction = 0.0;
    if let Some((d, _)) = c.push {
        let mut ku = vec![0.0; n];
        matvec(&m, &u, &mut ku);
        for i in 0..m.nodes.len() { if is_load[i] { reaction += ku[3 * i + d]; } }
    }
    let st = stresses(&m, &u);
    // leave out cubes that touch a held or loaded node: the stress right there depends on how the
    // load is applied in the model, not on the part
    let keep: Vec<usize> = (0..m.elems.len()).filter(|&e| m.elems[e].iter().all(|&a| !is_fix[a as usize] && !is_load[a as usize])).collect();
    let mut s1: Vec<f64> = keep.iter().map(|&e| st[e].1).collect();
    s1.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let p999 = s1[((s1.len() as f64 * 0.999) as usize).min(s1.len() - 1)];
    let max_disp = (0..m.nodes.len()).map(|i| (u[3 * i].powi(2) + u[3 * i + 1].powi(2) + u[3 * i + 2].powi(2)).sqrt()).fold(0.0, f64::max);
    Outcome {
        name: c.name, what: c.what, elems: m.elems.len(), dofs: n, iters, secs: t0.elapsed().as_secs_f64(), max_disp,
        s1_max: *s1.last().unwrap(), s1_p999: p999,
        e1_max: keep.iter().map(|&e| st[e].2).fold(0.0, f64::max),
        reaction: reaction.abs(), force: (c.force[0].powi(2) + c.force[1].powi(2) + c.force[2].powi(2)).sqrt(),
    }
}

// Places in the assembled case (millimetres, the fit check's model coordinates):
const B: &str = "enclosure/fit_check/build/";
const LED: [f64; 2] = [52.9, 36.0];       // the party LED, under the dome
const LID_TOP: f64 = 25.3;
const WINDOW: [f64; 2] = [31.5, 21.9];    // centre of the screen window
const BAY: [f64; 2] = [41.05, 35.8];      // centre of the battery bay
const RADAR_ROOF: [f64; 2] = [-3.25, 24.5];   // middle of the radar bay's roof (radar base only)
const RADAR_HOLE: [f64; 2] = [36.5, 13.8];   // centre (y, z) of the hole in the bay's end wall
/// Distance from the LED's centre measured the way a hexagon with flats facing left and right grows.
fn hexd(p: V3) -> f64 {
    let (dx, dy) = (p[0] - LED[0], p[1] - LED[1]);
    dx.abs().max((0.5 * dx + 0.866025 * dy).abs()).max((0.5 * dx - 0.866025 * dy).abs())
}
fn r2(p: V3, c: [f64; 2]) -> f64 { ((p[0] - c[0]).powi(2) + (p[1] - c[1]).powi(2)).sqrt() }

fn cases() -> Vec<Case> {
    let eps = 1e-6;
    vec![
        Case { name: "dome_press", what: "Dome: 50 N (5 kg) fingertip press on its top",
            stl: "dome_asm.stl", lo: [46.5, 28.5, 19.0], hi: [59.5, 43.5, 29.2], h: 0.1,
            fix: Box::new(move |p| (p[2] - LID_TOP).abs() < eps && hexd(p) > 5.45),   // its foot, sitting on the lid
            load: Box::new(|p| p[2] > 28.85 && r2(p, LED) < 3.0), force: [0.0, 0.0, -50.0], push: None },
        Case { name: "dome_pen", what: "Dome: 20 N (2 kg) pen-tip press (1 mm across) on its top",
            stl: "dome_asm.stl", lo: [46.5, 28.5, 19.0], hi: [59.5, 43.5, 29.2], h: 0.1,
            fix: Box::new(move |p| (p[2] - LID_TOP).abs() < eps && hexd(p) > 5.45),
            load: Box::new(|p| p[2] > 28.85 && r2(p, LED) < 0.5), force: [0.0, 0.0, -20.0], push: None },
        Case { name: "snap_finger", what: "Snap finger: hook pushed 0.25 mm inwards, as when the dome clicks on",
            stl: "dome_asm.stl", lo: [46.5, 28.5, 19.0], hi: [59.5, 43.5, 29.2], h: 0.08,
            fix: Box::new(move |p| p[2] >= LID_TOP - eps),                        // the dome above the lid
            load: Box::new(|p| p[0] - LED[0] > 5.5 && p[2] < LID_TOP - 4.0),       // the right hook's tip
            force: [0.0; 3], push: Some((0, -0.25)) },
        Case { name: "window_press", what: "Screen window: 50 N (5 kg) thumb press (8 mm across) in its middle",
            stl: "lid_asm.stl", lo: [WINDOW[0] - 17.0, WINDOW[1] - 17.0, 21.0], hi: [WINDOW[0] + 17.0, WINDOW[1] + 17.0, 25.4], h: 0.2,
            fix: Box::new(|p| (p[0] - (WINDOW[0] - 17.0)).abs() < 1e-6 || (p[0] - (WINDOW[0] + 17.0)).abs() < 0.11
                || (p[1] - (WINDOW[1] - 17.0)).abs() < 1e-6 || (p[1] - (WINDOW[1] + 17.0)).abs() < 0.11),   // the lid round it
            load: Box::new(|p| p[2] > LID_TOP - 0.05 && r2(p, WINDOW) < 4.0), force: [0.0, 0.0, -50.0], push: None },
        Case { name: "floor_press", what: "Floor under the battery: 50 N (5 kg) press on the back of the watch",
            stl: "base.stl", lo: [24.0, 26.0, 0.0], hi: [58.0, 49.6, 8.0], h: 0.2,
            fix: Box::new(|p| (p[0] - 24.0).abs() < 1e-6 || (p[0] - 58.0).abs() < 0.11 || (p[1] - 26.0).abs() < 1e-6),
            load: Box::new(|p| p[2] < 0.05 && r2(p, BAY) < 2.0), force: [0.0, 0.0, 50.0], push: None },
        Case { name: "lug_pull", what: "Strap lug: 100 N (10 kg) pull from the strap",
            stl: "base.stl", lo: [11.0, 44.0, -0.1], hi: [52.0, 55.4, 6.0], h: 0.15,
            fix: Box::new(|p| (p[1] - 44.0).abs() < 1e-6),                       // the case body
            load: Box::new(|p| (p[1] - 52.2).abs() < 0.08 && (p[0] - 31.5).abs() < 11.0), force: [0.0, 100.0, 0.0], push: None },
        // The radar bay (only with the radar base: run the fit check with -D radar_bay=true first).
        // The watch lies on its back; the plastic is cut 4 mm into the base's left wall and held there.
        // the bay is closed by the radar lid's plate, which rests on the bay's walls
        Case { name: "bay_roof", what: "Radar lid over the bay: 50 N (5 kg) thumb press (8 mm across) in its middle",
            stl: "lid_asm.stl", lo: [-8.2, -0.5, 21.5], hi: [4.0, 49.5, 25.4], h: 0.25,
            fix: Box::new(|p| (p[0] - 4.0).abs() < 0.13
                || ((p[2] - 23.75).abs() < 0.13 && (p[0] < -6.5 || p[1] < 1.6 || p[1] > 47.4))),
            load: Box::new(|p| p[2] > 25.2 && r2(p, RADAR_ROOF) < 4.0), force: [0.0, 0.0, -50.0], push: None },
        Case { name: "bay_wall", what: "Radar bay end wall: 50 N (5 kg) thumb press on the bar above the hole (lid left off, so its top edge is free)",
            stl: "base.stl", lo: [-8.2, -0.5, 0.0], hi: [4.0, 49.5, 25.4], h: 0.25,
            fix: Box::new(|p| p[2] < 1e-6 || (p[0] - 4.0).abs() < 0.13),
            load: Box::new(|p| p[0] < -8.05 && p[2] > RADAR_HOLE[1] + 7.0 && p[2] < 23.5 && (p[1] - RADAR_HOLE[0]).abs() < 4.0),
            force: [50.0, 0.0, 0.0], push: None },
        // the same press with the radar lid on: base and lid joined (bay_asm.stl, made by joining base.stl and lid_asm.stl)
        Case { name: "bay_wall_lid", what: "Radar bay end wall, lid on: 50 N (5 kg) thumb press on the bar above the hole",
            stl: "bay_asm.stl", lo: [-8.2, -0.5, 0.0], hi: [4.0, 49.5, 25.4], h: 0.25,
            fix: Box::new(|p| p[2] < 1e-6 || (p[0] - 4.0).abs() < 0.13),
            load: Box::new(|p| p[0] < -8.05 && p[2] > RADAR_HOLE[1] + 7.0 && p[2] < 23.5 && (p[1] - RADAR_HOLE[0]).abs() < 4.0),
            force: [50.0, 0.0, 0.0], push: None },
    ]
}

/// A check against a known answer: a 20 x 2 x 2 mm resin beam held at one end, 1 N at the other.
/// Beam theory says the end moves P L^3 / (3 E I).
fn verify() {
    let (l, w) = (20.0, 2.0);
    let mut tris = Vec::new();
    let c = |x: f64, y: f64, z: f64| [x, y, z];
    let v = [c(0., 0., 0.), c(l, 0., 0.), c(l, w, 0.), c(0., w, 0.), c(0., 0., w), c(l, 0., w), c(l, w, w), c(0., w, w)];
    for f in [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6], [1, 2, 6], [1, 6, 5], [0, 4, 7], [0, 7, 3]] {
        tris.push([v[f[0]], v[f[1]], v[f[2]]]);
    }
    let h = 0.25;
    let m = build(voxelize(&tris, [0.0, 0.0, 0.0], [l, w, w], h));
    let n = 3 * m.nodes.len();
    let (mut fixed, mut u, mut f) = (vec![false; n], vec![0.0; n], vec![0.0; n]);
    let tip: Vec<usize> = (0..m.nodes.len()).filter(|&i| (m.nodes[i][0] - l).abs() < 1e-9).collect();
    for i in 0..m.nodes.len() { if m.nodes[i][0].abs() < 1e-9 { for d in 0..3 { fixed[3 * i + d] = true; } } }
    for &i in &tip { f[3 * i + 2] = -1.0 / tip.len() as f64; }
    let (it, _) = solve(&m, &f, &fixed, &mut u);
    let fe = tip.iter().map(|&i| -u[3 * i + 2]).sum::<f64>() / tip.len() as f64;
    let i_ = w.powi(4) / 12.0;
    let exact = l.powi(3) / (3.0 * E * i_);
    println!("verify: beam end moves {fe:.4} mm in the simulation, {exact:.4} mm by beam theory ({:+.1} %), {} cubes, {it} solver steps",
             100.0 * (fe - exact) / exact, m.elems.len());
}

fn main() {
    let arg = std::env::args().nth(1).unwrap_or_else(|| "all".into());
    if arg == "verify" { verify(); drop::verify_drop(); return; }
    if arg.starts_with("drop") { drops(&arg); return; }
    let all = cases();
    let pick: Vec<&Case> = all.iter().filter(|c| arg == "all" || c.name == arg).collect();
    if pick.is_empty() { eprintln!("unknown case {arg}"); std::process::exit(2); }
    if arg == "all" { verify(); }
    let mut rows = Vec::new();
    for c in pick {
        let c2 = Case { stl: Box::leak(format!("{B}{}", c.stl).into_boxed_str()), ..*c_clone(c) };
        let o = run(&c2);
        println!("{}: {} cubes, {} unknowns, {} solver steps, {:.1} s", o.name, o.elems, o.dofs, o.iters, o.secs);
        rows.push(o);
    }
    println!();
    println!("| Case | Moves at most | Highest stress (top 0.1 % / peak) | Safety (bending strength {FLEX_STRENGTH} MPa) | Notes |");
    println!("|---|---|---|---|---|");
    for o in &rows {
        let note = if o.reaction > 0.0 {
            format!("takes {:.1} N to push; stretch {:.2} % (springs back below {:.1} %, breaks at {:.0} %)", o.reaction, 100.0 * o.e1_max,
                    100.0 * TENSILE_STRENGTH / E, 100.0 * ELONGATION)
        } else {
            format!("would reach the bending strength at about {:.0} N", o.force * FLEX_STRENGTH / o.s1_p999)
        };
        println!("| {} | {:.3} mm | {:.1} / {:.1} MPa | x{:.1} | {} |", o.what, o.max_disp, o.s1_p999, o.s1_max, FLEX_STRENGTH / o.s1_p999, note);
    }
}

// Case holds boxed closures, so it is rebuilt from cases() by name rather than cloned.
fn c_clone(c: &Case) -> Box<Case> {
    let mut v = cases();
    let i = v.iter().position(|x| x.name == c.name).unwrap();
    Box::new(v.swap_remove(i))
}

/// The drop tests: the whole watch (base, lid and dome joined, with the electronics' mass) from 1 m onto a hard floor.
fn drops(arg: &str) {
    let parts: Vec<String> = ["base.stl", "lid_asm.stl", "dome_asm.stl"].iter().map(|p| format!("{B}{p}")).collect();
    let centre = [31.5, 24.5, 13.5];
    // electronics: 1 = on the four posts (board, screen, SuperMini), 2 = on the floor (battery, charger, clock, motor)
    let posts = [[5.5, 43.5], [57.5, 43.5], [5.5, 5.5], [57.5, 5.5]];
    let extra = move |p: V3| -> u8 {
        if p[2] > 1.6 && p[2] < 23.8 && posts.iter().any(|c| ((p[0] - c[0]).powi(2) + (p[1] - c[1]).powi(2)).sqrt() < 3.0) { return 1; }
        if (p[2] - 1.6).abs() < 0.35 && p[0] > 3.0 && p[0] < 60.0 && p[1] > 3.0 && p[1] < 46.0 { return 2; }
        0
    };
    let cases: Vec<(&str, &str, V3)> = vec![
        ("drop_back", "Flat on its back", [0.0, 0.0, -1.0]),
        ("drop_face", "Face down: the dome lands first", [0.0, 0.0, 1.0]),
        ("drop_corner", "On a bottom corner", [-31.5, -24.5, -13.5]),
        ("drop_edge", "On its long bottom edge (the side with the strap lug)", [0.0, 1.0, -0.6]),
        ("drop_side", "On its right side (the SuperMini's USB opening)", [1.0, 0.0, 0.0]),
        ("drop_lug", "On the end of a strap lug", [0.0, 1.0, 0.0]),
        // radar base only: the bay sticks out of the left end
        ("drop_bay_end", "On the radar bay's end wall (the one with the hole)", [-1.0, 0.0, 0.0]),
        ("drop_bay_corner", "On the radar bay's bottom corner", [-39.6, -24.5, -13.5]),
    ];
    let h = 0.4;
    let mut rows = Vec::new();
    for (n, w, d) in cases {
        if arg != "drops" && arg != n { continue; }
        let r = drop::drop(n, w, &parts, centre, d, 1000.0, h, &extra);
        println!("{}: {} cubes, {:.0} g, {} steps, {:.0} s", r.name, r.elems, r.mass_g, r.steps, r.secs);
        rows.push(r);
    }
    println!();
    println!("| Lands on | Contact time | Peak floor force | Highest pulling stress (top 0.1 % / peak) | Safety | Safe height (top 0.1 %) |");
    println!("|---|---|---|---|---|---|");
    for r in &rows {
        let safe = 1.0 * (FLEX_STRENGTH / r.s1_p999).powi(2);
        println!("| {} | {:.0} us | {:.0} N | {:.1} / {:.1} MPa at ({:.0}, {:.0}, {:.0}) | x{:.1} | {:.1} m |", r.what, r.contact_us, r.peak_force,
                 r.s1_p999, r.s1_peak, r.where_[0], r.where_[1], r.where_[2], FLEX_STRENGTH / r.s1_p999, safe);
    }
}

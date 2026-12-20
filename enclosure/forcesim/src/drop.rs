//! Drop tests: the whole watch falls onto a hard floor and bounces off.
//!
//! This is "explicit dynamics": time is cut into steps of about 0.07 microseconds. At each step every
//! corner of every cube gets a force (from its stretched neighbours, and from the floor if it has
//! gone into it), and from that force and its mass a new speed and position (Newton's second law).
//! Nothing is assumed about how the force spreads: the stress waves travel through the plastic.
//! Units: mm, N, tonnes (so the resin's density is 1.15e-9 t/mm3) and seconds.

use crate::*;

const RHO: f64 = 1.15e-9;          // 8001 resin, t/mm3 (1.15 g/cm3, typical for clear SLA resin)
const ELECTRONICS_G: f64 = 22.0;   // board, screen, SuperMini, battery, charger, clock, motor, screws (grams)

/// Rotation that turns unit vector `a` to point straight down (0, 0, -1).
fn rot_down(a: V3) -> [[f64; 3]; 3] {
    let n = (a[0] * a[0] + a[1] * a[1] + a[2] * a[2]).sqrt();
    let a = [a[0] / n, a[1] / n, a[2] / n];
    let b = [0.0, 0.0, -1.0];
    let v = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    let c = a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    if c < -0.999999 { return [[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]]; } // a points up: turn over
    let k = 1.0 / (1.0 + c);
    let vx = [[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]];
    let mut r = [[0.0; 3]; 3];
    for i in 0..3 { for j in 0..3 {
        let mut vv = 0.0; for m in 0..3 { vv += vx[i][m] * vx[m][j]; }
        r[i][j] = if i == j { 1.0 } else { 0.0 } + vx[i][j] + vv * k;
    } }
    r
}
fn apply(r: &[[f64; 3]; 3], p: V3) -> V3 {
    [r[0][0] * p[0] + r[0][1] * p[1] + r[0][2] * p[2], r[1][0] * p[0] + r[1][1] * p[1] + r[1][2] * p[2], r[2][0] * p[0] + r[2][1] * p[1] + r[2][2] * p[2]]
}
fn apply_t(r: &[[f64; 3]; 3], p: V3) -> V3 {
    [r[0][0] * p[0] + r[1][0] * p[1] + r[2][0] * p[2], r[0][1] * p[0] + r[1][1] * p[1] + r[2][1] * p[2], r[0][2] * p[0] + r[1][2] * p[1] + r[2][2] * p[2]]
}

pub struct DropResult { pub name: String, pub what: String, pub elems: usize, pub mass_g: f64, pub steps: usize, pub secs: f64,
    pub contact_us: f64, pub peak_force: f64, pub s1_p999: f64, pub s1_peak: f64, pub where_: V3 }

/// Runs one drop. `parts` are STL files that are joined into one body (the screws hold them together);
/// `extra` adds the electronics' mass to nodes picked in the case's own coordinates.
pub fn drop(name: &str, what: &str, parts: &[String], centre: V3, down: V3, height_mm: f64, h: f64,
            extra: &dyn Fn(V3) -> u8) -> DropResult {
    let t0 = Instant::now();
    let r = rot_down(down);
    let mut all: Vec<Vec<[V3; 3]>> = Vec::new();
    let (mut lo, mut hi) = ([f64::MAX; 3], [f64::MIN; 3]);
    for p in parts {
        let tris: Vec<[V3; 3]> = load_stl(p).into_iter()
            .map(|t| t.map(|v| apply(&r, [v[0] - centre[0], v[1] - centre[1], v[2] - centre[2]]))).collect();
        for t in &tris { for v in t { for d in 0..3 { lo[d] = lo[d].min(v[d]); hi[d] = hi[d].max(v[d]); } } }
        all.push(tris);
    }
    for d in 0..3 { lo[d] -= h; hi[d] += h; }
    // one grid for every part, so touching parts share corners and act as one body
    let mut g = voxelize(&all[0], lo, hi, h);
    for t in &all[1..] { let g2 = voxelize(t, lo, hi, h); for (a, b) in g.solid.iter_mut().zip(g2.solid) { *a |= b; } }
    let m = build(g);
    let nn = m.nodes.len();
    // masses: each cube's resin shared by its 8 corners, plus the electronics on the posts and the floor
    let mut mass = vec![0.0; nn];
    let me = RHO * h * h * h / 8.0;
    for e in &m.elems { for &a in e { mass[a as usize] += me; } }
    let resin_g = mass.iter().sum::<f64>() * 1e6;
    let tag: Vec<u8> = m.nodes.iter().map(|&p| { let q = apply_t(&r, p); extra([q[0] + centre[0], q[1] + centre[1], q[2] + centre[2]]) }).collect();
    for kind in [1u8, 2u8] {
        let share = if kind == 1 { 0.55 } else { 0.45 } * ELECTRONICS_G * 1e-6; // tonnes: posts carry the board stack, the floor the rest
        let cnt = tag.iter().filter(|&&t| t == kind).count();
        assert!(cnt > 0, "{name}: no nodes picked for electronics group {kind}");
        for i in 0..nn { if tag[i] == kind { mass[i] += share / cnt as f64; } }
    }
    let total_g = mass.iter().sum::<f64>() * 1e6;
    // explicit time stepping
    let c = (E / RHO).sqrt();
    let dt = 0.25 * h / c;
    let kp = E * h;                                   // floor stiffness per corner: as stiff as a cube
    let v0 = (2.0 * 9810.0 * height_mm).sqrt();       // mm/s at the moment it reaches the floor
    let zf = m.nodes.iter().map(|p| p[2]).fold(f64::MAX, f64::min) - 1e-9;
    let n = 3 * nn;
    let (mut u, mut v, mut fi) = (vec![0.0; n], vec![0.0; n], vec![0.0; n]);
    for i in 0..nn { v[3 * i + 2] = -v0; }
    let mut touched = vec![false; nn];
    let (mut s1max, mut s1peak, mut fmax) = (0.0f64, 0.0f64, 0.0f64);
    let mut where_ = [0.0; 3];
    let (mut t_first, mut t_last, mut steps) = (f64::NAN, 0.0, 0usize);
    let mut quiet = 0usize;
    // how long to follow it after the first touch (ms); a landing on the soft dome lasts longer than a flat one
    let tmax = std::env::var("FORCESIM_TMAX_MS").ok().and_then(|v| v.parse::<f64>().ok()).unwrap_or(0.6) * 1e-3;
    for step in 0..400000 {
        matvec(&m, &u, &mut fi);
        let mut fc_total = 0.0;
        for i in 0..nn {
            let pen = zf - (m.nodes[i][2] + u[3 * i + 2]);
            let fc = if pen > 0.0 { touched[i] = true; kp * pen } else { 0.0 };
            fc_total += fc;
            for d in 0..3 {
                let f = if d == 2 { fc } else { 0.0 } - fi[3 * i + d];
                v[3 * i + d] += f / mass[i] * dt;
                u[3 * i + d] += v[3 * i + d] * dt;
            }
        }
        let t = step as f64 * dt;
        if fc_total > 0.0 { if t_first.is_nan() { t_first = t; } t_last = t; quiet = 0; fmax = fmax.max(fc_total); }
        else if !t_first.is_nan() { quiet += 1; }
        if !t_first.is_nan() && step % 12 == 0 {
            let st = stresses(&m, &u);
            // skip cubes on the very corners that touch the floor: the model's floor contact is a point there
            let mut s1: Vec<(f64, usize)> = (0..m.elems.len()).filter(|&e| m.elems[e].iter().all(|&a| !touched[a as usize]))
                .map(|e| (st[e].1, e)).collect();
            s1.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
            let k = ((s1.len() as f64 * 0.999) as usize).min(s1.len() - 1);
            if s1[k].0 > s1max { s1max = s1[k].0; let e = s1[k].1; let p = m.nodes[m.elems[e][0] as usize];
                let q = apply_t(&r, p); where_ = [q[0] + centre[0], q[1] + centre[1], q[2] + centre[2]]; }
            s1peak = s1peak.max(s1.last().unwrap().0);
        }
        steps = step + 1;
        if quiet > 3000 { break; }     // well clear of the floor again
        // stop tmax after the first touch: the first impact, where the stress peaks, is long over by then
        if !t_first.is_nan() && t - t_first > tmax { break; }
        if step % 2000 == 0 && std::env::var("FORCESIM_PROGRESS").is_ok() {
            eprintln!("  {name}: {:.0} us, floor force {:.0} N, stress so far {:.1} MPa", t * 1e6, fc_total, s1max);
        }
    }
    DropResult { name: name.into(), what: what.into(), elems: m.elems.len(), mass_g: total_g.max(resin_g), steps,
        secs: t0.elapsed().as_secs_f64(), contact_us: (t_last - t_first) * 1e6, peak_force: fmax,
        s1_p999: s1max, s1_peak: s1peak, where_ }
}

/// Check against a known answer: a 2 x 2 x 20 mm resin rod falls 1 m and lands on its end. A rod hitting a
/// rigid wall end-on stays in contact for 2L/c and is squeezed by rho c v (1D wave theory).
pub fn verify_drop() {
    let (l, w) = (20.0, 2.0);
    let c3 = |x: f64, y: f64, z: f64| [x, y, z];
    let v = [c3(0., 0., 0.), c3(w, 0., 0.), c3(w, w, 0.), c3(0., w, 0.), c3(0., 0., l), c3(w, 0., l), c3(w, w, l), c3(0., w, l)];
    let mut tris = Vec::new();
    for f in [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6], [1, 2, 6], [1, 6, 5], [0, 4, 7], [0, 7, 3]] {
        tris.push([v[f[0]], v[f[1]], v[f[2]]]);
    }
    let h = 0.25;
    let m = build(voxelize(&tris, [0.0, 0.0, 0.0], [w, w, l], h));
    let nn = m.nodes.len();
    let mut mass = vec![0.0; nn];
    for e in &m.elems { for &a in e { mass[a as usize] += RHO * h * h * h / 8.0; } }
    let c = (E / RHO).sqrt();
    let dt = 0.25 * h / c;
    let kp = E * h;
    let v0 = (2.0 * 9810.0 * 1000.0f64).sqrt();
    let n = 3 * nn;
    let (mut u, mut vel, mut fi) = (vec![0.0; n], vec![0.0; n], vec![0.0; n]);
    for i in 0..nn { vel[3 * i + 2] = -v0; }
    let (mut t0, mut t1, mut smin) = (f64::NAN, 0.0, 0.0f64);
    let mut quiet = 0;
    for step in 0..200000 {
        matvec(&m, &u, &mut fi);
        let mut fc_t = 0.0;
        for i in 0..nn {
            let pen = -(m.nodes[i][2] + u[3 * i + 2]);
            let fc = if pen > 0.0 { kp * pen } else { 0.0 };
            fc_t += fc;
            for d in 0..3 { let f = if d == 2 { fc } else { 0.0 } - fi[3 * i + d]; vel[3 * i + d] += f / mass[i] * dt; u[3 * i + d] += vel[3 * i + d] * dt; }
        }
        let t = step as f64 * dt;
        if fc_t > 0.0 { if t0.is_nan() { t0 = t; } t1 = t; quiet = 0; } else if !t0.is_nan() { quiet += 1; if quiet > 2000 { break; } }
        if !t0.is_nan() && step % 4 == 0 {
            // squeeze along the rod, in the middle of it
            let b = b_matrix(h, [0.0; 3]);
            let d = d_matrix();
            for (k, e) in m.elems.iter().enumerate() {
                let z = m.nodes[e[0] as usize][2];
                if (z - l / 2.0).abs() > h { continue; }
                let _ = k;
                let mut eps = [0.0; 6];
                for i in 0..6 { for j in 0..24 { eps[i] += b[i][j] * u[3 * e[j / 3] as usize + j % 3]; } }
                let szz: f64 = (0..6).map(|j| d[2][j] * eps[j]).sum();
                smin = smin.min(szz);
            }
        }
    }
    let t_th = 2.0 * l / c * 1e6;
    let s_th = RHO * c * v0;
    println!("verify drop: rod in contact {:.1} us (theory {:.1}), squeezed to {:.2} MPa in the middle (theory {:.2} MPa for a thin rod)",
             (t1 - t0) * 1e6, t_th, -smin, s_th);
}

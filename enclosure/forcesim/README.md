# forcesim: a force simulation of the Watch V1 case

`forcesim` pushes on the real case files and works out how far each part bends and how hard the plastic is being stressed. It is written in Rust with no libraries, so it builds in seconds and runs on an ordinary laptop or a small cloud machine.

```
sh enclosure/fit_check/run.sh                                                   # makes the assembled STL files it reads
cargo run --release --manifest-path enclosure/forcesim/Cargo.toml -- all          # every case, about 9 minutes on 4 cores
cargo run --release --manifest-path enclosure/forcesim/Cargo.toml -- dome_press   # one case
```

Cases: `verify`, `dome_press`, `dome_pen`, `snap_finger`, `window_press`, `floor_press`, `lug_pull`, `all`.

Drop tests: `drops` (all six, about 45 minutes on 4 cores), or one of `drop_back`, `drop_face`, `drop_corner`, `drop_edge`, `drop_side`, `drop_lug`. `FORCESIM_TMAX_MS=1.6` follows a landing for longer than the default 0.6 ms (the face-down and edge landings need it), and `FORCESIM_PROGRESS=1` prints how it is going.

## How it works

This is the finite element method, the same idea that big engineering programs use, kept small enough to read in one sitting (`src/main.rs`):

1. **Voxels.** The STL file is cut into tiny cubes, 0.08 to 0.2 mm on a side. For each column of cubes, a straight line is shot up through the part and the program counts how many times it crosses the surface. An odd count below a cube's centre means the cube is inside the plastic.
2. **Elements.** Each solid cube becomes an 8-corner "brick". Its stiffness, a 24 × 24 table that says how hard each corner pushes back when any corner moves, comes from Hooke's law for the resin (stiffness 2,100 MPa) and is the same for every cube, so it is worked out once.
3. **Loads and supports.** Some corners are held still (for example the dome's foot, which sits on the lid). A force is shared between other corners, or they are moved a set distance (the snap finger's hook).
4. **Solving.** Every corner must balance: the springs of all the cubes around it add up to the force on it. With up to 1.5 million unknowns, the program never builds the giant table. It uses conjugate gradients, which only ever needs "push on every corner and see what comes back", done cube by cube on every CPU core.
5. **Stress.** From how much each cube stretched, Hooke's law gives its stress. Resin breaks where it is pulled apart, so the table uses the largest pulling stress (the "first principal stress"). The program ignores cubes that touch a held or loaded corner, because the stress right there depends on how the model applies the load, not on the part. It reports the top 0.1 % of what is left, and the peak.

`verify` checks the method against cases with known answers:
- A 20 × 2 × 2 mm resin beam held at one end, with 1 N at the other. Beam theory says its end moves 0.952 mm; the simulation gives 0.940 mm, 1.3 % less.
- The same rod dropped 1 m onto its end. Wave theory says it stays on the floor for 29.6 µs; the simulation gives 30.4 µs. Thin-rod theory says it is squeezed to 6.9 MPa; the simulation gives 9.2 MPa, because a 2 mm rod is not truly thin and the stress wave's front rings a little. So the drop stresses lean high, which is the safe way to be wrong.

## Results (19 December 2026, snap-dome case files)

Bending strength of JLC3DP's 8001 resin: 86 MPa. Safety = 86 MPa ÷ the top 0.1 % stress.

| Case | Moves at most | Highest stress (top 0.1 % / peak) | Safety | What it means |
|---|---|---|---|---|
| Dome: 50 N (5 kg) fingertip press on its top | 0.033 mm | 7.2 / 7.8 MPa | ×12 | It would take about 600 N (60 kg) to break |
| Dome: 20 N (2 kg) pen-tip press, 1 mm across | 0.033 mm | 10.8 / 15.4 MPa | ×8 | About 160 N (16 kg) on a pen tip to break |
| Snap finger: hook pushed in 0.25 mm, as when it clicks on | 0.28 mm | 34.1 / 36.0 MPa | ×2.5 | 5.4 N to bend each finger; stretch 1.5 %, springs back up to 2.3 %, breaks at 12 % |
| Screen window: 50 N (5 kg) thumb press, 8 mm across | 0.74 mm | 26.1 / 33.5 MPa | ×3.3 | About 165 N (17 kg) to break; the screen glass is 3.1 mm below |
| Floor under the battery: 50 N (5 kg) press on the back | 0.18 mm | 15.7 / 20.2 MPa | ×5.5 | About 270 N (27 kg) to break; the cell has 0.4 mm of foam |
| Strap lug: 100 N (10 kg) pull from the strap | 0.52 mm | 42.3 / 81.9 MPa | ×2.0 | About 200 N (20 kg) to break; the peak is at a sharp inside corner |

With 5.4 N per finger, the dome takes about 11 N (a firm thumb press) to click on and about 25 N to pull off with a fingernail or coin. That is about twice the hand estimate in `fit_check/strength.py`, which treats each finger as a simple beam fixed at its root; the real root is stiffer.

## Drop tests (20 December 2026)

The whole watch falls 1 m (about the height of a wrist when standing) onto a perfectly hard floor. Base, lid and dome are joined into one body, as the four screws hold them, and the electronics add 22 g: 55 % on the four posts (board, screen and SuperMini) and 45 % on the floor (battery, charger, clock and motor). The watch weighs 47 g in the model.

How it works: time is cut into steps of 0.07 microseconds. At every step each cube corner gets a force from its stretched neighbours, and from the floor if it has gone into it, and Newton's second law moves it on. The stress waves really travel through the plastic, so nothing is assumed about where the force goes. Cubes are 0.4 mm here (about 340,000 of them), so thin walls are only two or three cubes thick: treat the stresses as good to about a third.

"Safe height" says how far the stress would let it fall before the top 0.1 % reached the resin's bending strength, using the rule that stress grows with landing speed (the square root of the height).

| Lands on | On the floor for | Peak floor force | Highest pulling stress (top 0.1 % / peak) | Safety | Safe height |
|---|---|---|---|---|---|
| Flat on its back | 165 µs | 44,500 N | 35.1 / 85.9 MPa | ×2.5 | 6.0 m |
| Face down: the dome lands first | 1,067 µs | 800 N | 34.7 / 113.7 MPa | ×2.5 | 6.1 m |
| A bottom corner | 694 µs | 955 N | 20.1 / 57.8 MPa | ×4.3 | 18 m |
| Its long bottom edge, the strap lug side | 700 µs | 837 N | 38.7 / 77.3 MPa | ×2.2 | 4.9 m |
| Its right side (the SuperMini's USB opening) | 302 µs | 9,050 N | 37.0 / 125.4 MPa | ×2.3 | 5.4 m |
| The end of a strap lug | 477 µs | 1,470 N | 29.1 / 84.6 MPa | ×3.0 | 8.7 m |

What this says:
- **1 m drops:** every landing keeps the top 0.1 % of stress under half the resin's strength. The long bottom edge is the weakest landing, at ×2.2.
- **The flat landings** (back and side) hit very hard for a very short time, because a perfectly flat face meets a perfectly hard floor all at once. A real floor gives a little and a real watch never lands perfectly flat, so those are worst cases.
- **The battery:** none of the highest-stress spots is on the battery bay. They are on the outer walls, the corner posts and the edges of the openings.
- **Sharp inside corners:** the peak column, at sharp inside corners where walls meet, reaches 77 to 125 MPa, around and above the resin's 86 MPa. Those numbers grow as the cubes get smaller, so they are not exact, but they point at where a crack would start in a hard drop. Rounding those inside corners (a 0.5 to 1 mm fillet) would lower them; that is a change to the case to decide on, not made here.
- **The dome** stays on its foot in a face-down landing. In this model it is joined to the lid; a real snap-on dome can also unclip in a hard knock, which is how it is meant to give way.

## What it does not cover

- **Brittle cracking.** The drop tests follow the plastic while it springs; they do not model a crack once it starts. This resin is about as brittle as acrylic (notched impact strength 28 J/m), so treat the sharp-corner peaks with care.
- **Exact numbers at sharp corners.** Stress at a sharp inside corner keeps rising as the cubes get smaller, so the peak column is a warning, not a value. The top 0.1 % column is steadier.
- **Heat and sunlight.** The resin softens at 53 °C.
- **Printing errors.** It uses the exact shapes in the files. A real print can be 0.1 mm off.

## The radar base (27 December 2026)

With the radar bay (`RADAR=1 sh enclosure/fit_check/run.sh` first), four more cases check the bay at the left end:
`bay_roof`, `bay_wall`, `drop_bay_end` and `drop_bay_corner`.

| Case | Result | Safety |
|---|---|---|
| Bay roof: 50 N (5 kg) thumb press in its middle | moves 0.036 mm, 3.4 / 5.5 MPa | ×25 |
| Bay end wall: 50 N thumb press on the bar above the 14 × 14 mm hole | moves 0.18 mm (the radar is 0.5 mm behind it), 4.8 / 10.9 MPa | ×17.8 |
| 1 m drop onto the bay's end wall | 34.0 / 158 MPa, the peak at a sharp inside corner by the right-hand bottom post, not in the bay | ×2.5 (safe to 6.4 m) |
| 1 m drop onto the bay's bottom corner | 16.2 / 43.8 MPa | ×5.3 |

The bay is as strong as the rest of the case: the weakest landings are still the plain case's own (×2.2 to ×2.5).


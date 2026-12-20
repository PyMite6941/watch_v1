# forcesim: a force simulation of the Watch V1 case

`forcesim` pushes on the real case files and works out how far each part bends and how hard the plastic is being stressed. It is written in Rust with no libraries, so it builds in seconds and runs on an ordinary laptop or a small cloud machine.

```
sh enclosure/fit_check/run.sh                                                   # makes the assembled STL files it reads
cargo run --release --manifest-path enclosure/forcesim/Cargo.toml -- all          # every case, about 9 minutes on 4 cores
cargo run --release --manifest-path enclosure/forcesim/Cargo.toml -- dome_press   # one case
```

Cases: `verify`, `dome_press`, `dome_pen`, `snap_finger`, `window_press`, `floor_press`, `lug_pull`, `all`.

## How it works

This is the finite element method, the same idea that big engineering programs use, kept small enough to read in one sitting (`src/main.rs`):

1. **Voxels.** The STL file is cut into tiny cubes, 0.08 to 0.2 mm on a side. For each column of cubes, a straight line is shot up through the part and the program counts how many times it crosses the surface. An odd count below a cube's centre means the cube is inside the plastic.
2. **Elements.** Each solid cube becomes an 8-corner "brick". Its stiffness, a 24 × 24 table that says how hard each corner pushes back when any corner moves, comes from Hooke's law for the resin (stiffness 2,100 MPa) and is the same for every cube, so it is worked out once.
3. **Loads and supports.** Some corners are held still (for example the dome's foot, which sits on the lid). A force is shared between other corners, or they are moved a set distance (the snap finger's hook).
4. **Solving.** Every corner must balance: the springs of all the cubes around it add up to the force on it. With up to 1.5 million unknowns, the program never builds the giant table. It uses conjugate gradients, which only ever needs "push on every corner and see what comes back", done cube by cube on every CPU core.
5. **Stress.** From how much each cube stretched, Hooke's law gives its stress. Resin breaks where it is pulled apart, so the table uses the largest pulling stress (the "first principal stress"). The program ignores cubes that touch a held or loaded corner, because the stress right there depends on how the model applies the load, not on the part. It reports the top 0.1 % of what is left, and the peak.

`verify` checks the method against a case with a known answer: a 20 × 2 × 2 mm resin beam held at one end, with 1 N at the other. Beam theory says its end moves 0.952 mm; the simulation gives 0.940 mm, 1.3 % less.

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

## What it does not cover

- **Drops and knocks.** This is a slow, steady push. A drop onto tile is a sharp impact, and this resin is about as brittle as acrylic (notched impact strength 28 J/m), so a corner can chip.
- **Exact numbers at sharp corners.** Stress at a sharp inside corner keeps rising as the cubes get smaller, so the peak column is a warning, not a value. The top 0.1 % column is steadier.
- **Heat and sunlight.** The resin softens at 53 °C.
- **Printing errors.** It uses the exact shapes in the files. A real print can be 0.1 mm off.

# Case fit check, board r7 (December 2026)

This page is a check of the case files in `stl/` against board r7 (the 1.3" colour screen). They were tested against a 3D model of the whole watch: the board with every part at its real size, the screen on its printed stand, the battery in its bay, the charger, the clock module, the motor and the screws. You can run the check yourself with `sh enclosure/fit_check/run.sh` (what it needs is at the top of that file). To check a board file other than `hardware/kicad/watch_v1.kicad_pcb`, run `BOARD=path/to/board.kicad_pcb sh enclosure/fit_check/run.sh`.

![The whole watch cut in half](fit_check/pictures/cutaway.png)

## What changed for r7

1. **The screen sits on a printed stand.** `screen_stand.stl` is two rails and a cross brace, 4.5 mm tall. Two pegs drop into holes H5 and H6, and two notches clear the SuperMini's pins. The resistors under the screen lie flat (2.5 mm), so the module clears them by 2 mm.
2. **The party-mode dome sits top right and snaps on from outside** (see [The snap-on dome](#the-snap-on-dome-december-2026) below). It was first made bigger and moved top right: The half-hexagon is now 10.4 mm across its flat sides and stands 3.6 mm above the lid (on r6 it was 6.8 mm across and 2.6 mm tall). It sits over the LED at board position (50.4, 10.5), with its flat sides facing left and right. The ring under the lid is trimmed on the right and round the lid's screw boss so it fits in the corner. The dome's sloping walls are 0.8 mm measured square to the slope.
3. **The accessory socket J4 opens through the left wall,** in an opening just above the charger's USB opening (board y 25.2 to 33.8, 5.6 mm tall). There is no longer a hole in the lid for it.
4. **The battery bay moved to the top right of the floor,** beside the clock module and above the charger. It is still a closed box with a press-in cover.
5. **The motor lies on the floor under the SuperMini,** at board position (43, 29). The SuperMini's chips are 2.5 mm above it.
6. **C1 and C2 were turned on edge on the board.** Lying the other way, their 5 mm discs ran 0.4 mm under the screen and its stand, which the check showed as a collision. `gen_pcb.py` now checks every capacitor's disc against the screen and stand, the way it already checked the transistors.
7. **The battery can be swapped.** Its wires now end in a 2-pin 1.25 mm plug instead of being soldered to the charger. The joined plug lies flat on the floor in a 4.6 × 13 × 3.6 mm space between the battery bay and the motor, just right of the charger, with a 1.5 mm rail on its right. The bay's wire notch moved to the bottom corner of its left wall, so the wires drop straight down to the plug. How to change the cell is in [BUILD_GUIDE.md](../docs/BUILD_GUIDE.md#changing-the-battery).

## What fits (gaps in mm, with the default part sizes)

| Part | Next to | Gap |
|---|---|---|
| Screen glass top | lid | 2.7 |
| Screen module | tallest flat resistor | 2.0 |
| Screen module | J5 header plastic | 2.0 |
| Screen module | Q3, the nearest transistor | 0.38 |
| Screen module | C1 and C2 | 0.86 |
| Screen stand rails | resistors R1 and R22 | 0.3 |
| Button stems | lid holes | 0.34 |
| Party LED | dome | 1.9 |
| Q4 and C5, beside the LED | dome's fingers | 1.4 or more |
| Screen module | dome's left finger | 1.97 |
| Light sensor | lid | 0.39 |
| Accessory socket J4 | left wall opening | 0.28 |
| SuperMini USB-C | right wall | 2.0 |
| SuperMini chips | motor | 2.46 |
| SuperMini board | battery bay | 0.43 |
| Battery (25 × 12 × 5 + 0.4 foam) | bay walls | 0.25 |
| Battery | cover plug | 0.2 |
| Cover pillars | PCB underside | 0.3 |
| Clock module | battery bay | 3.0 |
| Charger board | battery bay | 2.95 |
| Charger board (17.5 mm wide) | corner post | 0 (touching, still fits) |
| Charger board | its rails | 0.3 |
| Battery plug | charger board | 0.7 |
| Battery plug | battery bay (room for the wires) | 2.2 |
| Battery plug | its rail | 0.3 |
| Battery plug | motor | 4.0 |
| Battery plug | SuperMini above it | 3.9 |

No part collides with another, and the lid only touches the base at the wall top. Both USB openings line up with their sockets. In the check, 400 rays fired in random directions from inside the cell all hit the bay or its cover. Each screw head sits inside its counterbore, and about 5 mm of thread grips the lid.

![Inside, lid off](fit_check/pictures/inside_angle.png)
![What lies on the floor: charger (blue), clock module (purple), battery bay (white), motor (yellow)](fit_check/pictures/floor_layout.png)

## Sizes that must be right when you build it

- **Screen module:** 27.8 × 39.2 mm board, 7 pins along one short edge. The window in the lid is placed from sellers' drawings, so measure where the lit area sits on yours and set `display_center` in `enclosure.scad`. With a clear lid a small error only shifts the frame round the picture.
- **Resistors under the screen:** flat on the board, no more than 2.5 mm tall.
- **C1 to C5:** small 100 nF discs, about 5 mm across, standing on their legs no more than 7.5 mm tall.
- **Battery:** no bigger than 25.5 × 12.6 mm, and 5.2 mm thick with its foam.
- **Battery plug:** a 1.25 mm pitch 2-pin pair (Molex PicoBlade style). Plugged together it must fit in 4.6 × 13 × 3.6 mm. A bigger 2.0 mm "JST PH" pair (6 × 4.5 mm across) does not fit there.
- **Clock module:** take its 5-pin socket off, or it is 12 mm tall and does not fit. Without the socket it is about 4 mm, and it lies on the floor at the top left.
- **Motor:** a 10 mm coin motor, 3 mm thick, glued flat on the floor under the SuperMini.
- **Q5's legs on the back:** trim them short. Their solder joints end 0.1 mm from the SuperMini's header.
- **Charger board:** 17.5 mm wide just fits. A wider board needs its edge sanded.

## Thin spots that remain (fine on an FDM printer, may be flagged by a resin service)

- The ring of plastic round each screw counterbore is 0.55 mm. This comes from the original design.
- The battery bay walls and its cover plate are exactly 0.8 mm. The dome's walls are now 1.0 mm and its top 1.2 mm, and its fingers 0.8 mm.

## The snap-on dome (December 2026)

Until now the dome was held by a ring under the lid, so it only came off with the lid unscrewed, and a press on the dome went straight onto the LED's tip. It now snaps on and off from outside.

![The dome cut in half through the LED: fingers clicked under the skirts](fit_check/pictures/snap_cut.png)

- **How it holds.** The dome stands on a 12 mm foot on the lid's top face. Below the foot, a hexagonal stem goes down through the lid's 10.8 mm hole. Two spring fingers on the stem's left and right flats carry on below the lid, past two short skirts that hang 3.5 mm under the lid, and end in small hooks that click under the skirts.
- **On and off.** Push it straight down: the hooks' 30° lead-in bends each finger 0.25 mm and it clicks home at about 11 N (a firm thumb press). It pulls off at about 25 N (2.5 kg) with a fingernail or coin in the notch under its right foot. These figures are from the force simulation ([`forcesim/`](forcesim/README.md)); the simple beam sum in `enclosure.scad` gives about 7 N and 15 N. The 50° catch slope means a knock on its side well over 25 N is needed to unclip it, and it unclips rather than breaking.
- **Will the resin take it?** Each finger is 5.0 × 0.8 mm and 4.7 mm long and bends 0.25 mm. The simulation puts the most stretched spot, at the finger's root, at 1.5 % (the simple beam sum says 1.4 %). JLC3DP's 8001 resin stays springy to about 2.3 % (48 MPa ÷ 2,100 MPa) and breaks at 12 %, so it can be clicked on and off many times. `enclosure.scad` refuses to export a finger whose beam sum passes 1.5 %.
- **Fit, from the model** (`fit_check/snap.py`): no overlap between dome and lid. With the hooks clicked in, it can lift 0.05 mm before the hooks catch, cannot move down at all (the foot is on the lid), and slides 0.07 mm left or right and 0.23 mm front or back. Printing errors of ±0.1 mm still leave at least 0.15 mm of hook under each skirt.
- **Room inside.** The skirts and fingers clear every part: C5 by 1.4 mm, the screen module by 1.97 mm, the LED by 1.9 mm. A finger still has 1.6 mm between it and the LED when it bends.

## Strength (December 2026)

`fit_check/strength.py` works these out by hand with standard plate and beam formulas, using JLC3DP's figures for 8001 resin (flexural strength 86 MPa, tensile 48 MPa, notched impact 28 J/m). The force simulation in [`forcesim/`](forcesim/README.md) then pushed on the real case files; its safety figures are in the last column. Both are estimates, not a test: treat the weakest ones as the places to be careful.

| What | Load | By hand | Simulation |
|---|---|---|---|
| Dome top, fingertip press | 50 N (5 kg) | 14 MPa, safety ×6.2 | 7.2 MPa, safety ×12 |
| Dome top, pen-tip press | 20 N (2 kg) | 23 MPa, safety ×3.8 | 10.8 MPa, safety ×8 |
| Screen window (now 1.2 mm, was 0.8) | 50 N (5 kg) thumb | 26 MPa, safety ×3.3 | 26 MPa, safety ×3.3; the screen glass is 3.1 mm below |
| Floor under the battery, hard press on the back | 50 N (5 kg) | safety ×3.2, bends 0.16 mm | safety ×5.5, bends 0.18 mm; the cell has 0.4 mm of foam |
| Floor under the battery, pushed through by a pin | 0.5 mm pin | needs about 72 N (7 kg); a 1 mm nail about 145 N | not simulated |
| Strap lug | strap pull | breaks at about 157–236 N (16–24 kg) | breaks at about 200 N (20 kg) |

The battery has the case floor under it, the bay walls and then the 2 mm case wall round it, and the bay cover, the PCB and the lid over it.

**Drops (December 2026).** The force simulation also drops the whole watch (47 g with its electronics) 1 m onto a hard floor in six ways: on its back, face down, on a corner, on its long edge, on its right side and on a strap lug. Every landing keeps the top 0.1 % of stress under half the resin's strength; the weakest is the long bottom edge, at ×2.2 (safe to about 4.9 m by the same rule). The highest stresses land on the outer walls, corner posts and edges of openings, never on the battery bay. The peaks at sharp inside corners reach about the resin's strength, so that is where a crack would start in a very hard drop; rounding those corners is an option. Details in [`forcesim/README.md`](forcesim/README.md#drop-tests-20-december-2026). The resin starts to soften at 53 °C, so the watch must not be left in a car in the sun.

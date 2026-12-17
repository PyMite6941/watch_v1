# Case fit check, board r7 (December 2026)

This page is a check of the case files in `stl/` against board r7 (the 1.3" colour screen). They were tested against a 3D model of the whole watch: the board with every part at its real size, the screen on its printed stand, the battery in its bay, the charger, the clock module, the motor and the screws. You can run the check yourself with `sh enclosure/fit_check/run.sh` (what it needs is at the top of that file). To check a board file other than `hardware/kicad/watch_v1.kicad_pcb`, run `BOARD=path/to/board.kicad_pcb sh enclosure/fit_check/run.sh`.

![The whole watch cut in half](fit_check/pictures/cutaway.png)

## What changed for r7

1. **The screen sits on a printed stand.** `screen_stand.stl` is two rails and a cross brace, 4.5 mm tall. Two pegs drop into holes H5 and H6, and two notches clear the SuperMini's pins. The resistors under the screen lie flat (2.5 mm), so the module clears them by 2 mm.
2. **The party-mode dome is bigger and sits top right.** The half-hexagon is now 10.4 mm across its flat sides and stands 3.6 mm above the lid (on r6 it was 6.8 mm across and 2.6 mm tall). It sits over the LED at board position (50.4, 10.5), with its flat sides facing left and right. The ring under the lid is trimmed on the right and round the lid's screw boss so it fits in the corner. The dome's sloping walls are 0.8 mm measured square to the slope.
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
| Party LED | dome | 0.54 |
| Q4 and C5, beside the LED | dome ring | 2.2 or more |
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
- The battery bay walls, its cover plate and the dome's walls are exactly 0.8 mm.

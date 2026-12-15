# Case fit check (December 2026)

This page is a check of the case files in `stl/`. They were tested against a 3D model of the whole watch: the board with every part at its real size, plus the battery, the charger, the clock module, the motor and the screws. You can run the check yourself with `sh enclosure/fit_check/run.sh` (what it needs is at the top of that file).

![The whole watch cut in half through the battery](fit_check/pictures/cutaway.png)

## What was wrong, and is now fixed

1. **The base had no screw holes.** In the old `base.stl`, the 1.6 mm floor covered all four holes, so the screws had nowhere to go in. The reason was the order of the steps in `base()`: the holes were cut, and then the posts and the charger rails were added on top, which filled them in again. Now `base()` builds the body first and cuts the screw paths last, so nothing can close them.
   ![Base from below, before and after](fit_check/pictures/screw_holes_before_after.png)
2. **Three walls were thinner than a resin printer allows.** JLC3DP's smallest resin wall is 0.8 mm, so all three are now 0.8 mm:
   - the clear skin over the display, which was 0.4 mm;
   - the floor of the pocket for the display's pins, which was 0.6 mm;
   - the strip under the charger's USB opening, which was 0.65 mm.

## What fits (gaps in mm, with the default part sizes)

| Part | Next to | Gap |
|---|---|---|
| Display top | lid | 0.58 |
| Button stems | lid holes | 0.34 |
| RGB LED | light dome | 0.54 |
| Accessory socket J4 | lid | 0.7 |
| Tallest resistors (R11, R12, R14) | dome ring | 1.2 |
| C4 | lid boss | 0.3 |
| SuperMini board | battery bay wall | 0.38 |
| Trimmed legs under the board | battery bay roof | 1.38 |
| Battery (25 × 12 × 5 + 0.4 foam) | bay roof | 0.2 |
| Charger board (17.5 mm wide) | corner post | 0 (touching, still fits) |
| Charger board | its rails | 0.3 |

No part collides with another. Both USB openings line up with their sockets (less than 0.05 mm off). Each screw head sits 0.9 mm inside its counterbore, and about 5 mm of thread grips the lid.

![Inside, lid off](fit_check/pictures/inside_angle.png)
![What lies on the floor: charger (blue), battery bay, clock module (purple), motor (yellow)](fit_check/pictures/floor_layout.png)

## Sizes that must be right when you build it

- **Battery:** no bigger than 25.5 × 12.6 mm, and 5.2 mm thick with its foam. A 26.5 mm long cell hits the charger, and a 5.5 mm thick one hits the bay roof.
- **Clock module:** take its 5-pin socket off, or it is 12 mm tall and does not fit. Without the socket it is about 4 mm, and it lies on the floor near J1.
- **Motor:** flat on the floor under U2.
- **Resistors:** at most 9 mm tall above the board. At 10 mm they touch the dome ring.
- **Charger board:** 17.5 mm wide just fits. A wider board needs its edge sanded.

## Thin spots that remain (fine on an FDM printer, may be flagged by a resin service)

- The LED dome's walls are 0.6 mm, and the lid strip between the dome's hole and the display window is 0.6 mm. Making them thicker would push the LED off the window.
- The light-sensor hole overlaps the display window by 0.35 mm, which leaves a thin sliver. With a clear lid you can set `ldr_hole_d = 0`, because the sensor sees through the plastic.
- The ring of plastic round each screw counterbore is 0.55 mm. This comes from the original design.
- The battery bay walls are exactly 0.8 mm.

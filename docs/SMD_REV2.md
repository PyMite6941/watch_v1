# Board r8: the surface-mount watch

r8 is the same circuit as r7 with the 29 small parts swapped for surface-mount ones, all on the
**top** side of the board. You spread solder paste through a stencil, place the parts with
tweezers, and a hot plate or reflow oven solders them in one pass. Hand soldering drops from
about 151 joints to about 45. The firmware does not change: every part keeps its job and its pins.

The circuit is still described in [`hardware/scripts/design.py`](../hardware/scripts/design.py);
this page only lists what changed and how to build it.

## What changed

| Ref | r7 (through-hole) | r8 (surface-mount) | LCSC / JLCPCB part | Notes |
|---|---|---|---|---|
| R1-R10, R13, R18-R20, R22, R23 (16) | ¼ W axial | 0805, same values | pick parts marked **Basic** in JLCPCB's library | 0805 (2.0 x 1.25 mm) is the easiest size to place by hand |
| C1-C5 | 100 nF disc | 100 nF 0805 | C49678 (Basic) | |
| Q1, Q3, Q5 | 2N2222, TO-92 | MMBT3904, SOT-23 | C20526 (Basic) | **Pin order is now B-E-C** (pin 1 base, 2 emitter, 3 collector) |
| Q2, Q4 | 2N3906, TO-92 | MMBT3906, SOT-23 | look up a current listing | Same B-E-C order |
| D1 | 1N5819 | B5819W, SOD-123 | C8598 | 40 V, 1 A Schottky; the small package fits between the light sensor and the screen |
| D2 | 1N4148 | 1N4148WS, SOD-323 | C2128 | |
| D3 | WS2812D-F5, 5 mm round | WS2812B, 5 x 5 mm | C114586 (WS2812B-B/W) | Pads 1 VDD, 2 DOUT, 3 VSS, 4 DIN. Still sends green, red, blue, so `rgbLedWrite` works as before |
| FID1-FID3 | - | 1 mm fiducials | - | Copper dots for lining up a stencil jig or a pick-and-place camera |

**Unchanged (still hand-soldered, about 45 joints):** U1 SuperMini (16), J5 screen header (7),
J4 accessory socket (6), J1-J3 wire pads (about 10), R21 light sensor (2), SW1 and SW2 (4).
The two buttons stay through-hole because their 13 mm stems reach the lid.

**Check before ordering:** stock and Basic/Extended status change often. Part numbers above were
read from JLCPCB's part pages in December 2026.

## Things to check on the case

- The WS2812B is about 1.6 mm tall instead of a 5 mm round LED on a spacer, so it sits lower
  under the half-hexagon dome. The light still reaches the dome, but `enclosure/enclosure.scad`
  may want a short light pipe or a lower dome. Print a test lid.
- The surface-mount parts under the screen are lower than the old flat resistors, so the screen
  stand has more room, not less.

## Building one

1. Order 5 boards **plus a stencil** from JLCPCB (frameless is fine). The stencil only needs the top side.
2. Buy the parts in packs from LCSC (or have JLCPCB place them: see below).
3. Tape the board into a 3D-printed frame the same thickness as the board, line up the stencil
   on the fiducials, and spread lead-free paste across it once with a card.
4. Place the parts with tweezers. Watch the direction of Q1-Q5 (single leg = collector),
   D1 and D2 (band = cathode, pin 1) and D3 (cut corner = pad 1).
5. Reflow on a hot plate or in an oven, following the paste's temperature curve.
6. Hand-solder the through-hole parts, then test with the usual firmware and self-test.

**Factory option:** every r8 surface-mount part is a normal JLCPCB library part, so JLCPCB's
Economic assembly can place them instead of you. The through-hole parts are still soldered by hand.

## Routing

The board is placed by `gen_pcb.py` and routed by the "Route the board" workflow, as before.
Pushes to the `smd-rev2` branch run it, and the routed board lands on the `routed-smd-rev2` branch.

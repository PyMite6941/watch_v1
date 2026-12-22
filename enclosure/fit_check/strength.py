"""Rough strength sums for the printed case in JLC3DP's clear 8001 resin.
Hand calculations with standard plate and beam formulas (Roark / Timoshenko), not a simulation:
treat them as a guide to where the case is strong and where it is weakest. Sizes are from enclosure.scad.
Material (JLC3DP's 8001 resin page, read 19 Dec 2026): tensile strength 48 MPa, elongation at break 12 %,
flexural strength 86 MPa, flexural modulus 2,100 MPa, notched Izod 28 J/m, heat deflection 53 C."""
from math import pi, log, sqrt
E, nu, flex, tens = 2100.0, 0.35, 86.0, 48.0
shear = 0.6 * tens                     # usual estimate of shear strength from tensile strength
rows = []
def row(what, load, result, sf): rows.append((what, load, result, sf))

# 1. Dome top, pressed: hexagonal top plate 6 mm across, 1.2 mm thick, on the dome's walls (taken as a round plate, edge free to turn: the weaker case)
a, t = 3.0, 1.2
P = 50.0; s = 3 * (3 + nu) * P / (8 * pi * t * t)
row("Dome top, fingertip press", "50 N (5 kg)", f"{s:.0f} MPa", flex / s)
P = 20.0; r0 = 0.5; s = 3 * P / (2 * pi * t * t) * ((1 + nu) * log(a / r0) + 1)
row("Dome top, pen-tip press", "20 N (2 kg)", f"{s:.0f} MPa", flex / s)
# 2. The press goes through the dome's foot into the lid: hexagonal ring 12 mm outside, 10.8 mm hole
area = sqrt(3) / 2 * (12.0 ** 2 - 10.8 ** 2)
row("Dome foot bearing on the lid", "50 N", f"{50 / area:.1f} MPa on {area:.0f} mm2", flex / (50 / area))
# 3. Side knock that would pop the dome off: one finger holds about half the pull-off force (snap check)
hold_one = 15.2 / 2; F = hold_one * (6.0 + 5.4) / 3.6
row("Side knock at the dome's top before it pops off (it unclips, it does not break)", f"about {F:.0f} N", "dome comes off", None)
# 4. Display window: clear skin 1.2 mm thick over a 25.6 mm square, edges joined to the lid; thumb pad 8 mm across
t, a, r0 = 1.2, 25.6 / 2, 4.0
D = E * t ** 3 / (12 * (1 - nu * nu))
for P, lab in ((20.0, "20 N (2 kg)"), (50.0, "50 N (5 kg)")):
    s = 3 * P / (2 * pi * t * t) * ((1 + nu) * log(a / r0))        # round plate, clamped edge, load spread over r0
    w = P * a * a / (16 * pi * D)                                     # centre deflection, clamped round plate
    row(f"Display window, thumb press", lab, f"{s:.0f} MPa, bends {w:.2f} mm (screen glass is 3.1 mm below)", flex / s)
# 5. Battery from below: case floor 1.6 mm under the cell. A pin has to shear a plug of floor out to get through
for d, lab in ((0.5, "pin 0.5 mm"), (1.0, "nail or pen tip 1 mm")):
    F = shear * pi * d * 1.6
    row(f"Floor under the battery, pushed through by a {lab}", f"needs about {F:.0f} N ({F / 9.81:.0f} kg)", "-", None)
# 6. Floor panel under the cell, between the bay walls (12.6 x 25.5 mm, 1.6 mm), hard press on the back of the watch
t, a = 1.6, 12.6
D = E * t ** 3 / (12 * (1 - nu * nu)); P = 50.0
w = 0.01651 * P * a * a / D                                           # simply supported rectangle, b/a = 2, centre load
s = 3 * P / (2 * pi * t * t) * ((1 + nu) * log(2 * a / (pi * 2.0)) + 1)
row("Floor under the battery, press on the back", "50 N (5 kg)", f"{s:.0f} MPa, bends {w:.2f} mm (the cell has 0.4 mm of foam)", flex / s)
# 7. Strap lug: bar 3.0 x 3.5 mm across a 23 mm strap slot, ends joined to the case (pull spread along the bar)
L, b, h = 23.0, 3.0, 3.5
Z = h * b * b / 6
P_break = flex * Z * 12 / L                                          # fixed ends; with free-turning ends it is 2/3 of this
row("Strap lug, pulled by the strap", f"breaks at about {P_break * 2 / 3:.0f}-{P_break:.0f} N ({P_break * 2 / 3 / 9.81:.0f}-{P_break / 9.81:.0f} kg)", "-", None)

w1 = max(len(r[0]) for r in rows)
for what, load, res, sf in rows:
    print(f"{what:<{w1}}  {load:<38} {res:<60} {'safety x' + format(sf, '.1f') if sf else ''}")
print("Heat: the resin starts to soften at 53 C. A car in the Bangkok sun gets hotter than that: do not leave the watch on a dashboard.")

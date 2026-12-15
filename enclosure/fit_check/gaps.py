import sys
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.py")).read().split('if __name__')[0])
S = {k: v[0] for k, v in solids.items()}
def gap(a, b, search=4.0):
    sa = S[a] if isinstance(a, str) else a; sb = S[b] if isinstance(b, str) else b
    if (sa ^ sb).volume() > 1e-3: return "OVERLAP"
    return round(sa.min_gap(sb, search), 2)
base, lid, dome = S["case base"], S["case lid"], S["LED dome"]
rows = [
 ("Display top to lid underside", gap("DS1 display", "case lid")),
 ("Button 1 stem to lid hole (side)", gap("SW1 button", "case lid")),
 ("Button 2 stem to lid hole (side)", gap("SW2 button", "case lid")),
 ("RGB LED to light dome", gap("D3 RGB LED", "LED dome")),
 ("Light sensor to lid", gap("R21 light sensor", "case lid")),
 ("Accessory socket to lid", gap("J4 accessory socket", "case lid")),
 ("R14 (beside LED) to dome ring", gap("R14 resistor", "LED dome")),
 ("R17 (beside LED) to dome ring", gap("R17 resistor", "LED dome")),
 ("R11 to dome ring", gap("R11 resistor", "LED dome")),
 ("R12 to dome ring", gap("R12 resistor", "LED dome")),
 ("R1 (top edge row) to lid", gap("R1 resistor", "case lid")),
 ("C4 to lid boss", gap("C4 capacitor", "case lid")),
 ("Transistors to lid", min(gap(f"Q{i} transistor", "case lid") for i in range(1, 6))),
 ("SuperMini USB-C to wall", gap("U1 USB-C socket", "case base")),
 ("SuperMini board to battery bay", gap("U1 SuperMini board", "case base")),
 ("SuperMini parts to battery bay", gap("U1 chips", "case base")),
 ("Chip U3 to charger board", min(gap("U3 chip", "charger USB-C socket"), gap("U3 chip", "charger chips"))),
 ("Chip U2/U3 to clock module", min(gap("U2 chip", "DS3231 clock module"), gap("U3 chip", "DS3231 clock module"))),
 ("Chip U2/U3 to motor", min(gap("U2 chip", "vibration motor"), gap("U3 chip", "vibration motor"))),
 ("Clock module to SuperMini", gap("DS3231 clock module", "U1 SuperMini board")),
 ("Charger USB-C to left wall", gap("charger USB-C socket", "case base")),
]
for name, g in rows: print(f"{name:40s} {g}")
# lid onto base: they touch only at the wall top
print("lid/base overlap volume", round((lid ^ base).volume(), 3))
print("--- measured on their own (wall-touching parts read 0 above, so they are measured here)")
post_h3 = base ^ cyl(3, 41, 6.0, 1.7, 11.0)
print("charger board (17.5 wide) to post at hole 3", gap("charger board", post_h3))
print("charger 17.0 wide to post", gap(box(-0.5, 29.5-8.5, 27.5, 29.5+8.5, FLOOR, FLOOR+1.2), post_h3))
rails = base ^ box(3, 18, 24, 41, 1.7, 5) - cyl(3, 41, 6.2, 0, 12)
print("charger board to rails", gap("charger board", rails))
# ---- battery bay: box + press-in cover
cover = S["battery cover"]; c = S["battery (with foam)"]
print("battery top to cover plug", gap(c, cover))
print("battery to bay walls", gap(c, base ^ box(27, 24, 56, 40, 1.7, 9.0)))
print("cover pillars to PCB underside", gap(cover, "PCB"))
print("cover to trimmed legs", gap(cover, "trimmed legs (under)"))
print("charger board to bay end wall", gap("charger board", base ^ box(27.6, 24, 29, 40, 1.7, 9.0)))
# is the cell boxed in? rays from points on the cell, in every direction, must hit the base or the cover
import trimesh, numpy as np
shell = trimesh.util.concatenate([trimesh.load("base.stl"), trimesh.load("cover_asm.stl")])
lo, hi = np.array(c.bounding_box()[:3]), np.array(c.bounding_box()[3:])
rng = np.random.default_rng(1)
pts = lo + (hi - lo) * rng.uniform(0.05, 0.95, (400, 3))
dirs = rng.normal(size=(400, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
hit = shell.ray.intersects_any(pts, dirs)
esc = pts[~hit]
print(f"rays from the cell that escape the bay: {len(esc)} of 400",
      "(all through the wire notch)" if len(esc) and np.all(esc[:, 2] < FLOOR + 3) else "")

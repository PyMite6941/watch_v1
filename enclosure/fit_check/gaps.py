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
 ("Screen glass top to lid underside", gap("screen glass", "case lid")),
 ("Screen module to lid lip / walls", gap("screen module PCB", "case base")),
 ("Screen module to tallest resistor", min(gap("screen module PCB", f"{r} resistor") for r in P if r.startswith("R") and r != "R21")),
 ("Screen module to J5 header plastic", gap("screen module PCB", "J5 screen header")),
 ("Screen module to Q3 (nearest transistor)", gap("screen module PCB", "Q3 transistor")),
 ("Screen module to C1/C2 (tall discs)", min(gap("screen module PCB", "C1 capacitor"), gap("screen module PCB", "C2 capacitor"))),
 ("Screen stand to resistors", min(gap("screen stand", f"{r} resistor") for r in P if r.startswith("R") and r != "R21")),
 ("Screen stand to J5", gap("screen stand", "J5 screen header")),
 ("Button 1 stem to lid hole (side)", gap("SW1 button", "case lid")),
 ("Button 2 stem to lid hole (side)", gap("SW2 button", "case lid")),
 ("RGB LED to light dome", gap("D3 RGB LED", "LED dome")),
 ("Q4 (beside LED) to dome ring", gap("Q4 transistor", "LED dome")),
 ("C5 (beside LED) to dome ring", gap("C5 capacitor", "LED dome")),
 ("Screen module to dome ring", gap("screen module PCB", "LED dome")),
 ("Light sensor to lid", gap("R21 light sensor", "case lid")),
 ("Accessory socket to lid", gap("J4 accessory socket", "case lid")),
 ("Accessory socket to left wall", gap("J4 accessory socket", "case base")),
 ("C4 to lid", gap("C4 capacitor", "case lid")),
 ("Transistors to lid", min(gap(f"Q{i} transistor", "case lid") for i in range(1, 6))),
 ("SuperMini USB-C to wall", gap("U1 USB-C socket", "case base")),
 ("SuperMini chips to motor", gap("U1 chips", "vibration motor")),
 ("SuperMini USB-C to motor", gap("U1 USB-C socket", "vibration motor")),
 ("SuperMini board to battery bay", gap("U1 SuperMini board", "case base")),
 ("Motor to charger", min(gap("vibration motor", "charger board"), gap("vibration motor", "charger wire joints"))),
 ("Clock module to battery bay", gap("DS3231 clock module", "case base")),
 ("Clock module to charger", gap("DS3231 clock module", "charger board")),
 ("Clock module to wire joints J1", gap("DS3231 clock module", "J1 wire joints")),
 ("Charger USB-C to left wall", gap("charger USB-C socket", "case base")),
 ("Battery plug to charger board", min(gap("battery plug", "charger board"), gap("battery plug", "charger wire joints"))),
 ("Battery plug to motor", gap("battery plug", "vibration motor")),
 ("Battery plug to SuperMini", min(gap("battery plug", "U1 chips"), gap("battery plug", "U1 SuperMini board"), gap("battery plug", "U1 SuperMini headers"))),
 ("Battery plug to trimmed legs", gap("battery plug", "trimmed legs (under)")),
]
for name, g in rows: print(f"{name:42s} {g}")
# lid onto base: they touch only at the wall top
print("lid/base overlap volume", round((lid ^ base).volume(), 3))
print("--- measured on their own (wall-touching parts read 0 above, so they are measured here)")
post_h3 = base ^ cyl(3, 41, 6.0, 1.7, 11.0)
print("charger board (17.5 wide) to post at hole 3", gap("charger board", post_h3))
rails = base ^ box(3, 18, 24, 41, 1.7, 5) - cyl(3, 41, 6.2, 0, 12)
print("charger board to rails", gap("charger board", rails))
bay = base ^ box(24.5, 3.0, 53.0, 18.5, 1.7, 9.0)
print("battery to bay walls", gap("battery (with foam)", bay))
print("clock module to bay wall", gap("DS3231 clock module", bay))
print("motor to bay wall", gap("vibration motor", bay))
print("charger board to bay", gap("charger board", bay))
print("battery plug to bay wall", gap("battery plug", bay))
print("battery plug to its rail", gap("battery plug", base ^ box(32.8, 19.0, 35.0, 34.0, 1.65, 4.0)))
print("J4 socket to left-wall opening edges", gap("J4 accessory socket", base ^ box(-3, 20, 0.5, 40, Z_TOP - 1, Z_WALL)))
# ---- battery bay: box + press-in cover
cover = S["battery cover"]; c = S["battery (with foam)"]
print("battery top to cover plug", gap(c, cover))
print("cover pillars to PCB underside", gap(cover, "PCB"))
print("cover to trimmed legs", gap(cover, "trimmed legs (under)"))
print("cover to SuperMini", min(gap(cover, "U1 SuperMini board"), gap(cover, "U1 chips"), gap(cover, "U1 SuperMini headers")))
print("cover to J1 wire joints", gap(cover, "J1 wire joints"))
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

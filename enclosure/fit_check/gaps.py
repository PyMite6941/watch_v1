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
 ("Trimmed legs to battery bay roof", gap("trimmed legs (under)", base ^ box(28, 24, 56, 40, 0, 9.0))),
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
bay = base ^ box(28.4, 24.5, 55, 39.7, 1.7, 9.0)
c = S["battery (with foam)"]
print("battery bbox", [round(v,2) for v in c.bounding_box()])
print("bay roof underside z, top z:")
import trimesh, numpy as np
t = trimesh.load("base.stl")
locs,_,_ = t.ray.intersects_location([[mx(40), my(32), 3]], [[0,0,1]]); print(sorted(set(np.round(locs[:,2],2))))
for yy in [25.5, 25.9, 38.3, 38.9]:
    locs,_,_ = t.ray.intersects_location([[mx(40), my(yy), 4]], [[0,0,1]]); print(" y", yy, sorted(set(np.round(locs[:,2],2))))
for xx in [53.9, 54.1, 54.7, 54.9]:
    locs,_,_ = t.ray.intersects_location([[mx(xx), my(32), 4]], [[0,0,1]]); print(" x", xx, sorted(set(np.round(locs[:,2],2))) if len(locs) else "open above")
roof = sorted(set(np.round(t.ray.intersects_location([[mx(40), my(32), 3]], [[0, 0, 1]])[0][:, 2], 2)))[0]
print("battery top to bay roof", round(roof - c.bounding_box()[5], 2))

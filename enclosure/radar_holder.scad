/*
 * Radar pack holder - holds SparkFun's XM125 radar board (SEN-24540, 25.4 x 50.8 mm)
 * upright against the left end of the watch, looking along your forearm towards the
 * elbow, the way the EpiPad research watch looked along the arm.
 *
 *   - two arms slide over the watch's long walls and hook over the lid's top edge
 *   - the radar board slides down into two rails, components facing out, and stands
 *     on a ledge; nothing needs gluing
 *   - a window in the plate lets the four wires from the board's back reach the
 *     accessory socket J4 behind it (docs/RADAR_PACK.md)
 *   - it covers the charging socket: slide it off to charge
 *
 * Print: standing up, as it is worn (no supports needed), in PETG or the same resin as
 * the case. Export:
 *   openscad -D 'part="print"' -o stl/radar_holder.stl radar_holder.scad
 *   openscad -D 'part="preview"' -o radar_preview.png --render radar_holder.scad
 *
 * Coordinates match enclosure.scad's base: the watch's left outside wall is x = 0,
 * its long walls are y = 0 and y = 49, its bottom z = 0 and the lid top z = 25.3.
 */

part = "preview";            // "preview" (with the watch), "holder", "print"

/* [Watch - from enclosure.scad] */
case_w  = 49.0;              // outer[1]: pcb 44 + 2 x gap 0.5 + 2 x wall 2
case_h  = 25.3;              // floor 1.6 + below 10 + pcb 1.6 + above 10.5 + lid 1.6
corner_r = 3.0;

/* [Radar board - SparkFun SEN-24540] */
board   = [50.8, 25.4, 1.6]; // width (across the wrist), height, thickness
fit     = 0.3;               // clearance around the board in the rails

/* [Holder] */
standoff = 7.0;              // room between the watch and the plate for the wires
plate_t  = 1.6;
arm_t    = 1.6;
arm_l    = 14.0;             // how far the arms reach along the watch (the strap lugs start at about 19)
arm_grip = 0.15;             // arms squeeze the watch by this much on each side
lip      = 1.0;              // how far the hooks reach over the lid's top edge
lip_t    = 1.0;
rail_t   = 1.2;              // rail wall
rail_lip = 1.2;              // how far the rails reach over the board's face
ledge    = 1.0;              // the board stands on this

span   = case_w - 2 * arm_grip;                       // inside width between the arms
y0     = (case_w - span) / 2;
bw     = board[0] + 2 * fit;                          // slot width
yb     = case_w / 2 - bw / 2;                         // slot's first edge
px     = -standoff - plate_t;                         // plate's outer face
total_w_lo = min(y0 - arm_t, yb - rail_t);
total_w_hi = max(y0 + span + arm_t, yb + bw + rail_t);

module holder() {
    difference() {
        union() {
            // back plate
            translate([px, total_w_lo, 0]) cube([plate_t, total_w_hi - total_w_lo, case_h]);
            // arms, each with a hook over the lid edge
            for (side = [0, 1]) {
                y = side == 0 ? y0 - arm_t : y0 + span;
                translate([px, y, 0]) cube([plate_t + standoff + arm_l, arm_t, case_h]);
                translate([-0.01, side == 0 ? y0 - arm_t : y0 + span - lip, case_h - 0.01])
                    cube([arm_l + 0.01, arm_t + lip, lip_t + 0.01]);
            }
            // rails for the board, on the outer face of the plate
            for (side = [0, 1]) {
                y = side == 0 ? yb - rail_t : yb + bw;
                translate([px - board[2] - fit - rail_t, y, 0]) cube([board[2] + fit + rail_t, rail_t, case_h]);
                translate([px - board[2] - fit - rail_t, side == 0 ? yb - rail_t : yb + bw - rail_lip, 0])
                    cube([rail_t, rail_t + rail_lip, case_h]);
            }
            // ledge the board stands on
            translate([px - board[2] - fit - 0.01, yb - 0.01, 0]) cube([board[2] + fit + 0.02, bw + 0.02, ledge]);
        }
        // window for the wires
        translate([px - 1, case_w / 2 - 18, 4]) cube([plate_t + 2, 36, case_h - 8]);
    }
}

module board_mock() {
    color("red", 0.8) translate([px - board[2] - fit / 2, case_w / 2 - board[0] / 2, ledge]) cube([board[2], board[0], board[1]]);
    // the radar module on its front face (position is only a sketch)
    color("silver") translate([px - board[2] - 2.5, case_w / 2 - 9.3, ledge + board[1] / 2 - 7.5]) cube([2.4, 18.6, 15]);
}

module watch_mock() {
    color("lightgrey", 0.6) hull() for (x = [corner_r, 63 - corner_r], y = [corner_r, case_w - corner_r])
        translate([x, y, 0]) cylinder(r = corner_r, h = case_h, $fn = 24);
}

if (part == "holder") holder();
else if (part == "print") holder();   // prints standing as it is worn: no supports, the hooks overhang only 1 mm
else { holder(); board_mock(); watch_mock(); }

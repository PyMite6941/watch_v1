/*
 * Watch V1 enclosure - parametric OpenSCAD model (works in OpenSCAD 2021.01+).
 *
 * Two printed parts, no supports needed:
 *   base - open box with four PCB posts, two USB openings and strap lugs. Print as modelled.
 *          Right-hand wall: the SuperMini's USB-C (data and firmware).
 *          Left-hand wall:  the TP4056 charger board's own USB socket (charging only), and above
 *                           it the accessory socket J4, which lies flat facing out (board r7).
 *   screen_stand - holds the 1.3" colour screen 4.5 mm above the PCB (board r7). Its pegs go in
 *          holes H5 and H6.
 *   lid  - top plate with the screen window, button/LED/LDR holes and four bosses that clamp the PCB. Print UPSIDE DOWN (outer face on the bed) - the
 *          "plate" part already has it flipped.
 *
 * Four M2 x 16 screws go in from the bottom, through the base posts and the
 * PCB, and self-tap into the lid bosses. Nothing is visible on the top face.
 *
 * Export from the command line:
 *   openscad -D "part=\"base\"" -o stl/base.stl enclosure.scad
 *   openscad -D "part=\"lid\""  -o stl/lid.stl  enclosure.scad
 * or in the GUI: set `part` below, press F6, then File > Export > STL.
 *
 * A personal case: set "Personal touches" below, e.g.
 *   openscad -D "part=\"lid\"" -D "lid_pattern=\"honeycomb\"" -o stl/lid_honeycomb.stl enclosure.scad
 *   openscad -D "part=\"base\"" -D "base_text=\"THANK YOU\"" -o my_base.stl enclosure.scad
 * Ready-made setups for particular people are in ../kits/. Stand and probe case: accessories.scad.
 *
 * All PCB positions are in the same coordinates as hardware/scripts/gen_pcb.py:
 * millimetres from the board's top-left corner, looking at the display side.
 */

part = "assembly";   // "base", "lid", "plate" (both, ready to print), "assembly", "fit_test", "battery_test",
                     // "led_dome", "led_spacer", "led_parts" (both LED pieces, ready to print),
                     // "screen_clip" (holds the Screen Pack's OLED on the lid), "screen_clip_test"
                     // (its left end only, to check the fit), "screen_assembly", "screen_stand"

/* [Radar bay: the radar board inside the case] */
// true adds a bay to the left end of the base for the radar board (hardware/addons/radar_board):
// an Acconeer XM125 radar standing upright, looking out of the left end along your forearm
// towards the elbow. The lid does not change. Export: -D radar_bay=true -D 'part="base"'.
radar_bay = false;
radar_board = [18.0, 21.4, 1.6];   // width (along y), height (z), thickness
radar_module_h = 2.2;              // XM125: 1.0 mm board + 1.0 mm parts (Acconeer datasheet v1.2, fig. 6.1), + 0.2 room
radar_back_h = 1.2;                // tallest part on the board's back (the SOT-23-5 regulator)
radar_wires = 1.0;                 // room behind the board for the five wires
radar_bay_wall = 1.6;              // bay's outer walls; the radar looks out through a hole in the end one
radar_hole = [14, 14];             // the hole (y, z): wide enough that the radar's cone clears the wall edges
radar_chip_from_top = 9.2;         // A121 chip centre below the board's top edge (7.8 mm from the module's pin-1 end)
radar_gap = 0.5;                   // module face to radome
radar_y = 36.5;                    // board centre in base y: clear of J4 and the charging socket (y 10-24)
bay_roof = 1.6;
bay_l = radar_bay_wall + radar_gap + radar_module_h + radar_board[2] + radar_back_h + radar_wires;   // how far the bay sticks out

/* [PCB - must match the KiCad board] */
pcb = [58, 44, 1.6];
pcb_holes = [[3, 3], [55, 3], [3, 41], [55, 41]];
// Board r7: 1.3" 240 x 240 colour screen (ST7789) standing on the printed screen stand.
display_center = [29, 24.6];   // centre of the screen's lit area. ESTIMATED from sellers' drawings: measure yours
display_size = [25.0, 25.0];   // window: the lit area is 23.4 mm square; 0.8 mm extra each side covers the guess
screen_module = [15.11, 2.39, 42.89, 41.61];   // the module's PCB outline x0, y0, x1, y1 (gen_pcb.py SCREEN)
screen_stand_h = 4.5;          // module underside above the PCB: flat resistors (2.5 mm) and J5's plastic fit below
button_centers = [[7.25, 18.75], [50.25, 28.75]];   // SW1 MODE, SW2 SET
led_center = [50.4, 10.5];     // WS2812D-F5 party-mode LED, under the dome in the top-right corner
ldr_center = [6.7, 36.2];
usb_center_y = 28.82;          // centre of the SuperMini on the right-hand edge
accessory_center = [45.74, 2.7];   // (r6) J4 seen through the lid; r7 uses the side opening below
accessory_opening = [0, 0];        // 0 width = no opening in the lid (board r7: J4 faces the left wall)
accessory_side = [25.2, 33.8, 5.6];   // r7: opening in the left wall for J4 lying flat: PCB y from, to; height above the PCB top
accessory_pin1_notch_d = 2.0;      // round notch marking the socket's pin 1 corner
screen_pack = false;               // r6 Screen Pack (OLED strip on the lid + clip). Board r7 has its own screen

/* [Screen Pack r2: OLED strip lying on the lid, held by the printed screen clip] */
// hardware/addons/screen_pack/gen_screen_pack.py READS THESE LINES to build the strip PCB,
// so the board and the clip cannot drift apart. Keep each one a plain number or list
// on one line (no maths). PCB coordinates, like everything above.
screen_strip = [10.0, -5.4, 50.5, 5.5];   // strip PCB outline x0, y0, x1, y1: overhangs the case's top edge
oled = [38.0, 12.0, 2.7];                  // 0.91" module: length, width (sellers' drawings); thickness (DFRobot DFR0648). Measure yours
oled_y = 0.5;                              // PCB y of the module's centre line
oled_left = [10.0, 12.54];                 // the module's left edge when soldered in column A / column B
oled_pin_inset = 1.7;                      // pin row to the module's left edge: read off a seller's photo, measure yours
oled_view = [7.7, 30.0, 5.9];              // lit area: from / to along the module (from its left edge), and its height. Estimated
digit_h = 14.2;                            // 0.56" 7-segment digits
strip_t = 1.6;
screen_pin_h = 2.5;                        // header plastic between the strip and the module
screen_pocket_depth = 0.8;                 // pocket in the lid's top for the OLED's trimmed pins under the strip (trim them to 0.8 mm); leaves 0.8 mm of lid, JLC3DP's thinnest resin wall
// The screen clip: two side arms that run down both short sides of the case and hook
// under its floor, joined over the top by a plate that braces on the lid.
// MEASURE YOUR PRINTED CASE FIRST (lid screwed on), then export the clip:
measured_case_h = 0;                       // calipers, bottom face to lid top face, at the left or right end. 0 = the model's 25.3
measured_glass_h = 0;                      // OLED glass top above the lid top, with the strip plugged in. 0 = the model's value
clip_wall = 1.2;                           // top plate thickness
clip_arm_t = 1.5;                          // side arm thickness (it is the spring)
clip_arm_v = [-7.0, 8.0];                  // PCB y range of each arm: clear of both USB openings
clip_side_gap = 0.1;                       // arm to case side face
clip_hook = [1.5, 18, 0.2];                // hook depth under the floor, catch angle (degrees), interference
clip_glass_gap = 0.6;                      // plate above the OLED glass
clip_rib = [1.0, 0.6, 4.0];                // locating rib on each arm: width, height, PCB y of its centre

/* [Heights] */
below_pcb = 10.0;              // room under the PCB: SuperMini + USB-C, battery bay, charger (which sits partly under U3)
above_pcb = 10.5;              // room above the PCB: display on a 2 mm standoff
usb_below_pcb = 5.1;           // USB-C centre line below the PCB underside

/* [Shell] */
wall = 2.0;
floor_t = 1.6;
lid_t = 1.6;
gap = 0.5;                     // clearance between PCB edge and wall (PCBs are cut to +-0.2 mm)
corner_r = 3.0;
lip_h = 1.5;                   // lid lip that drops inside the base
lip_t = 1.2;
lip_gap = 0.3;                 // lid lip to wall, each side: slides in without sanding on a typical FDM printer

/* [Openings] */
window_margin = 0.3;
window_membrane = 1.2;         // 0 = open hole; otherwise a clear skin over the display. 1.2 (Dec 2026) takes a hard 5 kg thumb press with room to spare; 0.8 is the thinnest wall JLC3DP prints in resin; 0.4 is fine on an FDM printer
button_hole_d = 4.2;           // 6x6x13 mm tactile switch stem is 3.5 mm
ldr_hole_d = 5.5;              // 0 = no hole (fine with a clear lid)

/* [RGB LED light dome: a separate small print, part "led_dome"] */
// A hollow half-hexagon dome over the 5 mm RGB LED. Its hexagonal stem passes up
// through a hexagonal hole in the lid with a gap all the way round; a full ring
// (the collar) under the lid joins it to the lid all the way round the circle and is
// clamped there, so it cannot fall out or turn. The LED stands inside the stem's
// round bore with clearance on every side, and lights the whole dome.
led_d = 5.0;                   // LED body
led_bore_gap = 0.3;            // LED to bore, each side
dome_wall = 1.0;               // dome wall (r7 snap: 1.0 for strength; JLC3DP's thinnest resin wall is 0.8)
dome_flats = 10.4;             // stem and dome base across the flats (r7: bigger dome, as asked); 0 = as small as the LED allows
dome_fit = 0.2;                // stem to lid hole, each side
dome_h = 3.6;                  // how far the dome stands above the lid
dome_top_flats = 6.0;          // across the flats of the dome's flat top
dome_top_t = 1.2;              // light-spreading thickness over the LED (also takes a press on the dome)
collar_t = 0.8;
collar_d = 14.1;               // the ring under the lid; trimmed straight on the display side
collar_cut_right = 6.4;        // r7: trimmed this far right of the LED, clear of the lid's lip (0 = no trim); also cut round a lid boss
bore_chamfer = 0.6;            // lead-in at the bore's mouth that guides the LED in
// How the dome is held. "snap": it sits on top of the lid and two spring fingers on its left and right
// flats click under two short skirts below the lid, so it snaps on from outside and pulls off with a
// fingernail in the notch beside it (December 2026). "collar": the older ring under the lid, which
// only comes out with the lid unscrewed.
dome_mount = "snap";           // [snap, collar]
dome_base_flats = 12.0;        // snap: the dome's foot on the lid top, wider than the hole so a press on the dome goes into the lid
dome_foot_t = 0.8;             // snap: solid ring at the dome's foot that joins the shell to the fingers
dome_band = 0.8;               // snap: upright band at the foot before the slope starts
snap_t = 0.8;                  // finger thickness (JLC3DP's recommended minimum wall)
snap_slot = 0.5;               // slot each side of a finger
snap_skirt_h = 3.5;            // how far the skirts hang below the lid; longer = more flexible fingers
snap_skirt_t = 1.0;
snap_hook = 0.45;              // hook sticks out this far past the finger (0.25 of it catches under the skirt)
snap_in_angle = 30;            // lead-in slope, from the push direction: low = easy to push on
snap_out_angle = 50;           // catch slope, from the push direction: 50 holds firmly (a side knock under about 25 N leaves it on) but still pulls off
snap_play = 0.05;              // up-down play between hook and skirt
snap_root = 0.3;               // the slots stop this far below the lid top, so a solid ring ties the stem together
pry_notch = [2.6, 1.2, 0.6];   // snap: notch in the lid top under the dome's right foot: width, reach, depth
led_tip_above_pcb = 11.6;      // where the LED's tip ends up (set by the LED spacer)
led_body_h = 8.6;              // a standard 5 mm LED: flange to tip
usb_cutout = [13.0, 7.5];      // wide enough for a USB-C plug's plastic body

/* [Charger board: TP4056 module lying on the floor against the left-hand wall] */
// MEASURE YOUR MODULE. USB-C versions are about 28 x 17.5 mm, micro-USB ones 26 x 17.
charger = [28, 17.5];          // length (along x, from the left wall), width; length 0 = no charger port
charger_center_y = 29.5;       // PCB y of the module's centre line = centre of its USB socket
charger_usb_z = 2.8;           // socket centre above the floor: board thickness + half the socket height
charger_fence_h = 2.5;

/* [Screws: M2 x 16 pan head] */
screw_clear_d = 2.4;
screw_tap_d = 1.8;             // self-tap into the lid boss; use 3.2 for M2 heat-set inserts
screw_head_d = 4.4;
screw_head_h = 2.5;
post_d = 5.5;
boss_d = 5.0;

/* [Strap] */
strap_w = 22;                  // strap width; a one-piece NATO / velcro strap threads through both lugs
strap_slot = 3.2;
lug_bar = 3.0;
lug_h = 3.5;

/* [Battery bay: a closed box on the floor with a press-in cover] */
// The cell sits in its own box at the bottom of the case: the case floor under it, walls on all
// four sides and a separate cover on top (part "battery_cover"), so no leg soldered through the
// PCB can reach it from any direction. The cover's plug presses into the top of the box, and the
// PCB above leaves it less room to lift than the plug is deep, so it cannot come out once the
// board is in. The cell's two wires leave through a notch at the foot of the end wall that faces
// the charger board. Drop the cell in from above, wires to the notch, then press the cover on.
// Sized for a 25 x 12 x 5 mm cell ("501225", 100 mAh) plus a layer of foam tape. A 551521 cell
// (21 x 15 x 5.5 mm) does NOT fit this bay: it is too wide. MEASURE YOUR CELL.
battery = [25.5, 12.6, 5.6];   // inside of the bay: length (x), width, height; set length 0 for no bay
battery_corner = [25.8, 4.4];  // inside top-left corner in PCB coordinates (r7: top right, beside the clock module)
bay_wall = 0.8;                // side and end walls
bay_cover_t = 0.8;             // the cover's plate, on top of the walls
bay_cover_plug = 0.8;          // the cover's plug, inside the top of the walls
bay_cover_fit = 0.15;          // plug to walls, each side
bay_notch = [3.0, 1.6];        // wire notch at the foot of the left-hand end wall: width, height
bay_notch_y = 0.3;             // notch's distance from the charger-side long wall (r7 plug: at that corner, so the wires turn straight down to the plug)

/* [Battery plug: the cell is swappable] */
// The cell is not soldered to the charger: its wires end in a 2-pin 1.25 mm pitch plug
// (Molex PicoBlade 51021 / 51047 style, sold as a "JST 1.25" or "MX1.25" pigtail pair), and the
// matching socket's wires are soldered to the charger's B+ and B- pads. To change the cell:
// take out the 4 screws, lift the lid and the board, press the bay cover off, unplug the cell,
// plug in the new one and put it all back. No soldering.
// The mated pair lies flat on the floor between the battery bay and the vibration motor, beside
// the charger board, with a low rail on its right so it cannot slide under the motor.
plug = [4.6, 13.0, 3.6];       // mated pair with its crimps, outside size: width (x), length (y), height; width 0 = no plug space
plug_corner = [28.2, 20.0];    // its top-left corner in PCB coordinates
plug_rail = [1.0, 1.5, 0.3];   // rail width, height, gap to the plug
bay_pillars = [[38.5, 9.0], [46.0, 8.0]];   // PCB x, y of the cover's two pillars: spots with no pad above (fit check)
bay_pillar_d = 2.0;
bay_pillar_gap = 0.3;          // pillar top to PCB underside

/* [Personal touches] */
// Engraved into the lid's outer face, in the strip below the display (clear of every hole).
lid_pattern = "none";          // [none, honeycomb, binary, staff, sine]
lid_binary_text = "CS";        // for "binary": each character's 8 bits as long (1) / short (0) bars
pattern_depth = 0.4;           // 2 layers at 0.2 mm
// Engraved under the base, readable when the watch is turned over. Empty = none.
base_text = "";
base_text2 = "";
base_text_size = 4.5;
base_text_depth = 0.5;

$fn = 32;

// ---------------------------------------------------------------- derived
inner = [pcb[0] + 2 * gap, pcb[1] + 2 * gap];
outer = [inner[0] + 2 * wall, inner[1] + 2 * wall];
z_pcb = floor_t + below_pcb;               // underside of the PCB
z_wall = z_pcb + pcb[2] + above_pcb;       // top of the base walls = underside of the lid plate
total_h = z_wall + lid_t;
echo(str("outer size: ", outer[0], " x ", outer[1], " x ", total_h, " mm"));

// PCB coordinates (y down, origin top-left) -> model coordinates (y up)
function at(p) = [wall + gap + p[0], wall + gap + pcb[1] - p[1]];

// LED dome, derived. Hexagons are described across their flats; hex(f) is the
// circumradius OpenSCAD wants for a 6-sided cylinder with flats f apart.
function hex(f) = f / (2 * cos(30));
led_bore_d = led_d + 2 * led_bore_gap;
stem_flats = max(dome_flats, led_bore_d + 2 * dome_wall);
led_hole_flats = stem_flats + 2 * dome_fit;
led_spacer_h = led_tip_above_pcb - led_body_h;
led_ring_d = 2 * hex(led_hole_flats) + 2.4;  // keep-out round the LED for lid patterns
// From the LED's centre to the display window's edge: the lid between them holds the
// collar, so the collar is trimmed 0.2 mm short of it.
// Works out which side of the LED the window is on (board r6: above it; r7: to its left).
led_win_dx = max(0, max(display_center[0] - display_size[0] / 2 - window_margin - led_center[0],
                        led_center[0] - (display_center[0] + display_size[0] / 2 + window_margin)));
led_win_dy = max(0, max(display_center[1] - display_size[1] / 2 - window_margin - led_center[1],
                        led_center[1] - (display_center[1] + display_size[1] / 2 + window_margin)));
led_to_window = max(led_win_dx, led_win_dy);
collar_trim = min(collar_d / 2, led_to_window - 0.2);
collar_trim_angle = led_win_dx > led_win_dy ? (display_center[0] < led_center[0] ? 90 : -90)   // the trim faces the window
                                            : (display_center[1] < led_center[1] ? 0 : 180);
echo(str("LED: spacer ", led_spacer_h, " mm, lid hole ", led_hole_flats, " mm across flats, ",
         "lid wall to the window ", led_to_window - led_hole_flats / 2, " mm, collar rim on the display side ",
         collar_trim - led_hole_flats / 2, " mm"));
assert(led_to_window - led_hole_flats / 2 >= 0.5, "LED hole too close to the display window");
if (dome_mount == "collar") assert(collar_trim - led_hole_flats / 2 >= 0.3, "collar has no rim on the display side");
if (dome_mount == "collar") assert(collar_d / 2 - hex(led_hole_flats) >= 0.8, "collar too small to hold at the hole's corners");
if (dome_mount == "collar") assert(collar_cut_right == 0 || collar_cut_right - led_hole_flats / 2 >= 0.8, "collar has no rim on the right");
if (dome_mount == "collar") assert(collar_cut_right == 0 || at(led_center)[0] + collar_cut_right <= outer[0] - wall - lip_gap - lip_t - 0.2,
       "collar would hit the lid's lip on the right");
if (dome_mount == "collar") assert(led_tip_above_pcb > above_pcb - collar_t, "the LED tip must reach into the dome's bore");
if (dome_mount == "collar") assert(led_tip_above_pcb + 0.6 < above_pcb + lid_t + dome_h - dome_top_t, "the LED would touch the top of the dome");
// Snap dome, derived. Fingers are the stem's left and right flats; the root is at the lid's top face.
snap_w = stem_flats / sqrt(3) - 2 * snap_slot;          // finger width along its flat
snap_dz = snap_hook / tan(snap_out_angle);              // height of the catch slope
snap_in_dz = snap_hook / tan(snap_in_angle);            // height of the lead-in slope
snap_bend = snap_hook - dome_fit;                       // how far a finger bends as its hook passes the hole
snap_catch = snap_hook - dome_fit;                      // hook width under the skirt
// catch slope placed so the skirt's inner bottom edge sits snap_play above it
snap_top_z = -(lid_t + snap_skirt_h) - snap_play + (dome_fit / snap_hook) * snap_dz;   // top of the catch slope (z = 0 is the lid top)
snap_L = -snap_top_z - snap_root;                       // finger length, root (slot top) to catch
snap_strain = 1.5 * snap_t * snap_bend / (snap_L * snap_L);
snap_E = 2100;                                          // JLC3DP 8001 resin flexural modulus, MPa
snap_P = snap_w * snap_t * snap_t * snap_E * snap_strain / (6 * snap_L);   // force to bend one finger, N
snap_mu = 0.3;
snap_on_N = 2 * snap_P * (snap_mu + tan(snap_in_angle)) / (1 - snap_mu * tan(snap_in_angle));
snap_off_N = 2 * snap_P * (snap_mu + tan(snap_out_angle)) / (1 - snap_mu * tan(snap_out_angle));
if (dome_mount == "snap") {
    echo(str("Snap dome: fingers ", snap_w, " x ", snap_t, " mm, ", snap_L, " mm long, bend ", snap_bend,
             " mm, strain ", round(snap_strain * 1000) / 10, " %, push on about ", round(snap_on_N * 10) / 10,
             " N, pull off about ", round(snap_off_N * 10) / 10, " N"));
    assert(snap_strain <= 0.015, "snap fingers bend too far for resin (keep strain at 1.5 % or less)");
    assert(dome_base_flats >= led_hole_flats + 1.0, "the dome's foot must overlap the lid round the hole");
    assert(stem_flats / 2 - snap_t - snap_bend >= led_bore_d / 2 + 0.3, "fingers would hit the LED as they bend");
    assert(led_tip_above_pcb + 0.6 < above_pcb + lid_t + dome_h - dome_top_t, "the LED would touch the top of the dome");
    assert(at(led_center)[0] + led_hole_flats / 2 + snap_skirt_t <= outer[0] - wall - lip_gap + 0.01,
           "right skirt would stick out past the lid's lip");
}

bay_top = battery[2] + bay_cover_plug + bay_cover_t;   // cover top above the floor
assert(battery[0] == 0 || bay_top + 2.5 <= below_pcb,
       "battery cover too close to the PCB: the parts' trimmed legs need about 2.5 mm");
assert(battery[0] == 0 || bay_pillar_gap < bay_cover_plug,
       "battery cover could lift out of the box: its pillars stop too far below the PCB");
assert(battery[0] == 0 || battery_corner[0] - bay_wall >= charger[0] - gap + 0.15 ||   // charger[0] runs from the wall, gap left of the PCB edge
       battery_corner[1] + battery[1] + bay_wall <= charger_center_y - charger[1] / 2 - 0.3,   // or the bay is wholly above the charger
       "battery bay end wall would overlap the charger board");
assert(plug[0] == 0 || plug_corner[0] >= charger[0] - gap + 0.3, "battery plug would sit on the charger board");
assert(plug[0] == 0 || plug_corner[1] >= battery_corner[1] + battery[1] + bay_wall + 1.2, "no room for the wires between the bay and the plug");
echo(str("battery bay: inside ", battery[0], " x ", battery[1], " x ", battery[2], " mm, cover top ",
         bay_top, " mm above the floor, ", below_pcb - bay_top, " mm below the PCB"));
assert(led_spacer_h >= 0, "LED spacer would be negative: lower led_tip_above_pcb");
assert(screen_pack || display_center[0] - display_size[0] / 2 >= screen_module[0] && display_center[0] + display_size[0] / 2 <= screen_module[2],
       "screen window wider than the screen module");
assert(accessory_side[2] == 0 || charger[0] == 0 ||
       floor_t + charger_usb_z + usb_cutout[1] / 2 + 2 <= z_pcb, "accessory opening too close to the charger opening");

// Screen Pack, derived. v = PCB y; z is measured up from the lid's top face.
oled_rows = [for (i = [0 : 3]) oled_y + (i - 1.5) * 2.54];    // SDA, SCL, power, power
oled_cols = [for (l = oled_left) l + oled_pin_inset];          // column A, column B
window_top = display_center[1] - display_size[1] / 2 - window_margin;
digit_top = display_center[1] - digit_h / 2;
case_edge = -(gap + wall);                                     // the case's top face, in PCB y
oled_top = strip_t + screen_pin_h + oled[2];
pocket = [oled_cols[0] - 1.2, oled_cols[1] + 1.2, case_edge - 1, oled_rows[3] + 1.05];   // x0 x1 v0 v1
case_h = measured_case_h > 0 ? measured_case_h : total_h;
glass_h = measured_glass_h > 0 ? measured_glass_h : oled_top;
clip_glass = [oled_left[0] + oled_view[0] - 0.5, oled_left[1] + oled_view[1] + 0.5,
              oled_y - oled_view[2] / 2 - 0.5, oled_y + oled_view[2] / 2 + 0.5];
// Left half in PCB x (the right half is its mirror about the case centre, x' = pcb[0] - x).
clip_face = -(gap + wall);                                     // the case's left side face
clip_arm = [clip_face - clip_side_gap - clip_arm_t, clip_face - clip_side_gap];   // outer, inner face
clip_tip = clip_arm[1] + clip_side_gap + clip_hook[0];         // hook tip, under the floor
clip_tan = tan(clip_hook[1]);
clip_zb = -case_h;                                             // the case's bottom face
clip_zr = clip_zb + clip_hook[2] + clip_side_gap * clip_tan;   // catch face where it leaves the arm
clip_tip_z = clip_zr - (clip_tip - clip_arm[1]) * clip_tan;    // catch face at the tip
clip_plate_z = glass_h + clip_glass_gap;
clip_top = clip_plate_z + clip_wall;
clip_front = [clip_arm_v[0], clip_arm_v[0] + clip_wall];       // front wall, in PCB y
clip_back = oled_y + oled[1] / 2 + 0.5;                        // back edge of the plate between the arms
// End blocks resting on the lid top, each side of the strip and the module
clip_block_l = min(screen_strip[0], oled_left[0]) - 0.5;                  // left block reaches to here
clip_block_r = max(screen_strip[2], oled_left[1] + oled[0]) + 0.5;       // right block starts here
clip_block_v = [clip_face - clip_side_gap, window_top - 0.2];             // on the lid top
clip_groove = [clip_rib[0] + 0.4, clip_rib[1] + 0.1, -13];               // width, depth, bottom z
clip_rib_z = [-12, -2.8];
// Hook window: how far the real case may differ from case_h and the clip still fits
clip_win_short = -clip_hook[2];                                 // shorter: the clip is loose by this much
clip_win_tall = clip_hook[0] * clip_tan - clip_hook[2];         // taller: the hook no longer reaches under
if (screen_pack) {
  echo(str("Screen clip: ", pcb[0] + 2 * (clip_side_gap + clip_arm_t + gap + wall), " mm wide, ",
           clip_top, " mm above the lid, hooks ", -clip_zb, " mm below it. Fits a case ",
           clip_win_short, " to +", clip_win_tall, " mm off case_h = ", case_h));
  assert(screen_strip[3] <= window_top - 0.2 + 1e-6, "screen strip runs onto the display window");
  assert(oled_y + oled[1] / 2 <= digit_top - 1, "the OLED module would hide the top of the digits");
  assert(pocket[3] <= window_top - 0.3, "pin pocket would break into the display window");
  assert(clip_win_tall >= 0.2, "hook window too small: deepen the hook or steepen the catch");
  assert(clip_arm_v[1] + 0.5 <= usb_center_y - usb_cutout[0] / 2, "clip arm would cover the USB-C opening");
  assert(charger[0] == 0 || clip_arm_v[1] + 0.5 <= charger_center_y - usb_cutout[0] / 2,
         "clip arm would cover the charger opening");
  assert(clip_rib[2] - clip_groove[0] / 2 >= corner_r - wall - gap + 0.5, "rib groove on the case's rounded corner");
  assert(clip_groove[1] <= wall - 1.0, "rib groove too deep for the wall");
  assert(clip_tip < pcb_holes[0][0] - screw_head_d / 2 - 0.5, "hook would reach the screw counterbore");
  assert(clip_block_l <= min(screen_strip[0], oled_left[0]) - 0.4 &&
         clip_block_r >= max(screen_strip[2], oled_left[1] + oled[0]) + 0.4, "end blocks touch the strip or module");
  assert(clip_front[1] <= screen_strip[1] - 0.4 + 1e-6, "front wall touches the strip");
  assert(clip_plate_z >= glass_h + 0.3, "plate would press on the OLED glass");
  assert(clip_glass[2] >= oled_y - oled[1] / 2 + 1, "plate needs a rim over the module's front edge");
}

module rounded_box(size, r) {
    hull() for (x = [r, size[0] - r], y = [r, size[1] - r])
        translate([x, y, 0]) cylinder(r = r, h = size[2]);
}

module strap_lug() {   // sits at z = 0 against a long wall, pointing in +y
    w = strap_w + 1 + 2 * 4;
    difference() {
        translate([-w / 2, -0.01, 0]) cube([w, strap_slot + lug_bar, lug_h]);
        translate([-(strap_w + 1) / 2, -0.02, -1]) cube([strap_w + 1, strap_slot, lug_h + 2]);
    }
}

module base() {
  difference() {
    union() {
        base_body();
        if (radar_bay) radar_bay_shell();
    }
    // screw paths: through the floor, with a counterbore for the head, cut last so that
    // nothing added on the floor (posts, charger rails, battery bay) can close them
    for (h = pcb_holes) translate(concat(at(h), [-1])) {
        cylinder(d = screw_clear_d, h = z_pcb + 2);
        cylinder(d = screw_head_d, h = screw_head_h + 1);
    }
  }
}

// The radar bay: a box on the left end, roof flush with the lid, holding the radar board in two slots.
radar_front_x = -bay_l + radar_bay_wall + radar_gap + radar_module_h;   // board's front face (the module faces -x)
radar_chip_z = floor_t + radar_board[1] - radar_chip_from_top;     // height of the radar chip's centre
// The bay is kept left of the base's outside face, except where it joins the wall below the lid:
// nothing of it may reach the lid's place, the base's cavity or the wall's openings.
module radar_bay_shell() {
    difference() {
        intersection() {
            radar_bay_shell_raw();
            union() {
                translate([-bay_l - 1, -1, -1]) cube([bay_l + 0.99, outer[1] + 2, total_h + 2]);   // the bay itself (ends 0.01 short, so no edge is shared)
                translate([-0.01, -1, -1]) cube([corner_r + 0.02, outer[1] + 2, z_wall + 1]);      // the joint, below the lid
            }
        }
        translate([wall, wall, floor_t]) cube([inner[0], inner[1], z_wall]);   // the base's cavity
        wall_openings_left();
    }
}

// The openings in the base's left wall (charger socket and accessory socket J4).
module wall_openings_left() {
    if (charger[0] > 0)
        translate([-1, at([0, charger_center_y])[1] - usb_cutout[0] / 2,
                   max(0.8, floor_t + charger_usb_z - usb_cutout[1] / 2)])   // keeps a 0.8 mm sill under the opening
            cube([wall + 2, usb_cutout[0], usb_cutout[1]]);
    if (accessory_side[2] > 0)
        translate([-1, at([0, accessory_side[1]])[1], z_pcb + pcb[2] - 0.2])
            cube([wall + 2, accessory_side[1] - accessory_side[0], accessory_side[2] + 0.2]);
}

module radar_bay_shell_raw() {
    h = z_wall;   // walls stop where the base's walls stop: the bay is open on top, so the board can go in, and the radar lid closes it
    y0 = radar_y - radar_board[0] / 2;
    y1 = radar_y + radar_board[0] / 2;
    rail_h = h - lip_h - 0.3 - floor_t;   // stops under the radar lid's lip
    difference() {
        hull() {
            for (y = [corner_r, outer[1] - corner_r]) translate([-bay_l + corner_r, y, 0]) cylinder(r = corner_r, h = h);
            cube([corner_r, outer[1], h]);
        }
        // hollow, up to the base's own left wall
        translate([-bay_l + radar_bay_wall, radar_bay_wall, floor_t]) cube([bay_l - radar_bay_wall + 0.01, outer[1] - 2 * radar_bay_wall, h - floor_t + 1]);
        // the base's rounded corners leave slivers between bay and wall: open them into the bay
        translate([-0.01, radar_bay_wall, floor_t]) cube([corner_r, outer[1] - 2 * radar_bay_wall, z_wall - floor_t - 0.01]);
        // the radar looks out through a hole, so the case material does not matter to it
        translate([-bay_l - 1, radar_y - radar_hole[0] / 2, radar_chip_z - radar_hole[1] / 2])
            cube([radar_bay_wall + 2, radar_hole[0], radar_hole[1]]);
        // charging socket: the cable reaches through the bay
        if (charger[0] > 0)
            translate([-bay_l - 1, at([0, charger_center_y])[1] - usb_cutout[0] / 2,
                       max(0.8, floor_t + charger_usb_z - usb_cutout[1] / 2)])
                cube([bay_l + 1.5, usb_cutout[0], usb_cutout[1]]);
    }
    // two rails with slots that hold the board's side edges (0.5 mm of each edge goes in)
    for (side = [0, 1]) translate([0, 0, floor_t - 0.01]) difference() {
        translate([radar_front_x - 1.2, side == 0 ? y0 - 1.3 : y1 - 0.5, 0]) cube([radar_board[2] + 2.7, 1.8, rail_h]);
        translate([radar_front_x - 0.15, side == 0 ? y0 - 0.01 : y1 - 0.51, -1]) cube([radar_board[2] + 0.3, 0.52, rail_h + 2]);
    }
}

// The radar lid's extra part: the plate over the bay, a lip that drops inside the bay's walls,
// and a rib that rests on the radar board's top edge so the board cannot rattle up and down.
radar_clamp_gap = 0.1;   // rib bottom to board top
module radar_lid_part() {
    inner_x0 = -bay_l + radar_bay_wall;
    hull() {
        for (y = [corner_r, outer[1] - corner_r]) translate([-bay_l + corner_r, y, z_wall]) cylinder(r = corner_r, h = lid_t);
        translate([0, 0, z_wall]) cube([corner_r, outer[1], lid_t]);
    }
    // lip inside the bay's three outer walls
    translate([inner_x0 + lip_gap, radar_bay_wall + lip_gap, z_wall - lip_h]) difference() {
        cube([-inner_x0 - lip_gap, outer[1] - 2 * radar_bay_wall - 2 * lip_gap, lip_h + 0.01]);
        translate([lip_t, lip_t, -1]) cube([-inner_x0, outer[1] - 2 * radar_bay_wall - 2 * lip_gap - 2 * lip_t, lip_h + 2]);
    }
    // clamp rib on the board's top edge, the length of the board
    rib_z = floor_t + radar_board[1] + radar_clamp_gap;
    translate([radar_front_x, radar_y - radar_board[0] / 2 + 1, rib_z]) cube([radar_board[2], radar_board[0] - 2, z_wall - rib_z + 0.01]);
}

module radar_board_mock() {
    color("green", 0.8) translate([radar_front_x, radar_y - radar_board[0] / 2, floor_t]) cube([radar_board[2], radar_board[0], radar_board[1]]);
    color("silver") translate([radar_front_x - radar_module_h + 0.2, radar_y - 7.5, floor_t + radar_board[1] / 2 - 9.3]) cube([radar_module_h - 0.2, 15, 18.6]);
    color("black") translate([radar_front_x - radar_module_h, radar_y - 2.75, radar_chip_z - 2.6]) cube([0.4, 5.5, 5.2]);   // the A121 chip
}

module base_body() {
    difference() {
        union() {
            rounded_box([outer[0], outer[1], z_wall], corner_r);
            translate([outer[0] / 2, outer[1], 0]) strap_lug();
            translate([outer[0] / 2, 0, 0]) mirror([0, 1, 0]) strap_lug();
        }
        // cavity
        translate([wall, wall, floor_t]) cube([inner[0], inner[1], z_wall]);
        // USB-C opening in the right-hand wall
        translate([outer[0] - wall - 1, at([0, usb_center_y])[1] - usb_cutout[0] / 2,
                   z_pcb - usb_below_pcb - usb_cutout[1] / 2])
            cube([wall + 2, usb_cutout[0], usb_cutout[1]]);
        // charger USB opening and accessory socket J4 opening in the left-hand wall
        wall_openings_left();
        if (base_text != "") translate([0, 0, -1]) linear_extrude(base_text_depth + 1) base_text_2d();
        // vertical grooves in both side walls that the screen clip's ribs run in
        if (screen_pack) clip_grooves(clip_groove[2], -lid_t + 0.01);
        // (r7: J4 lies flat and faces the left wall, just above the charger opening: in wall_openings_left)
    }
    // two rails that keep the charger board square to its opening
    if (charger[0] > 0) for (side = [-1, 1])
        translate([wall, at([0, charger_center_y])[1] + side * (charger[1] / 2 + 0.3) - (side < 0 ? 1 : 0), floor_t])
            translate([4, 0, 0]) cube([charger[0] - 8, 1, charger_fence_h]);
    // PCB posts with screw clearance and a counterbore for the head
    for (h = pcb_holes) translate(concat(at(h), [0])) difference() {
        cylinder(d = post_d, h = z_pcb);
        translate([0, 0, -1]) cylinder(d = screw_clear_d, h = z_pcb + 2);
        translate([0, 0, -1]) cylinder(d = screw_head_d, h = screw_head_h + 1);
    }
    // battery bay
    if (battery[0] > 0) battery_bay();
    // low printed stops that keep the foam-taped floor parts from sliding in a knock or a drop
    if (floor_stops) { clock_stops(); motor_stops(); }
    // rail on the right of the battery plug
    if (plug[0] > 0)
        translate(concat(at([plug_corner[0] + plug[0] + plug_rail[2], plug_corner[1] + plug[1]]), [floor_t - 0.01]))
            cube([plug_rail[0], plug[1], plug_rail[1] + 0.01]);
}

/* [Floor stops: printed corners round the clock module and arcs round the motor] */
floor_stops = true;
rtc_box = [6.0, 1.0, 22.0, 15.0];   // DS3231 module on the floor, socket removed: PCB x0, y0, x1, y1 (fit_check/model.py)
motor_center = [43.0, 29.0];         // coin vibration motor on the floor, PCB position
motor_d = 10.0;
stop_h = 2.5;                        // under the clock module's 4 mm and the motor's 3 mm, so they still sit on their tape
stop_t = 1.2;                        // JLC3DP flags walls under 1.2 mm as thin
stop_gap = 0.3;
// three L-shaped corners round the clock module; the PCB post at its fourth corner (top left) is the fourth stop
module clock_stops() {
    a = at([rtc_box[0], rtc_box[1]]); b = at([rtc_box[2], rtc_box[3]]);
    x0 = min(a[0], b[0]) - stop_gap; x1 = max(a[0], b[0]) + stop_gap;
    y0 = min(a[1], b[1]) - stop_gap; y1 = max(a[1], b[1]) + stop_gap;
    arm = 4;
    for (c = [[x1, y1, 1, 1], [x0, y0, -1, -1], [x1, y0, 1, -1]]) translate([0, 0, floor_t - 0.01]) {
        // c = corner x, y and which way is out
        translate([c[2] > 0 ? c[0] : c[0] - stop_t, c[3] > 0 ? c[1] - arm : c[1] - stop_t, 0]) cube([stop_t, arm + stop_t, stop_h + 0.01]);
        translate([c[2] > 0 ? c[0] - arm : c[0] - stop_t, c[3] > 0 ? c[1] : c[1] - stop_t, 0]) cube([arm + stop_t, stop_t, stop_h + 0.01]);
    }
}
// three short arcs round the motor
module motor_stops() {
    r = motor_d / 2 + stop_gap;
    translate(concat(at(motor_center), [floor_t - 0.01])) for (k = [0 : 2]) rotate(30 + 120 * k)
        rotate_extrude(angle = 50, $fn = 72) translate([r, 0]) square([stop_t, stop_h - 0.5]);
}

// The battery plug's space, for the fit check and the assembly picture.
module battery_plug() {
    translate(concat(at([plug_corner[0], plug_corner[1] + plug[1]]), [floor_t])) cube(plug);
}

// A box on the floor, closed on all four sides, open on top for the cover.
module battery_bay() {
    difference() {
        translate(concat(at([battery_corner[0], battery_corner[1] + battery[1]]), [floor_t]))
            difference() {
                translate([-bay_wall, -bay_wall, 0])
                    cube([battery[0] + 2 * bay_wall, battery[1] + 2 * bay_wall, battery[2] + bay_cover_plug]);
                translate([0, 0, -1]) cube([battery[0], battery[1], battery[2] + bay_cover_plug + 2]);   // the cell's space
                // wire notch at the foot of the charger-end wall
                translate([-bay_wall - 1, bay_notch_y, -1]) cube([bay_wall + 2, bay_notch[0], bay_notch[1] + 1]);
            }
        // keep the screw paths clear where a wall passes a PCB post
        for (h = pcb_holes) translate(concat(at(h), [-1])) {
            cylinder(d = screw_clear_d, h = z_pcb + 2);
            cylinder(d = screw_head_d, h = screw_head_h + 1);
        }
    }
}

// The bay's cover, as it prints and as it sits: plug at the bottom (into the box), plate on top,
// and two pillars that stand up to just under the PCB, so the board holds the cover down.
module battery_cover() {
    translate([bay_cover_fit, bay_cover_fit, 0])
        cube([battery[0] - 2 * bay_cover_fit, battery[1] - 2 * bay_cover_fit, bay_cover_plug + 0.01]);
    translate([-bay_wall, -bay_wall, bay_cover_plug]) cube([battery[0] + 2 * bay_wall, battery[1] + 2 * bay_wall, bay_cover_t]);
    for (c = bay_pillars)
        translate([c[0] - battery_corner[0], battery_corner[1] + battery[1] - c[1], bay_cover_plug + bay_cover_t - 0.01])
            cylinder(d = bay_pillar_d, h = below_pcb - bay_top - bay_pillar_gap + 0.01, $fn = 24);
}

// The cover in its place in the case.
module battery_cover_in_place() {
    translate(concat(at([battery_corner[0], battery_corner[1] + battery[1]]), [floor_t + battery[2]])) battery_cover();
}

// Lid in its assembled position (plate on top of the walls).
module lid() {
    difference() {
        union() {
            translate([0, 0, z_wall]) rounded_box([outer[0], outer[1], lid_t], corner_r);
            // locating lip
            translate([wall + lip_gap, wall + lip_gap, z_wall - lip_h]) difference() {
                cube([inner[0] - 2 * lip_gap, inner[1] - 2 * lip_gap, lip_h]);
                translate([lip_t, lip_t, -1])
                    cube([inner[0] - 2 * lip_gap - 2 * lip_t, inner[1] - 2 * lip_gap - 2 * lip_t, lip_h + 2]);
            }
            // snap dome: the two skirts its fingers click under, on the hole's left and right flats
            if (dome_mount == "snap") for (side = [-1, 1])
                translate(concat(at(led_center), [z_wall - snap_skirt_h]))
                    translate([side > 0 ? led_hole_flats / 2 - 0.01 : -led_hole_flats / 2 - snap_skirt_t, -(snap_w + 2 * snap_slot) / 2, 0])
                        cube([snap_skirt_t + 0.01, snap_w + 2 * snap_slot, snap_skirt_h + 0.01]);
            // radar bay: the lid runs on over the bay and closes it (only with radar_bay)
            if (radar_bay) radar_lid_part();
            // bosses that press the PCB onto the posts
            for (h = pcb_holes) translate(concat(at(h), [z_pcb + pcb[2]]))
                cylinder(d = boss_d, h = above_pcb);
        }
        for (h = pcb_holes) translate(concat(at(h), [z_pcb + pcb[2] - 1]))
            cylinder(d = screw_tap_d, h = above_pcb - 1);
        // display window (leaves a thin membrane on the outer face if asked to)
        translate([at(display_center)[0] - display_size[0] / 2 - window_margin,
                   at(display_center)[1] - display_size[1] / 2 - window_margin, z_wall - lip_h - 1])
            cube([display_size[0] + 2 * window_margin, display_size[1] + 2 * window_margin,
                  lip_h + 1 + lid_t - window_membrane + (window_membrane > 0 ? 0 : 1)]);
        for (b = button_centers) translate(concat(at(b), [z_wall - 1])) cylinder(d = button_hole_d, h = lid_t + 2);
        // snap dome: notch in the lid top under the dome's right foot, for a fingernail
        if (dome_mount == "snap")
            translate(concat(at(led_center), [total_h - pry_notch[2]]))
                translate([led_hole_flats / 2 - 0.01, -pry_notch[0] / 2, 0])
                    cube([dome_base_flats / 2 - led_hole_flats / 2 + pry_notch[1], pry_notch[0], pry_notch[2] + 1]);
        // hexagonal hole for the LED dome's stem (flats left-right, like the dome)
        translate(concat(at(led_center), [z_wall - 1])) rotate(30) cylinder(r = hex(led_hole_flats), h = lid_t + 2, $fn = 6);
        if (ldr_hole_d > 0) translate(concat(at(ldr_center), [z_wall - 1])) cylinder(d = ldr_hole_d, h = lid_t + 2);
        // accessory socket
        if (accessory_opening[0] > 0) {
            ax = at(accessory_center)[0] - accessory_opening[0] / 2;
            ay = at(accessory_center)[1] - accessory_opening[1] / 2;
            // through the plate
            translate([ax, ay, z_wall - 1]) cube([accessory_opening[0], accessory_opening[1], lid_t + 2]);
            // relief in the lip, which the socket body would otherwise hit
            translate([ax, ay, z_wall - lip_h - 1]) cube([accessory_opening[0], accessory_opening[1] + 3, lip_h + 1]);
            // round notch at the PIN 1 corner (top-left seen from the front), so a pack
            // cannot be read the wrong way round. Pin 1 = GND.
            translate([ax, ay + accessory_opening[1], z_wall - 1]) cylinder(d = accessory_pin1_notch_d, h = lid_t + 2);
        }
        if (lid_pattern != "none")
            translate([0, 0, total_h - pattern_depth]) linear_extrude(pattern_depth + 1) lid_pattern_2d();
        // pocket under the Screen Pack strip for the OLED's soldered (trimmed) pins
        if (screen_pack) pbox(pocket[0], pocket[1], pocket[2], pocket[3], -screen_pocket_depth, 1);
        // the screen clip's rib grooves continue through the plate's edges
        if (screen_pack) clip_grooves(-lid_t - 0.01, 1);
    }
}

// The rib grooves, left and right side walls, between heights z0 and z1 above the lid top.
module clip_grooves(z0, z1) {
    for (s = [0, 1]) clip_mirror(s)
        pbox(clip_face - 1, clip_face + clip_groove[1], clip_rib[2] - clip_groove[0] / 2,
             clip_rib[2] + clip_groove[0] / 2, z0, z1);
}

// s = 0: as modelled (left side); s = 1: mirrored onto the right side about the case centre.
module clip_mirror(s) {
    if (s == 0) children();
    else translate([outer[0], 0, 0]) mirror([1, 0, 0]) children();
}

// A box given in PCB x, PCB y (v) and height above the lid's top face, placed in the model.
module pbox(x0, x1, v0, v1, z0, z1) {
    translate([wall + gap + x0, wall + gap + pcb[1] - v1, total_h + z0]) cube([x1 - x0, v1 - v0, z1 - z0]);
}

// ------------------------------------------------------------ screen clip
// In its assembled position. Fitted from above AFTER the strip and the OLED are plugged in:
//  - two side arms run down the case's left and right faces and hook under the floor
//    (the bottom brace). The catch face slopes 18 degrees, so the arms' spring pulls the
//    clip down onto the lid and a case a little taller or shorter than case_h still fits;
//  - two end blocks rest on the lid top either side of the strip (the top brace), and
//    their front faces sit against the case's front face;
//  - a rib on each arm runs in a vertical groove in the case wall, so the clip cannot
//    slide forward or back, and guides it straight down while it is pushed on;
//  - the top plate sits 0.6 mm above the OLED glass with a window over the lit area,
//    open at the back: nothing presses on the module or on the display's thin skin.
// Nothing reaches under the strip, so it can go on and off with the strip in place.
module screen_clip() {
    xr = pcb[0] - clip_arm[0];                                     // right arm's outer face
    clip_half(clip_block_l);
    clip_mirror(1) clip_half(pcb[0] - clip_block_r);
    pbox(clip_arm[0], xr, clip_front[0], clip_front[1], -2.5, clip_top);                 // front wall
    difference() {                                                                       // top plate
        pbox(clip_arm[0], xr, clip_front[0], clip_back, clip_plate_z, clip_top);
        pbox(clip_glass[0], clip_glass[1], clip_glass[2], clip_arm_v[1] + 1, clip_plate_z - 1, clip_top + 1);
    }
}

// One arm with its hook, rib and end block (left side; mirrored for the right).
// reach = the end block's inner edge, in this side's PCB x.
module clip_half(reach) {
    a0 = clip_arm[0];
    a1 = clip_arm[1];
    low = clip_tip_z - 0.3;
    pbox(a0, a1, clip_arm_v[0], clip_arm_v[1], clip_zr - 0.01, clip_top);                // arm
    // hook: sloped catch on top, 0.3 mm flat at the tip, 45 degree lead-in underneath
    vprism(clip_arm_v[0], clip_arm_v[1]) polygon([
        [a0, clip_zr], [a1, clip_zr], [clip_tip, clip_tip_z], [clip_tip, low],
        [a1, low - (clip_tip - a1)], [a0, low - (clip_tip - a1)]]);
    // locating rib, with a 45 degree lead-in at its lower end
    vprism(clip_rib[2] - clip_rib[0] / 2, clip_rib[2] + clip_rib[0] / 2) polygon([
        [a1 - 0.01, clip_rib_z[1]], [a1 + clip_rib[1], clip_rib_z[1]],
        [a1 + clip_rib[1], clip_rib_z[0] + clip_rib[1]], [a1 - 0.01, clip_rib_z[0]]]);
    // end block: on the lid top, and down in front of the case's front face
    pbox(a1 - 0.01, reach, clip_front[0], clip_block_v[0] + 0.01, -2.5, clip_plate_z + 0.01);
    pbox(a1 - 0.01, reach, clip_block_v[0], clip_block_v[1], 0, clip_plate_z + 0.01);
}

// A 2D profile in (PCB x, height above the lid top), extruded from PCB y v0 to v1.
module vprism(v0, v1) {
    translate([wall + gap, wall + gap + pcb[1] - v0, total_h]) rotate([90, 0, 0])
        linear_extrude(v1 - v0) children();
}

// The clip's print orientation: lying on its front face, every feature a prism
// growing straight up from the bed. No supports.
module screen_clip_for_printing() {
    translate([0, 0, wall + gap + pcb[1] - clip_front[0]]) rotate([-90, 0, 0]) children();
}

// Stand-ins for the strip and the module, for the assembly view only.
module screen_pack_mock(column = 0) {
    color("darkgreen") pbox(screen_strip[0], screen_strip[2], screen_strip[1], screen_strip[3], 0, strip_t);
    color("black") pbox(oled_left[column], oled_left[column] + oled[0], oled_y - oled[1] / 2, oled_y + oled[1] / 2,
                        strip_t + screen_pin_h, oled_top);
    color("dimgray") pbox(oled_cols[column] - 1.27, oled_cols[column] + 1.27, oled_rows[0] - 1.27, oled_rows[3] + 1.27,
                          strip_t, strip_t + screen_pin_h);
    color("dimgray") pbox(43.2 - 1.27, 48.28 + 1.27, 1.4 - 1.27, 3.94 + 1.27, -screen_pin_h, 0);   // J1, in the lid opening
}

// ------------------------------------------------------- personal touches
// The strip of lid below the display, in model coordinates, minus a ring round each hole.
band_pcb_y = [display_center[1] + display_size[1] / 2 + window_margin + 1.2, pcb[1] + gap - 0.6];
band_x = [wall + 1.0, outer[0] - wall - 1.0];
band_y = [at([0, band_pcb_y[1]])[1], at([0, band_pcb_y[0]])[1]];

module band_area() {
    difference() {
        translate([band_x[0], band_y[0]]) square([band_x[1] - band_x[0], band_y[1] - band_y[0]]);
        for (b = button_centers) translate(at(b)) circle(d = button_hole_d + 2.4);
        translate(at(led_center)) circle(d = led_ring_d);
        if (ldr_hole_d > 0) translate(at(ldr_center)) circle(d = ldr_hole_d + 2.4);
    }
}

module lid_pattern_2d() {
    w = band_x[1] - band_x[0];
    h = band_y[1] - band_y[0];
    intersection() {
        band_area();
        if (lid_pattern == "honeycomb") {
            s = 3.2;                                           // cell size across flats
            for (i = [-1 : w / (s * 0.866) + 1], j = [-1 : h / s + 1])
                translate([band_x[0] + i * s * 0.866 * 1.0, band_y[0] + j * s + (i % 2) * s / 2])
                    difference() { circle(d = s / 0.866 + 0.01, $fn = 6); circle(d = (s - 0.5) / 0.866, $fn = 6); }
        } else if (lid_pattern == "staff") {
            for (k = [0 : 4]) translate([band_x[0], band_y[0] + h / 2 + (k - 2) * 1.6 - 0.2]) square([w, 0.4]);
        } else if (lid_pattern == "sine") {
            n = 60;
            for (k = [0 : n - 1]) hull() for (q = [k, k + 1])
                translate([band_x[0] + q * w / n, band_y[0] + h / 2 + 0.38 * h * sin(q * 720 / n)]) circle(d = 0.6, $fn = 8);
            translate([band_x[0], band_y[0] + h / 2 - 0.15]) square([w, 0.3]);          // the x-axis
        } else if (lid_pattern == "binary") {
            bits = [for (c = lid_binary_text) for (b = [7 : -1 : 0]) floor(ord(c) / pow(2, b)) % 2];
            pitch = w / max(1, len(bits));
            for (k = [0 : len(bits) - 1])
                translate([band_x[0] + (k + 0.5) * pitch - 0.3, band_y[0] + h / 2 - (bits[k] ? 0.35 : 0.15) * h])
                    square([0.6, (bits[k] ? 0.7 : 0.3) * h]);
        }
    }
}

module base_text_2d() {
    // Seen from underneath, so mirrored in x to read the right way round.
    translate([outer[0] / 2, outer[1] / 2]) mirror([1, 0]) {
        translate([0, base_text2 == "" ? 0 : base_text_size * 0.75])
            text(base_text, size = base_text_size, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
        if (base_text2 != "") translate([0, -base_text_size * 0.75])
            text(base_text2, size = base_text_size * 0.8, halign = "center", valign = "center", font = "Liberation Sans");
    }
}

// ------------------------------------------------------------ screen stand (board r7)
// Two rails under the colour screen module's long edges hold it screen_stand_h above the PCB, so
// the flat resistors under it stay clear. A brace at the bottom end ties the rails together, kept
// 0.7 mm below the module so it never presses on the screen's ribbon. Two pegs drop into holes H5
// and H6 to place it. The right rail is notched over two of the SuperMini's solder joints.
// Modelled in PCB coordinates with z = 0 on the PCB's top face. Print it upside down (part
// "screen_stand" is already flipped): flat top on the bed, pegs up, no supports.
stand_rails = [[15.3, 16.95], [40.9, 42.7]];     // PCB x of each rail
stand_y = [2.6, 41.4];
stand_pegs = [[16.6, 30.0], [41.6, 11.0]];      // H5, H6
stand_notches = [[41.8, 21.2], [41.8, 36.44]];  // over U1's pads at x 40.4 / 42.94
module screen_stand() {
    function sp(p) = [p[0], pcb[1] - p[1]];
    difference() {
        union() {
            for (r = stand_rails) translate([r[0], pcb[1] - stand_y[1], 0])
                cube([r[1] - r[0], stand_y[1] - stand_y[0], screen_stand_h]);
            translate([stand_rails[0][0], pcb[1] - stand_y[1], screen_stand_h - 1.7])
                cube([stand_rails[1][1] - stand_rails[0][0], 1.6, 1.0]);
            for (g = stand_pegs) translate(concat(sp(g), [-1.4])) cylinder(d = 1.9, h = 1.41, $fn = 24);
        }
        for (n = stand_notches) translate(concat(sp(n) - [2, 1.4], [-1])) cube([4, 2.8, 2.2]);
    }
}

// ------------------------------------------------------------ LED dome
// Modelled standing on its collar (z = 0 = underside of the lid), which is also
// how it prints: collar on the bed, no supports. Clear or translucent white
// PETG / resin; a 0.4 mm nozzle; 0.12-0.16 mm layers make the facets crisp.
module led_dome_collar() {
    stem_h = collar_t + lid_t;
    difference() {
        union() {
            difference() {                                                        // the ring under the lid
                intersection() {
                    cylinder(d = collar_d, h = collar_t, $fn = 64);
                    rotate(collar_trim_angle) translate([-collar_d, -collar_d, -1]) cube([2 * collar_d, collar_d + collar_trim, collar_t + 2]);
                    if (collar_cut_right > 0) translate([-collar_d, -collar_d, -1]) cube([collar_d + collar_cut_right, 2 * collar_d, collar_t + 2]);
                }
                for (h = pcb_holes) translate(concat(at(h) - at(led_center), [-1]))   // clear of the lid's bosses
                    cylinder(d = boss_d + 0.6, h = collar_t + 2, $fn = 32);
            }
            rotate(30) cylinder(r = hex(stem_flats), h = stem_h + 0.01, $fn = 6);            // through the lid
            translate([0, 0, stem_h]) rotate(30)                                  // the half-hexagon dome
                cylinder(r1 = hex(stem_flats), r2 = hex(dome_top_flats), h = dome_h, $fn = 6);
        }
        // the LED's bore through the stem, with a lead-in that guides the LED in
        translate([0, 0, -1]) cylinder(d = led_bore_d, h = stem_h + 1.01, $fn = 48);
        translate([0, 0, -0.01]) cylinder(d1 = led_bore_d + 2 * bore_chamfer, d2 = led_bore_d, h = bore_chamfer, $fn = 48);
        // the dome is a hollow hexagonal shell dome_wall thick, so the whole of it lights up
        // the sloping sides are dome_wall thick measured square to the slope, not just across
        dome_shell = dome_wall / cos(atan((stem_flats - dome_top_flats) / 2 / dome_h));
        translate([0, 0, stem_h - 0.01]) rotate(30)
            cylinder(r1 = hex(stem_flats - 2 * dome_shell),
                     r2 = hex(stem_flats - 2 * dome_shell - (stem_flats - dome_top_flats) * (dome_h - dome_top_t) / dome_h),
                     h = dome_h - dome_top_t + 0.01, $fn = 6);
    }
}

module led_dome() { if (dome_mount == "snap") led_dome_snap(); else led_dome_collar(); }

// The dome where it sits in the case.
module led_dome_in_place() {
    if (dome_mount == "snap") translate(concat(at(led_center), [total_h])) led_dome_snap();
    else translate(concat(at(led_center), [z_wall - collar_t])) led_dome_collar();
}

// Snap dome, modelled where it sits: z = 0 is the lid's top face. It prints upside down or on its side;
// JLC3DP chooses the orientation and supports for resin.
module led_dome_snap() {
    slope = (dome_base_flats - dome_top_flats) / 2 / (dome_h - dome_band);   // run per unit height, each side
    dome_shell = dome_wall / cos(atan(slope));
    inner_flats = stem_flats - 2 * snap_t;
    difference() {
        union() {
            // the half-hexagon dome, standing on its foot on the lid; a short upright band at the foot
            // keeps its bottom edge blunt, so the resin cannot chip there
            rotate(30) cylinder(r = hex(dome_base_flats), h = dome_band + 0.01, $fn = 6);
            translate([0, 0, dome_band]) rotate(30) cylinder(r1 = hex(dome_base_flats), r2 = hex(dome_top_flats), h = dome_h - dome_band, $fn = 6);
            // the stem through the lid: a hexagonal tube
            translate([0, 0, -lid_t]) rotate(30) cylinder(r = hex(stem_flats), h = lid_t + 0.01, $fn = 6);
            // the two fingers carry on below the lid, past the skirts, and end in hooks
            for (side = [-1, 1]) mirror([side < 0 ? 1 : 0, 0, 0]) {
                bottom = snap_top_z - snap_dz - snap_in_dz;
                translate([stem_flats / 2 - snap_t, -snap_w / 2, bottom]) cube([snap_t, snap_w, -bottom - lid_t + 0.01]);
                // hook profile in x-z, swept along the finger's width
                translate([0, snap_w / 2, 0]) rotate([90, 0, 0]) linear_extrude(snap_w)
                    polygon([[stem_flats / 2 - 0.01, snap_top_z], [stem_flats / 2 + snap_hook, snap_top_z - snap_dz],
                             [stem_flats / 2 - 0.01, snap_top_z - snap_dz - snap_in_dz]]);
            }
        }
        // hollow dome: the shell is dome_wall thick square to its slope; a solid foot ring joins it to the stem
        cav0 = max(dome_foot_t, dome_band);
        translate([0, 0, cav0]) rotate(30)
            cylinder(r1 = hex(dome_base_flats - 2 * dome_shell - 2 * slope * (cav0 - dome_band)),
                     r2 = hex(dome_base_flats - 2 * dome_shell - 2 * slope * (dome_h - dome_top_t - dome_band)),
                     h = dome_h - dome_top_t - cav0, $fn = 6);
        // the stem's inside, open down to the LED (the light comes up through it)
        translate([0, 0, -lid_t - 1]) rotate(30) cylinder(r = hex(inner_flats), h = lid_t + 1 + max(dome_foot_t, dome_band) + 0.02, $fn = 6);
        // slots that free each finger from the rest of the stem, from below up to snap_root under the lid's top face
        // (each slot runs on past the stem's corner, so no knife edge is left beside it)
        for (side = [-1, 1]) for (e = [-1, 1])
            translate([side * (stem_flats / 2 - snap_t / 2), e * (snap_w / 2 + (snap_slot + 0.8) / 2), -lid_t / 2 - 0.5 - snap_root])
                cube([snap_t + 2.4, snap_slot + 0.8, lid_t + 1], center = true);
        // below the solid ring only the two fingers stay: the stem's front and back corners are cut away,
        // which leaves no thin slivers where the slots cross them
        for (e = [-1, 1]) translate([-stem_flats, e > 0 ? snap_w / 2 + snap_slot : -stem_flats - snap_w / 2 - snap_slot, -lid_t - 1])
            cube([2 * stem_flats, stem_flats, lid_t + 1 - snap_root]);
    }
}

// Sets the LED's height while it is soldered: the LED's flange sits on it, the legs
// go through the slot. Leave it in place.
module led_spacer() {
    difference() {
        translate([-3.3, -1.6, 0]) cube([6.6, 3.2, led_spacer_h]);
        translate([-2.4, -0.6, -1]) cube([4.8, 1.2, led_spacer_h + 2]);
    }
}

module lid_for_printing() {
    translate([0, outer[1], total_h]) rotate([180, 0, 0]) lid();
}

// Small piece to check screw, post and boss fit before printing the real thing.
module fit_test() {
    intersection() {
        base();
        translate([-10, -10, 0]) cube([wall + gap + 16, wall + gap + 16, z_pcb + 2]);
    }
    translate([30, 0, 0]) intersection() {
        lid_for_printing();
        translate([-1, -1, 0]) cube([wall + gap + 17, wall + gap + 17, total_h]);
    }
    translate([-at([battery_corner[0], 0])[0] + 1, 26, 0]) battery_test();
}

// The battery bay with the floor under it: check that your cell slides in and is covered.
module battery_test() {
    intersection() {
        base();
        translate(concat(at([battery_corner[0] - bay_wall - 1, battery_corner[1] + battery[1] + bay_wall + 0.5]), [0]))
            cube([battery[0] + 2 * bay_wall + 1.5, battery[1] + 2 * bay_wall + 1, floor_t + battery[2] + bay_cover_plug + 0.01]);
    }
    translate(concat(at([battery_corner[0], battery_corner[1] + battery[1]]) + [0, -battery[1] - 2 * bay_wall - 4], [0])) battery_cover();
}

if (part == "base") base();
else if (part == "radar_bay_check") { base(); radar_board_mock(); %lid(); }
else if (part == "radar_bay_cutaway") { difference() { base(); translate([-30, -30, 16]) cube([200, 200, 50]); } radar_board_mock(); }   // for pictures
else if (part == "radar_bay_clash") intersection() { base(); radar_board_mock(); }   // must come out empty
else if (part == "radar_lid_clash") intersection() { lid(); radar_board_mock(); }   // must come out empty too
else if (part == "lid") lid_for_printing();
else if (part == "plate") { base(); translate([0, outer[1] + 14, 0]) lid_for_printing(); }
else if (part == "fit_test") fit_test();
else if (part == "battery_test") battery_test();
else if (part == "battery_cover") battery_cover();
else if (part == "led_dome") led_dome();
else if (part == "screen_stand") translate([0, 0, screen_stand_h]) mirror([0, 0, 1]) screen_stand();
else if (part == "led_spacer") led_spacer();
else if (part == "led_parts") { led_dome(); translate([max(collar_d, dome_base_flats) / 2 + 6, 0, 0]) led_spacer(); }
else if (part == "screen_clip") screen_clip_for_printing() screen_clip();
// Left end only (arm, hook, rib, end block): a cheap print to check the fit first.
else if (part == "screen_clip_test") screen_clip_for_printing() intersection() {
    screen_clip();
    translate([-20, -20, -20]) cube([20 + wall + gap + clip_block_l + 0.5, outer[1] + 40, total_h + 60]);
}
else if (part == "screen_assembly") { base(); lid(); screen_pack_mock(); color("orange", 0.7) screen_clip(); }
else {
    base();
    if (battery[0] > 0) color("white", 0.8) battery_cover_in_place();
    if (plug[0] > 0) color("orange", 0.9) battery_plug();
    %lid();
    color("white", 0.8) led_dome_in_place();
    color("green", 0.6) translate([wall + gap, wall + gap, z_pcb]) cube(pcb);
    if (screen_pack) { screen_pack_mock(); color("orange", 0.5) screen_clip(); }
    else color("royalblue", 0.8) translate([wall + gap, wall + gap, z_pcb + pcb[2]]) screen_stand();
}

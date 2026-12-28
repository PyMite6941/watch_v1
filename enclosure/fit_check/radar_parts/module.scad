include <../build/lib.scad>
radar_bay = true;
translate([radar_front_x - radar_module_h + 0.2, radar_y - 7.5, floor_t + radar_board[1] / 2 - 9.3]) cube([radar_module_h - 0.2, 15, 18.6]);

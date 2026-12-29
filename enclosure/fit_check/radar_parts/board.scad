include <../build/lib.scad>
radar_bay = true;
translate([radar_front_x, radar_y - radar_board[0] / 2, floor_t]) cube([radar_board[2], radar_board[0], radar_board[1]]);

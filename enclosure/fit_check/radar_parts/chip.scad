include <../build/lib.scad>
radar_bay = true;
translate([radar_front_x - radar_module_h, radar_y - 2.75, radar_chip_z - 2.6]) cube([0.4, 5.5, 5.2]);

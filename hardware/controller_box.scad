// Air-valve controller box: Waveshare + Mean Well DIN-rail supplies (v2: 130 mm inside, 3.5 mm lid ledge, 4 corner wall holes reachable with the DIN parts installed)
// Open front closed by 1/8" plexiglass in a recessed lip, 4x M3 pan-head screws into brass inserts.
// part = "box" | "lid" | "lid2d" (outline for the Shaper Origin, export as SVG) | "both"
part = "both";
$fn = 96;

// ---- inside and walls ----
IW = 130; IH = 130;             // inside width and height (below the lip)
ID = 73.3;                      // inside depth, back floor to underside of the plexiglass
rim = 2.0; ledge = 1.5;         // same lip as the button box
wall = rim + ledge;             // 3.5
floor_t = 3.5;                  // back
LT = 3.2;                       // pocket depth for 1/8" (3.175) plexiglass
clr = 0.25;                     // lid clearance per side
BW = IW + 2*wall; BH = IH + 2*wall;     // 137 x 137 outside
BD = floor_t + ID + LT;                  // 80 deep
BR = 6;                         // outside corner radius, same as the button box
chamf = 0.6;

// ---- lid (plexiglass) ----
LW = BW - 2*rim - 2*clr;        // 132.5
LH = BH - 2*rim - 2*clr;
LR = BR - rim - clr;            // 3.75
off = rim + clr;

// ---- corner bosses for M3 inserts (same as the button box) ----
boss_c = 8.5; boss_d = 9;
ins_d = 4.0; ins_depth = 6.0; pilot_d = 2.6; pilot_depth = 12;
screw_clear = 3.4;

// ---- DIN rail: 2 pads with M3 inserts on the back, 75 mm apart (3 slot pitches of slotted TH35) ----
rail_y = BH/2;                  // rail centreline; 90 mm tall DIN parts leave 20 mm free above and below
rail_dx = 37.5;
pad_d = 10; pad_h = 4;

// ---- wall mounting: 4x M4 near the corners, outside the DIN parts' footprint (x 15-115, y 20-110 inside) ----
mount_d = 4.5; mount_in = 12;   // hole centres 12 mm in from the inside walls
mounts = [for (x = [wall+mount_in, BW-wall-mount_in], y = [wall+mount_in, BH-wall-mount_in]) [x, y]];
// ---- wider lid ledge: a band under the lid sticks out 2 mm past the wall, 45 deg chamfer below ----
ledge_extra = 2.0; band_h = 2.5;

// ---- cable ports along the bottom (y = 0): [x, bore, sleeve OD, label] ----
ports = [ [BW/2 - 35, 9.0, 18, "AC"],      // 120 VAC cord (SJT 18/3 is ~7-8 mm)
          [BW/2,      6.5, 15, "12V"],     // 12 VDC to the valve
          [BW/2 + 35, 6.5, 15, "Cat5"] ];  // Cat5 from the button box
gl_len = 10;
zt_w = 12; zt_y = 8; zt_slot_w = 4.0; zt_slot_h = 2.0;
function pz(p) = floor_t + 2 + p[1]/2 + 3.5;   // bore centre height: leaves room for the zip-tie block under the cable

module rr(w, h, r) { offset(r=r) offset(delta=-r) square([w, h]); }
module box_outline(inset=0) { translate([inset, inset]) rr(BW-2*inset, BH-2*inset, max(BR-inset, 0.5)); }
module teardrop(r, h) { rotate([-90,0,0]) linear_extrude(h) union() { circle(r); rotate(225) square(r); } }

module box() {
  difference() {
    union() {
      hull() {
        linear_extrude(0.01) box_outline(chamf);
        translate([0,0,chamf]) linear_extrude(BD - 2*chamf) box_outline();
        translate([0,0,BD-0.01]) linear_extrude(0.01) box_outline(chamf);
      }
      for (p = ports) translate([p[0], 0, 0]) hull() {
        translate([0, 0.01, pz(p)]) rotate([90,0,0]) cylinder(d=p[2], h=gl_len);
        translate([-p[2]/2, -gl_len, 0]) cube([p[2], gl_len + 0.01, 0.01]);
      }
    }
    translate([0,0,floor_t]) linear_extrude(BD) box_outline(wall);
    translate([0,0,BD-LT]) linear_extrude(LT+1) box_outline(rim);
    for (m = mounts) translate([m[0], m[1], -1]) cylinder(d=mount_d, h=floor_t+2);
    for (p = ports) {
      translate([p[0], -gl_len-1, pz(p)]) teardrop(p[1]/2, gl_len + wall + 2);
      translate([p[0], -gl_len-0.01, pz(p)]) rotate([-90,0,0]) cylinder(d1=p[1]+2, d2=p[1], h=1);
    }
  }
  // lid ledge band
  difference() {
    translate([0,0,BD-LT-band_h-ledge_extra]) linear_extrude(band_h+ledge_extra) box_outline(wall-0.01);
    hull() {   // 45 deg chamfer under the band
      translate([0,0,BD-LT-band_h-ledge_extra-0.01]) linear_extrude(0.01) box_outline(wall);
      translate([0,0,BD-LT-band_h]) linear_extrude(0.01) box_outline(wall+ledge_extra);
    }
    translate([0,0,BD-LT-band_h]) linear_extrude(band_h+1) box_outline(wall+ledge_extra);
  }
  // corner bosses, solid into the corners
  for (x = [boss_c, BW-boss_c], y = [boss_c, BH-boss_c])
    difference() {
      union() {
        translate([x, y, floor_t-0.01]) cylinder(d=boss_d, h=BD-LT-floor_t+0.01);
        translate([x, y, floor_t-0.01]) mirror([x<BW/2 ? 0 : 1, 0, 0]) mirror([0, y<BH/2 ? 0 : 1, 0]) {
          translate([-(boss_c-wall+0.5), -(boss_c-wall+0.5), 0]) cube([boss_c-wall+0.5, boss_c-wall+0.5+boss_d/2, BD-LT-floor_t+0.01]);
          translate([-(boss_c-wall+0.5), -(boss_c-wall+0.5), 0]) cube([boss_c-wall+0.5+boss_d/2, boss_c-wall+0.5, BD-LT-floor_t+0.01]);
        }
      }
      translate([x, y, BD-LT-ins_depth]) cylinder(d=ins_d, h=ins_depth+1);
      translate([x, y, BD-LT-0.5]) cylinder(d1=ins_d, d2=ins_d+1, h=0.51);
      translate([x, y, BD-LT-pilot_depth]) cylinder(d=pilot_d, h=pilot_depth);
    }
  // DIN-rail pads with M3 inserts
  for (s = [-1,1]) translate([BW/2 + s*rail_dx, rail_y, floor_t-0.01]) difference() {
    cylinder(d=pad_d, h=pad_h+0.01);
    translate([0,0,pad_h+0.01-ins_depth]) cylinder(d=ins_d, h=ins_depth+1);
    translate([0,0,pad_h-0.5]) cylinder(d1=ins_d, d2=ins_d+1, h=0.52);
  }
  // zip-tie anchors just inside each port
  for (p = ports) difference() {
    translate([p[0] - zt_w/2, wall - 0.01, floor_t - 0.01]) cube([zt_w, zt_y, pz(p) - p[1]/2 - floor_t + 0.01]);
    translate([p[0] - zt_w/2 - 1, wall + zt_y/2 - zt_slot_w/2, floor_t + 1.5]) cube([zt_w + 2, zt_slot_w, zt_slot_h]);
  }
}

module lid2d() {
  difference() {
    rr(LW, LH, LR);
    for (x = [boss_c-off, LW-(boss_c-off)], y = [boss_c-off, LH-(boss_c-off)]) translate([x, y]) circle(d=screw_clear);
  }
}
module lid() { linear_extrude(3.175) lid2d(); }

if (part == "box") box();
if (part == "lid") lid();
if (part == "lid2d") lid2d();
if (part == "both") {
  color("silver") box();
  color([0.7,0.85,1,0.35]) translate([off, off, BD-LT]) lid();
}

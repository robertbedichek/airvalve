// Air-valve control box + matching front plate (v1)
// part = "box" | "plate" | "both" (both = assembled, for renders)
part = "both";
$fn = 96;

// ---- box ----
BW = 85; BD = 85; BH = 45;     // outside: width, height (on the wall), depth
BR = 6;                         // outside corner radius
rim = 2.0;                      // wall beside the plate (the lip)
ledge = 1.5;                    // shelf the plate rests on
wall = rim + ledge;             // 3.5 mm wall below the plate
floor_t = 3.0;                  // back
PT = 2.5;                       // plate thickness (FPD aluminium 2.5 mm)
clr = 0.25;                     // plate-to-lip clearance per side
chamf = 0.6;                    // outside edge chamfers (also stops elephant foot)

// ---- plate (derived from the box so they always match) ----
PW = BW - 2*rim - 2*clr;        // 80.5
PH = BD - 2*rim - 2*clr;        // 80.5
PR = BR - rim - clr;            // 3.75
off = rim + clr;                // plate origin inside the box (2.25)

// ---- corner bosses, M3 heat-set inserts ----
boss_c = 8.5;                   // boss centre from the box's outside edges
boss_d = 9;
ins_d = 4.0; ins_depth = 6.0;   // M3 x 5.7 insert
pilot_d = 2.6; pilot_depth = 12;
screw_clear = 3.4;              // M3 pan-head clearance in the plate

// ---- back: two M4 wall-mount holes ----
mount_d = 4.5; mount_dx = 27;   // on the horizontal centreline, +-27 mm

// ---- Cat5 entry on the bottom side (y = 0) ----
cab_d = 6.5;                    // Cat5 jacket ~5-6 mm
cab_z = 12;                     // centre height above the back
gl_d = 15; gl_len = 10;         // outside sleeve
// zip-tie anchor inside, under the cable
zt_w = 12; zt_y = 8; zt_top = cab_z - cab_d/2;
zt_slot_w = 4.0; zt_slot_h = 2.0;

// ---- engraving ----
engrave = 0.6; font = "DIN Alternate:style=Bold";
texts = [ ["Compressed Air", PH/2 + 18.70, 69.2],
          ["Valve Control",  PH/2 - 26.30, 60.4] ];
btn_d = 22.0;

module rr(w, h, r) { offset(r=r) offset(delta=-r) square([w, h]); }
module box_outline(inset=0) { translate([inset, inset]) rr(BW-2*inset, BD-2*inset, max(BR-inset, 0.5)); }

module teardrop(r, h) {   // horizontal hole along +y that prints without support
  rotate([-90,0,0]) linear_extrude(h) union() {
    circle(r);
    rotate(225) square(r);
  }
}

module box() {
  difference() {
    union() {
      // shell with chamfered back and front outside edges
      hull() {
        linear_extrude(0.01) box_outline(chamf);
        translate([0,0,chamf]) linear_extrude(BH - 2*chamf) box_outline();
        translate([0,0,BH-0.01]) linear_extrude(0.01) box_outline(chamf);
      }
      // Cat5 sleeve: flat underside flush with the back, so it prints without support
      translate([BW/2, 0, 0]) hull() {
        translate([0, 0.01, cab_z]) rotate([90,0,0]) cylinder(d=gl_d, h=gl_len);
        translate([-gl_d/2, -gl_len, 0]) cube([gl_d, gl_len + 0.01, 0.01]);
      }
    }
    // cavity
    translate([0,0,floor_t]) linear_extrude(BH) box_outline(wall);
    // plate pocket (inside the lip)
    translate([0,0,BH-PT]) linear_extrude(PT+1) box_outline(rim);
    // wall-mount holes
    for (s = [-1,1]) translate([BW/2 + s*mount_dx, BD/2, -1]) cylinder(d=mount_d, h=floor_t+2);
    // Cat5 bore through the sleeve and wall, outer mouth chamfered
    translate([BW/2, -gl_len-1, cab_z]) teardrop(cab_d/2, gl_len + wall + 2);
    translate([BW/2, -gl_len-0.01, cab_z]) rotate([-90,0,0]) cylinder(d1=cab_d+2, d2=cab_d, h=1);
  }
  // corner bosses
  for (x = [boss_c, BW-boss_c], y = [boss_c, BD-boss_c])
    difference() {
      union() {
        translate([x, y, floor_t-0.01]) cylinder(d=boss_d, h=BH-PT-floor_t+0.01);
        // fill the corner: boss is solid with both walls, no slits
        translate([x, y, floor_t-0.01]) mirror([x<BW/2 ? 0 : 1, 0, 0]) mirror([0, y<BD/2 ? 0 : 1, 0]) {
          translate([-(boss_c-wall+0.5), -(boss_c-wall+0.5), 0]) cube([boss_c-wall+0.5, boss_c-wall+0.5+boss_d/2, BH-PT-floor_t+0.01]);
          translate([-(boss_c-wall+0.5), -(boss_c-wall+0.5), 0]) cube([boss_c-wall+0.5+boss_d/2, boss_c-wall+0.5, BH-PT-floor_t+0.01]);
        }
      }
      translate([x, y, BH-PT-ins_depth]) cylinder(d=ins_d, h=ins_depth+1);
      translate([x, y, BH-PT-0.5]) cylinder(d1=ins_d, d2=ins_d+1, h=0.51);
      translate([x, y, BH-PT-pilot_depth]) cylinder(d=pilot_d, h=pilot_depth);
    }
  // zip-tie anchor under the cable, just inside the entry
  difference() {
    translate([BW/2 - zt_w/2, wall - 0.01, floor_t - 0.01]) cube([zt_w, zt_y, zt_top - floor_t + 0.01]);
    translate([BW/2 - zt_w/2 - 1, wall + zt_y/2 - zt_slot_w/2, floor_t + 1.5]) cube([zt_w + 2, zt_slot_w, zt_slot_h]);
  }
}

module plate() {
  difference() {
    linear_extrude(PT) rr(PW, PH, PR);
    for (x = [boss_c-off, PW-(boss_c-off)], y = [boss_c-off, PH-(boss_c-off)])
      translate([x, y, -1]) cylinder(d=screw_clear, h=PT+2);
    translate([PW/2, PH/2, -1]) cylinder(d=btn_d, h=PT+2);
    for (t = texts) translate([PW/2, t[1], PT-engrave])
      linear_extrude(engrave+1) resize([t[2], 0], auto=true) text(t[0], size=10, font=font, halign="center");
  }
}

if (part == "box") box();
if (part == "plate") plate();
if (part == "both") {
  color("silver") box();
  color("gainsboro") translate([off, off, BH-PT]) plate();
}

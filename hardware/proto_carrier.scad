// Air-valve controller: DIN-rail (TH35-7.5) card carrier for the small proto board.
// v2 2026-12-31: grips the board's 25.5 mm sides (30.5 between posts), 4 mm posts 12 mm wide, 1.7 mm tighter on the rail.
// The board stands on edge, square to the rail (like a thin DIN module), slides down two grooves onto a stop,
// and is held by a zip tie through both uprights above its top edge.
// Axes: X along the rail (carrier width), Y across the rail, Z out from the wall; z = 0 is the rail's front face.
// Print lying on the X = 0 face (the YZ profile flat on the bed), no supports: grooves and tie holes are short bridges.
// part = "carrier" (for STL) | "assembly" (carrier + ghost rail and board, for renders)
part = "assembly";
$fn = 48;

// ---- the board (measured 2026-12-31: 25.5 x 30.5 x 1.6, 16 mm overall with parts and solder) ----
bw = 30.5;    // board width, across the rail (Y): the grooves grip the two 25.5 mm sides (Rob, 2026-12-31)
bh = 25.5;    // board height, out from the rail (Z)
bt = 1.6;     // board thickness
sold = 3;     // solder joints / leads below the board (solder side faces -X, toward the Waveshare)
comp = 11.4;  // tallest part above the board (component side faces +X); sold + bt + comp = 16
edge = 1.2;   // how far the grooves cover the board's side edges (clear edges: 2 mm and 5 mm)

// ---- carrier ----
clr = 0.2;                  // board clearance per side in the grooves
gw = bt + 0.4;              // groove width
xs = sold + 0.5;            // groove starts here: room for the solder side
wx = xs + gw + 6.5;         // carrier width along the rail (12 mm; was 9.5)
base_t = 4;                 // base bar thickness
lift = 2;                   // board bottom edge sits this far above the base (room for leads on the bottom edge)
uw = 4;                     // solid upright behind the groove (was 2.5)
top_extra = 4;              // upright above the board, for the zip-tie holes
tie_w = 4; tie_h = 2;       // zip-tie hole (along Y, through both uprights)

yi = bw/2 - edge;           // upright inner face
yo = bw/2 + clr + uw;       // upright outer face
zb = base_t + lift;         // board bottom edge
zt = zb + bh + top_extra;   // top of the uprights

// ---- DIN TH35-7.5 rail ----
rail_w = 35; flange = 1.0; hat_w = 27; rail_d = 7.5;
lip_in = rail_w/2 - 1.3;    // lips reach 1.3 mm over each flange
lip_z = flange + 0.1;       // lip top face this far behind the rail face
lip_t = 1.4;
// fixed hook on -Y
hook_c = 0.1;               // fixed hook's clearance to the rail edge (was 0.2)
hook_o = max(rail_w/2 + 2.0, yo);
// spring latch on +Y: a leaf hung from the upright, flexes outward in Y
leaf_gap = 1.0; leaf_t = 1.6;
leaf_i = max(yo, rail_w/2 + 0.2) + leaf_gap;
latch_i = rail_w/2 - 0.4;   // latch face on the rail edge: 0.3 mm press fit in all, taken up by the leaf (was +1.2 clear)
leaf_o = leaf_i + leaf_t;
leaf_top = base_t + 16;     // where the leaf joins the upright (~24 mm of spring)
tab = 2.5;                  // pry tab on the leaf's foot

module profile_base() {
  // base bar
  translate([-hook_o, 0]) square([hook_o + yo, base_t]);
  // fixed hook (-Y)
  translate([-hook_o, -(lip_z + lip_t)]) square([hook_o - rail_w/2 - hook_c, lip_z + lip_t + 0.01]);
  translate([-hook_o, -(lip_z + lip_t)]) square([hook_o - lip_in, lip_t]);
  // leaf (+Y), its bridge to the upright, the latch lip with a 45 deg lead-in, and a pry tab
  translate([leaf_i, -(lip_z + lip_t + (leaf_i - lip_in))]) square([leaf_t, leaf_top + 3 + lip_z + lip_t + (leaf_i - lip_in)]);
  translate([yo - 0.01, leaf_top]) square([leaf_o - yo + 0.01, 3]);
  polygon([[lip_in, -lip_z], [leaf_i + 0.01, -lip_z], [leaf_i + 0.01, -(lip_z + lip_t + (leaf_i - lip_in))], [lip_in, -(lip_z + lip_t)]]);
  translate([leaf_o - 0.01, -(lip_z + lip_t + (leaf_i - lip_in))]) square([tab, 2]);
  // latch foot reaching in from the leaf to the rail edge; its top stays 0.3 mm below the base bar so it can slide
  translate([latch_i, -lip_z]) square([leaf_i - latch_i + 0.01, lip_z - 0.3]);
}

module carrier() {
  difference() {
    union() {
      linear_extrude(wx) profile_base();                                   // extruded along +X (the rail)
      for (s = [-1, 1]) translate([0, 0, 0]) linear_extrude(wx)            // uprights
        translate([s < 0 ? -yo : yi, base_t - 0.01]) square([yo - yi, zt - base_t + 0.01]);
    }
    // grooves (run along Z, open at the top, stop at the board's bottom edge)
    for (s = [-1, 1]) translate([0, 0, xs])
      linear_extrude(gw) translate([s < 0 ? -(bw/2 + clr) : yi - 0.01, zb]) square([bw/2 + clr - yi + 0.01, zt]);
    // zip-tie holes along Y through both uprights, just above the board's top edge
    translate([0, zb + bh + 0.5 + tie_h/2, xs + gw/2]) cube([2*yo + 2, tie_h, tie_w], center=true);
  }
}

module rail() {
  color("silver") translate([0, 0, -40]) linear_extrude(80) union() {
    translate([-rail_w/2, -flange]) square([rail_w/2 - hat_w/2 + 1, flange]);
    translate([hat_w/2 - 1, -flange]) square([rail_w/2 - hat_w/2 + 1, flange]);
    translate([-hat_w/2, -rail_d]) square([1, rail_d]);
    translate([hat_w/2 - 1, -rail_d]) square([1, rail_d]);
    translate([-hat_w/2, -rail_d]) square([hat_w, 1]);
  }
}

module board() {
  color("DarkSlateGray") translate([-bw/2, zb, xs + 0.2]) cube([bw, bh, bt]);   // (in carrier coords: Y, Z, X)
  color("Tomato", 0.35) translate([-bw/2 + 1, zb + 1, xs + 0.2 - sold]) cube([bw - 2, bh - 2, sold]);           // solder side
  color("SkyBlue", 0.35) translate([-bw/2 + 1, zb + 1, xs + 0.2 + bt]) cube([bw - 2, bh - 2, comp]);           // parts
}

// carrier coords above are (Y, Z, X) = (x, y, z) of the extrusion; map to world X along rail, Y across, Z out.
module to_world() multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]]) children();

if (part == "carrier") {
  carrier();                                  // print orientation: X = 0 face on the bed
} else {
  to_world() { color("Gold") carrier(); board(); }
  multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]]) rail();
}

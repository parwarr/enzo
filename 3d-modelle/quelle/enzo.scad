// Enzo the Robot Head - all printable parts, parametric.
// Units: mm. Select a part with -D 'part="face"' etc.
// Coordinate systems:
//   head : x right, y forward (face front at y=0), z up (head bottom z=0)
//   eye  : origin on the eye pivot axis between both eyes (head [0, EY, EZ])
//   neck : origin on top of the turntable, nod axis along x at z=HN
//   base : origin at floor centre of the base box

part = "assembly";
$fn = 48;
e = 0.01;

// ---------------- poses (assembly only) ----------------
pitch = 0;  yaw = 0;  lid = 0;  jaw = 0;  nod = 0;  turn = 0;
show_servos = true;
show_shell = true;
show_head = true;

// ---------------- general ----------------
M3_FREE = 3.4;  M3_TAP = 2.8;  WIRE = 1.6;

// ---------------- servo dimensions ----------------
// SG90 / MG90S (same mounting)
SG_L = 22.6; SG_W = 12.3; SG_TABZ = 15.9; SG_TABT = 2.5; SG_TOP = 6.8;
SG_TABL = 32.3; SG_HOLE = 27.6; SG_OFF = 5.9;   // shaft centre from body end
// MG996R
MG_L = 40.7; MG_W = 19.7; MG_TABZ = 26.6; MG_TABT = 2.5; MG_TOP = 10.4;
MG_TABL = 54.5; MG_HOLE_L = 49.5; MG_HOLE_W = 10; MG_OFF = 10.2;
CLR = 0.4;

// ---------------- head ----------------
FACE_T = 3;
EX = 25; EY = -14; EZ = 66;          // eye centres (+-EX, EY, EZ)
EYE_R = 14; SOCKET_R = 19;
MOUTH_W = 46; MOUTH_Z0 = 16; MOUTH_Z1 = 30;
JAW_Y = -35; JAW_Z = 29;              // jaw pivot axis (along x)
PITCH_SERVO = [-39.5, -39];           // pitch servo shaft (head x,y), shelf top z=20
SHELF_Z = 20;
FRAME_SHELF_TOP = -7;                 // eye coords
YAW_SHAFT = [0, -30];  LID_SHAFT = [-29, -30];
NECK_FLANGE_Y = -45;                  // head y of the neck flange centre

// ---------------- neck / base ----------------
HN = 50;              // nod axis height above turntable top
HEAD_Z = 85;          // head bottom above turntable top
TT_R = 55; TT_T = 5;
BASE = 150; BASE_H = 48; LID_T = 3; BR = 8; WALL = 2;   // front of the base is +y
ROLL_R = 45; ROLL_Z = 14; BRG_D = 22; BRG_W = 7; BRG_ID = 8;
CABLE = [-24, 24];
// Pi 3 lies beside the turn servo: long side along y, USB/Ethernet towards the back (-y)
PI_HOLES = [[15.5, 19.5], [64.5, 19.5], [15.5, -38.5], [64.5, -38.5]];

// ================= helpers =================
M_YZ = [[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]];   // 2D x->y, 2D y->z, extrude->x
module yz_extrude(x0, x1) { multmatrix(M_YZ) translate([0,0,x0]) linear_extrude(x1-x0) children(); }
module sector2d(r0, r1, a0, a1, n=48) {
  polygon(concat([for (i=[0:n]) let(a=a0+(a1-a0)*i/n) r1*[cos(a), sin(a)]],
                 [for (i=[n:-1:0]) let(a=a0+(a1-a0)*i/n) r0*[cos(a), sin(a)]]));
}
module xcyl(r, x0, x1, c=[0,0]) { translate([x0, c[0], c[1]]) rotate([0,90,0]) cylinder(r=r, h=x1-x0); }
module ycyl(r, y0, y1, c=[0,0]) { translate([c[0], y1, c[1]]) rotate([90,0,0]) cylinder(r=r, h=y1-y0); }
module zcyl(r, z0, z1, c=[0,0]) { translate([c[0], c[1], z0]) cylinder(r=r, h=z1-z0); }
module box(x, y, z) { translate([x[0], y[0], z[0]]) cube([x[1]-x[0], y[1]-y[0], z[1]-z[0]]); }

// servo cut-out in local (u,v): shaft at origin, body extends to -u
module sg_cut2d(clr=CLR, holes=true) {
  translate([-(SG_L-SG_OFF)-clr, -SG_W/2-clr]) square([SG_L+2*clr, SG_W+2*clr]);
}
module sg_holes2d(d=2.0) { c = SG_OFF-SG_L/2; for (s=[-1,1]) translate([c+s*SG_HOLE/2, 0]) circle(d=d); }
module mg_cut2d(clr=0.5) { translate([-(MG_L-MG_OFF)-clr, -MG_W/2-clr]) square([MG_L+2*clr, MG_W+2*clr]); }
module mg_holes2d(d=3.0) { c = MG_OFF-MG_L/2; for (s=[-1,1], t=[-1,1]) translate([c+s*MG_HOLE_L/2, t*MG_HOLE_W/2]) circle(d=d); }

// dummy servos for checking (shaft at origin pointing +z, tab lower face at z=0,
// body extends towards -y)
module sg90_dummy() {
  color("royalblue") {
    box([-SG_W/2, SG_W/2], [-(SG_L-SG_OFF), SG_OFF], [-SG_TABZ, SG_TOP]);
    box([-SG_W/2, SG_W/2], [-(SG_L-SG_OFF)-(SG_TABL-SG_L)/2, SG_OFF+(SG_TABL-SG_L)/2], [0, SG_TABT]);
    zcyl(5.8, SG_TOP-e, SG_TOP+4);
    zcyl(2.4, SG_TOP+4, 13.6);
  }
}
module mg996_dummy() {
  color("dimgray") {
    box([-MG_W/2, MG_W/2], [-(MG_L-MG_OFF), MG_OFF], [-MG_TABZ, MG_TOP]);
    box([-MG_W/2+1, MG_W/2-1], [-(MG_L-MG_OFF)-(MG_TABL-MG_L)/2, MG_OFF+(MG_TABL-MG_L)/2], [0, MG_TABT]);
    zcyl(7, MG_TOP-e, 14);
    zcyl(3, 14, 16.9);
    zcyl(12, 15, 17.8);   // round horn
  }
}

// boxy head: octagonal section (x,z) extruded along y. Face plate at y=-FACE_T..0,
// robot mask in front (y>0), open-backed box behind. Everything prints without supports.
HB_X = 62; HB_Z = 100; HB_C = 10;     // half width, height, corner chamfer
SHELL_T = 2; FLOOR_T = 2.5; SHELL_D = 82;  // shell reaches back to y=-SHELL_D
TOP_D = 48;                           // top wall depth; side walls slope down to full depth
SCREWS = [[-54, 7], [54, 7], [-54, 93], [54, 93]];   // mask + face plate -> shell
MASK_T = 2;
module head_oct2d(inset=0) {
  offset(delta=-inset) polygon([[-HB_X+HB_C, 0], [HB_X-HB_C, 0], [HB_X, HB_C], [HB_X, HB_Z-HB_C],
    [HB_X-HB_C, HB_Z], [-HB_X+HB_C, HB_Z], [-HB_X, HB_Z-HB_C], [-HB_X, HB_C]]);
}
// free space inside the shell, in (x,z)
module head_inner2d(gap=0) { intersection() { head_oct2d(SHELL_T+gap); translate([-100, FLOOR_T+gap]) square([200, 200]); } }
module y_extrude(y0, y1) { translate([0, y1, 0]) rotate([90,0,0]) linear_extrude(y1-y0) children(); }
module rrect2d(x0, x1, z0, z1, r) { translate([x0+r, z0+r]) offset(r) square([x1-x0-2*r, z1-z0-2*r]); }

// ================= FACE =================
module face() {
  difference() {
    union() {
      y_extrude(-FACE_T, 0) head_oct2d();
      intersection() {
        y_extrude(-70, 1) head_inner2d(0.6);   // slides into the shell from the front
        union() {
          // eye pivot brackets
          for (s=[-1,1]) box(s>0 ? [50,54] : [-54,-50], [EY-12, -FACE_T+e], [EZ-12, EZ+12]);
          // jaw posts
          box([-29,-25], [-58, -FACE_T+e], [19, 37]);
          box([25, 29], [-58, -FACE_T+e], [19, 37]);
          // shelf for the eye pitch servo
          box([-56, -29+e], [-60, -FACE_T+e], [SHELF_Z-4, SHELF_Z]);
          // stiffening rib under the shelf
          box([-44, -42], [-31, -FACE_T+e], [6, SHELF_Z-4+e]);
        }
      }
    }
    // eye sockets with a small chamfer
    for (s=[-1,1]) {
      ycyl(SOCKET_R, -FACE_T-1, 1, [s*EX, EZ]);
      translate([s*EX, 0.01, EZ]) rotate([90,0,0]) cylinder(r1=SOCKET_R+1.2, r2=SOCKET_R, h=1.2);
    }
    // mouth
    box([-MOUTH_W/2, MOUTH_W/2], [-FACE_T-1, 1], [MOUTH_Z0, MOUTH_Z1]);
    // screws through mask and plate into the shell
    for (c=SCREWS) ycyl(M3_FREE/2, -FACE_T-1, 1, c);
    // eye pivot holes
    for (s=[-1,1]) xcyl(M3_FREE/2, s>0 ? 49 : -55, s>0 ? 55 : -49, [EY, EZ]);
    // jaw left pivot hole
    xcyl(M3_FREE/2, -30, -24, [JAW_Y, JAW_Z]);
    // jaw servo (MG90S) on right post: shaft at (JAW_Y, JAW_Z), body to the back
    yz_extrude(24, 30) translate([JAW_Y, JAW_Z]) { sg_cut2d(); }
    yz_extrude(24, 30) translate([JAW_Y, JAW_Z]) sg_holes2d();
    // pitch servo cut-out in shelf, body to the back (-y)
    translate([PITCH_SERVO[0], PITCH_SERVO[1], SHELF_Z-5]) linear_extrude(6)
      rotate(90) { sg_cut2d(); sg_holes2d(); }
  }
}

// ================= ROBOT MASK (optional alternative, prints back down) =================
VISOR = [-51, 51, 41, 91];  VISOR_IN = [-46, 46, 46, 86];
MOUTH_O = [-31, 31, 9, 37];  MOUTH_I = [-26, 26, 14, 32];
// raised frame with a 45 deg outer chamfer, from y=y0 to y=y1
module chamfer_frame(o, i, r, y0, y1, ch) {
  difference() {
    hull() { y_extrude(y0, y1-ch) rrect2d(o[0], o[1], o[2], o[3], r);
             y_extrude(y0, y1) rrect2d(o[0]+ch, o[1]-ch, o[2]+ch, o[3]-ch, max(r-ch, 0.5)); }
    y_extrude(y0-1, y1+1) rrect2d(i[0], i[1], i[2], i[3], max(r-2, 1));
  }
}
module robot_mask() {
  difference() {
    union() {
      // base plate with a chamfered front edge
      hull() { y_extrude(0, MASK_T-0.8) head_oct2d(); y_extrude(0, MASK_T) head_oct2d(0.8); }
      // visor frame and mouth frame
      chamfer_frame(VISOR, VISOR_IN, 7, 0, 5, 2);
      chamfer_frame(MOUTH_O, MOUTH_I, 4, 0, 4, 1.5);
      // grille bars across the mouth
      for (x=[-13.5, -4.5, 4.5, 13.5]) box([x-1.2, x+1.2], [0, 3], [MOUTH_I[2]-1, MOUTH_I[3]+1]);
      // cheek vents
      for (s=[-1,1], z=[20, 26, 32]) hull() {
        box(s>0 ? [36, 50] : [-50, -36], [0, 2], [z-1.5, z+1.5]);
        box(s>0 ? [37, 49] : [-49, -37], [0, 3.5], [z-0.5, z+0.5]);
      }
      // brow strip between visor and top screws
      hull() { box([-30, 30], [0, 2], [94, 97]); box([-29, 29], [0, 3.5], [95, 96]); }
      // bolt washers
      for (c=SCREWS) hull() { ycyl(6, 0, 2.5, c); ycyl(5, 0, 3.5, c); }
      // ears (side panels) and antenna
      for (s=[-1,1]) hull() {
        y_extrude(0, 6) rrect2d(s>0 ? HB_X-4 : -HB_X-6, s>0 ? HB_X+6 : -HB_X+4, 48, 84, 3);
        y_extrude(0, 8) rrect2d(s>0 ? HB_X-2 : -HB_X-4, s>0 ? HB_X+4 : -HB_X+2, 50, 82, 2);
      }
      box([-2.5, 2.5], [0, 4], [HB_Z-2, HB_Z+14]);
      hull() { box([-9, 9], [0, 4], [HB_Z-4, HB_Z+1]); box([-6, 6], [0, 4], [HB_Z-4, HB_Z+4]); }
      translate([0, 0, HB_Z+19]) rotate([-90,0,0]) cylinder(r=5.5, h=4, $fn=32);
    }
    // visor window (the face plate with the eye sockets shows through), mouth window
    y_extrude(-1, 10) rrect2d(VISOR_IN[0], VISOR_IN[1], VISOR_IN[2], VISOR_IN[3], 5);
    difference() {
      y_extrude(-1, 10) rrect2d(MOUTH_I[0], MOUTH_I[1], MOUTH_I[2], MOUTH_I[3], 2);
      for (x=[-13.5, -4.5, 4.5, 13.5]) box([x-1.2, x+1.2], [-2, 3], [0, 50]);
    }
    for (c=SCREWS) ycyl(M3_FREE/2, -1, 10, c);
  }
}


// ================= HUMAN FACE MASK (default, sits on the front of the box, prints back down) =================
MASK_C = [0, -25, 57]; MASK_R = [76, 45, 72];     // front ellipsoid, front at y=20
module ell(c, r) { translate(c) scale(r) sphere(1, $fn=$preview ? 48 : 96); }
module mask_body() {
  intersection() {
    y_extrude(0, 60) head_oct2d();
    union() {
      // flat base plate over the whole box front, soft front edge
      hull() { y_extrude(0, MASK_T-0.8) head_oct2d(); y_extrude(0, MASK_T) head_oct2d(0.8); }
      ell(MASK_C, MASK_R);
      // nose: bridge between the eyes down to the tip
      hull() {
        translate([0, 18, 72]) sphere(r=3, $fn=24);
        translate([0, 30, 43]) sphere(r=5, $fn=32);
        for (s=[-1,1]) translate([s*8, 20, 39]) sphere(r=4.5, $fn=32);
        translate([0, 17, 37]) sphere(r=4, $fn=24);
      }
      // soft brow ridges and lips
      for (s=[-1,1]) translate([s*23, 9, EZ+21]) rotate([0, s*-12, 0]) scale([18, 7, 5]) sphere(1, $fn=48);
      translate([0, 11, (MOUTH_Z0+MOUTH_Z1)/2]) scale([30, 7, 11]) sphere(1, $fn=48);
    }
  }
}
module face_mask() {
  difference() {
    mask_body();
    // eye openings (keep a 19 mm tunnel for the lids), opening up to an orbit
    for (s=[-1,1]) {
      ycyl(SOCKET_R, -1, 60, [s*EX, EZ]);
      translate([s*EX, 6, EZ]) rotate([-90,0,0]) cylinder(r1=SOCKET_R, r2=SOCKET_R+9, h=30, $fn=64);
    }
    // mouth
    hull() for (s=[-1,1], z=[MOUTH_Z0+3, MOUTH_Z1-3]) ycyl(3, -1, 60, [s*(MOUTH_W/2-3), z]);
    // screws in the corners
    for (c=SCREWS) { ycyl(M3_FREE/2, -1, 60, c); ycyl(3.3, MASK_T, 60, c); }
  }
}

// ================= HEAD SHELL (open-backed box) =================
module head_shell() {
  difference() {
    union() {
      difference() {
        y_extrude(-SHELL_D, -FACE_T) head_oct2d();
        y_extrude(-SHELL_D-1, -FACE_T+1) head_inner2d();
        // shorter top: the back edge slopes from the top wall down to the floor
        yz_extrude(-80, 80) polygon([[-TOP_D, HB_Z+1], [-SHELL_D-1, HB_Z+1], [-SHELL_D-1, 22]]);
      }
      // bosses for the mask screws, each tied into the corner
      intersection() {
        y_extrude(-SHELL_D, -FACE_T) head_oct2d();
        for (c=SCREWS) hull() {
          d = [sign(c[0]), sign(c[1]-HB_Z/2)] / sqrt(2);
          for (q=[c, c + 10*d]) ycyl(4.5, -18, -FACE_T, q);
        }
      }
      // floor reinforcement under the neck flange
      box([-30, 30], [NECK_FLANGE_Y-30, NECK_FLANGE_Y+30], [0, FLOOR_T+2.5]);
    }
    for (c=SCREWS) ycyl(M3_TAP/2, -16, -FACE_T+1, c);
    // neck flange screws
    for (x=[-22,22], y=[-22,22]) {
      zcyl(M3_FREE/2, -1, 10, [x, NECK_FLANGE_Y+y]);
      zcyl(3.2, FLOOR_T+2.5-0.01, 10, [x, NECK_FLANGE_Y+y]);
    }
  }
}

// ================= EYE FRAME (eye coords) =================
EAR_POLY = [[8,6],[8,-12],[2,-26],[-8,-26],[-21,-13],[-53,-13],[-53,-5],[-19,-5],[-8,6]];
module eye_frame() {
  difference() {
    union() {
      // bottom plate carrying the eye axles
      box([-49, 49], [-14, 3], [-26, -22]);
      // ears + arms
      for (s=[-1,1]) yz_extrude(s>0 ? 46 : -49, s>0 ? 49 : -46) polygon(EAR_POLY);
      // pitch lever below the left ear
      box([-49, -46], [-8, 0], [-37, -25]);
      // servo shelf
      box([-49, 49], [-53, -18.5], [FRAME_SHELF_TOP-4, FRAME_SHELF_TOP]);
    }
    for (s=[-1,1]) zcyl(M3_FREE/2, -30, -20, [s*EX, 0]);
    // pivot holes (tapped)
    xcyl(M3_TAP/2, -60, 60);
    // pitch lever holes
    for (z=[-29,-32,-35]) xcyl(WIRE/2, -50, -45, [-4, z]);
    // servo cut-outs (inverted servos), bodies to the back
    for (p=[YAW_SHAFT, LID_SHAFT]) translate([p[0], p[1], FRAME_SHELF_TOP-6]) linear_extrude(8)
      rotate(90) { sg_cut2d(); sg_holes2d(); }
    // weight saving
    translate([22, -36, FRAME_SHELF_TOP-6]) linear_extrude(8) offset(3) square([10, 8], center=true);
  }
}

// ================= EYELIDS (eye coords, closed) =================
LID_RI = 15.2; LID_RO = 16.8; BAND_RO = 18.5;
module eyelids() {
  difference() {
    union() {
      for (s=[-1,1]) intersection() {
        translate([s*EX, 0, 0]) difference() { sphere(r=LID_RO, $fn=72); sphere(r=LID_RI, $fn=72); }
        yz_extrude(-60, 60) sector2d(0, 25, -20, 90);
        box([s*EX-15.5, s*EX+15.5], [-30, 30], [-30, 30]);
      }
      // band joining both lids behind the face
      yz_extrude(-45, 45) sector2d(LID_RI, BAND_RO, 68, 90);
      // ears
      for (s=[-1,1]) {
        xcyl(5.5, s>0 ? 42 : -45, s>0 ? 45 : -42);
        yz_extrude(s>0 ? 42 : -45, s>0 ? 45 : -42) sector2d(0, BAND_RO, 70, 88);
      }
      // lever on the left ear (vertical at half travel)
      yz_extrude(-45, -42) hull() { circle(r=4); rotate(212.5) translate([13,0]) circle(r=3); }
    }
    xcyl(M3_FREE/2, -60, 60);
    for (r=[10, 12.5]) yz_extrude(-46, -41) rotate(212.5) translate([r, 0]) circle(d=WIRE);
  }
}

// ================= EYEBALL (own coords at eye centre) =================
module eyeball() {
  difference() {
    intersection() { sphere(r=EYE_R, $fn=96); box([-20,20],[-20,20],[-12,20]); }
    zcyl(M3_TAP/2, -13, -3);
    // iris recess for painting
    translate([0, EYE_R-0.8, 0]) rotate([-90,0,0]) cylinder(r=6.5, h=3);
  }
}
module eye_post() {
  difference() {
    union() {
      zcyl(4, -21.4, -12.2);   // sits on an M3 washer on the frame plate
      hull() { zcyl(2.2, -21.4, -19.4); zcyl(2.2, -21.4, -19.4, [0, -15]); }
    }
    zcyl(M3_FREE/2, -23, -11);
    zcyl(WIRE/2, -23, -18, [0, -15]);
  }
}
module tie_bar() {
  difference() {
    hull() for (x=[-27, 27]) zcyl(2.5, -19.4, -17.9, [x, -15]);
    for (x=[-EX, EX]) zcyl(WIRE/2, -21, -16, [x, -15]);
    hull() for (y=[-16.7, -13.3]) zcyl(WIRE/2+0.1, -21, -16, [0, y]);
  }
}

// ================= JAW (head coords, closed) =================
module jaw() {
  difference() {
    union() {
      box([-24, 24], [-7, -4], [15, 31]);
      // right arm (horn side) and left arm (screw side)
      for (s=[-1,1]) hull() {
        box(s>0 ? [12.4, 16.4] : [-16.4, -12.4], [-8, -6], [22, 31]);
        xcyl(s>0 ? 7 : 5, s>0 ? 12.4 : -16.4, s>0 ? 16.4 : -12.4, [JAW_Y, JAW_Z]);
      }
      xcyl(5, -24, -12.4, [JAW_Y, JAW_Z]);
    }
    // teeth grooves
    for (x=[-18:6:18]) box([x-0.5, x+0.5], [-4.8, -3], [24, 32]);
    box([-25, 25], [-4.8, -3], [22.6, 23.4]);
    // pivots
    xcyl(M3_TAP/2, -25, -14, [JAW_Y, JAW_Z]);
    xcyl(3.2, 12, 17, [JAW_Y, JAW_Z]);
  }
}

// ================= NECK CARRIER (neck coords) =================
CARRIER_X = [-33.5, 30];
module carrier() {
  difference() {
    union() {
      yz_extrude(CARRIER_X[0], CARRIER_X[1]) polygon([
        [-18, HN-15], [18, HN-15], [18, HN+15], [15, HN+18], [15, HEAD_Z-12],
        [30, HEAD_Z-8], [30, HEAD_Z], [-30, HEAD_Z], [-30, HEAD_Z-8], [-15, HEAD_Z-12],
        [-15, HN+18], [-18, HN+15]]);
      xcyl(BRG_ID/2-0.05, CARRIER_X[1]-e, 42, [0, HN]);   // stub into 608 bearing
    }
    for (x=[-22,22], y=[-22,22]) zcyl(M3_TAP/2, HEAD_Z-11, HEAD_Z+1, [x, y]);
    xcyl(3.5, CARRIER_X[0]-1, CARRIER_X[0]+4, [0, HN]);   // horn screw head
    // hollow: open-topped channel with 4 mm walls; the head floor closes it
    box([-27.5, 24], [-11, 11], [HN-11, HEAD_Z+1]);
  }
}

// ================= TURNTABLE + YOKE (neck coords) =================
module turntable() {
  difference() {
    union() {
      zcyl(TT_R, -TT_T, 0, $fn=120);
      zcyl(14, -e, 6);
      // left arm (nod servo)
      box([-49, -44], [-20, 20], [0, 70]);
      // right arm (bearing)
      box([33, 42], [-20, 20], [0, 66]);
      // ribs
      for (y=[-18, 14]) {
        hull() { box([-44, -43], [y, y+4], [0, 15]); box([-44, -34], [y, y+4], [0, 1]); }
        hull() { box([32, 33], [y, y+4], [0, 15]); box([23, 33], [y, y+4], [0, 1]); }
        hull() { box([42, 43], [y, y+4], [0, 12]); box([42, 51], [y, y+4], [0, 1]); }
      }
    }
    // horn adapter pins
    for (s=[-1,1]) zcyl(3.4, -TT_T-1, 5, [s*11, 0]);
    zcyl(5, -TT_T-1, 7);
    // cable hole
    zcyl(9, -TT_T-1, 1, CABLE);
    // weight-saving windows
    for (a=[40, 220]) translate([0,0,-TT_T-1]) linear_extrude(TT_T+2) sector2d(17, 38, a, a+100);
    // nod servo: shaft at (y0, z HN), length vertical, body downwards
    yz_extrude(-50, -43) translate([0, HN]) rotate(90) { mg_cut2d(); mg_holes2d(); }
    // bearing pocket + through hole
    xcyl(BRG_D/2+0.1, 33-e, 40, [0, HN]);
    xcyl(6, 39, 43, [0, HN]);
  }
}
module horn_adapter() {
  difference() {
    union() {
      zcyl(17, 0, 4);
      for (s=[-1,1]) zcyl(3, 3.9, 13, [s*11, 0]);
    }
    zcyl(13, -1, 1.5);
    zcyl(3.5, -1, 5);
    for (a=[0:45:315]) zcyl(0.9, -1, 5, 8.5*[cos(a), sin(a)]);
  }
}

// ================= BASE (base coords) =================
module rr2d(s, r) { offset(r) square(s-2*r, center=true); }
module base_box() {
  difference() {
    union() {
      difference() {
        linear_extrude(BASE_H) rr2d(BASE, BR);
        translate([0,0,WALL]) linear_extrude(BASE_H) rr2d(BASE-2*WALL, BR-WALL);
      }
      // screw posts only at the top, carried by a 45 deg cone in the corner (no supports)
      for (sx=[-1,1], sy=[-1,1]) hull() {
        zcyl(4.5, BASE_H-16, BASE_H, [sx*68, sy*68]);
        zcyl(2, BASE_H-16, BASE_H, [sx*72, sy*72]);
        zcyl(0.5, BASE_H-28, BASE_H-27, [sx*72.5, sy*72.5]);
      }
      for (p=PI_HOLES) zcyl(3, 0, WALL+6, p);
    }
    for (sx=[-1,1], sy=[-1,1]) zcyl(M3_TAP/2, BASE_H-14, BASE_H+1, [sx*68, sy*68]);
    for (p=PI_HOLES) zcyl(1.2, 1, WALL+7, p);
    // port opening at the back (USB, Ethernet, 9V cable)
    box([14, 62], [-BASE/2-1, -BASE/2+WALL+1], [6, 30]);
    // big windows in the left and back walls (45 deg tops, no supports)
    yz_extrude(-BASE/2-1, -BASE/2+WALL+1) polygon([[-52, 8], [52, 8], [52, 12], [24, 40], [-24, 40], [-52, 12]]);
    translate([0, -BASE/2+WALL+1, 0]) rotate([90,0,0]) linear_extrude(WALL+2) polygon([[-60, 8], [2, 8], [2, 14], [-24, 40], [-34, 40], [-60, 14]]);
    // vents next to the Pi
    for (y=[-40:10:20]) box([BASE/2-WALL-1, BASE/2+1], [y-2, y+2], [12, 36]);
    // button hole (front)
    ycyl(6.5, BASE/2-WALL-1, BASE/2+1, [40, 30]);
    // floor window under the turn servo (saves print time)
    translate([0,0,-1]) linear_extrude(WALL+2) {
      rrect2d(-62, 4, -60, 60, 8);
      rrect2d(22, 58, -32, 13, 6);     // between the Pi standoffs
      rrect2d(14, 62, 30, 62, 6);      // in front of the Pi
    }
  }
}
module roller_cheeks() {
  for (a=[90, 210, 330]) rotate(a) difference() {
    union() for (r=[[ROLL_R-7.5, ROLL_R-4], [ROLL_R+4, ROLL_R+7.5]])
      hull() { box(r, [-7, 7], [0, 6]); translate([r[0], 0, ROLL_Z]) rotate([0,90,0]) cylinder(r=6.5, h=r[1]-r[0]); }
    translate([ROLL_R-9, 0, ROLL_Z]) rotate([0,90,0]) cylinder(d=BRG_ID+0.1, h=18);
  }
}
// printed slide ring: the turntable slides on its top (a little Vaseline helps)
module slide_ring() {
  difference() {
    union() {
      zcyl(47, 0, 25, $fn=120);
    }
    translate([0,0,-1]) zcyl(43, 0, 27, $fn=120);
    // windows to reach the servo and route cables
    for (a=[45, 135, 225, 315]) rotate(a) box([38, 50], [-9, 9], [-1, 18]);
  }
}
module base_lid() {
  difference() {
    union() {
      linear_extrude(LID_T) rr2d(BASE, BR);
      translate([0,0,LID_T-e]) slide_ring();
    }
    for (sx=[-1,1], sy=[-1,1]) {
      zcyl(M3_FREE/2, -1, LID_T+1, [sx*68, sy*68]);
      zcyl(3.2, LID_T-1.8, LID_T+1, [sx*68, sy*68]);
    }
    translate([0,0,-1]) linear_extrude(LID_T+2) { mg_cut2d(); mg_holes2d(); }
    // windows left, right and back (not at the front)
    for (a=[0, 180, 270]) translate([0,0,-1]) linear_extrude(LID_T+2)
      intersection() { rotate(a) sector2d(51, 110, -35, 35); square(BASE-14, center=true); }
    zcyl(11, -1, LID_T+1, CABLE);
  }
}
module roller_axle() { zcyl(BRG_ID/2-0.05, 0, 16.5); zcyl(5.5, 0, 1.5); }

// ================= ASSEMBLY =================
TT_TOP = BASE_H + LID_T + 25 + TT_T;   // turntable top in base coords
module rot_x(a, c) { translate([0, c[0], c[1]]) rotate([a,0,0]) translate([0, -c[0], -c[1]]) children(); }

module head_assembly() {
  color("white") face();
  if (show_shell) color("bisque") face_mask();
  if (show_shell) color("lightgray", 0.35) head_shell();
  translate([0, EY, EZ]) rot_x(pitch, [0,0]) {
    color("orange") eye_frame();
    rot_x(lid, [0,0]) color("tan") render() eyelids();
    for (s=[-1,1]) translate([s*EX, 0, 0]) rotate([0,0,yaw]) {
      color("ivory") eyeball(); color("red") eye_post();
      // painted iris and pupil (render only)
      color("steelblue") translate([0, EYE_R-0.85, 0]) rotate([-90,0,0]) cylinder(r=6.4, h=0.3);
      color("black") translate([0, EYE_R-0.6, 0]) rotate([-90,0,0]) cylinder(r=3, h=0.3);
    }
    color("green") translate([-15*sin(yaw), 0, 0]) tie_bar();
    if (show_servos) {
      for (p=[YAW_SHAFT, LID_SHAFT]) translate([p[0], p[1], FRAME_SHELF_TOP]) mirror([0,0,1]) translate([0,0,-SG_TABT]) sg90_dummy();
    }
  }
  rot_x(-jaw, [JAW_Y, JAW_Z]) color("salmon") jaw();
  if (show_servos) {
    translate([PITCH_SERVO[0], PITCH_SERVO[1], SHELF_Z]) sg90_dummy();
    translate([29, JAW_Y, JAW_Z]) multmatrix([[0,0,-1,0],[0,1,0,0],[1,0,0,0],[0,0,0,1]]) translate([0,0,-SG_TABT]) sg90_dummy();
  }
}
module neck_assembly() {
  color("skyblue") turntable();
  rot_x(nod, [0, HN]) {
    color("gold") carrier();
    if (show_head) translate([0, -NECK_FLANGE_Y, HEAD_Z]) head_assembly();
  }
  if (show_servos)
    translate([-49, 0, HN]) multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]]) translate([0,0,-MG_TABT]) mg996_dummy();
}
module assembly() {
  color("slategray") base_box();
  color("silver") translate([0,0,BASE_H]) base_lid();
  if (show_servos) translate([0,0,BASE_H+LID_T]) rotate([0,0,-90]) mg996_dummy();
  color("teal") translate([0,0,BASE_H+LID_T+18]) rotate([0,0,turn]) horn_adapter();
  translate([0,0,TT_TOP]) rotate([0,0,turn]) neck_assembly();
}

// ================= part selector (print orientation) =================
if (part == "assembly") assembly();
else if (part == "head") head_assembly();
else if (part == "face") rotate([-90,0,0]) face();
else if (part == "face_mask") rotate([90,0,0]) face_mask();   // flat back down
else if (part == "robot_mask") rotate([90,0,0]) robot_mask();
else if (part == "head_shell") translate([0,0,-FACE_T]) rotate([-90,0,0]) head_shell();  // front rim down, no supports
else if (part == "eye_frame") rotate([0,-90,0]) translate([49,0,0]) eye_frame(); // on its left side
else if (part == "eyelids") translate([0,0,LID_RO]) rotate([180,0,0]) eyelids();
else if (part == "eyeball") translate([0,0,12]) eyeball();
else if (part == "eye_post") translate([0,0,21.4]) eye_post();
else if (part == "tie_bar") translate([0,0,19.4]) tie_bar();
else if (part == "jaw") translate([0,0,-4]) rotate([-90,0,0]) jaw();
else if (part == "carrier") rotate([0,-90,0]) translate([-CARRIER_X[0],0,0]) carrier();
else if (part == "turntable") translate([0,0,TT_T]) turntable();
else if (part == "horn_adapter") horn_adapter();
else if (part == "base_box") base_box();
else if (part == "base_lid") base_lid();
else if (part == "roller_axle") roller_axle();
// collision-check helpers: parts in assembled position (base coords)
else if (part == "A_face" || part == "A_shell" || part == "A_frame" || part == "A_lids" || part == "A_eyes"
      || part == "A_jaw" || part == "A_servos_head" || part == "A_carrier" || part == "A_turntable"
      || part == "A_base" || part == "A_lid" || part == "A_servos_base" || part == "A_adapter" || part == "A_frame_servos" || part == "A_mask")
  placed(part);

module to_head() { translate([0,0,TT_TOP]) rotate([0,0,turn]) rot_x(nod, [0, HN]) translate([0, -NECK_FLANGE_Y, HEAD_Z]) children(); }
module to_eye() { to_head() translate([0, EY, EZ]) rot_x(pitch, [0,0]) children(); }
module placed(p) {
  if (p == "A_face") to_head() face();
  if (p == "A_shell") to_head() head_shell();
  if (p == "A_mask") to_head() face_mask();
  if (p == "A_frame") to_eye() eye_frame();
  if (p == "A_lids") to_eye() rot_x(lid, [0,0]) eyelids();
  if (p == "A_eyes") to_eye() { for (s=[-1,1]) translate([s*EX,0,0]) rotate([0,0,yaw]) { eyeball(); eye_post(); } translate([-15*sin(yaw),0,0]) tie_bar(); }
  if (p == "A_frame_servos") to_eye() for (q=[YAW_SHAFT, LID_SHAFT]) translate([q[0], q[1], FRAME_SHELF_TOP]) mirror([0,0,1]) translate([0,0,-SG_TABT]) sg90_dummy();
  if (p == "A_jaw") to_head() rot_x(-jaw, [JAW_Y, JAW_Z]) jaw();
  if (p == "A_servos_head") to_head() {
    translate([PITCH_SERVO[0], PITCH_SERVO[1], SHELF_Z]) sg90_dummy();
    translate([29, JAW_Y, JAW_Z]) multmatrix([[0,0,-1,0],[0,1,0,0],[1,0,0,0],[0,0,0,1]]) translate([0,0,-SG_TABT]) sg90_dummy();
  }
  if (p == "A_carrier") translate([0,0,TT_TOP]) rotate([0,0,turn]) rot_x(nod, [0, HN]) carrier();
  if (p == "A_turntable") translate([0,0,TT_TOP]) rotate([0,0,turn]) {
    turntable();
    translate([-49, 0, HN]) multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]]) translate([0,0,-MG_TABT]) mg996_dummy();
  }
  if (p == "A_base") base_box();
  if (p == "A_lid") translate([0,0,BASE_H]) base_lid();
  if (p == "A_servos_base") translate([0,0,BASE_H+LID_T]) rotate([0,0,-90]) mg996_dummy();
  if (p == "A_adapter") translate([0,0,BASE_H+LID_T+18]) rotate([0,0,turn]) horn_adapter();
}
// design-coordinate exports
if (part == "D_face") face();
if (part == "D_face_mask") face_mask();
if (part == "D_robot_mask") robot_mask();
if (part == "D_head_shell") head_shell();
if (part == "D_eye_frame") eye_frame();
if (part == "D_eyelids") eyelids();
if (part == "D_eyeball") eyeball();
if (part == "D_eye_post") eye_post();
if (part == "D_tie_bar") tie_bar();
if (part == "D_jaw") jaw();
if (part == "D_carrier") carrier();
if (part == "D_turntable") turntable();
if (part == "D_horn_adapter") horn_adapter();
if (part == "D_base_box") base_box();
if (part == "D_base_lid") base_lid();
if (part == "D_roller_axle") roller_axle();
if (part == "D_sg90") sg90_dummy();
if (part == "D_mg996") mg996_dummy();
// fit test: servo cut-outs, bearing pocket, M3 holes, axle hole
module fit_test() {
  difference() {
    union() {
      box([0, 100], [0, 46], [0, 4]);
      box([76, 100], [0, 24], [0, 12]);     // bearing block
    }
    translate([20, 23, -1]) linear_extrude(6) rotate(0) { mg_cut2d(); mg_holes2d(); }
    translate([62, 34, -1]) linear_extrude(6) rotate(90) { sg_cut2d(); sg_holes2d(); }
    translate([88, 12, 5]) cylinder(d=BRG_D+0.2, h=10);
    translate([88, 12, -1]) cylinder(d=12, h=10);
    for (i=[0:2]) translate([80+i*7, 34, -1]) cylinder(d=[M3_TAP, M3_FREE, BRG_ID+0.1][i], h=6);
    translate([30, 42, 3.4]) linear_extrude(1) text("Enzo Passtest", size=4);
  }
}
if (part == "fit_test") fit_test();

// Grooved air-core coil former for the sputnik-12m tank coils.
//   L4: turns=10, pitch=1.8      (18 mm long, 1.02 uH)
//   L6: turns=12, pitch=20/12    (20 mm long, 1.32 uH)
// Wire centre sits at 16 mm diameter. The flat faces the PCB: the wire
// bridges it in free air, so the ends, centre tap and grid taps can be
// soldered there without touching the plastic.

turns     = 10;     // number of turns
pitch     = 1.8;    // mm per turn
wire_d    = 1.0;    // wire diameter
mean_d    = 16.0;   // coil mean diameter (wire centre to wire centre)
groove_cl = 0.1;    // extra groove width for print tolerance
margin    = 4.0;    // plain length beyond the winding at each end
bore_d    = 10.0;   // through bore
flat_y    = 6.3;    // distance from axis to the flat
anchor_d  = 1.4;    // wire anchor holes at each end of the winding

steps_per_turn = 72;
$fn = 96;

rw    = (wire_d + groove_cl) / 2;        // groove radius
rc    = mean_d / 2 + groove_cl / 2;      // groove centre radius
r_out = mean_d / 2 + 0.1;                // former outer radius
len   = turns * pitch + 2 * margin;

// Solid helical "wire" used to cut the groove. Starts and ends at -90 deg
// (the flat), so every whole turn and the centre tap line up on the flat.
module helix(n, p, rc, rw, m = 16) {
    s = ceil(n * steps_per_turn);
    pts = [for (i = [0:s], j = [0:m-1])
        let (a   = -90 + 360 * n * i / s,
             z   = p * n * i / s,
             phi = 360 * j / m,
             rho = rc + rw * cos(phi))
        [rho * cos(a), rho * sin(a), z + rw * sin(phi)]];
    // triangulated explicitly: the quads of a helical sweep are not planar
    side = [for (i = [0:s-1], j = [0:m-1], t = [0, 1])
        let (a = i*m + j, b = (i+1)*m + j, c = (i+1)*m + (j+1)%m, d = i*m + (j+1)%m)
        t == 0 ? [a, b, c] : [a, c, d]];
    c0 = len(pts); c1 = c0 + 1;   // cap centre points
    cap0 = [for (j = [0:m-1]) [c0, j, (j+1)%m]];
    cap1 = [for (j = [0:m-1]) [c1, s*m + (j+1)%m, s*m + j]];
    polyhedron(points = concat(pts, [[0, -rc, 0], [rc * cos(-90 + 360 * n), rc * sin(-90 + 360 * n), p * n]]), faces = concat(side, cap0, cap1), convexity = 10);
}

difference() {
    cylinder(r = r_out, h = len);
    translate([0, 0, -1]) cylinder(d = bore_d, h = len + 2);
    translate([0, 0, margin]) helix(turns, pitch, rc, rw);
    // flat on the PCB side
    translate([-r_out - 1, -r_out - 1 - flat_y, -1])
        cube([2 * r_out + 2, r_out + 1, len + 2]);
    // anchor holes at both ends of the winding
    for (z = [margin, margin + turns * pitch])
        translate([0, 0, z]) rotate([90, 0, 0])
            cylinder(d = anchor_d, h = r_out + 1);
    // notch on the flat marking the centre-tap turn
    translate([-2.5, -flat_y - 0.01, margin + turns * pitch / 2 - 0.3])
        cube([1.5, 0.5, 0.6]);
}

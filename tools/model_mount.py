"""What fixes the unit to each car: two main bars that run back under the nose and are clamped to the rails, two lower tubes, and two upper
supports that go through the grille to the front of the body, under the hood. Positions come from grappler_spec.HOSTS. The shape is our own:
how the real unit is bolted on is not documented (docs/REAL_WORLD_RESEARCH.md)."""
from model_lib import *
from model_unit import X, Y, Z, SIDES, sweep_bend
C = "MOUNTING"


def mark(name, mesh, c, axis, r):
    """Paint stripe across a tightened screw, as mechanics draw it to see whether it has turned."""
    a = V(axis).normalized(); t = random.uniform(0, math.tau); u = a.orthogonal().normalized(); d = u * math.cos(t) + a.cross(u) * math.sin(t); w = a.cross(d)
    p = V(c) + a * (r * 1.72); box(name, mesh, "DETAILS", "mark", p + d * r * .45, (r * .9, r * .22, .0008), Matrix((d, w, a)).transposed(), 0)
    q = V(c) + a * .0006; box(name + "_Plate", mesh, "DETAILS", "mark", q + d * r * 2.2, (r * .8, r * .24, .0008), Matrix((d, w, a)).transposed(), 0)


def pin_joint(name, mesh, c, axis, half, r=.0065):
    """Clevis pin with a head, a washer and a split pin through its end."""
    c, a = V(c), V(axis).normalized(); lathe(name + "_Pin", mesh, "FASTENERS", "zinc", c - a * (half + .004), c + a * (half + .012), [(0, r * 1.5), (.10, r * 1.6), (.101, r), (.96, r), (1, r * .8)], 18)
    lathe(name + "_Washer", mesh, "FASTENERS", "zinc", c + a * half, c + a * (half + .0016), [(0, r * 1.75), (1, r * 1.7)], 18)
    u = a.orthogonal().normalized(); w = a.cross(u); p = c + a * (half + .0055)
    sweep(name + "_Split", mesh, "FASTENERS", "steel", [p + u * r * 1.5 + w * .0012, p + u * r * 2.0, p + u * r * 1.5 - w * .0012, p - u * r * 1.05 - w * .0005, p - u * r * 1.5 - a * .003, p - u * r * 1.7 - w * r * .6 - a * .003], .0009, 6)


def build(model):
    H = G.HOSTS[model]; M = "mount_" + model; dy, dz = H["dy"], H["dz"]; h = lambda x, y, z: V((x, y - dy, z - dz))      # car coordinates -> those of the unit
    tag = "_" + model[2:5]; bz, by = H["bar"]; zc = bz - dz; y0 = PY + .124; y1 = by - dy; W, D = .050, .060
    cx = .4205
    for sd, sx, lo in SIDES:
        n = lambda q: f"Mount{tag}_{q}_{sd}"; x = sx * cx
        # cheek between side plate and bar, held by the four large screws of the side plate
        q = [(.030, .395), (.118, .372), (.255, zc - .036), (.255, zc + .036), (.150, .600), (.030, .600)]
        plate(n("Cheek"), M, C, "black", [V((sx * .452, PY + y, z)) for y, z in q], X, .010, [(V((sx * .452, PY + .190, zc)), .0125)], [.014, .03, .014, .014, .03, .014], .0016)
        for i in (0, 1): box(n(f"Spacer{i}"), M, C, "black", (sx * .475, PY + .073, (.424, .535)[i]), (.037, .105, (.05, .11)[i]), bevel=.0025)
        for i, (y, z) in enumerate(((.045, .50), (.045, .57), (.10, .50), (.10, .57))): bolt(n(f"Nut{i}"), M, (sx * .447, PY + y, z), (-sx, 0, 0), .0092, stud=.008)
        # main bar with its front plate and weld, rear cap
        square_tube(n("Bar"), M, C, "black", (x, y0, zc), (x, y1, zc), X, W, .004, D)
        box(n("BarCap"), M, C, "plastic", (x, y1 + .001, zc), (W - .003, .006, D - .003), bevel=.0015); box(n("BarFront"), M, C, "black", (x, y0 - .002, zc), (W, .005, D), bevel=.001)
        for s in (-1, 1): weld(n(f"Weld_Bar{s}"), M, (sx * .4462, y0 + .006, zc + s * .0305), (sx * .4462, PY + .250, zc + s * .0305), .0036)
        weld(n("Weld_Front"), M, (x - .022, y0 + .0015, zc - .0305), (x + .022, y0 + .0015, zc - .0305), .0030)
        # clamps round the rail: plate under it, one cheek on each side, two through screws above the bar and two in the bar
        for i, yc in enumerate(H["clamps"]):
            yc -= dy; top = H["rail_z"] - dz
            for k, xx in ((-1, x - .0290), (1, x + .0290)):
                plate(n(f"Clamp{i}{k}"), M, C, "black", [V((xx, yc + a, z)) for a, z in ((-.055, zc - .040), (.055, zc - .040), (.055, zc + .045), (.040, top), (-.040, top), (-.055, zc + .045))], X, .008, [(V((xx, yc, (top + zc + .04) / 2)), .014)], .012, .0014)
                for j, (a, z) in enumerate(((-.034, zc), (.034, zc), (-.026, top - .022), (.026, top - .022))):
                    bolt(n(f"ClampBolt{i}{k}{j}"), M, (xx + k * .004, yc + a, z), (k, 0, 0), .0095, stud=.008 if k * sx < 0 else 0)
                    if k * sx > 0: mark(n(f"Mark{i}{j}"), M, (xx + k * .004, yc + a, z), (k, 0, 0), .0095)
            for a in (-.0565, .0565): weld(n(f"Weld_Clamp{i}{a}"), M, (x + sx * .0265, yc + a, zc - .030), (x + sx * .0265, yc + a, zc + .030), .0030)
        # lower tube: from the cross bar under the net bay, below the nose, to the front cross member
        xs = sx * H["skid_x"]; pts = [V((xs, PY + .110, .355)), V((xs, PY + .135, .355))] + [h(xs, *p) for p in H["skid"]]; end = pts[-1]
        sweep_bend(n("Skid"), M, C, "black", pts, .0190, .07, 20); weld_ring(n("Weld_Skid"), M, (xs, PY + .1265, .355), Y, .0200, .0034)
        d = (pts[-1] - pts[-2]).normalized(); R = Matrix((X, d, X.cross(d))).transposed()
        box(n("SkidFoot"), M, C, "black", end + R @ V((0, .004, .020)), (.095, .075, .008), R, .0025); box(n("SkidFootWeb"), M, C, "black", end + R @ V((0, .002, .008)), (.008, .070, .020), R, .001)
        for i, a in enumerate((-.034, .034)): bolt(n(f"SkidBolt{i}"), M, end + R @ V((a, .008, .0165)), R @ V((0, 0, -1)), .0095); mark(n(f"SkidMark{i}"), M, end + R @ V((a, .008, .0165)), R @ V((0, 0, -1)), .0095)
        # upper support: clevis on the side plate, tube with a threaded end, rubber grommet where it goes through the grille, foot on the body
        bx, yb, zb = H["brace"]; e = h(sx * bx, yb, zb); z0 = min(1.13, e.z + .035); a = V((sx * .474, PY + .252, z0)); d = (e - a).normalized()
        for k in (-1, 1): plate(n(f"BraceLug{k}"), M, C, "black", [V((a.x + k * .0135, a.y + p, a.z + r)) for p, r in ((-.055, -.030), (-.010, -.022), (.016, -.014), (.016, .014), (-.010, .022), (-.055, .030))], X, .006, [(a + X * k * .0135, .0066)], [.004, .01, .012, .012, .01, .004], .0012)
        box(n("BraceLugBase"), M, C, "black", (a.x + sx * .004, a.y - .050, a.z), (.046, .012, .078), bevel=.002)
        for k in (-1, 1): bolt(n(f"BraceLugBolt{k}"), M, (a.x, a.y - .044, a.z + k * .029), (0, 1, 0), .0062)
        lathe(n("BraceEye"), M, C, "zinc", a - X * .0098, a + X * .0098, [(0, .0125), (.12, .0140), (.88, .0140), (1, .0125)], 22); pin_joint(n("Brace"), M, a, X * sx, .0170)
        tube(n("BraceThread"), M, C, "zinc", a + d * .012, a + d * .050, .0078, 16); hexagon(n("BraceJamNut"), M, "zinc", a + d * .030, d, .0115, .009)
        L = (e - a).length; lathe(n("BraceTube"), M, C, "black", a + d * .042, e + d * .001, [(0, .0135), (.03, .0160), (.97, .0160), (1, .0135)], 24)
        yg = H["skin"] - dy; g = a + d * ((yg - a.y) / d.y)
        lathe(n("BraceGrommet"), M, C, "rubber", g - d * .008, g + d * .010, [(0, .0200), (.25, .0300), (.75, .0300), (1, .0220)], 26); lathe(n("BraceCollar"), M, C, "zinc", g - d * .020, g - d * .007, [(0, .0185), (.1, .0198), (.9, .0198), (1, .0185)], 24)
        bolt(n("BraceCollarScrew"), M, g - d * .0135 - Z * .0195, -Z, .0036, washer=False, head="round")
        box(n("BraceFoot"), M, C, "black", e + V((0, .004, 0)), (.085, .008, .060), bevel=.002); weld_ring(n("Weld_BraceFoot"), M, e - d * .004, d, .0172, .0030)
        for k in (-1, 1): bolt(n(f"BraceFootBolt{k}"), M, e + V((k * .030, 0, 0)), (0, -1, 0), .0078)
    # cross tube between the main bars, just behind the nose, and the bar under the net bay
    yc = y0 + (y1 - y0) * .33; tube(f"Mount{tag}_CrossTube", M, C, "black", (-(cx - .024), yc, zc), (cx - .024, yc, zc), .0210, 26)
    tube(f"Mount{tag}_BayBar", M, C, "black", (-.4935, PY + .110, .355), (.4935, PY + .110, .355), .0160, 24)
    for sx in (-1, 1):
        weld_ring(f"Mount{tag}_Weld_Cross{sx}", M, (sx * (cx - .0265), yc, zc), X, .0220, .0036); weld_ring(f"Mount{tag}_Weld_Bay{sx}", M, (sx * .4915, PY + .110, .355), X, .0170, .0032)
        gp = [V((sx * (cx - .025), yc + .022, zc)), V((sx * (cx - .025), yc + .085, zc)), V((sx * (cx - .085), yc + .018, zc))]; plate(f"Mount{tag}_Gusset{sx}", M, C, "black", gp, Z, .006, (), .006)

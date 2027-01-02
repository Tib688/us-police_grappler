"""Steel parts of the unit: laser-cut plates, folded sheet, round and square tube, welds and bolts.
Sizes come from photos scaled from the truck (+-10 %); thicknesses, bend radii and bolt sizes are estimates, see docs/REAL_WORLD_RESEARCH.md.
The extending guides and the hydraulic cylinder are not on any photo: they were added for the game."""
from model_lib import *

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
SIDES = (("R", -1, "r"), ("L", 1, "l"))
TUBES = ((.130, 1.205, .021), (.118, .800, .021), (.095, .530, .019))      # cross tubes: y, z, radius
fo = G.front_offset


def sweep_bend(name, mesh, coll, mat, line, r, bend, seg=14): return sweep(name, mesh, coll, mat, fillet(line, bend, 6, closed=False), r, seg)


# ---- frame ---------------------------------------------------------------------------------------
def build_frame():
    M = "frame"
    for sd, sx, lo in SIDES:
        x = sx * .497; out = sx * .501; inn = sx * .493; P = lambda y, z, px=x: V((px, PY + y, z))
        # side plate: 8 mm, laser cut, with the row of height holes, two mounting slots and the pivot hole
        line = [(-.035, .33), (.085, .31), (.14, .36), (.135, .74), (.25, .80), (.205, 1.235), (.155, 1.245), (.055, 1.235), (.005, .93), (-.04, .70)]
        holes = [(P(.055, z), .0065) for z in (.655, .685, .715, .745)] + [(P(.085, z), .0068) for z in (.90, .94, .98, 1.02, 1.06, 1.10)] + [(P(.030, z), .0055, Z * .010) for z in (.60, .87)]
        plate(f"Frame_SidePlate_{sd}", M, "FRAME", "black", [P(y, z) for y, z in line], X, .008, holes, [.022, .030, .020, .016, .030, .022, .014, .022, .06, .05], .0016)
        # flange folded inwards along the rear edge, and a welded stiffener along the front edge
        fold(f"Frame_RearFlange_{sd}", M, "FRAME", "black", [P(.232, .80, inn), P(.232, .80, inn - sx * .030)], V((0, -.1, 1)), .012, .005)
        plate(f"Frame_SideRib_{sd}", M, "FRAME", "black", [P(y, z, inn - sx * .003) for y, z in ((.12, .765), (.228, .818), (.190, 1.215), (.145, 1.22))], X, .006, [(P(.165, z), .016) for z in (.90, 1.00, 1.10)], .014)
        for z0, z1 in ((.84, .95), (1.02, 1.14)): weld(f"Weld_SideRib_{sd}{int(z0 * 100)}", M, P(.137 + (z0 - .84) * .05, z0, inn - sx * .001), P(.137 + (z1 - .84) * .05, z1, inn - sx * .001), .0030)
        # doubler round the pivot, welded on
        lathe(f"Pivot_Doubler_{sd}", M, "PIVOTS", "black", (out - sx * .001, PY, PZ), (out + sx * .005, PY, PZ), [(0, .0385), (.8, .0385), (1, .0375)], 28); weld_ring(f"Weld_PivotDoubler_{sd}", M, (out + sx * .001, PY, PZ), X, .0395, .0028)
        for i, (y, z) in enumerate(((.045, .50), (.045, .57), (.10, .50), (.10, .57), (.045, .42), (.10, .42))): bolt(f"Bolt_Mount_{sd}{i}", M, (out, PY + y, z), (sx, 0, 0), .0105)
        for i, (y, z) in enumerate(((.022, .82), (.118, .845), (.085, 1.17))): bolt(f"Bolt_Side_{sd}{i}", M, (out, PY + y, z), (sx, 0, 0), .0078)
        # pivot: boss, bushing, washer, lock nut, grease nipple
        lathe(f"Pivot_Boss_{sd}", M, "PIVOTS", "black", (sx * .457, PY, PZ), (inn, PY, PZ), [(0, .029), (.06, .031), (.94, .031), (1, .031)], 26); weld_ring(f"Weld_PivotBoss_{sd}", M, (sx * .4915, PY, PZ), X, .0325, .003)
        lathe(f"Pivot_Bushing_{sd}", M, "PIVOTS", "plastic", (sx * .447, PY, PZ), (sx * .458, PY, PZ), [(0, .027), (1, .027)], 24)
        lathe(f"Pivot_Washer_{sd}", M, "PIVOTS", "zinc", (out + sx * .004, PY, PZ), (out + sx * .0085, PY, PZ), [(0, .028), (.8, .028), (1, .027)], 26)
        hexagon(f"Pivot_LockNut_{sd}", M, "zinc", (out + sx * .0085, PY, PZ), (sx, 0, 0), .0165, .015); lathe(f"Pivot_LockCollar_{sd}", M, "PIVOTS", "zinc", (out + sx * .023, PY, PZ), (out + sx * .028, PY, PZ), [(0, .0142), (.7, .0140), (1, .0122)], 20)
        ring(f"Pivot_NylonInsert_{sd}", M, "PIVOTS", (out + sx * .0278, PY, PZ), (1, 0, 0), .0112, .0011, mat="plastic"); thread(f"Pivot_BoltEnd_{sd}", M, (out + sx * .025, PY, PZ), (sx, 0, 0), .0100, .010, "zinc", .002)
        lathe(f"Pivot_GreaseNipple_{sd}", M, "PIVOTS", "zinc", (sx * .474, PY - .029, PZ + .008), (sx * .474, PY - .045, PZ + .011), [(0, .0045), (.45, .0045), (.5, .0026), (.75, .0036), (1, .0022)], 10)
        # upper lug of the ram: welded boss with a cheek on both sides of the eye
        t = N["ugf7" + lo]; lathe(f"Ram_UpperBoss_{sd}", M, "ACTUATORS", "black", (out - sx * .002, t.y, t.z), (sx * .5495, t.y, t.z), [(0, .034), (.12, .034), (.30, .0215), (.9, .0215), (1, .0200)], 28); weld_ring(f"Weld_RamBoss_{sd}", M, (out + sx * .001, t.y, t.z), X, .0350, .0034)
        tube(f"Ram_UpperPin_{sd}", M, "ACTUATORS", "steel", (sx * .545, t.y, t.z), (sx * .583, t.y, t.z), .0080, 18); bolt(f"Ram_UpperNut_{sd}", M, (sx * .5765, t.y, t.z), (sx, 0, 0), .0105, stud=.006)
        for i in range(6): w = math.tau * i / 6 + .3; bolt(f"Ram_BossBolt_{sd}{i}", M, (out + sx * .0026, t.y + .0265 * math.cos(w), t.z + .0265 * math.sin(w)), (sx, 0, 0), .0036, washer=False)
        c = N["ugf6l"]; plate(f"Strut_LowerLug_{sd}", M, "ACTUATORS", "black", [V((sx * .4475, c.y + y, c.z + z)) for y, z in ((-.018, -.018), (.018, -.022), (.05, .0), (.045, .03), (.0, .020), (-.018, .012))], X, .006, (), .010)
        box(f"Strut_LugSpacer_Frame_{sd}", M, "ACTUATORS", "black", (sx * .4720, c.y + .004, c.z), (.043, .024, .024), bevel=.0015)
        for i, (y, z, r) in enumerate(TUBES):       # end flanges of the cross tubes, welded all round
            lathe(f"Frame_TubeFlange_{sd}{i}", M, "FRAME", "black", (sx * .486, PY + y, z), (inn, PY + y, z), [(0, r * 1.50), (.2, r * 1.55), (1, r * 1.55)], 24); weld_ring(f"Weld_Tube_{sd}{i}", M, (sx * .4850, PY + y, z), X, r + .0015, .0036)
    for i, (y, z, r) in enumerate(TUBES): tube(f"Frame_CrossTube_{i}", M, "FRAME", "black", (-.49, PY + y, z), (.49, PY + y, z), r, 28)
    build_grille(M); build_bay(M); build_release(M)


def build_grille(M):
    """Full-width perforated panels (the holes are in the opacity map) screwed to folded edge angles, two slanted stiffeners."""
    def panel(name, z0, z1, y0, y1):
        bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
        for o, rev in ((-.0012, False), (.0012, True)):
            q = [(-.485, PY + y0 + o, z0), (.485, PY + y0 + o, z0), (.485, PY + y1 + o, z1), (-.485, PY + y1 + o, z1)]
            f = bm.faces.new([bm.verts.new(p) for p in (q[::-1] if rev else q)])
            for l in f.loops: l[uv].uv = (l.vert.co.x / .0148, l.vert.co.z / (.0148 * 222 / 128))
        finish(bm, name, M, "FRAME", ["perf"], (0, PY + y0, z0), uv=True)
    panel("Grille_PerforatedPanel_Upper", .815, 1.185, .130, .142); panel("Grille_PerforatedPanel_Lower", .712, .788, .133, .128)
    for z, y, n, k in ((.822, .1275, 7, 1), (1.178, .1395, 7, -1), (.718, .1305, 5, 1), (.782, .1262, 5, -1)):
        tag = int(z * 1000); fold(f"Grille_Edge_{tag}", M, "FRAME", "black", [(0, PY + y, z + k * .009), (0, PY + y, z - k * .008), (0, PY + y + .018, z - k * .008)], X, .970, .003, .005, .0006)
        for i in range(n): bolt(f"Screw_Grille_{tag}_{i}", M, ((i / (n - 1) - .5) * .88, PY + y - .0015, z + k * .001), (0, -1, 0), .0042, washer=False, head="round")
    for sd, sx, _ in SIDES:
        a, b = V((sx * .155, PY + .1135, .812)), V((sx * .195, PY + .1285, 1.192)); tube(f"Grille_Stiffener_{sd}", M, "FRAME", "black", a, b, .0085, 16)
        for i, p in enumerate((a, b)): weld_ring(f"Weld_Stiffener_{sd}{i}", M, p + (b - a).normalized() * (.004 if i == 0 else -.004), b - a, .0095, .0024)


def build_bay(M):
    """Shelf, floor and back of the net bay, and the folded tray that carries the tether."""
    q = lambda *pts: [(0, PY + y, z) for y, z in pts]
    fold("Storage_Shelf", M, "NET_STORAGE", "black", q((.128, .792), (.128, .768), (-.0185, .722), (-.0185, .700), (-.006, .694)), X, .964, .004, .007, .0008)
    for i in range(8): bolt(f"Screw_Shelf_{i}", M, (-.43 + .86 * i / 7, PY + .055, .7468), (0, -.3, 1), .0045, washer=False, head="round")
    for sx in (-1, 1):
        weld(f"Weld_Shelf_{sx}", M, (sx * .4815, PY + .005, .7325), (sx * .4815, PY + .115, .767), .0032)
        plate(f"Storage_ShelfGusset_{sx}", M, "NET_STORAGE", "black", [(sx * .30, PY + .118, .763), (sx * .30, PY + .030, .7355), (sx * .30, PY + .118, .690)], X, .004, (), .008)
    fold("Storage_Floor", M, "NET_STORAGE", "black", q((.030, .418), (.030, .402), (.116, .402), (.116, .702)), X, .964, .004, .008, .0008)
    for sx in (-1, 1): plate(f"Storage_FloorCorner_{sx}", M, "NET_STORAGE", "black", [(sx * .478, PY + y, z) for y, z in ((.034, .402), (.114, .402), (.114, .52))], X, .004, (), .006); weld(f"Weld_Floor_{sx}", M, (sx * .4745, PY + .111, .415), (sx * .4745, PY + .111, .51), .003)
    fold("Storage_TetherTray", M, "NET_STORAGE", "black", q((.113, .585), (.113, .559), (.022, .559), (.022, .582)), X, .70, .004, .007, .0008, origin=(-.05, PY + .06, .56))
    for x in (-.30, .22): plate(f"Storage_TetherGuide_{x}", M, "NET_STORAGE", "plastic", [(x, PY + y, z) for y, z in ((.026, .562), (.108, .562), (.108, .690), (.026, .672))], X, .006, [[(x, PY + y, z) for y, z in ((.029, .568), (.099, .568), (.099, .680), (.029, .664))]], .010); bolt(f"Screw_TetherGuide_{x}", M, (x + .010, PY + .060, .561), (0, 0, 1), .0038, washer=False, head="round")
    for i, x in enumerate((-.25, .0, .17)): bolt(f"Screw_TetherTray_{i}", M, (x, PY + .111, .575), (0, -1, 0), .0042, washer=False, head="round")
    decal("Label_Warning", M, "DETAILS", "label", (-.385, PY - .0210, .7115), (1, 0, 0), (0, 0, 1), .034, .0165, (0, 0, .5, 1)); decal("Label_TypePlate", M, "DETAILS", "label", (.5014, PY + .092, .625), (0, 1, 0), (0, 0, 1), .060, .030, (.5, 0, 1, 1))


def build_release(M):
    """Release unit on the truck's left, the black cylinder on its right (purpose not documented, shape only), latch actuator and wiring."""
    c = V((.405, PY + .055, .645)); box("Release_Housing", M, "ACTUATORS", "plastic", c, (.085, .080, .095), bevel=.005)
    for i, (a, b) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))): bolt(f"Release_Screw_{i}", M, c + V((a * .035, -.040, b * .040)), (0, -1, 0), .0036, washer=False, head="round")
    fold("Release_Bracket", M, "ACTUATORS", "black", [(.405, PY + .113, .588), (.405, PY + .030, .588), (.405, PY + .030, .600)], X, .095, .005, .006)
    for s in (-1, 1): plate(f"Release_JawCheek_{s}", M, "ACTUATORS", "zinc", [(.366, PY + .058 + s * .030, .655), (.366, PY + .058 + s * .030, .690), (.338, PY + .058 + s * .030, .682), (.338, PY + .058 + s * .030, .662)], Y, .006, [((.349, PY + .058 + s * .030, .672), .0052)], .007)
    tube("Release_JawPin", M, "ACTUATORS", "steel", (.349, PY + .020, .672), (.349, PY + .096, .672), .0050, 14); lathe("Release_JawPinHead", M, "ACTUATORS", "steel", (.349, PY + .016, .672), (.349, PY + .021, .672), [(0, .0072), (.6, .0085), (1, .0085)], 16)
    lathe("Release_SelectorPlate", M, "ACTUATORS", "worn", (.405, PY + .0155, .645), (.405, PY + .0125, .645), [(0, .032), (.7, .032), (1, .031)], 30); tube("Release_KnobShaft", M, "ACTUATORS", "steel", (.405, PY + .014, .645), (.405, PY - .006, .645), .006, 12)
    star = [V((.405 + (.0165 + .0055 * math.cos(5 * t)) * math.cos(t), PY - .010, .645 + (.0165 + .0055 * math.cos(5 * t)) * math.sin(t))) for t in [i * math.tau / 50 for i in range(50)]]; solid("Release_Knob", M, "ACTUATORS", "plastic", star, Y, .014, bevel=.0025); lathe("Release_KnobCap", M, "ACTUATORS", "zinc", (.405, PY - .0165, .645), (.405, PY - .0185, .645), [(0, .0075), (1, .0062)], 16)
    lathe("Unit_Cylinder", M, "ACTUATORS", "plastic", (-.39, PY + .114, .607), (-.39, PY + .012, .585), [(0, .024), (.08, .024), (.09, .021), (.52, .021), (.54, .027), (.57, .028), (.74, .028), (.77, .027), (.79, .019), (1, .017)], 26); lathe("Unit_CylinderStem", M, "ACTUATORS", "rubber", (-.39, PY + .014, .586), (-.39, PY - .004, .580), [(0, .012), (.2, .0125), (.4, .0105), (.6, .0118), (.8, .0098), (1, .009)], 16)
    # actuator of the latch: motor, gearbox, rod, clevis, bracket and cable
    y, z = PY + .055, .368
    lathe("Actuator_Body", M, "ACTUATORS", "plastic", (-.02, y, z), (.155, y, z), [(0, .020), (.03, .024), (.20, .024), (.21, .0228), (.23, .0228), (.24, .024), (.96, .024), (1, .022)], 26); box("Actuator_Gearbox", M, "ACTUATORS", "plastic", (.185, y + .004, z), (.060, .066, .056), bevel=.006)
    for i, (a, b2) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))): bolt(f"Actuator_Screw_{i}", M, (.215, y + .004 + a * .025, z + b2 * .020), (1, 0, 0), .0032, washer=False, head="round")
    tube("Actuator_Rod", M, "ACTUATORS", "steel", (-.14, y, z), (-.018, y, z), .0085, 18); lathe("Actuator_Wiper", M, "ACTUATORS", "rubber", (-.026, y, z), (-.018, y, z), [(0, .0105), (.5, .013), (1, .016)], 18)
    for s in (-1, 1): plate(f"Actuator_Clevis_{s}", M, "ACTUATORS", "zinc", [(-.165, y + s * .008, z - .009), (-.132, y + s * .008, z - .009), (-.132, y + s * .008, z + .009), (-.165, y + s * .008, z + .009)], Y, .004, (), .006)
    box("Actuator_ClevisHead", M, "ACTUATORS", "zinc", (-.137, y, z), (.012, .020, .018)); tube("Actuator_ClevisPin", M, "ACTUATORS", "steel", (-.155, y - .014, z), (-.155, y + .014, z), .0045, 12)
    fold("Actuator_Bracket", M, "ACTUATORS", "black", [(.06, y - .030, z + .0345), (.06, y + .034, z + .0345)], X, .050, .006, 0); ring("Actuator_Clamp", M, "ACTUATORS", (.06, y, z), (1, 0, 0), .0255, .0030)
    for s in (-1, 1): bolt(f"Actuator_ClampNut_{s}", M, (.06, y + s * .024, z + .0315), (0, 0, -1), .0045)
    sweep("Actuator_Cable", M, "DETAILS", "rubber", [V((.213, y, z)).lerp(V((.44, PY + .11, .56)), k / 16) + V((0, .03 * math.sin(k / 16 * math.pi), -.045 * math.sin(k / 16 * math.pi))) for k in range(17)], .005, 10)
    lathe("Latch_Lever", M, "ACTUATORS", "zinc", (-.20, y, z), (-.160, y, z), [(0, .006), (1, .006)], 12); plate("Latch_Crank", M, "ACTUATORS", "zinc", [(-.200, y - .012, z + .014), (-.200, y + .014, z + .014), (-.200, y + .008, z - .016), (-.200, y - .006, z - .016)], X, .006, (), .006); tube("Latch_CrankPost", M, "ACTUATORS", "black", (-.200, y, z + .010), (-.200, y, z + .034), .008, 14)
    for sd, sx, _ in SIDES:
        sweep_bend(f"Loom_{sd}", M, "DETAILS", "rubber", [(sx * .435, PY + .105, .545), (sx * .435, PY + .105, .715), (sx * .43, PY + .135, .745), (sx * .43, PY + .175, .752)], .0055, .025, 10)
        for i, z2 in enumerate((.58, .63, .68)): ring(f"Loom_Tie_{sd}{i}", M, "DETAILS", (sx * .435, PY + .105, z2), (0, 0, 1), .0066, .0013, mat="plastic", up=(1, 0, 0)); box(f"Loom_TieHead_{sd}{i}", M, "DETAILS", "plastic", (sx * .435, PY + .0975, z2), (.005, .005, .004), bevel=.0006)


def build_pins():
    """Safety pins with red flags: fitted while the unit is safe, pulled when it is armed."""
    for sd, sx, _ in SIDES:
        M = "pins"; x = sx * .502; y, z = PY - .026, .655
        lathe(f"SafetyPin_{sd}", M, "DETAILS", "zinc", (sx * .44, y, z), (x + sx * .022, y, z), [(0, .0038), (.05, .0055), (1, .0055)], 14); lathe(f"SafetyPin_Collar_{sd}", M, "DETAILS", "zinc", (x, y, z), (x + sx * .006, y, z), [(0, .010), (.8, .010), (1, .009)], 18)
        ring(f"SafetyPin_Ring_{sd}", M, "DETAILS", (x + sx * .024, y, z - .013), (0, 1, 0), .015, .0018)
        pts = [(x + sx * .024, y, z - .026), (x + sx * .030, y - .006, z - .065), (x + sx * .026, y + .004, z - .115), (x + sx * .032, y - .004, z - .165)]
        strap(f"SafetyPin_Flag_{sd}", M, "DETAILS", "red", pts, [(0, 1, 0), (.15, 1, 0), (-.1, 1, 0), (.1, 1, 0)], .030, .0018, sub=6)
        sweep(f"SafetyPin_Lanyard_{sd}", M, "DETAILS", "cable", [V((sx * .44, y, z)).lerp(V((sx * .40, PY - .015, .70)), k / 12) - V((0, .01, .022)) * math.sin(k / 12 * math.pi) for k in range(13)], .0012, 6)


# ---- arms ----------------------------------------------------------------------------------------
def axes(a, b):
    """Along the part, across it, and towards the truck."""
    ax = (V(b) - V(a)).normalized(); x = (X - ax * ax.x).normalized(); y = ax.cross(x).normalized(); return ax, x, y if y.y > 0 else -y


def channel(name, mesh, a, b, w, d, t=T, r=.009):
    """U-channel folded from sheet: web in front, open towards the truck. a, b = centre of the web."""
    a, b = V(a), V(b); ax, x, y = axes(a, b); m = (a + b) / 2; h = w / 2 - t / 2
    return fold(name, mesh, "ARMS", "black", [m - x * h + y * d, m - x * h + y * t / 2, m + x * h + y * t / 2, m + x * h + y * d], ax, (b - a).length, t, r, .0014, origin=a)


def arm_pt(s, sx, dy=0.0): return V((sx * G.half_width(s), PY - fo(s) + dy, PZ + s))


def net_loop(tag, mesh, c, along, across, up, low):
    """Two tear-away loops of hook-and-loop strap, one on each side of a rung: round the holder (low = half its width) and the side strap of the net that lies on it."""
    for k in (-1, 1):
        o = V(c) + V(along) * k * .034; q = [(0, .0150), (.022, .0150), (.0285, .0100), (low + .002, -.0045), (low - .002, -.0068), (0, -.0070)]; q = q + [(-a, b) for a, b in q[-2::-1]]; pts = fillet([o + V(across) * a + V(up) * b for a, b in q], .003, 3, closed=False)
        strap(f"NetLoop_Band_{tag}{k}", mesh, "DETAILS", "black", pts, [V(along)] * len(pts), .022, .0022, sub=1)
        box(f"NetLoop_Tongue_{tag}{k}", mesh, "DETAILS", "black", o + V(up) * .0168 + V(across) * .004, (.034, .021, .0020), Matrix((V(across), V(along), V(up))).transposed(), .0005)


def build_arms():
    M, MS = "arms", "arm_slide"; u = V(G.slide_dir()); v = u.cross(X); v = v if v.y < 0 else -v            # v points away from the truck
    g = lambda s, x, off: V((x, PY - fo(0), PZ)) + u * s + v * off; frame3 = Matrix((X, v, u)).transposed()
    for sd, sx, lo in SIDES:
        a, b = arm_pt(-.03, sx, .008), arm_pt(G.S_ELBOW + .035, sx, .004); L = G.S_ELBOW + .065; ax, x, y = axes(a, b); cut = (G.S_MOUTH + .042) / L; at = lambda s: a.lerp(b, (s + .03) / L)
        channel(f"Arm_LowerChannel_{sd}", M, a, a.lerp(b, cut), .070, .066); channel(f"Arm_ElbowChannel_{sd}", MS, a.lerp(b, cut + .006), b, .070, .066)
        for nm, me, s0, s1, w in ((f"Arm_CoverStrip_{sd}", M, .030, .360, .040), (f"Arm_ElbowCover_{sd}", MS, G.S_ELBOW - .060, G.S_ELBOW + .026, .058)):       # cover plates screwed to the front face
            p, q = at(s0) - y * .002, at(s1) - y * .002; plate(nm, me, "ARMS", "black", [p - x * w / 2, p + x * w / 2, q + x * w / 2, q - x * w / 2], y, .004, (), .008, .0010)
            for i, s in enumerate((s0 + .018, s1 - .018)): bolt(f"Screw_{nm}_{i}", me, at(s) - y * .004, -y, .0050, washer=False, head="round")
        # pivot ear with its doubler, welded to the channel
        ear = [V((sx * .433, PY + p, PZ + q)) for p, q in ((-.034, -.034), (.034, -.034), (.034, .060), (-.050, .11), (-.064, .11))]
        plate(f"Arm_PivotEar_{sd}", M, "PIVOTS", "black", ear, X, .010, (), [.03, .03, .03, .008, .008], .0015); lathe(f"Arm_PivotHub_{sd}", M, "PIVOTS", "black", (sx * .418, PY, PZ), (sx * .447, PY, PZ), [(0, .022), (.08, .024), (.92, .024), (1, .022)], 24); weld_ring(f"Weld_PivotHub_{sd}", M, (sx * .4265, PY, PZ), X, .0255, .003)
        weld(f"Weld_PivotEar_{sd}", M, V((sx * .4385, PY - .050, PZ + .030)), V((sx * .4385, PY - .058, PZ + .105)), .0032)
        e = N["uga2" + lo]     # elbow pin: the tip turns about it
        lathe(f"Elbow_Pin_{sd}", MS, "PIVOTS", "zinc", e + Y * .004, e + Y * .070, [(0, .010), (1, .010)], 20); bolt(f"Elbow_PinHead_{sd}", MS, e - Y * .006, -Y, .0120); bolt(f"Elbow_LockNut_{sd}", MS, e + Y * .066, Y, .0108, stud=.008)
        tube(f"Elbow_Bushing_{sd}", MS, "PIVOTS", "plastic", e + Y * .008, e + Y * .060, .0145, 20)
        s = G.S_ELBOW - .052; box(f"Elbow_StopBlock_{sd}", MS, "PIVOTS", "black", at(s) + y * .019 - x * sx * .010, (.034, .027, .020), bevel=.002); box(f"Elbow_StopPad_{sd}", MS, "PIVOTS", "rubber", at(s + .0125) + y * .019 - x * sx * .010, (.030, .022, .006))
        for i, s in enumerate((G.S_MOUTH - .05, G.S_MOUTH - .015)): bolt(f"Bolt_ArmInner_{sd}{i}", M, at(s) - x * sx * .035 + y * .036, -x * sx, .0062)
        c = N["uga6" + lo]; plate(f"Strut_UpperLug_{sd}", M, "ACTUATORS", "black", [V((sx * .4455, c.y + p, c.z + q)) for p, q in ((-.022, -.040), (.012, -.016), (.016, .010), (-.004, .020), (-.026, .034))], X, .006, (), .008); weld(f"Weld_StrutLug_{sd}", M, (sx * .4495, c.y - .0225, c.z - .034), (sx * .4495, c.y - .025, c.z + .028), .003)
        box(f"Strut_LugSpacer_{sd}", M, "ACTUATORS", "black", (sx * .4560, c.y + .003, c.z), (.0165, .016, .050), bevel=.0015)
        # lug of the ram on the outer side of the arm
        t = N["ugam" + lo]; xo = sx * (G.half_width(.22) + .034)
        plate(f"Ram_ArmLug_{sd}", M, "ACTUATORS", "black", [V((xo, t.y + p, t.z + q)) for p, q in ((-.046, -.060), (.018, -.030), (.022, .010), (.006, .024), (-.046, .060))], X, .008, (), [.01, .02, .016, .016, .01], .0014)
        lathe(f"Ram_ArmBoss_{sd}", M, "ACTUATORS", "black", (xo, t.y, t.z), (sx * .5510, t.y, t.z), [(0, .0190), (.9, .0190), (1, .0175)], 24); weld_ring(f"Weld_RamArmBoss_{sd}", M, (xo + sx * .004, t.y, t.z), X, .0200, .0030)
        tube(f"Ram_ArmPin_{sd}", M, "ACTUATORS", "steel", (sx * .545, t.y, t.z), (sx * .583, t.y, t.z), .0080, 18); bolt(f"Ram_ArmNut_{sd}", M, (sx * .5765, t.y, t.z), (sx, 0, 0), .0105, stud=.006)
        # rod the net is strapped to: welded to the sliding part, led by eyes on the fixed arm, so the net moves out with the tube
        rx = sx * G.RAIL_X; off = -.082
        tube(f"NetRail_Rod_{sd}", MS, "ACTUATORS", "steel", g(.150, rx, off), g(G.S_ELBOW - .002, rx, off), .0060, 16); lathe(f"NetRail_Stop_{sd}", MS, "ACTUATORS", "zinc", g(.146, rx, off), g(.153, rx, off), [(0, .0075), (.3, .0088), (1, .0088)], 16)
        box(f"NetRail_EndBlock_{sd}", MS, "ACTUATORS", "black", g(G.S_ELBOW - .006, rx, -.073), (.022, .034, .020), frame3, .002); bolt(f"NetRail_EndScrew_{sd}", MS, g(G.S_ELBOW - .006, rx, -.090), -v, .0046, head="round")
        for i, s in enumerate((.285, .465)):
            e0 = g(s, rx, off); c0 = V((sx * (G.half_width(s) + .034), *g(s, 0, -.052).yz)); plate(f"NetRail_EyePlate_{sd}{i}", M, "ACTUATORS", "black", [g(s, c0.x - sx * .003, -.030), g(s, c0.x + sx * .004, -.030), g(s, rx + sx * .014, -.074), g(s, rx + sx * .014, -.091), g(s, rx - sx * .014, -.091), g(s, rx - sx * .014, -.074), g(s, c0.x - sx * .003, -.064)], u, .008, [(e0, .0072)], .003, .0008)
            lathe(f"NetRail_Bush_{sd}{i}", M, "ACTUATORS", "plastic", e0 - u * .007, e0 + u * .007, [(0, .0078), (.15, .0092), (.85, .0092), (1, .0078)], 18); weld(f"Weld_NetRail_{sd}{i}", M, g(s - .0045, c0.x, -.034), g(s - .0045, c0.x, -.062), .0024)
        for r_ in range(3): net_loop(f"{sd}{r_}", MS, g(G.rung_s(r_), rx, off), u, X, -v, .0066)
        # guide tubes, hollow, in saddles welded to the arm
        gx = sx * G.GUIDE_X; w = G.GUIDE_X
        square_tube(f"Guide_OuterTube_{sd}", M, "ACTUATORS", "black", g(.060, gx, .030), g(G.S_MOUTH, gx, .030), X, .038, .0035); square_tube(f"Guide_MouthCollar_{sd}", M, "ACTUATORS", "black", g(G.S_MOUTH - .024, gx, .030), g(G.S_MOUTH + .003, gx, .030), X, .046, .0042)
        square_tube(f"Guide_InnerTube_{sd}", MS, "ACTUATORS", "steel", g(G.S_TAIL, gx, .030), g(G.S_ELBOW + .010, gx, .030), X, .0300, .0035); box(f"Guide_Wiper_{sd}", M, "ACTUATORS", "plastic", g(G.S_MOUTH + .0045, gx, .030), (.040, .040, .004), frame3, .0008)
        for i, s in enumerate((.10, .30, .50)):
            xs = [sx * (G.half_width(s) - .030), gx + sx * .016]; o = .0055; plate(f"Guide_Saddle_{sd}{i}", M, "ARMS", "black", [g(s, p, q) for p, q in ((xs[0], -.006), (xs[1], -.006), (xs[1], .0125), (xs[0], .0125))], u, .034, (), .002, .0015); weld(f"Weld_Saddle_{sd}{i}", M, g(s - .0185, gx - sx * .017, .0115), g(s - .0185, gx + sx * .015, .0115), .0028)
        for i, s in enumerate((.470, .515)): bolt(f"Bolt_GuideClamp_{sd}{i}", M, g(s, gx, .049), v, .0052)
        # end plate of the sliding tube, welded to the elbow channel
        p0, p1 = gx - sx * .020, sx * (G.half_width(G.S_ELBOW) + .030); s = G.S_ELBOW + .012
        plate(f"Guide_EndPlate_{sd}", MS, "ACTUATORS", "black", [g(s, p, q) for p, q in ((p0, .012), (p0, .050), (gx + sx * .020, .050), (p1, .012), (p1, -.004), (p0 + sx * .01, -.004))], u, .007, (), .007, .0014); weld(f"Weld_EndPlate_{sd}", MS, g(s - .0045, gx - sx * .016, .0125), g(s - .0045, gx - sx * .016, .046), .0028)
    # cross tube between the elbows
    z = G.S_ELBOW - .035; y0 = PY - fo(z) + .045; hx = G.half_width(z) - .030
    tube("Arm_ElbowCrossTube", MS, "ARMS", "black", (-hx, y0, PZ + z), (hx, y0, PZ + z), .016, 24); lathe("Arm_CrossTubeSleeve", MS, "ARMS", "black", (-.055, y0, PZ + z), (.055, y0, PZ + z), [(0, .017), (.02, .0205), (.98, .0205), (1, .017)], 24)
    for sx in (-1, 1): weld_ring(f"Weld_CrossTube_{sx}", MS, (sx * (hx - .002), y0, PZ + z), X, .0175, .0034); weld_ring(f"Weld_Sleeve_{sx}", MS, (sx * .056, y0, PZ + z), X, .0172, .0028)
    build_cylinder(M, MS, u, v, g, frame3, V((0, y0, PZ + z))); build_tray(M)


def build_cylinder(M, MS, u, v, g, R, cross):
    """Tie-rod hydraulic cylinder in the middle with its hoses. Added for the game."""
    c0, c1 = .085, .545; A, B = g(c0, 0, .040), g(c1, 0, .040)
    lathe("Cylinder_Barrel", M, "ACTUATORS", "black", A, B, [(0, .0215), (1, .0215)], 32); lathe("Cylinder_Gland", M, "ACTUATORS", "zinc", B, B + u * .014, [(0, .0185), (.6, .0185), (.7, .0165), (1, .0155)], 26); lathe("Cylinder_Wiper", M, "ACTUATORS", "rubber", B + u * .013, B + u * .0165, [(0, .0140), (1, .0125)], 22)
    lathe("Cylinder_Rod", MS, "ACTUATORS", "steel", g(G.S_TAIL + .03, 0, .040), g(.648, 0, .040), [(0, .0115), (1, .0115)], 26)
    for i, s in enumerate((c0 + .008, c1 - .010)): box(f"Cylinder_Head_{i}", M, "ACTUATORS", "black", g(s, 0, .040), (.054, .054, .022), R, .0025)
    for i, (p, q) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        o = lambda s: g(s, p * .0200, .040 + q * .0200); tube(f"Cylinder_TieRod_{i}", M, "ACTUATORS", "zinc", o(c0 + .004), o(c1 - .002), .0028, 10); bolt(f"Cylinder_TieRodNut_{i}", M, o(c1 + .001), u, .0050, washer=False, stud=.004)
    for s in (-1, 1): plate(f"Cylinder_RearLug_{s}", M, "ACTUATORS", "black", [g(p, s * .018, q) for p, q in ((c0 - .032, .050), (c0 - .032, .030), (c0 - .024, -.006), (c0 + .012, -.006), (c0 + .002, .030), (c0 - .004, .052))], X, .006, (), .008); weld(f"Weld_RearLug_{s}", M, g(c0 - .022, s * .0225, -.0015), g(c0 + .010, s * .0225, -.0015), .003)
    box("Cylinder_RearEye", M, "ACTUATORS", "black", g(c0 - .012, 0, .040), (.028, .028, .030), R, .003); lathe("Cylinder_RearPin", M, "ACTUATORS", "zinc", g(c0 - .016, -.027, .040), g(c0 - .016, .027, .040), [(0, .0055), (.04, .0062), (.96, .0062), (1, .0055)], 16)
    eye = g(.662, 0, .040); lathe("Cylinder_RodEye", MS, "ACTUATORS", "zinc", eye - X * .012, eye + X * .012, [(0, .0150), (.1, .0165), (.9, .0165), (1, .0150)], 24); hexagon("Cylinder_RodJamNut", MS, "zinc", g(.636, 0, .040), u, .0145, .010); lathe("Cylinder_RodPin", MS, "ACTUATORS", "zinc", eye - X * .025, eye + X * .025, [(0, .0055), (.05, .0065), (.95, .0065), (1, .0055)], 16)
    for s in (-1, 1):
        p = [V((s * .017, q.y, q.z)) for q in (eye + u * .016 + v * .010, eye - u * .016 + v * .010, cross - u * .016 - v * .004, cross + u * .016 - v * .004)]; plate(f"Cylinder_RodLug_{s}", MS, "ACTUATORS", "black", p, X, .006, (), .010); ring(f"Cylinder_PinClip_{s}", MS, "ACTUATORS", eye + X * s * .0225, X, .0068, .0010, mat="steel")
    for i, s in enumerate((c0 + .008, c1 - .010)):          # ports and hoses, led to the pivot line
        side = lambda s_, x, o=.040: g(s_, x, o); x1 = .058 + .015 * i
        lathe(f"Cylinder_Port_{i}", M, "FASTENERS", "zinc", side(s, .026), side(s, .032), [(0, .0095), (1, .0095)], 18); hexagon(f"Cylinder_HoseFitting_{i}", M, "zinc", side(s, .031), X, .0080, .010)
        path_ = fillet([side(s, .036), side(s, x1), side(s - .05, x1, .032), side(.060, x1, .030), side(.018, x1 + .008, .012), side(-.006, x1 + .012, -.018)] if i else [side(s, .036), side(s, x1, .038), side(s - .03, x1, .030), side(.018, x1 + .006, .012), side(-.006, x1 + .010, -.018)], .018, 6, closed=False)
        sweep(f"Cylinder_Hose_{i}", M, "DETAILS", "rubber", path_, .0056, 12); lathe(f"Cylinder_HoseCrimp_{i}", M, "FASTENERS", "steel", side(s, .040), side(s, .054), [(0, .0070), (.1, .0078), (.3, .0078), (.36, .0070), (.42, .0078), (.64, .0078), (.7, .0070), (.76, .0078), (.9, .0078), (1, .0066)], 14)
    for i, s in enumerate((.20, .42)): fold(f"Cylinder_HoseClip_{i}", M, "DETAILS", "zinc", [g(s, .020, .024), g(s, .050, .024), g(s, .050, .0385), g(s, .081, .0385), g(s, .081, .026)], u, .012, .0016, .003, .0003)


def build_tray(M):
    """Front plate: closes the net bay when up and carries the net as a tray when down. Latch and pivot rod."""
    s0, s1 = .045, .300; p = lambda s, d: V((0, PY - fo(s) - .004 + d, PZ + s))
    fold("Tray_FrontPlate", M, "NET_STORAGE", "black", [p(s0 + .002, .070), p(s0 + .002, 0), p(s1, 0), p(s1, .030), p(s1 - .012, .030)], X, .872, .004, .008, .0009)
    n = (p(s1, 0) - p(s0, 0)).normalized(); w = n.cross(X); w = w if w.y > 0 else -w
    for sx in (-1, 1):
        plate(f"Tray_EndPlate_{sx}", M, "NET_STORAGE", "black", [p(s, d) + X * sx * .434 for s, d in ((s0, .0), (s0, .066), (s0 + .05, .060), (s1 - .04, .028), (s1, .028), (s1, .0))], X, .004, (), .006); weld(f"Weld_TrayEnd_{sx}", M, p(s0 + .02, .0032) + X * sx * .4305, p(s1 - .01, .0032) + X * sx * .4305, .0026)
        for i, s in enumerate((.085, .262)): bolt(f"Bolt_Tray_{sx}{i}", M, p(s, -.002) + X * sx * .405, -w, .0060)
        # pressed stiffening beads either side of the cylinder
        for i, s in enumerate((.115, .175, .235)): c = p(s, -.0018); h = X * .125; bm_pts = [c + X * sx * .225 - h, c + X * sx * .225 + h]; sweep(f"Tray_Bead_{sx}{i}", M, "NET_STORAGE", "black", [bm_pts[0], bm_pts[0].lerp(bm_pts[1], .03), bm_pts[0].lerp(bm_pts[1], .97), bm_pts[1]], [.0020, .0046, .0046, .0020], 12)
        for i, x in enumerate((.12, .30)): lathe(f"Tray_DrainHole_{sx}{i}", M, "DETAILS", "rubber", p(s0 + .018, -.0021) + X * sx * x, p(s0 + .018, -.0024) + X * sx * x, [(0, .0055), (1, .0055)], 16)
    y0 = PY - fo(.04) + .010
    plate("Latch_Bracket", M, "ACTUATORS", "black", [(-.058, y0, PZ + .050), (.058, y0, PZ + .050), (.038, y0, PZ - .040), (-.038, y0, PZ - .040)], Y, .008, [((s * .024, y0, PZ + .018), .0055) for s in (-1, 1)], .010, .0016); weld("Weld_LatchBracket", M, (-.050, y0 - .0035, PZ + .0495), (.050, y0 - .0035, PZ + .0495), .0034)
    sweep("Latch_Hook", M, "ACTUATORS", "zinc", fillet([(0, y0 + .006, PZ - .026), (0, y0 + .006, PZ - .062), (0, y0 - .020, PZ - .066), (0, y0 - .018, PZ - .042)], .010, 6, closed=False), .0048, 12)
    tube("Pivot_CrossRod", M, "PIVOTS", "black", (-.42, PY, PZ), (.42, PY, PZ), .0115, 20)
    for s in (-1, 1):
        lathe(f"Pivot_RodSleeve_{s}", M, "PIVOTS", "black", (s * .07, PY, PZ), (s * .30, PY, PZ), [(0, .013), (.01, .015), (.99, .015), (1, .013)], 22)
        plate(f"Tray_Hinge_{s}", M, "PIVOTS", "black", [(s * .185, PY + a, PZ + b) for a, b in ((-.018, -.018), (.018, -.018), (.018, .018), (-.030, .060), (-.066, .060), (-.060, .030))], X, .008, (), .012); weld_ring(f"Weld_TrayHinge_{s}", M, (s * .1905, PY, PZ), X, .0162, .0026)
    sweep("Latch_TorsionSpring", M, "ACTUATORS", "steel", [(-.045 + .09 * k / 96, PY + .0142 * math.cos(k * math.tau / 12), PZ + .0142 * math.sin(k * math.tau / 12)) for k in range(97)], .0016, 6)


def build_tips():
    for sd, sx, lo in SIDES:
        M = "tip_" + lo; a, b = arm_pt(G.S_ELBOW - .030, sx, .012), arm_pt(G.S_TIP, sx, .008); a.x = sx * (G.ELBOW_X - .004); ax, x, y = axes(a, b); w, d = .054, .052
        channel(f"Tip_Channel_{sd}", M, a, b, w, d, .005, .008)
        for k in (-1, 1):             # rounded cheeks close the end and carry the eye pin
            c = b - ax * .030 + x * k * (w / 2 - .0075); q = [c + y * (.027 + .024 * math.cos(t)) + ax * (.030 + .026 * math.sin(t)) for t in [i * math.pi / 14 for i in range(15)]]
            solid(f"Tip_Cheek_{sd}{k}", M, "ARMS", "black", q + [c + y * .003 - ax * .020, c + y * .051 - ax * .020], x, .005, bevel=.0012)
        e = b + y * .027 + ax * .004
        tube(f"Tip_EyePin_{sd}", M, "PIVOTS", "zinc", e - x * .029, e + x * .029, .0055, 16)
        for k in (-1, 1): bolt(f"Tip_RubberFoot_{sd}{k}", M, e + x * k * (w / 2 - .005), x * k, .0100, "rubber", head="round")
        ring(f"Tip_CableEye_{sd}", M, "ARMS", e + y * .004 - ax * .006, x, .0115, .0028); tube(f"Tip_CableSpool_{sd}", M, "PIVOTS", "steel", e - x * .010, e + x * .010, .0078, 16)
        for i, f in enumerate((.38, .60)): bolt(f"Bolt_Tip_{sd}{i}", M, a.lerp(b, f) + x * sx * w / 2 + y * .030, x * sx, .0056)
        p0, p1 = a.lerp(b, .30), a.lerp(b, .88); plate(f"Tip_Doubler_{sd}", M, "ARMS", "black", [p0 - x * .019, p0 + x * .019, p1 + x * .019, p1 - x * .019], y, .004, (), .010, .0010); 
        e0 = V((sx * G.ELBOW_X, PY - fo(G.S_ELBOW), PZ + G.S_ELBOW)); d0 = (V((sx * G.TIP_X_STOWED, PY - fo(G.S_TIP), PZ + G.S_TIP)) - e0).normalized()
        for r_ in (3, 4):            # holders of the next two rungs on the swinging channel: a bar across its open side with the loops
            k = (G.rung_s(r_) - G.S_ELBOW) / .40 * .474; c = e0 + d0 * k + y * .060; box(f"NetHolder_Bar_{sd}{r_}", M, "ARMS", "zinc", c - y * .0035, (.044, .0060, .090), Matrix((x, y, ax)).transposed(), .001)
            for q in (-1, 1): bolt(f"NetHolder_Screw_{sd}{r_}{q}", M, c - y * .001 + ax * q * .0, y, .0042, washer=False, head="round") if q > 0 else None
            net_loop(f"T{sd}{r_}", M, c, ax, x, y, .0220)
        for i, f in enumerate((.34, .84)): bolt(f"Screw_TipDoubler_{sd}{i}", M, a.lerp(b, f) - y * .002, -y, .0046, washer=False, head="round")
        # link bar that swings the tip: pinned inside the channel, its other end at the elbow
        p, q = a.lerp(b, .34) + y * .034 - x * sx * .012, a.lerp(b, .03) + y * .034 - x * sx * .040; n = (q - p).normalized().cross(y).normalized()
        plate(f"Tip_LinkBar_{sd}", M, "ACTUATORS", "zinc", [p + n * .008 - (q - p).normalized() * .010, p - n * .008 - (q - p).normalized() * .010, q - n * .008 + (q - p).normalized() * .010, q + n * .008 + (q - p).normalized() * .010], y, .005, (), .0075)
        for i, c in enumerate((p, q)): bolt(f"Tip_LinkBolt_{sd}{i}", M, c + y * .0025, y, .0052)
        box(f"Tip_LinkBoss_{sd}", M, "ACTUATORS", "black", p - y * .0155, (.018, .027, .018), bevel=.002)


def build_struts():
    for sd, sx, lo in SIDES:
        a, b, s, r = N["ugf6" + lo], N["uga6" + lo], N["ugsb" + lo], N["ugsr" + lo]; d = (b - a).normalized(); M = "strut_barrel_" + lo
        lathe(f"Strut_Barrel_{sd}", M, "ACTUATORS", "plastic", a + d * .018, s, [(0, .0070), (.03, .0100), (.06, .0115), (.93, .0115), (.96, .0108), (1, .0085)], 24); lathe(f"Strut_BarrelSeal_{sd}", M, "ACTUATORS", "steel", s - d * .004, s + d * .002, [(0, .0092), (.6, .0092), (1, .0070)], 18)
        for (p, k, me, tag) in ((a, 1, M, "Lower"), (b, -1, "strut_rod_" + lo, "Upper")):
            lathe(f"Strut_{tag}Eye_{sd}", me, "ACTUATORS", "zinc", p - X * .008, p + X * .008, [(0, .0092), (.12, .0105), (.88, .0105), (1, .0092)], 20); tube(f"Strut_{tag}Stud_{sd}", me, "ACTUATORS", "zinc", p + d * k * .008, p + d * k * .022, .0048, 12); hexagon(f"Strut_{tag}JamNut_{sd}", me, "zinc", p + d * k * .013, d * k, .0068, .005)
            bolt(f"Strut_{tag}Bolt_{sd}", me, p - X * sx * .008, -X * sx, .0062); tube(f"Strut_{tag}Shank_{sd}", me, "ACTUATORS", "steel", p, p + X * sx * .016, .0045, 12)
        tube(f"Strut_Rod_{sd}", M, "ACTUATORS", "steel", r, b - d * .012, .0045, 18); bpy.data.objects[f"Strut_Rod_{sd}"]["bng_mesh"] = "usgrappler_strut_rod_" + lo


def build_rams():
    """Double-acting rams on the outside: they carry the lowered arms. Chromed rod, gland with a wiper, ports with pressed hoses."""
    for sd, sx, lo in SIDES:
        a, b = N["ugf7" + lo], N["ugam" + lo]; d = (b - a).normalized(); M, MR = "ram_barrel_" + lo, "ram_rod_" + lo; L = .385; w = d.cross(X).normalized(); n = lambda q: f"Ram_{q}_{sd}"
        for p, m, q in ((a, M, "Top"), (b, MR, "Arm")):
            lathe(n(q + "Eye"), m, "ACTUATORS", "zinc" if q == "Arm" else "black", p - X * .0135, p + X * .0135, [(0, .0165), (.08, .0185), (.92, .0185), (1, .0165)], 28); lathe(n(q + "Bush"), m, "ACTUATORS", "steel", p - X * .0140, p + X * .0140, [(0, .0102), (1, .0102)], 20)
        lathe(n("Base"), M, "ACTUATORS", "black", a + d * .014, a + d * .038, [(0, .0140), (.35, .0195), (1, .0200)], 28); weld_ring(n("Weld_Base"), M, a + d * .0385, d, .0192, .0030)
        lathe(n("Barrel"), M, "ACTUATORS", "black", a + d * .036, a + d * (L - .030), [(0, .0190), (1, .0190)], 34)
        lathe(n("Gland"), M, "ACTUATORS", "zinc", a + d * (L - .034), a + d * (L + .002), [(0, .0200), (.04, .0216), (.55, .0216), (.58, .0200), (.62, .0200), (.65, .0212), (.95, .0212), (1, .0190)], 34)
        for i in range(6): t = i * math.tau / 6; u = X * math.cos(t) + w * math.sin(t); lathe(n(f"GlandSlot{i}"), M, "DETAILS", "rubber", a + d * (L - .006) + u * .0205, a + d * (L - .006) + u * .0216, [(0, .0026), (1, .0026)], 8)
        lathe(n("Wiper"), M, "ACTUATORS", "rubber", a + d * (L + .001), a + d * (L + .006), [(0, .0135), (.6, .0130), (1, .0112)], 24)
        lathe(n("Rod"), MR, "ACTUATORS", "steel", b - d * .014, b - d * .392, [(0, .0100), (1, .0100)], 28); hexagon(n("RodJamNut"), MR, "zinc", b - d * .018, -d, .0150, .010)
        for i, s in enumerate((.055, L - .050)):               # ports, towards the truck, and one pair of hoses up to the side plate
            p = a + d * s - w * .0185 * (1 if w.y < 0 else -1); k = -w if w.y < 0 else w
            lathe(n(f"Port{i}"), M, "FASTENERS", "black", p - k * .002, p + k * .008, [(0, .0090), (1, .0084)], 16); hexagon(n(f"Fitting{i}"), M, "zinc", p + k * .007, k, .0072, .009)
            q = p + k * .016; top = a + X * sx * -.004 + d * .030 + k * .034
            pts = [q, q + k * .010, q + k * .012 - d * .02, top + k * .004 * i, top - d * .030 + k * .002 * i] if i else [q, q + k * .008, q + k * .010 - d * .018, top - d * .030 - k * .010]
            sweep(n(f"Hose{i}"), M, "DETAILS", "rubber", fillet(pts, .010, 5, closed=False), .0046, 10); lathe(n(f"Crimp{i}"), M, "FASTENERS", "steel", q - k * .002, q + k * .009, [(0, .0060), (.15, .0066), (.4, .0066), (.5, .0058), (.6, .0066), (.9, .0066), (1, .0054)], 14)
        for i, s in enumerate((.14, .25)): ring(n(f"HoseClamp{i}"), M, "DETAILS", a + d * s, d, .0198, .0013, mat="zinc"); box(n(f"HoseClampHead{i}"), M, "DETAILS", "zinc", a + d * s + (-w if w.y < 0 else w) * .0235, (.010, .010, .007), Matrix((X, w, d)).transposed(), .001)
        decal(n("Label"), M, "DETAILS", "label", a + d * .19 + X * sx * .0192, d, w, .030, .012, (.5, 0, 1, 1))


def build():
    import model_mount
    build_frame(); build_pins(); build_arms(); build_tips(); build_struts(); build_rams()
    for m in G.HOSTS: model_mount.build(m)

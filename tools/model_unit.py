"""Steel parts of the unit."""
from model_lib import *


# ---- frame ---------------------------------------------------------------------------------------
def build_frame():
    M = "frame"
    side = [(-.035, .33), (.085, .31), (.14, .36), (.135, .74), (.25, .80), (.205, 1.235), (.155, 1.245), (.055, 1.235), (.005, .93), (-.04, .70)]
    for sd, sx in (("R", -1), ("L", 1)):
        x = sx * .497; ox = sx * .501; P = lambda y, z: (x, PY + y, z)
        holes = [(P(.055, z), .007) for z in (.66, .70, .74)] + [(P(.10, z), .0065) for z in (.90, .95, 1.00, 1.05, 1.10)]
        solid(f"Frame_SidePlate_{sd}", M, "FRAME", "black", [P(y, z) for y, z in side], (1, 0, 0), .008, holes)
        solid(f"Frame_SideRib_{sd}", M, "FRAME", "black", [(sx * .487, PY + y, z) for y, z in ((.12, .76), (.235, .815), (.195, 1.22), (.145, 1.22))], (1, 0, 0), .006)
        for i, (y, z) in enumerate(((.045, .50), (.045, .57), (.10, .50), (.10, .57), (.045, .40), (.10, .40))): bolt(f"Bolt_Mount_{sd}{i}", M, (ox, PY + y, z), (sx, 0, 0), .0115)
        for i, (y, z) in enumerate(((.02, .82), (.13, .84), (.085, 1.17))): bolt(f"Bolt_Side_{sd}{i}", M, (ox, PY + y, z), (sx, 0, 0), .008)
        # pivot: bolt, lock nut, boss and bushing
        lathe(f"Pivot_Boss_{sd}", M, "PIVOTS", "black", (sx * .455, PY, PZ), (sx * .493, PY, PZ), [(0, .030), (.12, .033), (.88, .033), (1, .030)], 24)
        lathe(f"Pivot_Bushing_{sd}", M, "PIVOTS", "plastic", (sx * .447, PY, PZ), (sx * .456, PY, PZ), [(0, .027), (1, .027)], 24)
        lathe(f"Pivot_Washer_{sd}", M, "PIVOTS", "zinc", (ox, PY, PZ), (ox + sx * .004, PY, PZ), [(0, .030), (1, .030)], 24)
        lathe(f"Pivot_LockNut_{sd}", M, "PIVOTS", "zinc", (ox + sx * .004, PY, PZ), (ox + sx * .024, PY, PZ), [(0, .021), (.6, .021), (.65, .016), (1, .015)], 6)
        thread(f"Pivot_BoltEnd_{sd}", M, (ox + sx * .021, PY, PZ), (sx, 0, 0), .0105, .013, "zinc", .002)
        ring(f"Pivot_NylonInsert_{sd}", M, "PIVOTS", (ox + sx * .0235, PY, PZ), (1, 0, 0), .0125, .0016, mat="plastic")
        lathe(f"Pivot_GreaseNipple_{sd}", M, "PIVOTS", "zinc", (sx * .474, PY - .032, PZ + .008), (sx * .474, PY - .045, PZ + .011), [(0, .0045), (.45, .0045), (.5, .0026), (.75, .0036), (1, .0022)], 10)
        for i, (y, z) in enumerate(((.045, .50), (.045, .57), (.10, .50), (.10, .57))): bolt(f"Nut_Mount_{sd}{i}", M, (sx * .455, PY + y, z - .03), (-sx, 0, 0), .0095, stud=.007)
        # bracket to the chassis rail: channel, gusset, spacer, nuts on the inside
        br = [(.03, .35), (.45, .41), (.45, .50), (.12, .475), (.03, .445)]
        solid(f"Mount_RailPlate_{sd}", M, "MOUNTING", "black", [(sx * .452, PY + y, z) for y, z in br], (1, 0, 0), .010, [((sx * .452, PY + .40, .455), .008), ((sx * .452, PY + .30, .445), .008)])
        solid(f"Mount_RailFlange_{sd}", M, "MOUNTING", "black", [(sx * .43, PY + y, z) for y, z in ((.06, .346), (.45, .404), (.45, .412), (.06, .354))], (1, 0, 0), .05)
        solid(f"Mount_Gusset_{sd}", M, "MOUNTING", "black", [(sx * .44, PY + .13, .48), (sx * .44, PY + .13, .62), (sx * .44, PY + .145, .62), (sx * .44, PY + .30, .485)], (1, 0, 0), .008)
        box(f"Mount_Spacer_{sd}", M, "MOUNTING", "black", (sx * .475, PY + .075, .485), (.038, .11, .12))
        for i, (y, z) in enumerate(((.40, .455), (.30, .445))): bolt(f"Bolt_Rail_{sd}{i}", M, (sx * .458, PY + y, z), (sx, 0, 0), .010); bolt(f"Nut_Rail_{sd}{i}", M, (sx * .446, PY + y, z), (-sx, 0, 0), .010, stud=.009)
        for i, (a, b) in enumerate((((.12, .476), (.28, .489)), ((.13, .50), (.13, .61)))): weld(f"Weld_Bracket_{sd}{i}", M, (sx * .446, PY + a[0], a[1]), (sx * .446, PY + b[0], b[1]))
        solid(f"Strut_LowerLug_{sd}", M, "ACTUATORS", "black", [(sx * .447, N["ugf6l"].y + y, N["ugf6l"].z + z) for y, z in ((-.018, -.018), (.018, -.022), (.05, .0), (.045, .03), (.0, .020), (-.018, .012))], (1, 0, 0), .006)
        # cross-tube end flanges and weld beads
        for i, (y, z, r) in enumerate(TUBES):
            lathe(f"Frame_TubeFlange_{sd}{i}", M, "FRAME", "black", (sx * .485, PY + y, z), (sx * .493, PY + y, z), [(0, r * 1.45), (1, r * 1.45)], 20)
            ring(f"Weld_Tube_{sd}{i}", M, "DETAILS", (sx * .484, PY + y, z), (1, 0, 0), r + .002, .003, mat="black")
    for i, (y, z, r) in enumerate(TUBES): tube(f"Frame_CrossTube_{i}", M, "FRAME", "black", (-.49, PY + y, z), (.49, PY + y, z), r, 24)
    # grille: full-width perforated panels (pattern in the opacity map) with two slanted stiffeners
    def grille(name, z0, z1, y0, y1):
        bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
        for o, rev in ((-.0012, False), (.0012, True)):
            q = [(-.485, PY + y0 + o, z0), (.485, PY + y0 + o, z0), (.485, PY + y1 + o, z1), (-.485, PY + y1 + o, z1)]
            f = bm.faces.new([bm.verts.new(p) for p in (q[::-1] if rev else q)])
            for l in f.loops: l[uv].uv = (l.vert.co.x / .0148, l.vert.co.z / (.0148 * 222 / 128))
        finish(bm, name, M, "FRAME", ["perf"], (0, PY + y0, z0), uv=True)
    grille("Grille_PerforatedPanel_Upper", .815, 1.185, .130, .142); grille("Grille_PerforatedPanel_Lower", .712, .788, .133, .128)
    for z, y in ((.818, .129), (1.182, .141), (.714, .132), (.786, .127)): box(f"Grille_Edge_{int(z * 1000)}", M, "FRAME", "black", (0, PY + y, z), (.97, .008, .010))
    for z, y, n in ((.818, .1235, 7), (1.182, .1355, 7), (.714, .1265, 5), (.786, .1215, 5)):        # the panels are screwed to their edge strips
        for i in range(n): bolt(f"Screw_Grille_{int(z * 1000)}_{i}", M, ((i / (n - 1) - .5) * .88, PY + y, z), (0, -1, 0), .0042, washer=False, head="round")
    for sd, x0, x1 in (("R", -.155, -.195), ("L", .155, .195)): tube(f"Grille_Stiffener_{sd}", M, "FRAME", "black", (x0, PY + .115, .80), (x1, PY + .131, 1.19), .0085, 12)
    # shelf over the net bay: folded plate with a front lip
    solid("Storage_Shelf", M, "NET_STORAGE", "black", [(0, PY + y, z) for y, z in ((.13, .775), (-.018, .728), (-.022, .698), (-.016, .697), (-.012, .722), (.13, .767))], (1, 0, 0), .955)
    for sx in (-1, 1): weld(f"Weld_Shelf_{sx}", M, (sx * .487, PY + .0, .727), (sx * .487, PY + .12, .765))
    solid("Storage_Floor", M, "NET_STORAGE", "black", [(0, PY + y, z) for y, z in ((.118, .40), (.118, .56), (.112, .56), (.112, .408), (.03, .408), (.03, .40))], (1, 0, 0), .965)
    solid("Storage_BackPlate", M, "NET_STORAGE", "black", [(0, PY + y, z) for y, z in ((.112, .555), (.118, .555), (.118, .70), (.112, .70))], (1, 0, 0), .965)
    solid("Storage_TetherTray", M, "NET_STORAGE", "black", [(0, PY + y, z) for y, z in ((.112, .562), (.024, .562), (.024, .580), (.020, .580), (.020, .557), (.112, .557))], (1, 0, 0), .70, origin=(-.05, PY + .06, .56))
    for x in (-.33, .22): solid(f"Storage_TetherGuide_{x}", M, "NET_STORAGE", "plastic", [(x, PY + y, z) for y, z in ((.022, .56), (.11, .56), (.11, .69), (.022, .675))], (1, 0, 0), .006)
    for i in range(9): bolt(f"Screw_Shelf_{i}", M, (-.44 + .11 * i, PY + .055, .752), (0, -.3, 1), .0045, washer=False, head="round")
    decal("Label_Warning", M, "DETAILS", "label", (-.385, PY - .0225, .7125), (1, 0, 0), (0, .12, 1), .056, .027, (0, 0, .5, 1))
    decal("Label_TypePlate", M, "DETAILS", "label", (.5016, PY + .075, .625), (0, 1, 0), (0, 0, 1), .060, .030, (.5, 0, 1, 1))
    # release unit on the truck's left, with star knob and selector plate; strap buckle beside it
    box("Release_Housing", M, "ACTUATORS", "plastic", (.405, PY + .055, .645), (.085, .085, .095), bevel=.004)
    box("Release_Jaw", M, "ACTUATORS", "zinc", (.355, PY + .058, .672), (.022, .070, .020)); tube("Release_JawPin", M, "ACTUATORS", "steel", (.350, PY + .020, .672), (.350, PY + .096, .672), .005, 12)
    box("Release_SelectorPlate", M, "ACTUATORS", "worn", (.405, PY + .0115, .645), (.060, .003, .060), bevel=.0006); tube("Release_KnobShaft", M, "ACTUATORS", "steel", (.405, PY + .012, .645), (.405, PY - .006, .645), .006, 10)
    lathe("Release_KnobHub", M, "ACTUATORS", "plastic", (.405, PY - .004, .645), (.405, PY - .016, .645), [(0, .011), (.7, .011), (1, .008)], 16)
    for i in range(5):
        a = i * math.tau / 5 + .3; c = V((.405 + .015 * math.cos(a), PY - .010, .645 + .015 * math.sin(a))); lathe(f"Release_KnobLobe_{i}", M, "ACTUATORS", "plastic", c + V((0, .006, 0)), c - V((0, .006, 0)), [(0, .0075), (.8, .0075), (1, .005)], 10)
    R = Matrix.Rotation(-.5, 3, "Y"); box("Tether_BuckleFrame", M, "TETHER", "steel", (.265, PY + .030, .655), (.062, .004, .050), R, .001)
    for k in (-.018, .018): box(f"Tether_BuckleBar_{k}", M, "TETHER", "zinc", V((.265, PY + .026, .655)) + R @ V((k, 0, 0)), (.006, .006, .048), R, .001)
    # black cylindrical unit on the other side; its purpose is not documented, so it is shape only
    lathe("Unit_Cylinder", M, "ACTUATORS", "plastic", (-.39, PY + .060, .600), (-.39, PY + .012, .585), [(0, .021), (.5, .021), (.52, .027), (.72, .027), (.74, .019), (1, .017)], 20)
    lathe("Unit_CylinderStem", M, "ACTUATORS", "rubber", (-.39, PY + .014, .586), (-.39, PY - .004, .580), [(0, .012), (1, .009)], 14)
    # actuator of the latch: motor, gearbox, rod, clevis, bracket and cable
    y, z = PY + .055, .368
    lathe("Actuator_Body", M, "ACTUATORS", "plastic", (-.02, y, z), (.155, y, z), [(0, .020), (.04, .024), (.96, .024), (1, .021)], 22); lathe("Actuator_Gearbox", M, "ACTUATORS", "plastic", (.155, y, z), (.215, y, z), [(0, .030), (.1, .032), (.9, .032), (1, .028)], 22)
    tube("Actuator_Rod", M, "ACTUATORS", "steel", (-.14, y, z), (-.018, y, z), .0085, 14); box("Actuator_Clevis", M, "ACTUATORS", "zinc", (-.15, y, z), (.030, .022, .024)); tube("Actuator_ClevisPin", M, "ACTUATORS", "steel", (-.153, y - .018, z), (-.153, y + .018, z), .005, 10)
    box("Actuator_Bracket", M, "ACTUATORS", "black", (.06, y + .008, z + .032), (.045, .050, .020)); ring("Actuator_Clamp", M, "ACTUATORS", (.06, y, z), (1, 0, 0), .0255, .003)
    sweep("Actuator_Cable", M, "DETAILS", "rubber", [V((.213, y, z)).lerp(V((.44, PY + .11, .56)), k / 12) + V((0, .03 * math.sin(k / 12 * math.pi), -.045 * math.sin(k / 12 * math.pi))) for k in range(13)], .005, 8)
    lathe("Latch_Lever", M, "ACTUATORS", "zinc", (-.20, y, z), (-.153, y, z), [(0, .006), (1, .006)], 10)
    for sd, sx in (("R", -1), ("L", 1)): sweep(f"Loom_{sd}", M, "DETAILS", "rubber", [(sx * .435, PY + .105, .56 + k * .02) for k in range(8)] + [(sx * .43, PY + .115 + k * .01, .715 + .004 * k) for k in range(5)], .0055, 8); [ring(f"Loom_Tie_{sd}{i}", M, "DETAILS", (sx * .435, PY + .105, z), (0, 0, 1), .0068, .0013, mat="plastic", up=(1, 0, 0)) for i, z in enumerate((.585, .645))]


TUBES = ((.13, 1.205, .021), (.118, .80, .021), (.095, .53, .019))


def build_pins():
    """Safety pins with red flags: fitted while the unit is safe, pulled when it is armed."""
    for sd, sx in (("R", -1), ("L", 1)):
        M = "pins"; x = sx * .502; y, z = PY - .008, .655
        tube(f"SafetyPin_{sd}", M, "DETAILS", "zinc", (sx * .44, y, z), (x + sx * .022, y, z), .0055, 10); lathe(f"SafetyPin_Collar_{sd}", M, "DETAILS", "zinc", (x, y, z), (x + sx * .006, y, z), [(0, .010), (1, .010)], 12)
        ring(f"SafetyPin_Ring_{sd}", M, "DETAILS", (x + sx * .024, y, z - .013), (0, 1, 0), .015, .0018)
        pts = [(x + sx * .024, y, z - .028), (x + sx * .030, y - .006, z - .065), (x + sx * .026, y + .004, z - .115), (x + sx * .032, y - .004, z - .165)]
        strap(f"SafetyPin_Flag_{sd}", M, "DETAILS", "red", pts, [(0, 1, 0), (.15, 1, 0), (-.1, 1, 0), (.1, 1, 0)], .030, .0018, sub=3)
        sweep(f"SafetyPin_Lanyard_{sd}", M, "DETAILS", "rubber", [V((sx * .44, y, z)).lerp(V((sx * .40, PY - .03, .69)), k / 8) - V((0, .01, .022)) * math.sin(k / 8 * math.pi) for k in range(9)], .0012, 5)


# ---- arms ----------------------------------------------------------------------------------------
def channel(name, mesh, coll, a, b, sx, w, d, t=T, round_end=False, holes=()):
    """Folded U-channel from a to b: web in front, open towards the truck. a, b = centre of the web."""
    a, b = V(a), V(b); ax = (b - a).normalized(); x = (V((1, 0, 0)) - ax * ax.x).normalized(); y = ax.cross(x).normalized()
    if y.y < 0: y = -y
    o = [(-w / 2, 0), (w / 2, 0), (w / 2, d), (w / 2 - t, d), (w / 2 - t, t), (-w / 2 + t, t), (-w / 2 + t, d), (-w / 2, d)]
    return solid(name, mesh, coll, "black", [(a + b) / 2 + x * p + y * q for p, q in o], ax, (b - a).length, bevel=.0016, origin=a)


def arm_pt(s, sx, dy=0.0): return V((sx * G.half_width(s), PY - G.front_offset(s) + dy, PZ + s))


def build_arms():
    M, MS = "arms", "arm_slide"; fo = G.front_offset
    for sd, sx in (("R", -1), ("L", 1)):
        a, b = arm_pt(-.03, sx, .008), arm_pt(G.S_ELBOW + .035, sx, .004); ax = (b - a).normalized(); cut = (G.S_MOUTH + .012 + .03) / (G.S_ELBOW + .065)
        channel(f"Arm_LowerChannel_{sd}", M, "ARMS", a, a.lerp(b, cut), sx, .070, .066)
        channel(f"Arm_ElbowChannel_{sd}", MS, "ARMS", a.lerp(b, cut + .006), b, sx, .070, .066)
        front = lambda s, dx=0, off=0: a.lerp(b, (s + .03) / (G.S_ELBOW + .065)) + V((dx, -.001 - off, 0))
        # screwed cover strip on the front face and the cover plate over the elbow
        for nm, s0, s1, w in ((f"Arm_CoverStrip_{sd}", .03, .36, .040), (f"Arm_ElbowCover_{sd}", G.S_ELBOW - .085, G.S_ELBOW + .025, .074)):
            p, q = front(s0), front(s1); x = V((1, 0, 0))
            solid(nm, MS if "Elbow" in nm else M, "ARMS", "black", [p - x * w / 2, p + x * w / 2, q + x * w / 2, q - x * w / 2], (q - p).cross(x), .004, bevel=.001)
        for i, s in enumerate((.055, .335, G.S_ELBOW - .075, G.S_ELBOW)): bolt(f"Screw_ArmCover_{sd}{i}", MS if s > G.S_MOUTH else M, front(s, 0, .003), (0, -1, -.05), .0055, washer=False, head="round")
        # pivot ear doubled with a reinforcement plate
        lathe(f"Arm_PivotEar_{sd}", M, "PIVOTS", "black", (sx * .418, PY, PZ), (sx * .447, PY, PZ), [(0, .036), (1, .036)], 26, bevel=.0012)
        e = N["uga2l"] if sx > 0 else N["uga2r"]
        # elbow pin, parallel to the arm's short side: the tip turns about it
        lathe(f"Elbow_Pin_{sd}", MS, "PIVOTS", "zinc", e + V((0, .004, 0)), e + V((0, .070, 0)), [(0, .010), (1, .010)], 16); bolt(f"Elbow_PinHead_{sd}", MS, e + V((0, -.004, 0)), (0, -1, 0), .012); bolt(f"Elbow_LockNut_{sd}", MS, e + V((0, .068, 0)), (0, 1, 0), .011, stud=.008)
        tube(f"Elbow_Bushing_{sd}", MS, "PIVOTS", "plastic", e + V((0, .010, 0)), e + V((0, .060, 0)), .0145, 16)
        box(f"Elbow_StopBlock_{sd}", MS, "PIVOTS", "black", e + V((-sx * .018, .035, -.050)), (.016, .030, .022)); box(f"Elbow_StopPad_{sd}", MS, "PIVOTS", "rubber", e + V((-sx * .018, .035, -.037)), (.014, .026, .005))
        for i, s in enumerate((G.S_ELBOW - .17, G.S_ELBOW - .12)): bolt(f"Bolt_ArmInner_{sd}{i}", M, arm_pt(s, sx, .038) - V((sx * .037, 0, 0)), (-sx, 0, 0), .007)
        # upper strut lug
        u = N["uga6l"] if sx > 0 else N["uga6r"]
        solid(f"Strut_UpperLug_{sd}", M, "ACTUATORS", "black", [(sx * .451, u.y + y, u.z + z) for y, z in ((-.012, -.022), (.020, -.014), (.020, .014), (-.012, .024))], (1, 0, 0), .006)
        weld(f"Weld_Tray_{sd}", M, (sx * .452, PY - fo(.12) + .012, PZ + .05), (sx * .462, PY - fo(.25) + .012, PZ + .29))
    z = G.S_ELBOW - .035; y = PY - fo(z) + .045; hx = G.half_width(z) - .03
    tube("Arm_ElbowCrossTube", MS, "ARMS", "black", (-hx, y, PZ + z), (hx, y, PZ + z), .016, 20); lathe("Arm_CrossTubeSleeve", MS, "ARMS", "black", (-.05, y, PZ + z), (.16, y, PZ + z), [(0, .018), (.02, .0205), (.98, .0205), (1, .018)], 20)
    for i, x in enumerate((-.02, .05, .12)): bolt(f"Screw_Sleeve_{i}", MS, (x, y - .019, PZ + z), (0, -1, 0), .0045, washer=False, head="round")
    for sx in (-1, 1): ring(f"Weld_CrossTube_{sx}", MS, "DETAILS", (sx * hx, y, PZ + z), (1, 0, 0), .018, .003, mat="black")
    # telescopic guides in front of the arm channels, and the hydraulic cylinder in the middle. Not from a photo: added for the game
    u = V(G.slide_dir()); g = lambda s, x, off: V((x, PY - fo(0) - off, PZ)) + u * s
    for sd, sx in (("R", -1), ("L", 1)):
        x = sx * G.GUIDE_X
        def rod(name, mesh, mat, s0, s1, w): m = (s0 + s1) / 2; c = g(m, x, .030); y = u.cross(V((1, 0, 0))); return solid(name, mesh, "ACTUATORS", mat, [c + V((1, 0, 0)) * i * w / 2 + y * j * w / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], u, s1 - s0, bevel=.0015)
        rod(f"Guide_OuterTube_{sd}", M, "black", .060, G.S_MOUTH, .038); rod(f"Guide_MouthCollar_{sd}", M, "worn", G.S_MOUTH - .022, G.S_MOUTH + .004, .046)
        rod(f"Guide_InnerTube_{sd}", MS, "steel", G.S_TAIL, G.S_ELBOW + .012, .029); rod(f"Guide_EndBlock_{sd}", MS, "black", G.S_MOUTH + .030, G.S_ELBOW + .020, .040)
        for i, s in enumerate((.10, .30, .50)): box(f"Guide_Saddle_{sd}{i}", M, "ARMS", "black", g(s, sx * (G.half_width(s) + G.GUIDE_X) / 2, .012), (.060, .024, .028))
        for i, s in enumerate((.50, .525)): bolt(f"Bolt_GuideSaddle_{sd}{i}", M, g(s, x, .0495), (0, -1, 0), .0055)
    c0, c1 = .085, .545; A, B = g(c0, 0, .040), g(c1, 0, .040)
    lathe("Cylinder_Barrel", M, "ACTUATORS", "black", A, B, [(0, .019), (.02, .0225), (.95, .0225), (.955, .026), (1, .026)], 26); lathe("Cylinder_Gland", M, "ACTUATORS", "zinc", B, B + u * .012, [(0, .019), (.7, .019), (1, .015)], 22)
    lathe("Cylinder_Rod", MS, "ACTUATORS", "steel", g(G.S_TAIL + .03, 0, .040), g(.652, 0, .040), [(0, .0115), (1, .0115)], 20)
    for i in range(4):            # tie rods of the cylinder with their nuts
        q = [(-1, -1), (1, -1), (1, 1), (-1, 1)][i]; o = lambda s: g(s, q[0] * .0195, .040 + q[1] * .0195)
        tube(f"Cylinder_TieRod_{i}", M, "ACTUATORS", "zinc", o(c0 + .004), o(c1 - .002), .0028, 8); bolt(f"Cylinder_TieRodNut_{i}", M, o(c1 + .001), u, .0052, washer=False, stud=.004)
    for i, s in enumerate((c0 + .006, c1 - .010)): box(f"Cylinder_Head_{i}", M, "ACTUATORS", "black", g(s, 0, .040), (.052, .052, .016), Matrix((V((1, 0, 0)), u.cross(V((1, 0, 0))), u)).transposed(), .002)
    box("Cylinder_RearLug", M, "ACTUATORS", "black", g(c0 - .012, 0, .026), (.030, .040, .026)); tube("Cylinder_RearPin", M, "ACTUATORS", "zinc", g(c0 - .010, -.026, .040), g(c0 - .010, .026, .040), .006, 12)
    box("Cylinder_RodEye", MS, "ACTUATORS", "zinc", g(.655, 0, .040), (.026, .028, .030)); box("Cylinder_RodLug", MS, "ACTUATORS", "black", g(.655, 0, .012), (.040, .050, .030))
    for i, s in enumerate((c0 + .035, c1 - .045)):   # hose ports and the two hoses, led to the pivot line
        lathe(f"Cylinder_Port_{i}", M, "FASTENERS", "zinc", g(s, .020, .040), g(s, .036, .040), [(0, .008), (1, .008)], 6)
        lathe(f"Cylinder_HoseFitting_{i}", M, "FASTENERS", "zinc", g(s, .035, .040), g(s, .045, .040), [(0, .0092), (.85, .0092), (1, .0075)], 6)
        lathe(f"Cylinder_HoseCrimp_{i}", M, "FASTENERS", "steel", g(s - .024, .0605 + .016 * i, .0362), g(s - .048, .0603 + .016 * i, .030), [(0, .0070), (.1, .0080), (.3, .0080), (.36, .0072), (.42, .0080), (.64, .0080), (.7, .0072), (.76, .0080), (.9, .0080), (1, .0068)], 12)
        sweep(f"Cylinder_Hose_{i}", M, "DETAILS", "rubber", [g(s, .036, .040), g(s - .004, .052, .040), g(s - .025, .060 + .016 * i, .036)] + [g(s - .025 - (s - .070) * k / 6, .060 + .016 * i, .030) for k in range(1, 7)] + [g(.020, .070 + .016 * i, .016), g(-.005, .080 + .016 * i, -.02)], .0058, 8)
    for i, s in enumerate((.20, .42)): box(f"Cylinder_HoseClip_{i}", M, "DETAILS", "zinc", g(s, .068, .030), (.040, .016, .010), bevel=.0008)
    # front plate: closes the net bay when up, carries the net as a tray when down
    s0, s1 = .045, .300; p = lambda s, d: (0, PY - fo(s) - .006 + d, PZ + s)
    solid("Tray_FrontPlate", M, "NET_STORAGE", "black", [p(s0, 0), p(s1, 0), p(s1, .030), p(s1 - .005, .030), p(s1 - .005, .005), p(s0 + .005, .005), p(s0 + .005, .068), p(s0, .068)], (1, 0, 0), .865,)
    for i, (x, s) in enumerate(((-.10, .085), (.10, .085), (-.10, .262), (.10, .262))): lathe(f"Tray_PlateHole_{i}", M, "DETAILS", "rubber", V(p(s, 0)) + V((x, .0005, 0)), V(p(s, 0)) + V((x, -.0006, 0)), [(0, .006), (1, .006)], 14)
    for sx in (-1, 1): weld(f"Weld_TrayLip_{sx}", M, V(p(s1, .002)) + V((sx * .43, 0, 0)), V(p(s1, .002)) + V((sx * .30, 0, 0)))
    # latch: trapezoid bracket in the middle, hook, torsion spring on the cross rod
    y0 = PY - fo(.04) - .004
    solid("Latch_Bracket", M, "ACTUATORS", "black", [(-.058, y0, PZ + .050), (.058, y0, PZ + .050), (.038, y0, PZ - .045), (-.038, y0, PZ - .045)], (0, 1, 0), .008, [((0, y0, PZ + .03), .006)])
    sweep("Latch_Hook", M, "ACTUATORS", "zinc", [(0, y0 + .02, PZ - .035), (0, y0 + .012, PZ - .060), (0, y0 - .004, PZ - .068), (0, y0 - .016, PZ - .056), (0, y0 - .012, PZ - .042)], .005, 8)
    tube("Pivot_CrossRod", M, "PIVOTS", "black", (-.42, PY, PZ), (.42, PY, PZ), .0115, 16)
    for sx in (-1, 1): lathe(f"Pivot_RodSleeve_{sx}", M, "PIVOTS", "black", (sx * .07, PY, PZ), (sx * .30, PY, PZ), [(0, .015), (1, .015)], 18)
    sweep("Latch_TorsionSpring", M, "ACTUATORS", "steel", [(-.045 + .09 * k / 60, PY + .0155 * math.cos(k * math.tau / 10), PZ + .0155 * math.sin(k * math.tau / 10)) for k in range(61)], .0016, 5)


def build_tips():
    for sd, sx, lo in (("R", -1, "r"), ("L", 1, "l")):
        M = "tip_" + lo; a, b = arm_pt(G.S_ELBOW - .075, sx, .010), arm_pt(G.S_TIP, sx, .006); a.x = sx * (G.ELBOW_X - .004); ax = (b - a).normalized()
        channel(f"Tip_Channel_{sd}", M, "ARMS", a, b, sx, .056, .056)
        x = V((1, 0, 0)); x = (x - ax * ax.x).normalized(); y = ax.cross(x); y = y if y.y > 0 else -y
        # rounded nose closing the channel, eye plate for the net cable
        for k in (-1, 1): solid(f"Tip_Nose_{sd}{k}", M, "ARMS", "black", [b + x * k * .025 + y * (.028 + .028 * math.cos(t)) + ax * .028 * math.sin(t) for t in [i * math.pi / 10 for i in range(11)]], x, T, bevel=.0008)
        bolt(f"Tip_RubberBolt_{sd}", M, b + y * .028 - ax * .012 + x * sx * .028, x * sx, .010, "rubber"); tube(f"Tip_EyePin_{sd}", M, "PIVOTS", "zinc", b + y * .028 - ax * .012 - x * .030, b + y * .028 - ax * .012 + x * .030, .0055, 12)
        bolt(f"Tip_RubberBoltInner_{sd}", M, b + y * .028 - ax * .012 - x * sx * .028, -x * sx, .010, "rubber")
        ring(f"Tip_CableEye_{sd}", M, "ARMS", b + y * .028 - ax * .012 - x * sx * .012, x, .011, .003)
        for i, f in enumerate((.35, .62)): bolt(f"Bolt_Tip_{sd}{i}", M, a.lerp(b, f) + x * sx * .028 + y * .03, x * sx, .006)
        # diagonal link bar across the elbow
        p, q = a.lerp(b, .36) + y * .050 - x * sx * .020, a.lerp(b, .02) + y * .060 - x * sx * .050
        solid(f"Tip_LinkBar_{sd}", M, "ACTUATORS", "zinc", [p + y * .006, p - y * .006, q - y * .006, q + y * .006], (q - p).cross(y), .005); bolt(f"Tip_LinkBolt_{sd}", M, p, y, .006)


def build_struts():
    for lo in "rl":
        a, b = N["ugf6" + lo], N["uga6" + lo]; s, r = N["ugsb" + lo], N["ugsr" + lo]; d = (b - a).normalized(); sx = -1 if lo == "r" else 1; M = "strut_barrel_" + lo
        lathe(f"Strut_Barrel_{lo.upper()}", M, "ACTUATORS", "plastic", a + d * .020, s, [(0, .0085), (.06, .0115), (.94, .0115), (1, .0085)], 18); tube(f"Strut_BarrelSeal_{lo.upper()}", M, "ACTUATORS", "zinc", s - d * .006, s + d * .002, .0098, 16)
        lathe(f"Strut_LowerEye_{lo.upper()}", M, "ACTUATORS", "zinc", a - V((.008, 0, 0)), a + V((.008, 0, 0)), [(0, .010), (1, .010)], 16); tube(f"Strut_LowerStud_{lo.upper()}", M, "ACTUATORS", "zinc", a + d * .008, a + d * .022, .005, 10)
        bolt(f"Strut_LowerBolt_{lo.upper()}", M, a - V((sx * .008, 0, 0)), (-sx, 0, 0), .007); M = "strut_rod_" + lo
        tube(f"Strut_Rod_{lo.upper()}", M, "ACTUATORS", "steel", r, b - d * .012, .0045, 14); lathe(f"Strut_UpperEye_{lo.upper()}", M, "ACTUATORS", "zinc", b - V((.008, 0, 0)), b + V((.008, 0, 0)), [(0, .010), (1, .010)], 16); tube(f"Strut_UpperStud_{lo.upper()}", M, "ACTUATORS", "zinc", b - d * .026, b - d * .008, .0062, 10)
        bolt(f"Strut_UpperBolt_{lo.upper()}", M, b - V((sx * .008, 0, 0)), (-sx, 0, 0), .007)



def build(): build_frame(); build_pins(); build_arms(); build_tips(); build_struts()

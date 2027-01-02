"""One description of the device, shared by the JBeam generator and the Blender script.

Axes are BeamNG vehicle space: -Y forward, +Z up, "r" = -X. Metres, kilograms, newtons.
Where a number comes from: docs/REAL_WORLD_RESEARCH.md. Tuning values: docs/PHYSICS.md.
"""
import math

PREFIX = "usgrappler_tib688"

# ---- vehicle adapters -------------------------------------------------------------------------
# Everything that depends on the host vehicle: the slot, where the unit sits (dy forward/back, dz so that its pivots stay 32 cm over the
# road) and four pairs of chassis nodes to bolt to: lower front, upper front, lower rear, upper rear ("?" is the side, r or l).
# dy and dz were measured with tools/host_survey.py and corrected in the game (tools/devtest/host_tests.py). "config" is the police configuration
# our own one starts from, "off" are slots that would be in the way (push bars). Both cars are mods of other authors and are needed as well.
# Adapters for the D-Series, the Roamer, ten more stock vehicles and three more mods: branch v2.3-17-vehicles.
FRAME_RAILS, UNIBODY = ("f1?", "f11?", "f2?", "f12?"), ("f11??", "f13??", "f10??", "f12??")
CLEARANCE = 0.13                      # m under the lowered arms, TUNED. From 0.19 on the tips hit low bumpers instead of going under them


def _host(rail, config, title, text, dy, dz, off=(), slot=None, clearance=CLEARANCE, **more):
    return dict(rail=rail, config=config, title=title, text=text, dy=dy, dz=dz, off=off, slot=slot, clearance=clearance, **more)


# How the unit is fixed, in the vehicle's own coordinates (measured on its nodes): "bar" = height and rear end of the two main bars that run back
# under the nose to the rails, "clamps" where they are clamped; "skid" = points (y, z) of the two lower tubes, "skid_x" their distance from the middle;
# "brace" = end of the two upper supports under the hood and "skin" the y at which they pass through the grille; "body" the nodes they are bolted to.
HOSTS = {
    "ARtahoe21": _host(FRAME_RAILS, "sheriff", "Sheriff Tire Net (A)", "Sheriff SUV", -0.135, -0.098, ("ARtahoe21_bumperbar_accessory_F",),
        bar=(.375, -1.72), clamps=(-2.05, -1.79), rail_z=.60, skid=((-2.30, .300), (-1.66, .330)), skid_x=.25, brace=(.40, -2.08, 1.02), skin=-2.285, body=("s1?", "s2?")),
    "ARexplorer18": _host(UNIBODY, "belascosheriff", "Sheriff Tire Net (A)", "Sheriff SUV", -0.101, -0.122, ("ARexplorer18_pushbar",),
        bar=(.385, -1.84), clamps=(-1.96, -1.87), rail_z=.56, skid=((-2.37, .165), (-2.08, .165), (-1.90, .245)), skid_x=.30, brace=(.40, -1.95, .83), skin=-2.175, body=("f15?", "f13??")),
}
for _m, _h in HOSTS.items(): _h["slot"] = _h["slot"] or _m + "_mod"       # every vehicle has an "Additional Modification" slot
# mounting nodes of the unit -> which of the four rail nodes of the same side they are bolted to
RAIL = {("ugf1", "ugf2", "ugpv", "ugf4"): (0, 1), ("ugf1", "ugf2"): (2,), ("ugf3",): (3, 1), ("ugf5",): (3,)}

MASTER = "ARtahoe21"        # its input actions and keys are the ones to edit, the other hosts get copies


def folder(model):
    """Where the files of a host vehicle live in the repository."""
    return "vehicles/" + model


# ---- frame and arms ----------------------------------------------------------------------------
PY, PZ, PX = -2.42, 0.38, 0.46        # pivot line and half pivot width
S_ELBOW, S_TIP = 0.68, 1.15           # distances along the arm, scaled from photos (+-10 %)
ELBOW_X = 0.545
TIP_X_STOWED, TIP_X_OPEN = 0.605, 0.80   # open: scaled from the photos with the reported 52 in rung
BEND = 0.12
DROP_DEG = 96.0                       # nominal, fitted to the ride height in game
# Telescopic arms with a hydraulic cylinder. Not found on any published unit: added as a game feature.
STROKE = 0.40
# Hydraulic rams on the outside, one on each side, from the side plate to the lower arm: they carry the lowered arms. Added for the game as well.
RAM_X = 0.565
RAM_TOP, RAM_ARM = (0.17, 0.60), (-0.035, 0.22)      # (y, z) from the pivot: lug on the side plate, lug on the upright arm
RAM_BARREL, RAM_ROD = 0.37, 0.10                     # where the nodes sit that lead barrel and rod, seen from their own ends
RAIL_X = 0.517                        # rods on the sliding part that the net is strapped to
S_MOUTH, S_TAIL = 0.56, 0.10          # end of the fixed arm, inner end of the sliding tube
GUIDE_X = 0.502                       # guide tubes are parallel, the arm channels spread


def front_offset(s):
    """Front face of the arm ahead of the pivot line, stowed."""
    if s <= S_ELBOW:
        return 0.06 + (BEND - 0.06) * s / S_ELBOW
    return BEND + (0.05 - BEND) * min(1.0, (s - S_ELBOW) / (S_TIP - S_ELBOW))


def half_width(s):
    if s <= S_ELBOW:
        return PX + (ELBOW_X - PX) * s / S_ELBOW
    return ELBOW_X + (TIP_X_STOWED - ELBOW_X) * (s - S_ELBOW) / (S_TIP - S_ELBOW)


def slide_dir():
    """Unit vector along which the sliding part moves, arms stowed: parallel to the front face of the lower arm."""
    y, z = -(BEND - 0.06) / S_ELBOW, 1.0; d = math.hypot(y, z)
    return (0.0, y / d, z / d)


# ---- net ---------------------------------------------------------------------------------------
HOOK_AT = (.050, .028)                # eye of the snap hook, seen from the net corner
ROWS, COLS = 6, 13                    # six rungs (reported); 13 nodes each, so that the straps bend round bodywork edges
END, MID = COLS - 1, COLS // 2
RUNG = 1.32                           # m, reported 52 in
CELL_X = RUNG / (COLS - 1)            # 0.11
PITCH = 0.18                          # rung spacing, photo estimate
TAIL = 0.74                           # rear loops, each side. Shorter ones cannot reach both corners of a 1.32 m rung that lies straight
PACK_Y, PACK_S, PACK_PITCH = -.036, .068, .043   # folded rungs on the tray
HOOK = 0.11                           # steel cable between arm tip and net corner, photo estimate


# The JBeam holds the net spread flat, in its true size, because the game ties every mesh to the nodes as they stand there: a strap
# modelled folded would be stretched and twisted as soon as it is pulled out. The controller folds it into the tray at the start.
# net_packed and net_open are the two places it is guided to, both given in the frame of the upright arms.
NET_Y, NET_LOW = PY - .03, .50        # plane of the flat net and height of its rear rung, inside the outline of the truck


def net_node(r, c):
    """Flat and undistorted, as it is modelled."""
    return ((c - MID) * cell(r), NET_Y, NET_LOW + PITCH * r)


LEAD_S = 1.09                         # where the front rung lies along the lowered arms


def rung_s(r): return LEAD_S - PITCH * (ROWS - 1 - r)


def rung_end(r):
    """(x, y from the pivot line) where the end of a rung is held once the arms are down: the three rear ones on the rods of the sliding part,
    the next two on the tip channels, the front one by the cables of the tips."""
    s = rung_s(r)
    if r < 3: return RAIL_X, -front_offset(s) + .091
    if r < 5: return min(RUNG / 2, ELBOW_X + (TIP_X_OPEN - ELBOW_X) * (s - S_ELBOW) / .40), -front_offset(s) + .069
    return RUNG / 2 - .001, -.022


def cell(r):
    """Length of strap between two nodes of a rung. The rear rungs are shorter: cut to the distance of the rods they are strapped to."""
    return min(CELL_X, rung_end(r)[0] / MID * 1.006)


def net_open(r, c):
    """Spread between the lowered arms with both ends of every rung on its holder, slight sag in the middle."""
    u = (c - MID) / MID; x, y = rung_end(r)
    return (u * x, PY + y - .012 * (1 - u * u), PZ + rung_s(r))


def net_packed(r, c):
    """Packed behind the front plate: the rungs side by side on the tray, their ends folded in."""
    return (math.copysign((0, .11, .22, .285, .32, .345, .365)[abs(c - MID)] * cell(r) / CELL_X, c - MID), PY + PACK_Y, PZ + PACK_S + PACK_PITCH * r)


# ---- tether ------------------------------------------------------------------------------------
SEGS = 26                             # two per fold of the packed strap
STORED = 4.55                         # m, reported "15 or fewer" ft
EXTENDED = 9.1                        # m, reported 30 ft (range 30 to 40)
SEG = STORED / SEGS                   # 0.175
RAIL_Y = (PY + .032, PY + .084)       # the two edges of the strap, lying flat
PACK_TOP, PACK_STEP = 0.672, 0.0068   # top layer, height of one layer
TX0 = 0.35                            # release unit


def tether_node(i, k):
    fold = lambda j: TX0 if j == 0 else (TX0 - 2 * SEG if j % 2 else TX0 - 4 * SEG)
    return ((fold(i // 2) + fold((i + 1) // 2)) / 2, RAIL_Y[k], PACK_TOP - PACK_STEP * i / 2)


YOKE = (TX0 - 2 * SEG, (RAIL_Y[0] + RAIL_Y[1]) / 2, PACK_TOP - PACK_STEP * SEGS / 2)      # free end of the folded tether, where the rear loops start


def lerp(a, b, f): return tuple(p + (q - p) * f for p, q in zip(a, b))


def rot(p, deg, pivot=(PY, PZ)):
    """Turn a point of the arm frame forward about the pivot line."""
    a = math.radians(deg); y, z = p[1] - pivot[0], p[2] - pivot[1]
    return (p[0], pivot[0] + y * math.cos(a) - z * math.sin(a), pivot[1] + y * math.sin(a) + z * math.cos(a))


def tip_open(sx=1):
    """Front tip node with the channel swung out about the elbow pin, arms still upright."""
    a = (ELBOW_X, PY - front_offset(S_ELBOW), PZ + S_ELBOW)
    dx, dz = TIP_X_STOWED - a[0], S_TIP - S_ELBOW
    ln = math.hypot(dx, dz); x = TIP_X_OPEN - a[0]
    return (sx * TIP_X_OPEN, PY - front_offset(S_TIP), a[2] + math.sqrt(ln * ln - x * x))


def nodes():
    frame, arms, tips, struts, net, tether, tail = {}, {}, {}, {}, {}, {}, {}
    for sd, sx in (("r", -1), ("l", 1)):
        frame["ugf1" + sd] = (sx * PX, PY + .10, .44)
        frame["ugf2" + sd] = (sx * PX, PY + .14, .76)
        frame["ugf3" + sd] = (sx * PX, PY + .20, 1.20)
        frame["ugf4" + sd] = (sx * PX, PY + .04, .80)
        frame["ugf5" + sd] = (sx * PX, PY + .05, 1.19)
        frame["ugf6" + sd] = (sx * .435, PY + .06, .43)        # lower strut lug
        frame["ugpv" + sd] = (sx * PX, PY, PZ)
        frame["ugf7" + sd] = (sx * RAM_X, PY + RAM_TOP[0], PZ + RAM_TOP[1])      # upper lug of the ram
        fo = front_offset
        arms["uga1" + sd] = (sx * half_width(.12), PY - fo(.12), PZ + .12)
        arms["uga2" + sd] = (sx * ELBOW_X, PY - fo(S_ELBOW), PZ + S_ELBOW)
        arms["uga3" + sd] = (sx * ELBOW_X, PY - fo(S_ELBOW) + .07, PZ + S_ELBOW)
        arms["uga6" + sd] = (sx * .435, PY - .075, PZ + .30)    # upper strut lug
        arms["uga7" + sd] = (sx * .44, PY + .005, PZ + .10)     # rear lip of the tray
        arms["uga8" + sd] = (sx * GUIDE_X, PY - fo(S_MOUTH), PZ + S_MOUTH)            # end of the fixed arm, front
        arms["uga0" + sd] = (sx * .52, PY - fo(S_MOUTH) + .07, PZ + S_MOUTH)         # and back
        arms["uga9" + sd] = (sx * GUIDE_X, PY - fo(S_TAIL) - .02, PZ + S_TAIL)       # inner end of the sliding tube
        tips["uga4" + sd] = (sx * TIP_X_STOWED, PY - fo(S_TIP), PZ + S_TIP)
        tips["uga5" + sd] = (sx * TIP_X_STOWED, PY - fo(S_TIP) + .07, PZ + S_TIP)
        arms["ugam" + sd] = (sx * RAM_X, PY + RAM_ARM[0], PZ + RAM_ARM[1])       # its lug on the arm
        a, b = frame["ugf7" + sd], arms["ugam" + sd]; d = math.dist(a, b)
        struts["ugrb" + sd] = tuple(p + (q - p) * RAM_BARREL / d for p, q in zip(a, b))
        struts["ugrr" + sd] = tuple(q + (p - q) * RAM_ROD / d for p, q in zip(a, b))
        a, b = frame["ugf6" + sd], arms["uga6" + sd]
        d = math.dist(a, b)
        struts["ugsb" + sd] = tuple(p + (q - p) * .17 / d for p, q in zip(a, b))
        struts["ugsr" + sd] = tuple(q + (p - q) * .16 / d for p, q in zip(a, b))
    frame["ugf1"] = (0, PY + .10, .44)
    frame["ugf5"] = (0, PY + .05, 1.19)
    arms["uga1"] = (0, PY - front_offset(.12), PZ + .12)
    arms["uga2"] = (0, PY - front_offset(S_ELBOW), PZ + S_ELBOW)
    for r in range(ROWS):
        for c in range(COLS):
            net[f"ugn{r}_{c}"] = net_node(r, c)
    for i in range(SEGS + 1):
        for k in (0, 1):
            tether[f"ugt{i}_{k}"] = tether_node(i, k)
    for e, sx in ((0, -1), (END, 1)):                          # two rear loops from the end of the tether to the corners of rung 0
        for q, f in (("", 1 / 3), ("b", 2 / 3)): tail[f"ugy{e}{q}"] = lerp(YOKE, net[f"ugn0_{e}"], f)
    for lo, e, sx in (("r", 0, -1), ("l", END, 1)):              # snap hook at the free end of the pull-out cable
        x, y, z = net[f"ugn{ROWS-1}_{e}"]
        tail["ugc" + lo] = (x + sx * HOOK_AT[0], y, z + HOOK_AT[1])
    return dict(frame=frame, arms=arms, tips=tips, struts=struts, net=net, tether=tether, tail=tail)


def webbing():
    """Every strap node of the net: (packed, spread) position in the frame of the upright arms."""
    w = {f"ugn{r}_{c}": (net_packed(r, c), net_open(r, c)) for r in range(ROWS) for c in range(COLS)}
    for e, sx in ((0, -1), (END, 1)):
        corner = rot(net_open(0, e), DROP_DEG)
        for q, f in (("", 1 / 3), ("b", 2 / 3)): w[f"ugy{e}{q}"] = (lerp(YOKE, net_packed(0, e), f), rot(lerp(YOKE, corner, f), -DROP_DEG))
    for lo, e, sx in (("r", 0, -1), ("l", END, 1)):
        (a, b, c), (x, y, z) = w[f"ugn{ROWS-1}_{e}"]
        w["ugc" + lo] = ((a, b + .004, c + .03), (x + sx * HOOK_AT[0], y, z + HOOK_AT[1]))
    return w


# Barrel and rod of a gas strut or ram: node -> (its own end, the other end, nodes that hold it in line). The controller works out their
# lengths from the angle of the arms, so barrel and rod always point at each other and cannot wobble.
RODS = {"ugsb": ("ugf6", "uga6", ("ugf1", "ugf4", "ugpv")), "ugsr": ("uga6", "ugf6", ("uga1", "uga8", "uga7")),
        "ugrb": ("ugf7", "ugam", ("ugf2", "ugf3", "ugpv")), "ugrr": ("ugam", "ugf7", ("uga1", "uga8", "uga7"))}
SLIDING = ("uga2", "uga2r", "uga2l", "uga3r", "uga3l", "uga9r", "uga9l")   # arm nodes that move out with the cylinder

def plates():
    """Collision surfaces. They follow real sheet metal only; the space between the arms stays open."""
    f, a, tip = [], [], {}
    for s, o in (("r", 1), ("l", -1)):
        for q in (("ugpv", "ugf4", "ugf1"), ("ugf4", "ugf2", "ugf1"), ("ugf4", "ugf5", "ugf2"), ("ugf5", "ugf3", "ugf2")): f.append(tuple(n + s for n in q)[::o])          # side plate
        for q in (("uga1", "uga0", "uga7"), ("uga1", "uga8", "uga0"), ("uga8", "uga2", "uga3"), ("uga8", "uga3", "uga0"), ("ugpv", "uga1", "uga7")): a.append(tuple(n + s for n in q)[::o])   # arm channel
        tip[s] = [tuple(n + s for n in q)[::o] for q in (("uga4", "uga2", "uga3"), ("uga4", "uga3", "uga5"))]
    f += [("ugf5r", "ugf5", "ugf2r"), ("ugf5", "ugf2l", "ugf2r"), ("ugf5", "ugf5l", "ugf2l"), ("ugf2r", "ugf2l", "ugf1"), ("ugf2r", "ugf1", "ugf1r"), ("ugf2l", "ugf1l", "ugf1"),   # grille, back of the net bay
          ("ugf5r", "ugf3r", "ugf5"), ("ugf5", "ugf3r", "ugf3l"), ("ugf5", "ugf3l", "ugf5l")]                                                                                      # top
    a += [("uga6r", "uga1r", "uga1"), ("uga6r", "uga1", "uga6l"), ("uga6l", "uga1", "uga1l")]                                                                                      # front plate, the tray
    return f, a, tip


NODE_WEIGHT = dict(frame=3.3, arms=1.25, tips=1.0, struts=.3, net=.06, tether=.08, tail=.09)
ANCHOR_WEIGHT = 0.4                   # each half of the release unit at the truck end of the tether: steel. Five stiff beams hold it, a strap node would shake loose

# ---- flexbodies: mesh -> node groups it follows --------------------------------------------------
# Every webbing node is its own group, so each piece of strap follows only the nodes it touches.


def flexbodies(model=None):
    f = [("mount_" + m, ["usgrappler_frame"]) for m in HOSTS if model in (None, m)] + [("frame", ["usgrappler_frame"]), ("arms", ["usgrappler_arms"]), ("arm_slide", ["usgrappler_slide"]), ("pins", ["usgrappler_frame"]), ("packties", ["usgrappler_frame"])]
    for sd, o in (("r", "l"), ("l", "r")):
        f.append(("tip_" + sd, ["usgrappler_tip_" + sd]))
        f.append(("strut_barrel_" + sd, ["ugf6" + sd, "ugsb" + sd, "ugf6" + o]))
        f.append(("strut_rod_" + sd, ["uga6" + sd, "ugsr" + sd, "uga6" + o]))
        f.append(("ram_barrel_" + sd, ["ugf7" + sd, "ugrb" + sd, "ugf7" + o]))
        f.append(("ram_rod_" + sd, ["ugam" + sd, "ugrr" + sd, "ugam" + o]))
        f.append(("cord_" + sd, ["usgrappler_tip_" + sd]))                                                  # cable hanging from the tip once the hook is open
        f.append(("net_cord_" + sd, ["uga4" + sd, "uga5" + sd, "ugc" + sd, f"ugn{ROWS-1}_{0 if sd == 'r' else END}", f"ugn{ROWS-1}_{1 if sd == 'r' else END - 1}", f"ugn{ROWS-2}_{0 if sd == 'r' else END}"]))     # the same cable from the tip to the net
    for r in range(ROWS): f.append((f"netpack{r}", ["usgrappler_arms"]))                                  # one folded layer in the tray, shown instead of the live rung
    for r in range(ROWS):
        q = r + 1 if r < ROWS - 1 else r - 1
        f.append((f"net_rung{r}", [f"ugn{a}_{c}" for a in (r, q) for c in range(2, COLS - 2)]))
        for e, i, j in ((0, 1, 2), (END, END - 1, END - 2)):
            f.append((f"net_end{r}_{e}", [f"ugn{a}_{c}" for a in (r, q) for c in (e, i, j)]))
            if r < ROWS - 1:
                f.append((f"net_side{r}_{e}", [f"ugn{a}_{c}" for a in (r, r + 1) for c in (e, i)]))
    for e, i in ((0, 1), (END, END - 1)):
        f.append((f"net_tail{e}", [f"ugt{SEGS}_0", f"ugt{SEGS}_1", f"ugy{e}", f"ugy{e}b", f"ugn0_{MID}", f"ugn1_{e}"]))
        f.append((f"net_loop{e}", [f"ugy{e}", f"ugy{e}b", f"ugn0_{e}", f"ugn0_{MID}", f"ugn1_{e}"]))
    for i in range(SEGS):
        f.append((f"tether{i}", [f"ugt{j}_{k}" for j in (i, i + 1) for k in (0, 1)]))
    return f

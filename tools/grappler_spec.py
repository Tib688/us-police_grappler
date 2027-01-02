"""One description of the device, shared by the JBeam generator and the Blender script.

Axes are BeamNG vehicle space: -Y forward, +Z up, "r" = -X. Metres, kilograms, newtons.
Where a number comes from: docs/REAL_WORLD_RESEARCH.md. Tuning values: docs/PHYSICS.md.
"""
import math

PREFIX = "usgrappler_tib688"

# ---- vehicle adapters -------------------------------------------------------------------------
# Everything that depends on the host vehicle: the slot, where the unit sits (dy forward/back, dz so that its pivots stay 32 cm over the
# road) and four pairs of chassis nodes to bolt to: lower front, upper front, lower rear, upper rear ("?" is the side, r or l).
# dy and dz were measured with tools/host_survey.py. "config" is the stock police configuration our own one starts from, "off" are slots
# that would be in the way (push bars). "addon" vehicles are other authors' mods: their adapters go into a zip of their own.
FRAME_RAILS, UNIBODY = ("f1?", "f11?", "f2?", "f12?"), ("f11??", "f13??", "f10??", "f12??")
PANTHER, HOPPER = ("f22??", "f25??", "f21??", "f24??"), ("f1??", "f11??", "f2??", "f12??")
CLEARANCE = 0.13


def _host(rail, config, title, text, dy, dz, off=(), slot=None, addon=False, **more):
    return dict(rail=rail, config=config, title=title, text=text, dy=dy, dz=dz, off=off, slot=slot, addon=addon, clearance=CLEARANCE, **more)


HOSTS = {
    "pickup": _host(FRAME_RAILS, None, "", "", 0.0, 0.0, slot="pickup_bumper_accessory_F"),
    "roamer": _host(FRAME_RAILS, None, "", "", -0.05, 0.0, slot="roamer_bumper_accessory_F"),
    "bastion": _host(UNIBODY, "police_v8_awd_A", "Police Tire Net (A)", "Police sedan", -0.218, -0.015, ("bastion_bumper_accessory_F",)),
    "fullsize": _host(PANTHER, "police", "Police Tire Net (A)", "Police sedan", -0.119, -0.036, ("fullsize_bumper_accessory_F",)),
    "wendover": _host(UNIBODY, "interceptor", "Interceptor Tire Net (A)", "Police interceptor", -0.188, -0.019, ("wendover_bullbar_F",)),
    "legran": _host(UNIBODY, "police", "Police Tire Net (A)", "Police sedan", -0.076, -0.054, ("legran_bullbar_F",)),
    "midsize": _host(UNIBODY, "police", "Police Tire Net (A)", "Police sedan", -0.056, -0.014, ("midsize_bullbar",)),
    "lansdale": _host(UNIBODY, "33_police_late_A", "Police Tire Net (A)", "Police wagon", -0.176, -0.096, ("lansdale_bullbar_F",)),
    "van": _host(FRAME_RAILS, "police", "Police Tire Net (A)", "Police van", 0.057, -0.077, ("van_bumper_accessory_F",)),
    "hopper": _host(HOPPER, "sheriff", "Sheriff Tire Net", "Sheriff off-roader", 0.483, 0.028, ("hopper_bumper_F_accessory",)),
    "etk800": _host(UNIBODY, "844_police_A", "844 Police Tire Net (A)", "Police sedan", -0.003, -0.004),
    "sunburst2": _host(UNIBODY, "police", "Police Tire Net", "Police sedan", 0.133, -0.059),
    "ARtahoe21": _host(FRAME_RAILS, "sheriff", "Sheriff Tire Net (A)", "Sheriff SUV", -0.135, -0.098, addon=True),
    "ARexplorer18": _host(UNIBODY, "belascosheriff", "Sheriff Tire Net (A)", "Sheriff SUV", -0.101, -0.122, ("ARexplorer18_pushbar",), addon=True),
    "ct5": _host(UNIBODY, "Police", "Police Tire Net (A)", "Police sedan", 0.004, 0.007, addon=True),
    "AR14charger": _host(UNIBODY, "bcpd", "Police Tire Net (A)", "Police sedan", -0.178, -0.066, addon=True),
    "crownvic": _host(PANTHER, "2009_P71_Police_Interceptor", "P71 Tire Net (A)", "Police interceptor", -0.218, -0.097, ("crownvic_bumperbar_accessory_F",), addon=True),
}
for _m, _h in HOSTS.items(): _h["slot"] = _h["slot"] or _m + "_mod"       # every vehicle has an "Additional Modification" slot
# mounting nodes of the unit -> which of the four rail nodes of the same side they are bolted to
RAIL = {("ugf1", "ugf2", "ugpv", "ugf4"): (0, 1), ("ugf1", "ugf2"): (2,), ("ugf3",): (3, 1), ("ugf5",): (3,)}


def folder(model):
    """Where the files of a host vehicle live in the repository."""
    return ("addon/" if HOSTS[model]["addon"] else "") + "vehicles/" + model


# ---- frame and arms ----------------------------------------------------------------------------
PY, PZ, PX = -2.42, 0.38, 0.46        # pivot line and half pivot width
S_ELBOW, S_TIP = 0.68, 1.15           # distances along the arm, scaled from photos (+-10 %)
ELBOW_X = 0.545
TIP_X_STOWED, TIP_X_OPEN = 0.605, 0.80   # open: scaled from the photos with the reported 52 in rung
BEND = 0.12
DROP_DEG = 96.0                       # nominal, fitted to the ride height in game
# Telescopic arms with a hydraulic cylinder. Not found on any published unit: added as a game feature.
STROKE = 0.40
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
ROWS, COLS = 6, 13                    # six rungs (reported); 13 nodes each, so that the straps bend round bodywork edges
END, MID = COLS - 1, COLS // 2
RUNG = 1.32                           # m, reported 52 in
CELL_X = RUNG / (COLS - 1)            # 0.11
PITCH = 0.18                          # rung spacing, photo estimate
FOLD = 0.16                           # height of the folded net in the tray
TAIL = 0.60                           # loose rear loops; with the rungs the side straps total 1.5 m (reported 5 ft)
NET_Z = 0.42
LAYER = 0.009
HOOK = 0.14                           # steel cable between arm tip and net corner, photo estimate


def net_node(r, c):
    """Packed position behind the front plate: rungs in layers, the slack folded up near both ends."""
    x, up = ((0, 0), (.11, 0), (.22, 0), (.2775, .045), (.335, .09), (.3825, .045), (.43, 0))[abs(c - MID)]
    return (math.copysign(x, c - MID), PY + .012 - LAYER * r, NET_Z + up + FOLD * (r % 2))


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
        tail[f"ugy{e}"] = (sx * .17, PY + .045, .555)
        tail[f"ugy{e}b"] = (sx * .33, PY + .030, .500)
    for lo, e in (("r", 0), ("l", END)):                         # snap hook at the free end of the pull-out cable
        x, y, z = net[f"ugn{ROWS-1}_{e}"]
        tail["ugc" + lo] = (x, y - .012, z + .02)
    return dict(frame=frame, arms=arms, tips=tips, struts=struts, net=net, tether=tether, tail=tail)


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


def flexbodies():
    f = [("frame", ["usgrappler_frame"]), ("arms", ["usgrappler_arms"]), ("arm_slide", ["usgrappler_slide"]), ("pins", ["usgrappler_frame"]), ("packties", ["usgrappler_frame"])]
    for sd, o in (("r", "l"), ("l", "r")):
        f.append(("tip_" + sd, ["usgrappler_tip_" + sd]))
        f.append(("strut_barrel_" + sd, ["ugf6" + sd, "ugsb" + sd, "ugf6" + o]))
        f.append(("strut_rod_" + sd, ["uga6" + sd, "ugsr" + sd, "uga6" + o]))
        f.append(("cord_" + sd, ["usgrappler_tip_" + sd]))
    for r in range(ROWS):
        q = r + 1 if r < ROWS - 1 else r - 1
        f.append((f"net_rung{r}", [f"ugn{a}_{c}" for a in (r, q) for c in range(2, COLS - 2)]))
        for e, i, j in ((0, 1, 2), (END, END - 1, END - 2)):
            f.append((f"net_end{r}_{e}", [f"ugn{a}_{c}" for a in (r, q) for c in (e, i, j)]))
            if r < ROWS - 1:
                f.append((f"net_side{r}_{e}", [f"ugn{a}_{c}" for a in (r, r + 1) for c in (e, i)]))
    for e, i in ((0, 1), (END, END - 1)):
        f.append((f"net_tail{e}", [f"ugt{SEGS}_0", f"ugt{SEGS}_1", f"ugy{e}", f"ugy{e}b", f"ugn0_{MID}"]))
        f.append((f"net_loop{e}", [f"ugy{e}", f"ugy{e}b", f"ugn0_{e}", f"ugn0_{i}", f"ugn1_{e}"]))
    for i in range(SEGS):
        f.append((f"tether{i}", [f"ugt{j}_{k}" for j in (i, i + 1) for k in (0, 1)]))
    return f

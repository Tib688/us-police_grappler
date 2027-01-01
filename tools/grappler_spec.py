"""One description of the device, shared by the JBeam generator and the Blender script.

Axes are BeamNG vehicle space: -Y forward, +Z up, "r" = -X. Metres, kilograms, newtons.
Where a number comes from: docs/REAL_WORLD_RESEARCH.md. Tuning values: docs/PHYSICS.md.
"""
import math

PREFIX = "usgrappler_tib688"

# ---- vehicle adapters -------------------------------------------------------------------------
# Everything that depends on the host vehicle. A new truck needs one entry here, two rails to bolt to
# and a front bumper slot. "rail" maps the device's mounting nodes to chassis nodes of that truck.
HOSTS = {
    "pickup": dict(slot="pickup_bumper_accessory_F", dy=0.0, clearance=0.13),
    "roamer": dict(slot="roamer_bumper_accessory_F", dy=-0.05, clearance=0.13),   # rides about 10 cm higher
}
RAIL = {("ugf1", "ugf2", "ugpv", "ugf4"): ("f1", "f11"), ("ugf1", "ugf2"): ("f2",), ("ugf3",): ("f12", "f11"), ("ugf5",): ("f12",)}

# ---- frame and arms ----------------------------------------------------------------------------
PY, PZ, PX = -2.42, 0.38, 0.46        # pivot line and half pivot width
S_ELBOW, S_TIP = 0.68, 1.15           # distances along the arm, scaled from photos (+-10 %)
ELBOW_X = 0.545
TIP_X_STOWED, TIP_X_OPEN = 0.605, 0.80   # open: scaled from the photos with the reported 52 in rung
BEND = 0.12
DROP_DEG = 96.0                       # nominal, fitted to the ride height in game


def front_offset(s):
    """Front face of the arm ahead of the pivot line, stowed."""
    if s <= S_ELBOW:
        return 0.06 + (BEND - 0.06) * s / S_ELBOW
    return BEND + (0.05 - BEND) * min(1.0, (s - S_ELBOW) / (S_TIP - S_ELBOW))


def half_width(s):
    if s <= S_ELBOW:
        return PX + (ELBOW_X - PX) * s / S_ELBOW
    return ELBOW_X + (TIP_X_STOWED - ELBOW_X) * (s - S_ELBOW) / (S_TIP - S_ELBOW)


# ---- net ---------------------------------------------------------------------------------------
ROWS, COLS = 6, 7                     # six rungs (reported), seven nodes each
RUNG = 1.32                           # m, reported 52 in
CELL_X = RUNG / (COLS - 1)            # 0.22
PITCH = 0.18                          # rung spacing, photo estimate
FOLD = 0.16                           # height of the folded net in the tray
TAIL = 0.60                           # loose rear loops; with the rungs the side straps total 1.5 m (reported 5 ft)
NET_Z = 0.42
LAYER = 0.009
HOOK = 0.14                           # steel cable between arm tip and net corner, photo estimate


def net_node(r, c):
    """Packed position behind the front plate: rungs in layers, the slack folded up near both ends."""
    x, up = ((0, 0), (.22, 0), (.335, .09), (.43, 0))[abs(c - 3)]
    return (math.copysign(x, c - 3), PY + .012 - LAYER * r, NET_Z + up + FOLD * (r % 2))


# ---- tether ------------------------------------------------------------------------------------
SEGS = 14
STORED = 4.55                         # m, reported "15 or fewer" ft
EXTENDED = 9.1                        # m, reported 30 ft (range 30 to 40)
SEG = STORED / SEGS                   # 0.325
RAIL_Y = (PY + .032, PY + .084)       # the two edges of the strap, lying flat
PACK_TOP, PACK_STEP = 0.672, 0.0068
TX0 = 0.35                            # release unit


def tether_node(i, k):
    x = TX0 if i == 0 else (TX0 - SEG if i % 2 else TX0 - 2 * SEG)
    return (x, RAIL_Y[k], PACK_TOP - PACK_STEP * i)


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
    tail["ugy0"] = (-.40, PY + .020, .50)
    tail["ugy6"] = (.05, PY + .022, .50)
    for lo, e in (("r", 0), ("l", 6)):                         # snap hook at the free end of the pull-out cable
        x, y, z = net[f"ugn{ROWS-1}_{e}"]
        tail["ugc" + lo] = (x, y - .012, z + .02)
    return dict(frame=frame, arms=arms, tips=tips, struts=struts, net=net, tether=tether, tail=tail)


NODE_WEIGHT = dict(frame=3.3, arms=1.45, tips=1.0, struts=.3, net=.09, tether=.08, tail=.09)

# ---- flexbodies: mesh -> node groups it follows --------------------------------------------------
# Every webbing node is its own group, so each piece of strap follows only the nodes it touches.


def flexbodies():
    f = [("frame", ["usgrappler_frame"]), ("arms", ["usgrappler_arms"]), ("pins", ["usgrappler_frame"]), ("packties", ["usgrappler_frame"])]
    for sd, o in (("r", "l"), ("l", "r")):
        f.append(("tip_" + sd, ["usgrappler_tip_" + sd]))
        f.append(("strut_barrel_" + sd, ["ugf6" + sd, "ugsb" + sd, "ugf6" + o]))
        f.append(("strut_rod_" + sd, ["uga6" + sd, "ugsr" + sd, "uga6" + o]))
        f.append(("cord_" + sd, ["uga4" + sd, "uga5" + sd, "ugc" + sd, "uga4" + o]))
    for r in range(ROWS):
        q = r + 1 if r < ROWS - 1 else r - 1
        f.append((f"net_rung{r}", [f"ugn{a}_{c}" for a in (r, q) for c in range(1, COLS - 1)]))
        for e, i in ((0, 1), (COLS - 1, COLS - 2)):
            f.append((f"net_end{r}_{e}", [f"ugn{a}_{c}" for a in (r, q) for c in (e, i)]))
            if r < ROWS - 1:
                f.append((f"net_side{r}_{e}", [f"ugn{a}_{c}" for a in (r, r + 1) for c in (e, i)]))
    for e, i in ((0, 1), (COLS - 1, COLS - 2)):
        f.append((f"net_tail{e}", [f"ugt{SEGS}_0", f"ugt{SEGS}_1", f"ugy{e}", f"ugy{COLS-1-e}"] + (["ugn0_3"] if e else [])))
        f.append((f"net_loop{e}", [f"ugy{e}", f"ugn0_{e}", f"ugn0_{i}", f"ugn1_{e}"] + (["ugn0_3"] if e else [])))
    for i in range(SEGS):
        f.append((f"tether{i}", [f"ugt{j}_{k}" for j in (i, i + 1) for k in (0, 1)]))
    return f

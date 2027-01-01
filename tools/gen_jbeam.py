"""Generates the grappler JBeam for each host vehicle from one parametric layout.

Geometry estimates come from docs/research/VISUAL_REFERENCES.md (+-10 % or worse);
stiffness, mass and strength values are tuned for the game, not measured.
BeamNG axes: -Y forward, +Z up, "r" = -X.
"""
import itertools, math, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mod")
HOSTS = {
    # model: (slot type, y offset of the device, arm drop angle in degrees)
    "pickup": ("pickup_bumper_accessory_F", 0.0, 96),
    "roamer": ("roamer_bumper_accessory_F", -0.05, 99.5),   # rides about 10 cm higher
}
PIVOT_Y, PIVOT_Z = -2.42, 0.38
PX = 0.46                                   # half pivot width (0.92 m)
ROWS, COLS = 7, 5
NET_S0, NET_S1 = 0.14, 1.12                 # net rows along the arms; the edge hangs past the tips on hooks
S_ELBOW, S_TIP = 0.60, 1.02                 # photo estimate 0.95 m, taken at its upper error bound because
                                            # S12 gives a longer reach (1.5 m) than the photos suggest
BEND = 0.12                                 # the elbow stands forward of the pivot-tip line (V-shaped arms)


def front_offset(s):
    """Front face of the arm, metres ahead of the pivot line, in the stowed pose."""
    if s <= S_ELBOW:
        return 0.06 + (BEND - 0.06) * s / S_ELBOW
    return BEND + (0.05 - BEND) * min(1.0, (s - S_ELBOW) / (S_TIP - S_ELBOW))


def half_width(s):
    return PX + (0.60 - PX) * min(1.0, s / S_TIP)


def build(model):
    slot, dy, angle = HOSTS[model]
    py = PIVOT_Y + dy
    frame, arms, net = {}, {}, {}
    for sd, sx in (("r", -1), ("l", 1)):
        frame["ugf1" + sd] = (sx * PX, py + 0.10, 0.44)
        frame["ugf2" + sd] = (sx * PX, py + 0.14, 0.76)
        frame["ugf3" + sd] = (sx * PX, py + 0.20, 1.20)
        frame["ugf4" + sd] = (sx * PX, py + 0.04, 0.80)
        frame["ugf5" + sd] = (sx * PX, py + 0.05, 1.19)
        frame["ugpv" + sd] = (sx * PX, py, PIVOT_Z)
    frame["ugf1"] = (0, py + 0.10, 0.44)     # tether anchor (behind the tray)
    frame["ugf5"] = (0, py + 0.05, 1.19)
    for sd, sx in (("r", -1), ("l", 1)):
        arms["uga1" + sd] = (sx * half_width(.12), py - front_offset(.12) + 0, PIVOT_Z + .12)
        arms["uga2" + sd] = (sx * half_width(S_ELBOW), py - front_offset(S_ELBOW) + 0, PIVOT_Z + S_ELBOW)
        arms["uga3" + sd] = (sx * half_width(S_ELBOW), py - front_offset(S_ELBOW) + 0.07, PIVOT_Z + S_ELBOW)
        arms["uga4" + sd] = (sx * half_width(S_TIP), py - front_offset(S_TIP) + 0, PIVOT_Z + S_TIP)
        arms["uga5" + sd] = (sx * half_width(S_TIP), py - front_offset(S_TIP) + 0.07, PIVOT_Z + S_TIP)
    arms["uga1"] = (0, py - front_offset(.12), PIVOT_Z + .12)
    arms["uga2"] = (0, py - front_offset(S_ELBOW), PIVOT_Z + S_ELBOW)
    for r in range(ROWS):
        s = NET_S0 + (NET_S1 - NET_S0) * r / (ROWS - 1)
        for c in range(COLS):
            x = (c / (COLS - 1) * 2 - 1) * (half_width(s) - 0.03)
            net[f"ugn{r}_{c}"] = (x, py - front_offset(s) + 0.02, PIVOT_Z + s)

    o = []
    w = o.append
    dist = lambda a, b: math.dist(a, b)
    allp = {**frame, **arms, **net}

    w('{')
    w(f'"usgrappler_tib688_{model}": {{')
    w('    "information":{"authors":"Tib688","name":"Police Tire Net Bumper (US)","value":5500},')
    w(f'    "slotType":"{slot}",')
    w('    "controller":[["fileName"],["usGrappler_tib688", {"name":"usGrappler_tib688","deployAngle":' + str(angle) + '}]],')
    w('    "flexbodies":[\n        ["mesh","[group]:","nonFlexMaterials"],')
    off = f',[],{{"pos":{{"x":0,"y":{dy},"z":0}}}}' if dy else ''
    for mesh, grp in (("frame", '"usgrappler_frame"'), ("tetherpack", '"usgrappler_frame"'), ("arms", '"usgrappler_arms"'), ("netfold", '"usgrappler_arms"'), ("net", '"usgrappler_net"')):
        w(f'        ["usgrappler_{mesh}",[{grp}]{off}],')
    w('    ],')
    w('    "nodes":[\n        ["id","posX","posY","posZ"],')
    w('        {"frictionCoef":0.5},{"nodeMaterial":"|NM_METAL"},{"selfCollision":false},{"collision":true},')

    def nodes(group, d, weight, extra=""):
        w(f'        {{"group":"{group}"}},{{"nodeWeight":{weight}}},{extra}')
        for k, p in d.items():
            w(f'        ["{k}",{p[0]:.3f},{p[1]:.3f},{p[2]:.3f}],')
    nodes("usgrappler_frame", frame, 3.4)
    nodes("usgrappler_arms", arms, 2.2)
    nodes("usgrappler_net", net, 0.3, '{"nodeMaterial":"|NM_RUBBER"},{"frictionCoef":0.6},')
    w('        {"group":""},{"nodeMaterial":"|NM_METAL"},{"frictionCoef":0.5},\n    ],')

    w('    "beams":[\n        ["id1:","id2:"],')
    base = '{"beamPrecompression":1,"beamType":"|NORMAL","beamLongBound":1.0,"beamShortBound":1.0},'
    w('        ' + base)
    w('        //fixed frame: side plates, cross tubes, grille, shelf')
    w('        {"beamSpring":2092205,"beamDamp":112.8,"beamDeform":48000,"beamStrength":"FLT_MAX"},')
    for a, b in itertools.combinations(frame, 2):
        if dist(frame[a], frame[b]) < 0.95:
            w(f'        ["{a}","{b}"],')
    w('        //frame to chassis rails')
    w('        {"beamSpring":1434205,"beamDamp":122.2,"beamDeform":33600,"beamStrength":90000},')
    for sd in "rl":
        w(f'        {{"breakGroup":"usgrappler_mount_{sd}"}},')
        for a in ("ugf1", "ugf2", "ugpv", "ugf4"):
            for b in ("f1", "f11"):
                w(f'        ["{a}{sd}","{b}{sd}"],')
        for a, b in (("ugf1", "f2"), ("ugf2", "f2"), ("ugf3", "f12"), ("ugf3", "f11"), ("ugf5", "f12")):
            w(f'        ["{a}{sd}","{b}{sd}"],')
        w(f'        ["ugf1","f1{sd}"],["ugf1","f2{sd}"],["ugf1","f11{sd}"],')
    w('        {"breakGroup":""},')
    w('        //moving U-frame, hinged on the two pivot nodes')
    w('        {"beamSpring":900000,"beamDamp":70,"beamDeform":30000,"beamStrength":250000},')
    hinge = {k: frame[k] for k in ("ugpvr", "ugpvl")}
    for a, b in itertools.combinations({**hinge, **arms}, 2):
        if a in hinge and b in hinge:
            continue
        w(f'        ["{a}","{b}"],')
    w('        //drop actuator (length driven by the controller)')
    w('        {"beamSpring":60000,"beamDamp":1500,"beamDeform":"FLT_MAX","beamStrength":"FLT_MAX","tag":"usgrappler_act"},')
    for sd in "rl":
        w(f'        ["ugf3{sd}","uga3{sd}"],')
    w('        //stowed latch')
    w('        {"beamSpring":250000,"beamDamp":400,"tag":"usgrappler_latch"},')
    for sd in "rl":
        w(f'        ["ugf5{sd}","uga5{sd}"],["ugf4{sd}","uga3{sd}"],')
    w('        {"tag":""},')
    w('        //net straps: weak in compression, strong in tension')
    w('        {"beamType":"|ANISOTROPIC","beamLongBound":5,"beamSpring":800,"beamDamp":6,"springExpansion":80000,"dampExpansion":25,"beamDeform":"FLT_MAX","beamStrength":"FLT_MAX"},')
    for r in range(ROWS):
        for c in range(COLS):
            if c < COLS - 1:
                w(f'        ["ugn{r}_{c}","ugn{r}_{c+1}"],')
            if r < ROWS - 1:
                w(f'        ["ugn{r}_{c}","ugn{r+1}_{c}"],')
    w('        {"springExpansion":4000,"dampExpansion":5,"beamSpring":200},')
    for r in range(ROWS - 1):
        for c in range(COLS - 1):
            w(f'        ["ugn{r}_{c}","ugn{r+1}_{c+1}"],["ugn{r}_{c+1}","ugn{r+1}_{c}"],')
    w('        ' + base)
    w('        //clips holding the net on the arms (released by the controller when it is pulled off)')
    w('        {"beamSpring":12000,"beamDamp":30,"beamDeform":"FLT_MAX","beamStrength":"FLT_MAX","tag":"usgrappler_clip"},')
    for r in range(ROWS):
        for c in range(COLS):
            n = f"ugn{r}_{c}"
            near = sorted(arms, key=lambda a: dist(arms[a], net[n]))
            for a in near[:4]:
                w(f'        ["{n}","{a}"],')
    w('        //tether, software rope: rest length is set by the controller')
    w('        {"beamSpring":0,"beamDamp":0,"tag":"usgrappler_tether"},')
    for c in range(COLS):
        w(f'        ["ugf1","ugn0_{c}"],')
    w('        {"tag":""},\n    ],')

    w('    "triangles":[\n        ["id1:","id2:","id3:"],')
    w('        {"dragCoef":4},{"groundModel":"metal"},{"group":"usgrappler_frame"},')
    for t in (("ugf5r", "ugf4r", "ugf5"), ("ugf5", "ugf4r", "ugf1"), ("ugf4r", "ugpvr", "ugf1"),
              ("ugf5l", "ugf5", "ugf4l"), ("ugf5", "ugf1", "ugf4l"), ("ugf4l", "ugf1", "ugpvl"),
              ("ugf5r", "ugf5", "ugf3r"), ("ugf5", "ugf5l", "ugf3l"), ("ugf5", "ugf3l", "ugf3r")):
        w('        ["%s","%s","%s"],' % t)
    w('        {"group":"usgrappler_arms"},{"dragCoef":0},')
    for t in (("uga2r", "uga1r", "uga2"), ("uga2", "uga1r", "uga1"), ("uga2", "uga1", "uga1l"),
              ("uga2", "uga1l", "uga2l"), ("uga1r", "ugpvr", "uga1"), ("uga1", "ugpvr", "ugpvl"),
              ("uga1", "ugpvl", "uga1l")):
        w('        ["%s","%s","%s"],' % t)
    for a, b, c, d in (("uga4r", "uga2r", "uga3r", "uga5r"), ("uga4l", "uga5l", "uga3l", "uga2l")):
        w(f'        ["{a}","{b}","{c}"],["{a}","{c}","{d}"],')
    w('        {"group":""},\n    ],')
    w('},\n}')
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    for m in HOSTS:
        d = os.path.join(ROOT, "vehicles", m)
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, f"usgrappler_tib688_{m}.jbeam")
        open(p, "w", newline="\n").write(build(m))
        print(p)

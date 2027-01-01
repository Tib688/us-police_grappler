"""Writes the grappler JBeam for every vehicle in grappler_spec.HOSTS. Run: python tools/gen_jbeam.py
Stiffness, strength and damping values are game tuning (docs/PHYSICS.md), not published data."""
import itertools, math, os
import grappler_spec as G

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
dist = math.dist

# tuning ------------------------------------------------------------------------------------------
TEAR = 5000            # N per strap edge: force at which the accordion stitching opens
FUSE = 22000           # N per yoke strap edge: the tether tears off here. A beam with a finite strength also breaks at its
                       # stretch limit, so the yielding edges themselves are unbreakable
TEAR_STEP = 0.006      # relative rise per segment, so they open one after another
STRUT_FORCE = (620, 380)   # N at the stowed and at the open length, each side


def strut_params(n):
    """Linear spring that gives STRUT_FORCE at both ends of the stroke."""
    a, b = n["frame"]["ugf6r"], n["arms"]["uga6r"]
    l0, l1 = dist(a, b), dist(a, G.rot(b, G.DROP_DEG))
    k = (STRUT_FORCE[0] - STRUT_FORCE[1]) / (l1 - l0)
    return round(k), (l0 + STRUT_FORCE[0] / k) / l0


def build(model):
    H = G.HOSTS[model]
    n = G.nodes()
    dy = H["dy"]
    tip_out = dist(n["arms"]["uga2"], G.tip_open()) - dist(n["arms"]["uga2"], n["tips"]["uga4l"])
    o = []; w = o.append
    w("{"); w(f'"{G.PREFIX}_{model}": {{')
    w('    "information":{"authors":"Tib688","name":"Police Tire Net Bumper (US)","value":5270},')
    w(f'    "slotType":"{H["slot"]}",')
    w('    "variables":[\n        ["name","type","unit","category","default","min","max","title","description"],')
    w('        ["$usgrappler_reload","range","s","Tire Net",300,5,600,"Net replacement time","Time to fit a new net. The maker states about five minutes."],')
    w('        ["$usgrappler_recover","range","s","Tire Net",30,2,300,"Net removal time","Time to cut a used net out of a wheel. No published figure."],\n    ],')
    w(f'    "controller":[["fileName"],["usGrappler_tib688",{{"name":"usGrappler_tib688","clearance":{H["clearance"]},"reloadTime":"$usgrappler_reload","recoverTime":"$usgrappler_recover","tipOut":{tip_out:.4f}}}]],')
    off = f',[],{{"pos":{{"x":0,"y":{dy},"z":0}}}}' if dy else ''
    w('    "flexbodies":[\n        ["mesh","[group]:","nonFlexMaterials"],')
    for mesh, groups in G.flexbodies():
        w(f'        ["usgrappler_{mesh}",[{",".join(chr(34) + g + chr(34) for g in groups)}]{off}],')
    w('    ],')

    # nodes ---------------------------------------------------------------------------------------
    w('    "nodes":[\n        ["id","posX","posY","posZ"],')
    w('        {"selfCollision":false},{"collision":true},{"nodeMaterial":"|NM_METAL"},{"frictionCoef":0.5},')
    own = {"ugf6r", "ugf6l", "uga6r", "uga6l", "uga4r", "uga4l", "uga5r", "uga5l"}
    for part, d in n.items():
        w(f'        //{part}'); w(f'        {{"nodeWeight":{G.NODE_WEIGHT[part]}}},')
        if part == "struts": w('        {"collision":false},')
        if part == "net": w('        {"collision":true},{"nodeMaterial":"|NM_RUBBER"},{"frictionCoef":0.6},')
        for k, p in d.items():
            g = []
            if part == "frame": g = ["usgrappler_frame"]
            if part == "arms": g = ["usgrappler_arms"]
            if part == "tips" or k[:4] in ("uga2", "uga3") and len(k) == 5: g = g + ["usgrappler_tip_" + k[-1]]
            if part in ("struts", "net", "tether", "tail") or k in own: g = g + [k]
            gs = ",".join(f'"{x}"' for x in g)
            w(f'        ["{k}",{p[0]:.4f},{p[1] + dy:.4f},{p[2]:.4f},{{"group":[{gs}]}}],')
    w('        {"group":""},{"nodeMaterial":"|NM_METAL"},{"frictionCoef":0.5},\n    ],')

    # beams ---------------------------------------------------------------------------------------
    F, A, T, S, N, TE, TA = (n[k] for k in ("frame", "arms", "tips", "struts", "net", "tether", "tail"))
    P = {k: p for d in n.values() for k, p in d.items()}
    base = '{"beamType":"|NORMAL","beamPrecompression":1,"beamLongBound":1.0,"beamShortBound":1.0,"deformLimitExpansion":1.2,"breakGroup":"","tag":""},'
    w('    "beams":[\n        ["id1:","id2:"],'); w('        ' + base)
    w('        //welded frame: side plates, cross tubes, grille, shelf')
    w('        {"beamSpring":2001000,"beamDamp":110,"beamDeform":48000,"beamStrength":"FLT_MAX"},')
    for a, b in itertools.combinations(F, 2):
        if dist(F[a], F[b]) < .95: w(f'        ["{a}","{b}"],')
    w('        //mounting brackets and bolts to the chassis rails, one break group per side')
    w('        {"beamSpring":1401000,"beamDamp":120,"beamDeform":33600,"beamStrength":90000},')
    for sd in "rl":
        w(f'        {{"breakGroup":"usgrappler_mount_{sd}"}},')
        for dev, rails in G.RAIL.items():
            for a in dev:
                for b in rails: w(f'        ["{a}{sd}","{b}{sd}"],')
        w(f'        ["ugf1","f1{sd}"],["ugf1","f2{sd}"],["ugf1","f11{sd}"],')
    w('        {"breakGroup":""},')
    w('        //lower arms, tray and elbow tube: one welded U-frame')
    w('        {"beamSpring":801000,"beamDamp":60,"beamDeform":26000,"beamStrength":220000},')
    for a, b in itertools.combinations(A, 2): w(f'        ["{a}","{b}"],')
    w('        //pivot bolts')
    w('        {"beamDeform":60000,"beamStrength":140000},')
    for sd in "rl":
        w(f'        {{"breakGroup":"usgrappler_pivot_{sd}"}},')
        for a in A: w(f'        ["ugpv{sd}","{a}"],')
    w('        //folding tip channels, hinged on the elbow pin (uga2-uga3)')
    w('        {"beamSpring":601000,"beamDamp":40,"beamDeform":15000,"beamStrength":60000},')
    for sd in "rl":
        w(f'        {{"breakGroup":"usgrappler_tip_{sd}"}},')
        for a in ("uga4", "uga5"):
            for b in ("uga2", "uga3"): w(f'        ["{a}{sd}","{b}{sd}"],')
        w(f'        ["uga4{sd}","uga5{sd}"],')
    w('        //link bar that swings the tips out; its length follows the arm angle (controller)')
    w('        {"beamSpring":40000,"beamDamp":120,"beamDeform":"FLT_MAX","beamStrength":"FLT_MAX","tag":"usgrappler_tiplink"},')
    for sd in "rl":
        w(f'        {{"breakGroup":"usgrappler_tip_{sd}","breakGroupType":1}},'); w(f'        ["uga2","uga4{sd}"],')
    w('        {"breakGroup":"","breakGroupType":0},')
    k, pre = strut_params(n)
    w('        //gas struts')
    w(f'        {{"beamSpring":{k},"beamDamp":1500,"beamPrecompression":{pre:.4f},"tag":"usgrappler_strut"}},')
    for sd in "rl": w(f'        ["ugf6{sd}","uga6{sd}"],')
    w('        {"tag":"","beamPrecompression":1},')
    w('        //strut barrel and rod ends: held in line with the strut')
    for sd in "rl":
        w('        {"beamSpring":60000,"beamDamp":15},'); w(f'        ["ugf6{sd}","ugsb{sd}"],["uga6{sd}","ugsr{sd}"],')
        w('        {"beamSpring":400,"beamDamp":4,"beamPrecompression":0.2},'); w(f'        ["ugsb{sd}","uga6{sd}"],["ugsr{sd}","ugf6{sd}"],')
        w('        {"beamPrecompression":1},')
    w('        //check links: slack while the arms fall, taut when they are down; the same links lift the arms')
    w('        {"beamType":"|ANISOTROPIC","beamLongBound":10,"beamSpring":0,"beamDamp":0,"springExpansion":70000,"dampExpansion":2200,"beamStrength":70000,"tag":"usgrappler_check"},')
    for sd in "rl": w(f'        ["ugf3{sd}","uga3{sd}"],')
    w('        ' + base)
    w('        //stowed latch, released by the controller')
    w('        {"beamSpring":160000,"beamDamp":250,"beamDeform":"FLT_MAX","beamStrength":"FLT_MAX","tag":"usgrappler_latch"},')
    for sd in "rl": w(f'        ["ugf5{sd}","uga3{sd}"],["ugf4{sd}","uga3{sd}"],["ugf5{sd}","uga2{sd}"],')

    # net -----------------------------------------------------------------------------------------
    w('        //net: a ladder of webbing. Strong in tension, limp in compression, open between the rungs')
    w('        {"beamType":"|ANISOTROPIC","beamLongBound":5,"beamSpring":300,"beamDamp":3,"springExpansion":60000,"dampExpansion":12,"beamDeform":"FLT_MAX","beamStrength":45000,"tag":""},')
    def strap(a, b, rest):   # slack at the packed position where the real strap is longer
        w(f'        ["{a}","{b}",{{"beamPrecompression":{rest / dist(P[a], P[b]):.3f}}}],')
    for r in range(G.ROWS):
        for c in range(G.COLS - 1): strap(f"ugn{r}_{c}", f"ugn{r}_{c+1}", G.CELL_X)
    for e in (0, G.COLS - 1):
        for r in range(G.ROWS - 1): strap(f"ugn{r}_{e}", f"ugn{r+1}_{e}", G.PITCH)
    w('        //rear loops to the tether, both the same length')
    for e in (0, G.COLS - 1):
        y = f"ugy{e}"; path = sum(dist(P[a], P[b]) for a, b in ((f"ugt{G.SEGS}_0", y), (y, f"ugn0_{e}")))
        w(f'        {{"beamStrength":{FUSE},"breakGroup":"usgrappler_fuse","tag":"usgrappler_fuse"}},')
        for k_ in (0, 1): strap(f"ugt{G.SEGS}_{k_}", y, dist(P[f"ugt{G.SEGS}_{k_}"], P[y]) * G.TAIL / path)
        w('        {"beamStrength":45000,"breakGroup":"","tag":""},'); strap(y, f"ugn0_{e}", dist(P[y], P[f"ugn0_{e}"]) * G.TAIL / path)
    w('        {"beamPrecompression":1},')
    w('        //retainers that keep the folded net in the tray (let go by the controller)')
    w('        ' + base)
    w('        {"beamSpring":4000,"beamDamp":8,"beamDeform":"FLT_MAX","beamStrength":"FLT_MAX"},')
    for r in range(G.ROWS):
        w(f'        {{"tag":"usgrappler_tie{r}"}},')
        for c in range(G.COLS):
            a = f"ugn{r}_{c}"
            for b in sorted(("uga1", "uga1r", "uga1l", "uga6r", "uga6l", "uga7r", "uga7l"), key=lambda q: dist(P[q], P[a]))[:4]: w(f'        ["{a}","{b}"],')
    w('        {"tag":"usgrappler_tie0"},'); [w(f'        ["ugy{e}","{b}"],') for e in (0, 6) for b in ("uga1", "uga7r", "uga7l", "uga6r")]
    w('        //pull-out cables from the arm tips')
    w('        {"beamType":"|ANISOTROPIC","beamLongBound":20,"beamSpring":0,"beamDamp":0,"springExpansion":5000,"dampExpansion":14,"tag":"usgrappler_cord"},')
    w('        ["ugcr","uga4r"],["ugcl","uga4l"],')
    w('        //snap hooks at the net corners: open when the caught wheel pulls the net away (controller). A beam breaks at its long bound, and this one is only 2 cm long')
    w('        {"beamLongBound":100000,"springExpansion":20000,"dampExpansion":14,"tag":"usgrappler_hook"},')
    w(f'        ["ugcr","ugn{G.ROWS-1}_0"],["ugcl","ugn{G.ROWS-1}_{G.COLS-1}"],')

    # tether --------------------------------------------------------------------------------------
    w('        //tether: accordion-stitched strap. Each edge yields at a set force until it is twice as long, then holds')
    for i in range(G.SEGS):
        f = round(TEAR * (1 + TEAR_STEP * i))
        w(f'        {{"beamType":"|ANISOTROPIC","beamLongBound":5,"beamSpring":150,"beamDamp":2,"springExpansion":90000,"dampExpansion":10,"beamDeform":{f},"deformLimitStress":{f},"deformLimitExpansion":{G.EXTENDED / G.STORED:.3f},"beamStrength":"FLT_MAX","tag":"usgrappler_tether"}},')
        w(f'        ["ugt{i}_0","ugt{i+1}_0"],["ugt{i}_1","ugt{i+1}_1"],')
    w('        {"beamDeform":"FLT_MAX","deformLimitStress":"","deformLimitExpansion":"","beamStrength":"FLT_MAX","tag":"","springExpansion":60,"beamSpring":60,"dampExpansion":1,"beamDamp":1},')
    for i in range(G.SEGS): w(f'        ["ugt{i}_0","ugt{i+1}_1"],["ugt{i}_1","ugt{i+1}_0"],')
    w('        ' + base)
    w('        {"beamSpring":15000,"beamDamp":4,"beamDeform":"FLT_MAX","beamStrength":"FLT_MAX"},')
    for i in range(G.SEGS + 1): w(f'        ["ugt{i}_0","ugt{i}_1"],')
    w('        //release unit: holds the truck end of the tether')
    w('        {"beamSpring":300000,"beamDamp":20,"beamStrength":80000,"breakGroup":"usgrappler_release","tag":"usgrappler_release"},')
    for k_ in (0, 1):
        for b in ("ugf1", "ugf2l", "ugf4l", "ugpvl", "ugf1l"): w(f'        ["ugt0_{k_}","{b}"],')
    w('        {"breakGroup":""},{"beamStrength":"FLT_MAX"},')
    w('        //ties around the folded tether (let go by the controller)')
    w('        {"beamSpring":3000,"beamDamp":6},')
    for i in range(1, G.SEGS + 1):
        w(f'        {{"tag":"usgrappler_pack{i}"}},')
        for k_ in (0, 1):
            for b in ("ugf1", "ugf4r", "ugf4l", "ugf2r" if i % 2 == 0 else "ugf2l"): w(f'        ["ugt{i}_{k_}","{b}"],')
    w('        ' + base + '\n    ],')

    w('    "triangles":[\n        ["id1:","id2:","id3:"],')
    w('        {"dragCoef":4},{"groundModel":"metal"},{"group":"usgrappler_frame"},')
    for t in (("ugf5r", "ugf4r", "ugf5"), ("ugf5", "ugf4r", "ugf1"), ("ugf4r", "ugpvr", "ugf1"), ("ugf5l", "ugf5", "ugf4l"), ("ugf5", "ugf1", "ugf4l"), ("ugf4l", "ugf1", "ugpvl"),
              ("ugf5r", "ugf5", "ugf3r"), ("ugf5", "ugf5l", "ugf3l"), ("ugf5", "ugf3l", "ugf3r")):
        w('        ["%s","%s","%s"],' % t)
    w('        {"group":"usgrappler_arms"},{"dragCoef":0},')
    for t in (("uga2r", "uga1r", "uga2"), ("uga2", "uga1r", "uga1"), ("uga2", "uga1", "uga1l"), ("uga2", "uga1l", "uga2l"), ("uga1r", "ugpvr", "uga1"), ("uga1", "ugpvr", "ugpvl"), ("uga1", "ugpvl", "uga1l")):
        w('        ["%s","%s","%s"],' % t)
    for sd in "rl":
        a, b, c, d = ("uga4r", "uga2r", "uga3r", "uga5r") if sd == "r" else ("uga4l", "uga5l", "uga3l", "uga2l")
        w(f'        {{"group":"usgrappler_tip_{sd}"}},["{a}","{b}","{c}"],["{a}","{c}","{d}"],')
    w('        {"group":""},\n    ],\n},\n}')
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    for m in G.HOSTS:
        p = os.path.join(ROOT, "vehicles", m, f"{G.PREFIX}_{m}.jbeam")
        open(p, "w", newline="\n").write(build(m))
    n = G.nodes(); t = build("pickup")
    print({k: (len(v), round(len(v) * G.NODE_WEIGHT[k], 1)) for k, v in n.items()}, "kg", round(sum(len(v) * G.NODE_WEIGHT[k] for k, v in n.items()), 1))
    sec = t[t.index('"beams"'):t.index('"triangles"')]
    print("beams", sec.count('["ug') , "flexbodies", len(G.flexbodies()), "strut", strut_params(n))

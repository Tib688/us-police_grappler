"""Writes the grappler JBeam for every vehicle in grappler_spec.HOSTS. Run: python tools/gen_jbeam.py
Stiffness, strength and damping values are game tuning (docs/PHYSICS.md), not published data."""
import itertools, json, math, os
import grappler_spec as G

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
dist = math.dist

# tuning ------------------------------------------------------------------------------------------
TEAR = 5000            # N per strap edge: force at which the accordion stitching opens
HARD_LIMIT = 90000     # N per strap edge at the yoke. The tether normally tears off at FUSE_LOAD in the controller, which looks at the
                       # load over some milliseconds: a light strap node thrown by a tire gives single steps of 50 kN and more.
                       # A beam with a finite strength also breaks at its stretch limit, so the yielding edges themselves are unbreakable
TEAR_STEP = 0.003      # relative rise per segment, so they open one after another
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
    dy, up = H["dy"], H["dz"]
    rail = lambda i, sd: H["rail"][i].replace("?", sd)
    dz = G.S_TIP - G.S_ELBOW; rod = math.hypot(G.TIP_X_STOWED - G.ELBOW_X, dz)
    swing = math.asin((G.TIP_X_OPEN - G.ELBOW_X) / rod) - math.asin((G.TIP_X_STOWED - G.ELBOW_X) / rod)
    u = G.slide_dir()
    o = []; w = o.append
    w("{"); w(f'"{G.PREFIX}_{model}": {{')
    w('    "information":{"authors":"Tib688","name":"Police Tire Net Bumper (US)","value":5270},')
    w(f'    "slotType":"{H["slot"]}",')
    w('    "variables":[\n        ["name","type","unit","category","default","min","max","title","description"],')
    w('        ["$usgrappler_reload","range","s","Tire Net",300,5,600,"Net replacement time","Time to fit a new net. The maker states about five minutes."],')
    w('        ["$usgrappler_recover","range","s","Tire Net",30,2,300,"Net removal time","Time to cut a used net out of a wheel. No published figure."],\n    ],')
    w(f'    "controller":[["fileName"],["usGrappler_tib688",{{"name":"usGrappler_tib688","clearance":{H["clearance"]},"reloadTime":"$usgrappler_reload","recoverTime":"$usgrappler_recover","tipSwing":{swing:.5f},"stroke":{G.STROKE},"slideY":{u[1]:.5f},"slideZ":{u[2]:.5f}}}]],')
    # the game drops the key of every vehicle action that no part lists here
    keys = json.load(open(os.path.join(ROOT, f"vehicles/{G.MASTER}/input_actions_usgrappler_tib688.json"), encoding="utf8"))
    w(f'    "actionsEnabled":[["id"],{",".join(json.dumps([k]) for k in keys)}],')
    off = f',[],{{"pos":{{"x":0,"y":{dy},"z":{up}}}}}' if dy or up else ''
    w('    "flexbodies":[\n        ["mesh","[group]:","nonFlexMaterials"],')
    for mesh, groups in G.flexbodies(model):
        w(f'        ["usgrappler_{mesh}",[{",".join(chr(34) + g + chr(34) for g in groups)}]{off}],')
    w('    ],')

    # nodes ---------------------------------------------------------------------------------------
    w('    "nodes":[\n        ["id","posX","posY","posZ"],')
    w('        {"selfCollision":false},{"collision":true},{"nodeMaterial":"|NM_METAL"},{"frictionCoef":0.5},')
    web = G.webbing()           # where the controller guides each strap node to: folded in the tray, spread between the arms
    own = {"ugf6r", "ugf6l", "uga6r", "uga6l", "uga4r", "uga4l", "uga5r", "uga5l", "ugf7r", "ugf7l", "ugamr", "ugaml"}
    for part, d in n.items():
        w(f'        //{part}'); w(f'        {{"nodeWeight":{G.NODE_WEIGHT[part]}}},')
        if part == "struts": w('        {"collision":false},')
        if part == "net": w('        {"collision":true},{"selfCollision":true},{"nodeMaterial":"|NM_RUBBER"},{"frictionCoef":0.6},')
        for k, p in d.items():
            if k in ("ugt0_0", "ugt1_0"): w(f'        {{"nodeWeight":{G.ANCHOR_WEIGHT if k.startswith("ugt0_") else G.NODE_WEIGHT[part]}}},')
            if k.startswith("ugn") and k.split("_")[1] in ("0", "2", str(G.END - 1)): w(f'        {{"selfCollision":{"true" if k.endswith("_2") else "false"}}},')     # the strap ends lie on their holders outside the arms: they have to get past the arm walls
            g = []
            if part == "frame": g = ["usgrappler_frame"]
            if part == "arms": g = ["usgrappler_slide" if k in G.SLIDING else "usgrappler_arms"]
            if part == "tips" or k[:4] in ("uga2", "uga3") and len(k) == 5: g = g + ["usgrappler_tip_" + k[-1]]
            if part in ("struts", "net", "tether", "tail") or k in own: g = g + [k]
            gs = ",".join(f'"{x}"' for x in g)
            at = ""
            if k in web: at = "".join(f',"{a}{q}":{x + o:.4f}' for a, pt in zip(("pack", "open"), web[k]) for q, x, o in zip("XYZ", pt, (0, dy, up)))
            w(f'        ["{k}",{p[0]:.4f},{p[1] + dy:.4f},{p[2] + up:.4f},{{"group":[{gs}]{at}}}],')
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
                for b in rails: w(f'        ["{a}{sd}","{rail(b, sd)}"],')
        w(f'        ["ugf1","{rail(0, sd)}"],["ugf1","{rail(2, sd)}"],["ugf1","{rail(1, sd)}"],')
    w('        //upper supports to the front of the body, under the hood')
    w('        {"beamSpring":501000,"beamDamp":120,"beamDeform":22000,"beamStrength":45000},')
    for sd in "rl":
        w(f'        {{"breakGroup":"usgrappler_brace_{sd}"}},')
        for a in ("ugf3", "ugf5"): w("        " + "".join(f'["{a}{sd}","{b.replace("?", sd)}"],' for b in H["body"] if f'"{a}{sd}","{b.replace("?", sd)}"' not in "".join(o)))     # one of them may carry a mounting beam already
    w('        {"breakGroup":""},')
    fixed, sliding = [a for a in A if a not in G.SLIDING], [a for a in A if a in G.SLIDING]
    w('        //fixed part of the arms with the tray, then the sliding part with the elbow tube: each one welded piece')
    w('        {"beamSpring":801000,"beamDamp":60,"beamDeform":26000,"beamStrength":220000},')
    for part in (fixed, sliding):
        for a, b in itertools.combinations(part, 2): w(f'        ["{a}","{b}"],')
    w('        //guide tubes and hydraulic cylinder: hold both parts rigidly; the controller changes their lengths together while the cylinder moves')
    w('        {"beamSpring":301000,"beamDamp":60,"tag":"usgrappler_slide"},')
    for a in fixed:
        for b in sliding: w(f'        ["{a}","{b}"],')
    w('        {"tag":""},')
    w('        //pivot bolts')
    w('        {"beamDeform":60000,"beamStrength":140000},')
    for sd in "rl":
        w(f'        {{"breakGroup":"usgrappler_pivot_{sd}"}},')
        w('        {"beamSpring":801000},')
        for a in fixed: w(f'        ["ugpv{sd}","{a}"],')
    w('        //folding tip channels, hinged on the elbow pin (uga2-uga3)')
    w('        {"beamSpring":1001000,"beamDamp":60,"beamDeform":15000,"beamStrength":60000},')
    for sd in "rl":
        w(f'        {{"breakGroup":"usgrappler_tip_{sd}"}},')
        for a in ("uga4", "uga5"):
            for b in ("uga2", "uga3"): w(f'        ["{a}{sd}","{b}{sd}"],')
        w(f'        ["uga4{sd}","uga5{sd}"],')
    w('        //link bars that swing the tips out and hold them there; their lengths follow the arm angle (controller)')
    w('        {"beamSpring":301000,"beamDamp":120,"beamDeform":"FLT_MAX","beamStrength":"FLT_MAX","tag":"usgrappler_tiplink"},')
    for sd in "rl":
        w(f'        {{"breakGroup":"usgrappler_tip_{sd}","breakGroupType":1}},'); [w(f'        ["{b}","{a}{sd}"],') for a in ("uga4", "uga5") for b in ("uga2", "uga2" + "rl"["lr".index(sd)], "uga9" + sd)]
    w('        {"breakGroup":"","breakGroupType":0},')
    k, pre = strut_params(n)
    w('        //gas struts')
    w(f'        {{"beamSpring":{k},"beamDamp":1500,"beamPrecompression":{pre:.4f},"tag":"usgrappler_strut"}},')
    for sd in "rl": w(f'        ["ugf6{sd}","uga6{sd}"],')
    w('        {"tag":"","beamPrecompression":1},')
    w('        //barrel and rod of the gas struts and of the rams: a fixed distance from their own end, and led by three beams whose lengths the controller sets')
    for a, (own_end, _, hold) in G.RODS.items():
        for sd, o_ in ("rl", "lr"):
            w('        {"beamSpring":60000,"beamDamp":15,"tag":""},'); w(f'        ["{own_end}{sd}","{a}{sd}"],["{own_end}{o_}","{a}{sd}"],')
            w('        {"beamSpring":20000,"beamDamp":12,"tag":"usgrappler_rod"},'); w("        " + "".join(f'["{a}{sd}","{h}{sd}"],' for h in hold))
    w('        {"tag":""},')
    w('        //rams: slack while the arms fall, then they carry them')
    w('        {"beamType":"|ANISOTROPIC","beamLongBound":10,"beamSpring":0,"beamDamp":0,"springExpansion":300000,"dampExpansion":2000,"beamDeform":45000,"beamStrength":80000,"tag":"usgrappler_ram"},')
    for sd in "rl": w(f'        {{"breakGroup":"usgrappler_ram_{sd}"}},["ugf7{sd}","ugam{sd}"],')
    w('        ' + base)
    w('        //check links: slack while the arms fall, taut when they are down; the same links lift the arms. More damping than this rings at the light elbow nodes')
    w('        {"beamType":"|ANISOTROPIC","beamLongBound":10,"beamSpring":0,"beamDamp":0,"springExpansion":70000,"dampExpansion":900,"beamStrength":70000,"tag":"usgrappler_check"},')
    for sd in "rl": w(f'        ["ugf3{sd}","uga3{sd}"],')
    w('        ' + base)
    w('        //stowed latch, released by the controller')
    w('        {"beamSpring":160000,"beamDamp":250,"beamDeform":"FLT_MAX","beamStrength":"FLT_MAX","tag":"usgrappler_latch"},')
    for sd in "rl": w(f'        ["ugf5{sd}","uga3{sd}"],["ugf4{sd}","uga3{sd}"],["ugf5{sd}","uga2{sd}"],')

    # net -----------------------------------------------------------------------------------------
    w('        //net: a ladder of webbing. Strong in tension, limp in compression, open between the rungs')
    w('        {"beamType":"|ANISOTROPIC","beamLongBound":5,"beamSpring":50,"beamDamp":2,"springExpansion":70000,"dampExpansion":12,"beamDeform":"FLT_MAX","beamStrength":45000,"tag":""},')
    def strap(a, b, rest):   # slack at the packed position where the real strap is longer
        w(f'        ["{a}","{b}",{{"beamPrecompression":{rest / dist(P[a], P[b]):.3f}}}],')
    for r in range(G.ROWS):
        for c in range(G.COLS - 1): strap(f"ugn{r}_{c}", f"ugn{r}_{c+1}", G.cell(r))
    for e in (0, G.END):
        for r in range(G.ROWS - 1): strap(f"ugn{r}_{e}", f"ugn{r+1}_{e}", 1.008 * max(G.PITCH, dist(P[f"ugn{r}_{e}"], P[f"ugn{r+1}_{e}"]), dist(G.net_open(r, e), G.net_open(r + 1, e))))
    w('        //rear loops to the tether, both the same length')
    for e in (0, G.END):
        y = f"ugy{e}"; z = y + "b"; path = sum(dist(P[a], P[b]) for a, b in ((f"ugt{G.SEGS}_0", y), (y, z), (z, f"ugn0_{e}")))
        w(f'        {{"beamStrength":{HARD_LIMIT},"breakGroup":"usgrappler_fuse","tag":"usgrappler_fuse"}},')
        for k_ in (0, 1): strap(f"ugt{G.SEGS}_{k_}", y, dist(P[f"ugt{G.SEGS}_{k_}"], P[y]) * G.TAIL / path)
        w(f'        {{"beamStrength":{HARD_LIMIT},"breakGroup":"","tag":""}},'); strap(y, z, dist(P[y], P[z]) * G.TAIL / path); strap(z, f"ugn0_{e}", dist(P[z], P[f"ugn0_{e}"]) * G.TAIL / path)
    w('        {"beamPrecompression":1},')
    w('        //guides of the net: they hold it folded in the tray, or spread between the lowered arms. The controller changes their length and lets go of them at a capture')
    w('        ' + base)
    w('        {"beamSpring":4000,"beamDamp":8,"beamDeform":"FLT_MAX","beamStrength":"FLT_MAX"},')
    for r in range(G.ROWS):                            # all of them on the sliding part, so that the net moves out with the cylinder. Row 0 has the rear loops, the last one the hooks
        w(f'        {{"tag":"usgrappler_tie{r}"}},')
        rown = [(f"ugn{r}_{c}", c > G.MID) for c in range(G.COLS)]
        if r == 0: rown += [(f"ugy{e}{q}", e > 0) for e in (0, G.END) for q in ("", "b")]
        if r == G.ROWS - 1: rown += [("ugcr", False), ("ugcl", True)]
        for a, left in rown:
            for b in ("uga9r", "uga9l", "uga2", "uga3l" if left else "uga3r"): w(f'        ["{a}","{b}"],')
    w('        //seats: the guides lie almost in one plane, so a folded strap could settle in front of the tray instead of in it. These beams to a node behind it decide')
    w('        {"beamSpring":0,"beamDamp":0},')
    for r in range(G.ROWS):
        w(f'        {{"tag":"usgrappler_seat{r}"}},')
        for c in range(G.COLS): w(f'        ["ugn{r}_{c}","uga7{"l" if c > G.MID else "r"}"],')
    w('        {"tag":""},')
    w('        //pull-out cables from the arm tips')
    w('        {"beamType":"|ANISOTROPIC","beamLongBound":20,"beamSpring":0,"beamDamp":0,"springExpansion":5000,"dampExpansion":14,"tag":"usgrappler_cord"},')
    w('        ["ugcr","uga4r"],["ugcl","uga4l"],')
    w('        //snap hooks at the net corners: open when the caught wheel pulls the net away (controller). A beam breaks at its long bound, and this one is only 2 cm long')
    w('        {"beamLongBound":100000,"springExpansion":20000,"dampExpansion":14,"tag":"usgrappler_hook"},')
    w(f'        ["ugcr","ugn{G.ROWS-1}_0"],["ugcl","ugn{G.ROWS-1}_{G.END}"],')

    # tether --------------------------------------------------------------------------------------
    w('        //tether: accordion-stitched strap. Each edge yields at a set force until it is twice as long, then holds')
    for i in range(G.SEGS):
        f = round(TEAR * (1 + TEAR_STEP * i))
        w(f'        {{"beamType":"|ANISOTROPIC","beamLongBound":5,"beamSpring":150,"beamDamp":2,"springExpansion":130000,"dampExpansion":10,"beamDeform":{f},"deformLimitStress":{f},"deformLimitExpansion":{G.EXTENDED / G.STORED:.3f},"beamStrength":"FLT_MAX","tag":"usgrappler_tether"}},')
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
            for b in ("ugf1", "ugf4r", "ugf4l", "ugf2r" if P[f"ugt{i}_0"][0] < -.01 else "ugf2l"): w(f'        ["ugt{i}_{k_}","{b}"],')
    w('        ' + base + '\n    ],')

    w('    "triangles":[\n        ["id1:","id2:","id3:"],')
    w('        {"dragCoef":4},{"groundModel":"metal"},{"group":"usgrappler_frame"},')
    front, arm, tip = G.plates()
    for q in front: w('        ["%s","%s","%s"],' % q)
    w('        {"group":"usgrappler_arms"},{"dragCoef":0},')
    for q in arm: w('        ["%s","%s","%s"],' % q)
    for sd in "rl":
        w(f'        {{"group":"usgrappler_tip_{sd}"}},' + ",".join('["%s","%s","%s"]' % q for q in tip[sd]) + ",")
    w('        {"group":""},\n    ],\n},\n}')
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    import shutil
    for m in G.HOSTS:
        d = os.path.join(ROOT, G.folder(m)); os.makedirs(os.path.join(d, "inputmaps"), exist_ok=True)
        open(os.path.join(d, f"{G.PREFIX}_{m}.jbeam"), "w", newline="\n").write(build(m))
        for f in (f"input_actions_{G.PREFIX}.json", f"inputmaps/keyboard_{G.PREFIX}.json"):   # actions and keys are per vehicle; see MASTER
            if m != G.MASTER: shutil.copyfile(os.path.join(ROOT, "vehicles", G.MASTER, f), os.path.join(d, f))
        # read by lua/ge/extensions/usGrapplerEquip: this vehicle can carry the unit, in this slot, with these slots emptied
        json.dump({"part": f"{G.PREFIX}_{m}", "slot": G.HOSTS[m]["slot"], "off": list(G.HOSTS[m]["off"])}, open(os.path.join(d, f"{G.PREFIX}.json"), "w", newline="\n"), indent=1)
    n = G.nodes(); t = build(G.MASTER)
    mass = {k: sum(G.ANCHOR_WEIGHT if q.startswith("ugt0_") else G.NODE_WEIGHT[k] for q in v) for k, v in n.items()}
    print({k: (len(v), round(mass[k], 1)) for k, v in n.items()}, "kg", round(sum(mass.values()), 1))
    sec = t[t.index('"beams"'):t.index('"triangles"')]
    print("beams", sec.count('["ug') , "flexbodies", len(G.flexbodies()), "strut", strut_params(n))

"""Checks the mod files without the game. Exit code 1 on any problem.
With a BeamNG folder as argument it also looks up every engine call (obj:...) in the game's own Lua source."""
import glob, json, math, os, re, struct, sys
import xml.etree.ElementTree as ET
R = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); os.chdir(R)
bad = []; info = []
def need(ok, text):
    if not ok: bad.append(text)


def jbeam(path):
    """JBeam is JSON with comments and free commas."""
    t = re.sub(r"//[^\n]*", "", open(path).read()); t = re.sub(r"([}\]\"\w])(\s*)(?=[{\[\"])", lambda m: m.group(0), t)
    t = re.sub(r",(\s*[}\]])", r"\1", t); return json.loads(t)


for p in glob.glob("vehicles/**/*.json", recursive=True) + glob.glob("ui/**/*.json", recursive=True) + glob.glob("vehicles/**/*.pc", recursive=True):
    try: json.load(open(p))
    except ValueError as e: bad.append(f"{p}: {e}")
ns = {"c": "http://www.collada.org/2005/11/COLLADASchema"}
D = "vehicles/common/usgrappler_tib688/"
dae = ET.parse(D + "usgrappler_tib688.dae").getroot(); meshes = {}; used = set()
for g in dae.iterfind(".//c:geometry", ns):
    pos = [float(x) for x in g.find(".//c:float_array", ns).text.split()]; need(all(map(math.isfinite, pos)), g.get("name") + ": bad vertex")
    meshes[g.get("name")] = len(pos) // 3; used |= {t.get("material")[:-9] for t in g.iterfind(".//c:triangles", ns)}; need(len(pos) // 3 < 65536, g.get("name") + " too large")
mats = json.load(open(D + "main.materials.json"))
need(used <= set(mats), f"materials missing: {used - set(mats)}")
for m, d in mats.items():
    need(d["mapTo"] == m, m + ": mapTo differs")
    for k, x in d["Stages"][0].items():
        if k.endswith("Map"):
            f = x.lstrip("/"); need(os.path.isfile(f), f"{m}: {f} missing")
            if os.path.isfile(f):
                w, h = struct.unpack(">II", open(f, "rb").read(24)[16:]); need(w & (w - 1) == 0 and h & (h - 1) == 0, f + " size is not a power of two")
ctl = open("lua/vehicle/controller/usGrappler_tib688.lua").read(); exported = set(re.findall(r"^M\.(\w+) =", ctl, re.M))
for s in re.findall(r"^\s*(\w+) = \"ug", ctl[ctl.index("SOUND_NODE"):ctl.index("local sources")], re.M) + re.findall(r'sound\((?:why and )?"(\w+)"', ctl): need(os.path.isfile(f"{D}sounds/{s}.ogg"), f"sound {s} missing")
sys.path.insert(0, "tools"); import grappler_spec as G
for m in G.HOSTS:
    V = G.folder(m)
    part = jbeam(f"{V}/usgrappler_tib688_{m}.jbeam")[f"usgrappler_tib688_{m}"]; nodes, groups, g = {}, {}, ""
    for r in part["nodes"][1:]:
        if isinstance(r, list):
            need(r[0] not in nodes, f"{m}: node {r[0]} twice"); nodes[r[0]] = r[1:4]
            for x in r[4]["group"]: groups.setdefault(x, []).append(r[0])
    own = lambda n: n.startswith("ug"); pairs = set(); beams = 0
    for r in part["beams"][1:]:
        if isinstance(r, list):
            a, b = r[:2]; beams += 1; need(a != b and all(n in nodes or not own(n) for n in (a, b)), f"{m}: beam {a}-{b} has an unknown node"); need("?" not in a + b, f"{m}: rail name {a} {b}")
            need(frozenset((a, b)) not in pairs or "tie" in str(r), f"{m}: beam {a}-{b} twice"); pairs.add(frozenset((a, b)))
            if a in nodes and b in nodes: need(math.dist(nodes[a], nodes[b]) > .004, f"{m}: beam {a}-{b} has no length")
    for r in part["triangles"][1:]:
        if isinstance(r, list): need(all(n in nodes for n in r[:3]), f"{m}: triangle {r}")
    for f in part["flexbodies"][1:]:
        ns_ = {n for x in f[1] for n in groups.get(x, [])}; need(f[0] in meshes, f"{m}: mesh {f[0]} missing"); need(all(x in groups for x in f[1]), f"{m}: {f[0]} group missing"); P = [nodes[n] for n in ns_]
        def area(a, b, c): u = [b[i] - a[i] for i in range(3)]; w = [c[i] - a[i] for i in range(3)]; return math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        need(len(P) >= 3 and max(area(P[0], b, c) for b in P for c in P) > 1e-4, f"{m}: {f[0]} nodes lie on one line")
    a = json.load(open(f"{V}/usgrappler_tib688.json")); need(a == {"part": f"usgrappler_tib688_{m}", "slot": G.HOSTS[m]["slot"], "off": list(G.HOSTS[m]["off"])}, f"{m}: adapter file does not match")
    act = json.load(open(f"{V}/input_actions_usgrappler_tib688.json")); keys = json.load(open(f"{V}/inputmaps/keyboard_usgrappler_tib688.json"))["bindings"]
    for a, d in act.items(): need(re.search(r"\.(\w+)\(\)$", d["onDown"]).group(1) in exported, f"{m}: action {a} calls a missing function")
    need({b["action"] for b in keys} == set(act) and len({b["control"] for b in keys}) == len(keys), f"{m}: key bindings do not match the actions")
    on = re.search(r'"actionsEnabled":\[\["id"\],(.*)\],\n', open(f"{V}/usgrappler_tib688_{m}.jbeam", encoding="utf8").read())
    need(on and set(re.findall(r'"(\w+)"', on[1])) == set(act), f"{m}: the game drops keys of actions that are not in actionsEnabled")
    for pc in glob.glob(f"{V}/*.pc"):
        need(f"usgrappler_tib688_{m}" in json.load(open(pc))["parts"].values(), pc + " has no tire net"); n = os.path.splitext(os.path.basename(pc))[0]; need(os.path.isfile(f"{V}/info_{n}.json"), pc + ": info missing")
        if not os.path.isfile(f"{V}/{n}.jpg"): info.append(pc + ": NO PICTURE YET")
    info.append(f"{m}: {len(nodes)} nodes, {beams} beams, {len(part['flexbodies']) - 1} flexbodies")
app = json.load(open("ui/modules/apps/UsGrapplerTib688/app.json")); need(f"'{app['directive']}'" in open("ui/modules/apps/UsGrapplerTib688/app.js").read(), "HUD directive name"); need(os.path.isfile("ui/modules/apps/UsGrapplerTib688/app.png"), "HUD picture missing")
if len(sys.argv) > 1:
    src = "\n".join(open(p, encoding="utf8", errors="ignore").read() for p in glob.glob(os.path.join(sys.argv[1], "lua", "**", "*.lua"), recursive=True)); calls = set()
    for p in glob.glob("lua/**/*.lua", recursive=True): calls |= set(re.findall(r"(?:obj|veh|other|police):(\w+)\(", open(p).read()))
    miss = sorted(c for c in calls if not re.search(r":" + c + r"\(", src)); need(not miss, f"engine calls not found in game source: {miss}"); info.append(f"{len(calls)} engine calls found in the game source")
info.append(f"{len(meshes)} meshes, {sum(meshes.values())} vertices, {len(mats)} materials, {len(exported)} controller functions")
print("\n".join(info)); print("PROBLEMS:\n  " + "\n  ".join(bad) if bad else "static check: no problems"); sys.exit(bool(bad))

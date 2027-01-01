"""Builds the editable Blender project of the tire-net bumper and exports it for BeamNG.
Run: blender -b --python tools/build_model.py [-- --render]

Every component is its own object with a sensible origin, applied transforms and live bevel modifiers.
The custom property "bng_mesh" says which game mesh an object belongs to; export_dae.py joins them.
Shapes follow published photos of the current unit, scaled from the truck's known size (+-10 % or worse).
There is no brand name or logo anywhere. Axes: BeamNG vehicle space, -Y forward, Z up, metres.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector as V, Matrix, geometry
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import grappler_spec as G
import export_dae
ROOT = os.path.normpath(os.path.join(HERE, ".."))
TEX = os.path.join(ROOT, "vehicles", "common", "usgrappler_tib688")
BLEND = os.path.join(ROOT, "art", "blender", "usgrappler_tib688.blend")
PY, PZ = G.PY, G.PZ
N = {k: V(p) for d in G.nodes().values() for k, p in d.items()}
random.seed(688)
COLLECTIONS = ["FRAME", "MOUNTING", "ARMS", "PIVOTS", "ACTUATORS", "NET_STORAGE", "ARRESTING_NET", "TETHER", "FASTENERS", "DETAILS", "COLLISION", "LOD"]
MATS = {  # name: (base color or texture, normal, roughness, metallic, opacity)
    "black": ("powder_b.color.png", "powder_n.normal.png", "powder_r.data.png", "powder_m.data.png", None), "worn": ("worn_b.color.png", "powder_n.normal.png", "worn_r.data.png", "worn_m.data.png", None),
    "perf": ("powder_b.color.png", "powder_n.normal.png", "powder_r.data.png", .0, "perf_o.data.png"), "zinc": ("steel_b.color.png", "steel_n.normal.png", "steel_r.data.png", .8, None),
    "steel": ("chrome_b.color.png", "steel_n.normal.png", "chrome_r.data.png", .9, None), "rubber": ((.018, .018, .018), "powder_n.normal.png", .82, .0, None),
    "plastic": ((.022, .022, .024), "powder_n.normal.png", .55, .0, None), "net": ("net_b.color.png", "web_n.normal.png", "web_r.data.png", .0, None),
    "tether": ("tether_b.color.png", "web_n.normal.png", "web_r.data.png", .0, None), "red": ("red_b.color.png", "web_n.normal.png", "web_r.data.png", .0, None),
    "stitch": ("stitch_b.color.png", None, .8, .0, "stitch_o.data.png"), "thread": ((.72, .72, .69), None, .85, .0, None), "label": ("label_b.color.png", None, .45, .0, None)}
T = .006                          # plate thickness of the folded channels, estimate


def material(name):
    full = f"{G.PREFIX}_{name}"
    if full in bpy.data.materials: return bpy.data.materials[full]
    base, nrm, rough, metal, op = MATS[name]
    m = bpy.data.materials.new(full); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]
    def tex(f, color=False):
        im = bpy.data.images.load(os.path.join(TEX, f"{G.PREFIX}_{f}"), check_existing=True)
        if not color: im.colorspace_settings.name = "Non-Color"
        n = t.nodes.new("ShaderNodeTexImage"); n.image = im; return n.outputs["Color"]
    if isinstance(base, str): t.links.new(tex(base, True), b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*base, 1)
    if isinstance(rough, str): t.links.new(tex(rough), b.inputs["Roughness"])
    else: b.inputs["Roughness"].default_value = rough
    if isinstance(metal, str): t.links.new(tex(metal), b.inputs["Metallic"])
    else: b.inputs["Metallic"].default_value = metal
    if nrm:
        n = t.nodes.new("ShaderNodeNormalMap"); t.links.new(tex(nrm), n.inputs["Color"]); t.links.new(n.outputs[0], b.inputs["Normal"])
    if op:
        c = t.nodes.new("ShaderNodeMath"); c.operation = "GREATER_THAN"; c.inputs[1].default_value = .5; t.links.new(tex(op), c.inputs[0]); t.links.new(c.outputs[0], b.inputs["Alpha"])
    return m


def finish(bm, name, mesh, coll, mats, origin, uv=None, bevel=0, smooth=30):
    """bmesh in vehicle space -> object with its origin at `origin`."""
    o = V(origin); bmesh.ops.translate(bm, verts=bm.verts, vec=-o); bm.normal_update()
    lay = bm.loops.layers.uv.verify() if uv is None else None
    if lay:                       # box projection: 3 texture repeats per metre, more on small bright parts so that their surface shows
        k = 14 if coll == "FASTENERS" else 6 if mats[0] in ("zinc", "steel") else 3
        for f in bm.faces:
            ax = max(range(3), key=lambda i: abs(f.normal[i])); a, b = [i for i in range(3) if i != ax]
            for l in f.loops: l[lay].uv = ((l.vert.co[a] + o[a]) * k, (l.vert.co[b] + o[b]) * k)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(material(m))
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(smooth))
    ob = bpy.data.objects.new(name, me); ob.location = o; ob["bng_mesh"] = "usgrappler_" + mesh
    bpy.data.collections[coll].objects.link(ob)
    if bevel:
        if "worn" not in mats and "black" in mats: me.materials.append(material("worn"))
        b = ob.modifiers.new("Bevel", "BEVEL"); b.width = bevel; b.segments = 1; b.limit_method = "ANGLE"; b.angle_limit = math.radians(35); b.harden_normals = True
        if "black" in mats: b.material = len(me.materials) - 1      # paint worn off along the edges
    return ob


def solid(name, mesh, coll, mat, poly, axis, t, holes=(), bevel=.0012, origin=None):
    """Plate or extrusion: outline (3D points in one plane) with round holes [(centre, radius)], thickness t along axis."""
    a = V(axis).normalized(); pts = [V(p) for p in poly]
    nrm = sum((pts[i].cross(pts[(i + 1) % len(pts)]) for i in range(len(pts))), V())
    if nrm.dot(a) < 0: pts.reverse()
    u = a.orthogonal().normalized(); w = a.cross(u); loops = [pts]
    for c, r in holes: loops.append([V(c) - a * (V(c) - pts[0]).dot(a) + (u * math.cos(-k * math.tau / 14) + w * math.sin(-k * math.tau / 14)) * r for k in range(14)])
    flat = [V((p.dot(u), p.dot(w), 0)) for lp in loops for p in lp]; tri = geometry.tessellate_polygon([[V((p.dot(u), p.dot(w), 0)) for p in lp] for lp in loops])
    allp = [p for lp in loops for p in lp]; bm = bmesh.new()
    top = [bm.verts.new(p + a * t / 2) for p in allp]; bot = [bm.verts.new(p - a * t / 2) for p in allp]
    for q in tri:
        if (flat[q[1]] - flat[q[0]]).cross(flat[q[2]] - flat[q[0]]).z < 0: q = q[::-1]
        bm.faces.new([top[i] for i in q]); bm.faces.new([bot[i] for i in q[::-1]])
    k = 0
    for lp in loops:
        n = len(lp)
        for i in range(n): bm.faces.new([bot[k + i], bot[k + (i + 1) % n], top[k + (i + 1) % n], top[k + i]])
        k += n
    return finish(bm, name, mesh, coll, [mat], origin or sum(pts, V()) / len(pts), bevel=bevel)


def box(name, mesh, coll, mat, c, size, rot=None, bevel=.0015):
    R = rot or Matrix.Identity(3); c = V(c); hx, hy, hz = (s / 2 for s in size)
    return solid(name, mesh, coll, mat, [c + R @ V(p) for p in ((-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0))], R @ V((0, 0, 1)), size[2], bevel=bevel, origin=c)


def lathe(name, mesh, coll, mat, a, b, prof, seg=18, bevel=0):
    """Turned part between a and b. prof = [(position 0..1, radius)]."""
    a, b = V(a), V(b); d = (b - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); bm = bmesh.new(); rings = []
    for s, r in prof: rings.append([bm.verts.new(a + (b - a) * s + (u * math.cos(i * math.tau / seg) + w * math.sin(i * math.tau / seg)) * r) for i in range(seg)])
    for p, q in zip(rings, rings[1:]):
        for i in range(seg): bm.faces.new([p[i], p[(i + 1) % seg], q[(i + 1) % seg], q[i]])
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return finish(bm, name, mesh, coll, [mat], a, bevel=bevel)


def tube(name, mesh, coll, mat, a, b, r, seg=18): return lathe(name, mesh, coll, mat, a, b, [(0, r), (1, r)], seg)


def sweep(name, mesh, coll, mat, pts, r, seg=8, jitter=0, closed=False, origin=None):
    """Round bar, cable or weld bead along a path."""
    pts = [V(p) for p in pts]; n = len(pts); bm = bmesh.new(); rings = []; u = None
    for i, p in enumerate(pts):
        d = ((pts[(i + 1) % n] if closed or i < n - 1 else p) - (pts[i - 1] if closed or i else p)).normalized()
        u = (d.orthogonal() if u is None else u - d * u.dot(d)).normalized(); w = d.cross(u); q = r * (1 + random.uniform(-jitter, jitter))
        rings.append([bm.verts.new(p + (u * math.cos(k * math.tau / seg) + w * math.sin(k * math.tau / seg)) * q) for k in range(seg)])
    for i in range(n if closed else n - 1):
        p, q = rings[i], rings[(i + 1) % n]
        sh = min(range(seg), key=lambda s: (q[s].co - p[0].co).length) if closed and i == n - 1 else 0
        for k in range(seg): bm.faces.new([p[k], p[(k + 1) % seg], q[(k + 1 + sh) % seg], q[(k + sh) % seg]])
    if not closed: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(bm, name, mesh, coll, [mat], origin or pts[0], smooth=60)


def weld(name, mesh, a, b, r=.0035):
    a, b = V(a), V(b); k = max(3, int((b - a).length / .007)); return sweep(name, mesh, "DETAILS", "black", [a.lerp(b, i / k) for i in range(k + 1)], r, 6, .28)


def ring(name, mesh, coll, c, axis, R, r=.0035, sq=1.0, mat="zinc", up=(0, 0, 1)):
    """Ring; sq < 1 flattens it into a rectangular link."""
    d = V(axis).normalized(); u = (V(up) - d * V(up).dot(d)).normalized(); w = d.cross(u); pts = []
    for i in range(20):
        a = i * math.tau / 20; cx, sx = math.cos(a), math.sin(a)
        if sq < 1: e = .45; cx, sx = math.copysign(abs(cx) ** e, cx), math.copysign(abs(sx) ** e, sx)
        pts.append(V(c) + u * cx * R + w * sx * R * sq)
    return sweep(name, mesh, coll, mat, pts, r, 6, closed=True, origin=c)


def thread(name, mesh, c, axis, r, length, mat="zinc", pitch=.0016):
    """Threaded end that sticks out of a nut."""
    c, a = V(c), V(axis).normalized(); n = max(2, int(length / pitch)); prof = [q for i in range(n) for q in ((i / n, r * .86), ((i + .5) / n, r))] + [(1 - .2 / n, r * .86), (1, r * .74)]
    lathe(name + "_thread", mesh, "FASTENERS", mat, c, c + a * length, prof, 10)


def bolt(name, mesh, c, axis, r=.008, mat="zinc", washer=True, head="hex", stud=0.0):
    """Screw head with washer. r = half the width across flats, roughly. stud > 0: a nut with that much thread standing out."""
    c, a = V(c), V(axis).normalized(); k = .0025 if washer else 0; big = washer and r >= .0065 and mat == "zinc"
    if washer: lathe(name + "_washer", mesh, "FASTENERS", mat, c - a * .001, c + a * k, [(0, r * 1.62), (.8, r * 1.62), (1, r * 1.54)], 24)
    if big:                       # spring washer: an open ring, cut at an angle
        u = a.orthogonal().normalized(); w = a.cross(u); q = [c + a * (k + .0007 + .0005 * i / 14) + (u * math.cos(.2 + i * 5.95 / 14) + w * math.sin(.2 + i * 5.95 / 14)) * r * 1.13 for i in range(15)]
        sweep(name + "_spring", mesh, "FASTENERS", "steel", q, r * .13, 5); k += .0019
    h = r * 1.1
    if head == "hex":
        lathe(name, mesh, "FASTENERS", mat, c + a * k, c + a * (k + h), [(0, r * 1.1), (.80, r * 1.1), (.93, r * 1.0), (1, r * .90)], 6)
        if stud: thread(name, mesh, c + a * (k + h * .9), a, r * .58, stud, mat)
        elif big: ring(name + "_rim", mesh, "FASTENERS", c + a * (k + h), a, r * .76, r * .045, mat=mat, up=a.orthogonal())      # raised rim round the dished top of the head
    else:                         # button head with a socket for a hex key
        lathe(name, mesh, "FASTENERS", mat, c + a * k, c + a * (k + h * .6), [(0, r * 1.05), (.35, r * 1.02), (.75, r * .82), (1, r * .56)], 16)
        lathe(name + "_socket", mesh, "FASTENERS", "rubber", c + a * (k + h * .55), c + a * (k + h * .6 + .00015), [(0, r * .40), (1, r * .40)], 6)


# ---- webbing ------------------------------------------------------------------------------------
def strap(name, mesh, coll, mat, pts, side, width, t=.004, v0=0.0, pleat=0.0, pleats=0, sub=1, layers=1, scale=1.0):
    """Flat webbing through pts; side = width direction at each point. UV: u across, v along the strap.
    scale = real length / packed length. pleat = height of the accordion folds sewn into it."""
    pts = [V(p) for p in pts]; side = [V(s).normalized() for s in side]; P, S, L, l = [], [], [], 0
    for i in range(len(pts) - 1):
        for k in range(sub):
            f = k / sub; P.append(pts[i].lerp(pts[i + 1], f)); S.append(side[i].lerp(side[i + 1], f).normalized()); L.append(l + (pts[i + 1] - pts[i]).length * f)
        l += (pts[i + 1] - pts[i]).length
    P.append(pts[-1]); S.append(side[-1]); L.append(l); bm = bmesh.new(); uv = bm.loops.layers.uv.verify(); rows = []; n = len(P)
    for i, p in enumerate(P):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); nr = d.cross(S[i]).normalized()
        if pleats: p = p + nr * pleat * math.sin(L[i] / l * pleats * math.tau) * min(1, 12 * L[i] / l, 12 * (1 - L[i] / l))
        w, h = S[i] * width / 2, nr * t / 2
        rows.append([bm.verts.new(p + w * a + h * b) for a, b in ((-1, -.35), (-.93, -1), (.93, -1), (1, -.35), (1, .35), (.93, 1), (-.93, 1), (-1, .35))])
    U = (0, .035, .965, 1, 1, .965, .035, 0); vs = scale / width
    for i in range(n - 1):
        for k in range(8):
            j = (k + 1) % 8; f = bm.faces.new([rows[i][k], rows[i + 1][k], rows[i + 1][j], rows[i][j]])
            for lp, (uu, vv) in zip(f.loops, ((U[k], L[i]), (U[k], L[i + 1]), (U[j], L[i + 1]), (U[j], L[i]))): lp[uv].uv = (uu, v0 + vv * vs)
    for r, rev in ((rows[0], False), (rows[-1], True)):
        f = bm.faces.new(r[::-1] if rev else r)
        for lp in f.loops: lp[uv].uv = (.5, v0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(bm, name, mesh, coll, [mat], pts[0], uv=True, smooth=50)


def decal(name, mesh, coll, mat, c, ax, up, w, h, uvr=(0, 0, 1, 1), two=True):
    """Flat picture: stitching or label."""
    c, a, b = V(c), V(ax).normalized() * w / 2, V(up).normalized() * h / 2; bm = bmesh.new(); uv = bm.loops.layers.uv.verify(); n = a.cross(b).normalized()
    f = bm.faces.new([bm.verts.new(c + a * i + b * j) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); u0, v0, u1, v1 = uvr
    for l, q in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): l[uv].uv = q
    return finish(bm, name, mesh, coll, [mat], c, uv=True)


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


# ---- net -----------------------------------------------------------------------------------------
W = .050                          # webbing width, reported "two inch"
TILT = math.radians(38)           # the straps hang partly on edge


def net_dirs(r):
    """Directions of the net surface at rung r in the packed pose: towards the next rung, and 'up' once it is spread."""
    fw = (N[f"ugn{r+1}_{G.MID}"] - N[f"ugn{r}_{G.MID}"] if r < G.ROWS - 1 else N[f"ugn{r}_{G.MID}"] - N[f"ugn{r-1}_{G.MID}"]).normalized(); return fw, V((1, 0, 0)).cross(-fw).normalized()


def build_net():
    last = G.ROWS - 1; C = "ARRESTING_NET"
    for r in range(G.ROWS):
        fw, up = net_dirs(r); side = (fw * math.cos(TILT) + up * math.sin(TILT)); lead = r == last; w, t = (W * 1.06, .010) if lead else (W, .0045)
        p = [N[f"ugn{r}_{c}"] for c in range(G.COLS)]
        strap(f"Net_Rung{r}_Middle", f"net_rung{r}", C, "net", p[2:-2], [side] * (G.COLS - 4), w, t, sub=2)
        for e, i in ((0, 2), (G.END, G.END - 2)):
            sd = "R" if e == 0 else "L"; M = f"net_end{r}_{e}"; d = (p[i] - p[e]).normalized(); k = 2 * G.CELL_X / (p[i] - p[e]).length; sw = (side - d * side.dot(d)).normalized(); nr = d.cross(sw).normalized()
            strap(f"Net_Rung{r}_End_{sd}", M, C, "net", [p[e], p[i]], [side, side], w, t, sub=4, scale=k)
            strap(f"Net_Rung{r}_SewnLoop_{sd}", M, C, "net", [p[e] + nr * (t * .9), p[e].lerp(p[i], .46) + nr * (t * .9)], [side, side], w * .97, .0035, sub=2, scale=k)
            for s in (-1, 1): decal(f"Net_Rung{r}_Stitch_{sd}{s}", M, C, "stitch", p[e].lerp(p[i], .27) + nr * s * (t / 2 + (.0045 if s > 0 else .0006)), d * s, sw, .055 / k, w * .78)
            ring(f"Net_Ring{r}_{sd}", M, C, p[e], sw, .030, .0034, .62, up=d)
            if lead:
                for j, f in enumerate((.35, .75)): ring(f"Net_LeadTie{j}_{sd}", M, C, p[e].lerp(p[i], f), d, w * .60, .0016, .17, "steel", up=sw)
                out = (V((-1, 0, 0)) if e == 0 else V((1, 0, 0)))
                ring(f"Net_CornerRing_{sd}", M, C, p[e] - d * .040, fw.cross(d), .018, .004, up=d)
                sweep(f"Net_SnapHook_{sd}", M, C, "zinc", [p[e] - d * s + up * o for s, o in ((.050, .0), (.058, .012), (.082, .013), (.104, .006), (.108, -.004), (.090, -.011), (.066, -.009), (.056, -.002))], .0036, 7, closed=True)
                lathe(f"Net_SnapSwivel_{sd}", M, C, "steel", p[e] - d * .106, p[e] - d * .125, [(0, .007), (.5, .007), (1, .004)], 12)
            if not lead:
                q = N[f"ugn{r+1}_{e}"]; f2, u2 = (q - p[e]).normalized(), up; sx = V((1 if e == 0 else -1, 0, 0)); sw2 = (sx * math.cos(TILT) + up * math.sin(TILT)); sw2 = (sw2 - f2 * sw2.dot(f2)).normalized(); n2 = f2.cross(sw2).normalized(); M2 = f"net_side{r}_{e}"
                strap(f"Net_SideStrap{r}_{sd}", M2, C, "net", [p[e], q], [sw2, sw2], W * .96, .0055, sub=4)
                for s in (-1, 1): decal(f"Net_SideStitch{r}_{sd}{s}", M2, C, "stitch", p[e].lerp(q, .5) + n2 * s * .0035, f2 * s, sw2, .085, W * .76, (0, 0, 2, 1))
        if lead:
            for c in range(2, G.COLS - 3):
                d = (p[c + 1] - p[c]).normalized(); ring(f"Net_LeadTie_{c}", f"net_rung{r}", C, p[c].lerp(p[c + 1], .5), d, w * .60, .0016, .17, "steel", up=side)
    for e in (0, G.END):
        a, m, b = (N[f"ugt{G.SEGS}_0"] + N[f"ugt{G.SEGS}_1"]) / 2, N[f"ugy{e}"], N[f"ugy{e}b"]; c = N[f"ugn0_{e}"]; sd = "R" if e == 0 else "L"
        k = G.TAIL / ((m - a).length + (b - m).length + (c - b).length); sw = V((0, 1, .25)); d = (b - a).normalized(); s0 = (sw - d * sw.dot(d)).normalized(); d2 = (c - b).normalized(); s1 = (sw - d2 * sw.dot(d2)).normalized()
        strap(f"Net_RearLoop_{sd}", f"net_tail{e}", C, "net", [a, m, b], [s0, s0, s0], W, .004, sub=4, scale=k); strap(f"Net_RearLoopEnd_{sd}", f"net_loop{e}", C, "net", [b, c], [s1, s1], W, .004, sub=6, scale=k)
        decal(f"Net_RearStitch_{sd}", f"net_loop{e}", C, "stitch", b.lerp(c, .7) + d2.cross(s1).normalized() * .003, d2, s1, .05 / k, W * .76)


def build_tether():
    for i in range(G.SEGS):
        a, b = ((N[f"ugt{j}_0"] + N[f"ugt{j}_1"]) / 2 for j in (i, i + 1))
        strap(f"Tether_Segment{i:02d}", f"tether{i}", "TETHER", "tether", [a, b], [(0, 1, 0)] * 2, .051, .0046, v0=i * G.EXTENDED / G.SEGS / .051, pleat=.0013, pleats=7, sub=42, scale=2.0)
        for s in (-1, 1):         # seams that hold the accordion folds
            sweep(f"Tether_Seam{i:02d}_{s}", f"tether{i}", "TETHER", "thread", [a.lerp(b, k / 14) + V((0, s * .0235, .0026 * (1 if k % 2 else -1))) for k in range(15)], .0007, 4)
    a = (N[f"ugt{G.SEGS}_0"] + N[f"ugt{G.SEGS}_1"]) / 2; M = f"tether{G.SEGS-1}"
    ring("Tether_EndRing", M, "TETHER", a, (1, 0, 0), .030, .0045, .5, "steel", up=(0, 1, 0))
    a = (N["ugt0_0"] + N["ugt0_1"]) / 2; ring("Tether_ReleaseRing", "tether0", "TETHER", a + V((-.004, 0, 0)), (1, 0, 0), .029, .004, .45, "steel", up=(0, 1, 0))
    y = (G.RAIL_Y[0] + G.RAIL_Y[1]) / 2; z0, z1 = G.PACK_TOP - G.PACK_STEP * G.SEGS / 2 - .004, G.PACK_TOP + .003
    for i, x in enumerate((-.215, -.135, -.055)):    # cotton ties round the bundle; they go when the strap is pulled out
        ring(f"Tether_PackTie{i}", "packties", "TETHER", (x, y, (z0 + z1) / 2), (1, 0, 0), .030, .0012, (z1 - z0) / .060 + .03, "thread", up=(0, 1, 0))
    for lo, sx in (("r", -1), ("l", 1)):             # short steel cable on the arm tip, lying in the channel; the net hook clips to its eye
        top = (N["uga4" + lo] + N["uga5" + lo]) / 2 + V((-sx * .006, 0, -.01)); low = top + V((-sx * .03, .012, -G.HOOK))
        pts = [top.lerp(low, k / 10) + V((0, .010 * math.sin(k / 10 * math.pi), 0)) for k in range(11)]
        sweep(f"Cable_{lo.upper()}", f"cord_{lo}", "ARRESTING_NET", "steel", pts, .0026, 6); ring(f"Cable_Eye_{lo.upper()}", f"cord_{lo}", "ARRESTING_NET", low - V((0, 0, .012)), (0, 1, 0), .012, .0026, mat="steel")
        for f in (0, 1): lathe(f"Cable_Ferrule_{lo.upper()}{f}", f"cord_{lo}", "FASTENERS", "zinc", pts[1 if f == 0 else 8], pts[2 if f == 0 else 9], [(0, .0048), (1, .0048)], 10)


# ---- collision and distance versions (Blender only, see docs/BLENDER_MODEL.md) -------------------
def build_extra():
    J = G.nodes()
    f, a, tip = G.plates(); tri = {"Collision_Frame": f, "Collision_Arms": a, "Collision_Tips": tip["r"] + tip["l"]}
    for name, ts in tri.items():
        ids = sorted({n for t in ts for n in t}); me = bpy.data.meshes.new(name); me.from_pydata([N[n] for n in ids], [], [[ids.index(n) for n in t] for t in ts]); ob = bpy.data.objects.new(name, me); ob.display_type = "WIRE"; ob.hide_render = True; bpy.data.collections["COLLISION"].objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    for m in ("usgrappler_frame", "usgrappler_arms", "usgrappler_arm_slide"):
        bm = bmesh.new()
        for ob in [o for o in bpy.data.objects if o.get("bng_mesh") == m and o.users_collection[0].name in ("FRAME", "MOUNTING", "ARMS", "NET_STORAGE")]:
            tmp = ob.data.copy(); tmp.transform(ob.matrix_world); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        me = bpy.data.meshes.new(m + "_LOD1"); bm.to_mesh(me); bm.free(); me.materials.append(material("black")); ob = bpy.data.objects.new(m + "_LOD1", me); ob.hide_render = True; bpy.data.collections["LOD"].objects.link(ob)


def write_materials():
    """BeamNG PBR materials (version 1.5) from the same table, so Blender and the game agree."""
    import json
    web = f"/vehicles/common/{G.PREFIX}/{G.PREFIX}_"; out = {}
    for name, (base, nrm, rough, metal, op) in MATS.items():
        s = {"baseColorMap": web + base} if isinstance(base, str) else {"baseColorFactor": [*base, 1]}
        if nrm: s["normalMap"] = web + nrm
        if isinstance(rough, str): s["roughnessMap"] = web + rough
        else: s["roughnessFactor"] = rough
        if isinstance(metal, str): s["metallicMap"] = web + metal
        else: s["metallicFactor"] = metal
        m = {"name": f"{G.PREFIX}_{name}", "mapTo": f"{G.PREFIX}_{name}", "class": "Material", "version": 1.5, "materialTag0": "beamng", "materialTag1": "vehicle", "dynamicCubemap": True, "translucentBlendOp": "None"}
        if op: s["opacityMap"] = web + op; m.update(alphaTest=True, alphaRef=110)
        if name in ("perf", "stitch", "label", "net", "tether", "red"): m["doubleSided"] = True
        out[m["name"]] = {**m, "Stages": [s, {}, {}, {}]}
    open(os.path.join(TEX, "main.materials.json"), "w", newline="\n").write(json.dumps(out, indent=2) + "\n")


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "METERS"
    for c in COLLECTIONS: sc.collection.children.link(bpy.data.collections.new(c))
    build_frame(); build_pins(); build_arms(); build_tips(); build_struts(); build_net(); build_tether(); build_extra()
    for c in ("COLLISION", "LOD"): bpy.context.view_layer.layer_collection.children[c].hide_viewport = True


if __name__ == "__main__":
    build(); write_materials()
    tris = export_dae.export(os.path.join(TEX, f"{G.PREFIX}.dae"), G.PREFIX)
    want = {"usgrappler_" + m for m, _ in G.flexbodies()}
    print("MISSING", sorted(want - set(tris)), "EXTRA", sorted(set(tris) - want))
    print("TRIS", sum(tris.values()), {k: v for k, v in sorted(tris.items(), key=lambda q: -q[1])[:8]}, "objects", len(bpy.data.objects))
    if "--render" in sys.argv:
        import render_views; render_views.run()
    os.makedirs(os.path.dirname(BLEND), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, relative_remap=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()

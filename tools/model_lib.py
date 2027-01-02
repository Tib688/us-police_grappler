"""Shapes, materials and webbing used by the Blender model (tools/model_unit.py, tools/model_net.py)."""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector as V, Matrix, geometry
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import grappler_spec as G
ROOT = os.path.normpath(os.path.join(HERE, ".."))
TEX = os.path.join(ROOT, "vehicles", "common", "usgrappler_tib688")
BLEND = os.path.join(ROOT, "art", "blender", "usgrappler_tib688.blend")
PY, PZ = G.PY, G.PZ
N = {k: V(p) for d in G.nodes().values() for k, p in d.items()}
random.seed(688)
COLLECTIONS = ["FRAME", "MOUNTING", "ARMS", "PIVOTS", "ACTUATORS", "NET_STORAGE", "ARRESTING_NET", "TETHER", "FASTENERS", "DETAILS", "COLLISION", "LOD"]
MATS = {  # name: (base color or texture, normal, roughness, metallic, opacity)
    "unit": ("unit_b.color.png", "unit_n.normal.png", "unit_r.data.png", "unit_m.data.png", None),      # all steel parts, painted by atlas.py
    "mount": ("mount_b.color.png", "mount_n.normal.png", "mount_r.data.png", "mount_m.data.png", None),
    "black": ("powder_b.color.png", "powder_n.normal.png", "powder_r.data.png", "powder_m.data.png", None), "worn": ((.05, .05, .05), "powder_n.normal.png", .5, .0, None),
    "perf": ("powder_b.color.png", "powder_n.normal.png", "powder_r.data.png", .0, "perf_o.data.png"), "zinc": ("steel_b.color.png", "steel_n.normal.png", "steel_r.data.png", .8, None),
    "steel": ("chrome_b.color.png", "steel_n.normal.png", "chrome_r.data.png", .9, None), "cable": ("steel_b.color.png", "web_n.normal.png", "steel_r.data.png", .85, None), "weld": ("powder_b.color.png", "powder_n.normal.png", "powder_r.data.png", "powder_m.data.png", None), "rubber": ((.018, .018, .018), "powder_n.normal.png", .82, .0, None),
    "plastic": ((.022, .022, .024), "powder_n.normal.png", .55, .0, None), "net": ("net_b.color.png", "web_n.normal.png", "web_r.data.png", .0, None),
    "tether": ("tether_b.color.png", "web_n.normal.png", "web_r.data.png", .0, None), "red": ("red_b.color.png", "web_n.normal.png", "web_r.data.png", .0, None),
    "stitch": ("stitch_b.color.png", None, .8, .0, "stitch_o.data.png"), "thread": ((.72, .72, .69), None, .85, .0, None), "mark": ((.62, .36, .03), None, .55, .0, None), "label": ("label_b.color.png", None, .45, .0, None)}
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
        b = ob.modifiers.new("Bevel", "BEVEL"); b.width = bevel; b.segments = 2 if bevel >= .0015 else 1; b.limit_method = "ANGLE"; b.angle_limit = math.radians(35); b.harden_normals = True
        if "black" in mats: b.material = len(me.materials) - 1      # paint worn off along the edges
    return ob


def solid(name, mesh, coll, mat, poly, axis, t, holes=(), bevel=.0012, origin=None):
    """Plate or extrusion: outline (3D points in one plane) with holes, thickness t along axis."""
    a = V(axis).normalized(); pts = [V(p) for p in poly]
    nrm = sum((pts[i].cross(pts[(i + 1) % len(pts)]) for i in range(len(pts))), V())
    if nrm.dot(a) < 0: pts.reverse()
    u = a.orthogonal().normalized(); w = a.cross(u); loops = [pts]
    for h in holes:               # (centre, radius), (centre, radius, half length vector of a slot) or a list of points
        if isinstance(h, list):
            q = [V(x) for x in h]; m = sum((q[i].cross(q[(i + 1) % len(q)]) for i in range(len(q))), V()); loops.append(q[::-1] if m.dot(a) > 0 else q); continue
        c, rad, half = V(h[0]), h[1], V(h[2]) if len(h) > 2 else V(); g = 20 if rad > .008 else 12; c = c - a * (c - pts[0]).dot(a); cs = [(u * math.cos(-k * math.tau / g) + w * math.sin(-k * math.tau / g)) * rad for k in range(g)]
        loops.append([c + q + (half if q.dot(half) > 1e-9 else -half) for q in cs])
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
        u = (d.orthogonal() if u is None else u - d * u.dot(d)).normalized(); w = d.cross(u); q = (r[i] if isinstance(r, list) else r) * (1 + random.uniform(-jitter, jitter))
        rings.append([bm.verts.new(p + (u * math.cos(k * math.tau / seg) + w * math.sin(k * math.tau / seg)) * q) for k in range(seg)])
    for i in range(n if closed else n - 1):
        p, q = rings[i], rings[(i + 1) % n]
        sh = min(range(seg), key=lambda s: (q[s].co - p[0].co).length) if closed and i == n - 1 else 0
        for k in range(seg): bm.faces.new([p[k], p[(k + 1) % seg], q[(k + 1 + sh) % seg], q[(k + sh) % seg]])
    if not closed: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(bm, name, mesh, coll, [mat], origin or pts[0], smooth=60)


def weld(name, mesh, a, b, r=.0036):
    """Fillet weld: overlapping ripples, a little uneven."""
    a, b = V(a), V(b); k = max(4, int((b - a).length / .0032)); return bead(name, mesh, [a.lerp(b, i / k) for i in range(k + 1)], r)


def bead(name, mesh, pts, r=.0036, closed=False, origin=None):
    pts = [V(p) for p in pts]; n = len(pts); R = [r * (.84 if i % 2 else 1.06) * random.uniform(.93, 1.07) for i in range(n)]
    if not closed: R[0] *= .6; R[-1] *= .6
    return sweep(name, mesh, "DETAILS", "weld", pts, R, 6, closed=closed, origin=origin)


def weld_ring(name, mesh, c, axis, R, r=.0034):
    d = V(axis).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); n = 2 * int(math.pi * R / .0034); return bead(name, mesh, [V(c) + (u * math.cos(i * math.tau / n) + w * math.sin(i * math.tau / n)) * R for i in range(n)], r, True, c)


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


def hexagon(name, mesh, mat, c, a, r, h, bore=0.0):
    """Hexagon with the chamfer of a real one: a cone cuts its corners. r = half the width across flats."""
    c, a = V(c), V(a).normalized(); u = a.orthogonal().normalized(); w = a.cross(u); seg = 18; bm = bmesh.new(); rows = [[], [], [], []]; turn_ = random.uniform(0, 1)
    for i in range(seg):
        t = i * math.tau / seg; rh = r / math.cos((t + math.pi / 6) % (math.pi / 3) - math.pi / 6); d = u * math.cos(t + turn_) + w * math.sin(t + turn_)
        zc = (rh - r * .94) * .58
        for k, (q, z) in enumerate(((rh, 0), (rh, h - zc), (r * .94, h), (max(bore, r * .80), h - .0004 if not bore else h))): rows[k].append(bm.verts.new(c + d * q + a * z))
    for p, q in zip(rows, rows[1:]):
        for i in range(seg): bm.faces.new([p[i], p[(i + 1) % seg], q[(i + 1) % seg], q[i]])
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    return finish(bm, name, mesh, "FASTENERS", [mat], c, smooth=25)


def bolt(name, mesh, c, axis, r=.008, mat="zinc", washer=True, head="hex", stud=0.0):
    """Screw head on its washer. r = half the width across flats. stud > 0: a nut with that much thread standing out."""
    c, a = V(c), V(axis).normalized(); k = 0
    if washer:
        k = max(.0016, r * .2); lathe(name + "_washer", mesh, "FASTENERS", mat, c - a * .001, c + a * k, [(0, r * 1.72), (.85, r * 1.72), (1, r * 1.64)], 20)
        if r >= .0065 and mat == "zinc": lathe(name + "_spring", mesh, "FASTENERS", "steel", c + a * k, c + a * (k + r * .22), [(0, r * 1.18), (1, r * 1.18)], 16); k += r * .22
    if head == "hex":
        h = r * (1.55 if stud else 1.25); hexagon(name, mesh, mat, c + a * k, a, r, h)
        if stud: thread(name, mesh, c + a * (k + h * .96), a, r * .60, stud, mat)
    else:                         # button head with a socket for a hex key
        h = r * .95; lathe(name, mesh, "FASTENERS", mat, c + a * k, c + a * (k + h), [(0, r * 1.05), (.18, r * 1.05), (.50, r * .96), (.78, r * .78), (.95, r * .52), (.96, r * .40)], 16)
        lathe(name + "_socket", mesh, "FASTENERS", "rubber", c + a * (k + h * .5), c + a * (k + h * .965), [(0, r * .38), (1, r * .38)], 6)


# ---- sheet metal ---------------------------------------------------------------------------------
def fillet(pts, r, k=4, closed=True):
    """Outline or bend line with round corners; r may be one radius or one per corner."""
    pts = [V(p) for p in pts]; n = len(pts); out = []
    for i, p in enumerate(pts):
        q = r[i] if isinstance(r, (list, tuple)) else r
        if q <= 0 or not closed and i in (0, n - 1): out.append(p); continue
        a, b = pts[i - 1] - p, pts[(i + 1) % n] - p; la, lb = a.length, b.length; a.normalize(); b.normalize(); ang = a.angle(b)
        if ang > 3.05: out.append(p); continue
        d = min(q / math.tan(ang / 2), la * .48, lb * .48); q = d * math.tan(ang / 2); m = (a + b).normalized(); c = p + m * (q / math.sin(ang / 2)); s, e = p + a * d - c, p + b * d - c; arc = s.angle(e); nn = s.cross(e).normalized()
        kk = max(1, round(k * arc / 1.57)); out += [c + Matrix.Rotation(arc * j / kk, 3, nn) @ s for j in range(kk + 1)]
    return out


def plate(name, mesh, coll, mat, poly, axis, t, holes=(), r=.008, bevel=.0012): return solid(name, mesh, coll, mat, fillet(poly, r), axis, t, holes, bevel)


def fold(name, mesh, coll, mat, line, axis, length, t=.005, r=.008, bevel=.0010, origin=None):
    """Sheet bent along `line` (its middle), `length` wide along axis."""
    a = V(axis).normalized(); pts = fillet(line, r, 5, closed=False); n = len(pts); L, R = [], []
    for i, p in enumerate(pts):
        d0 = (p - pts[i - 1]).normalized() if i else None; d1 = (pts[i + 1] - p).normalized() if i < n - 1 else None; d = ((d0 or d1) + (d1 or d0)).normalized(); o = d.cross(a) * (t / 2 / max(.5, d.dot(d1 or d0)))
        L.append(p + o); R.append(p - o)
    return solid(name, mesh, coll, mat, L + R[::-1], a, length, bevel=bevel, origin=origin)


def square_tube(name, mesh, coll, mat, a, b, x, w, t=.003, d=None):
    """Hollow section from a to b with round corners; x = direction of its width."""
    a, b = V(a), V(b); ax = (b - a).normalized(); x = (V(x) - ax * V(x).dot(ax)).normalized(); y = ax.cross(x); d = d or w; m = (a + b) / 2
    q = lambda p, e: fillet([m + x * i * (w / 2 - e) + y * j * (d / 2 - e) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], p, 3)
    return solid(name, mesh, coll, mat, q(t * 1.8, 0), ax, (b - a).length, [q(t * .8, t)], bevel=.0008, origin=a)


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



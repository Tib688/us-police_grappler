"""Blender script: builds the grappler meshes, writes a Collada file and preview renders.
Run: blender -b --python tools/build_model.py
Coordinates are BeamNG vehicle space for the pickup (-Y forward). Blender 5.x has no Collada
exporter, so a minimal writer is included. Shapes follow photos of the current unit; there is
no lettering or logo on purpose.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_jbeam as J
OUT = os.path.join(HERE, "..", "mod", "vehicles", "common", "usgrappler_tib688")
PFX = "usgrappler_tib688_"
V = Vector
PY, PZ = J.PIVOT_Y, J.PIVOT_Z
MATS = {"black": ((.018, .018, .02, 1), .48, .6), "perf": ((.018, .018, .02, 1), .48, .6), "net": ((.02, .02, .022, 1), .85, 0),
        "tether": ((.72, .5, .01, 1), .8, 0), "zinc": ((.62, .62, .64, 1), .32, 1), "red": ((.55, .01, .01, 1), .7, 0),
        "stitch": ((.75, .75, .75, 1), .8, 0), "dark": ((.006, .006, .007, 1), .6, .1)}
parts = {}


class Part:
    def __init__(s, name):
        s.name, s.tris = name, []          # (mat, [(co, no, uv)*3])
        parts[name] = s

    def face(s, mat, pts, normal=None, uvs=None, smooth=None):
        pts = [V(p) for p in pts]
        n = normal or (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.length < 1e-9: return
        n = n.normalized()
        if uvs is None:
            ax = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != ax]
            uvs = [(p[a] * 8, p[b] * 8) for p in pts]
        for i in range(1, len(pts) - 1):
            s.tris.append((mat, [(pts[k], smooth[k] if smooth else n, uvs[k]) for k in (0, i, i + 1)]))

    def prism(s, mat, poly, axis, t):
        """Extrude a planar polygon by +-t/2 along axis."""
        a = V(axis).normalized() * t / 2
        poly = [V(p) for p in poly]
        nrm = sum((poly[i].cross(poly[(i + 1) % len(poly)]) for i in range(len(poly))), V())
        if nrm.dot(a) < 0: poly.reverse()
        s.cap(mat, [p + a for p in poly], a); s.cap(mat, [p - a for p in reversed(poly)], -a)
        for i, p in enumerate(poly):
            q = poly[(i + 1) % len(poly)]
            s.face(mat, [p - a, q - a, q + a, p + a])

    def cap(s, mat, pts, n):
        bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p) for p in pts])
        bmesh.ops.triangulate(bm, faces=[f])
        for g in bm.faces:
            vs = [v.co.copy() for v in g.verts]
            if (vs[1] - vs[0]).cross(vs[2] - vs[0]).dot(n) < 0: vs.reverse()
            s.face(mat, vs, normal=V(n))
        bm.free()

    def box(s, mat, c, size, rot=None):
        c, h = V(c), V(size) / 2
        R = rot or Matrix.Identity(3)
        poly = [c + R @ V((sx * h.x, sy * h.y, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        s.prism(mat, poly, R @ V((0, 0, 1)), h.z * 2)

    def tube(s, mat, a, b, r, seg=14, r2=None):
        a, b = V(a), V(b); d = (b - a).normalized(); r2 = r if r2 is None else r2
        u = d.orthogonal().normalized(); w = d.cross(u)
        ring = [u * math.cos(2 * math.pi * i / seg) + w * math.sin(2 * math.pi * i / seg) for i in range(seg + 1)]
        L = (b - a).length
        for i in range(seg):
            n0, n1 = ring[i], ring[i + 1]
            s.face(mat, [a + n0 * r, a + n1 * r, b + n1 * r2, b + n0 * r2], smooth=[n0, n1, n1, n0],
                   uvs=[(i / seg, 0), ((i + 1) / seg, 0), ((i + 1) / seg, L * 4), (i / seg, L * 4)])
        s.cap(mat, [b + n * r2 for n in ring[:-1]], d); s.cap(mat, [a + n * r for n in reversed(ring[:-1])], -d)

    def torus(s, mat, c, axis, R, r, seg=14, sub=6):
        c, d = V(c), V(axis).normalized(); u = d.orthogonal().normalized(); w = d.cross(u)
        def pt(i, j):
            a, b = 2 * math.pi * i / seg, 2 * math.pi * j / sub
            o = u * math.cos(a) + w * math.sin(a); n = o * math.cos(b) + d * math.sin(b)
            return c + o * R + n * r, n
        for i in range(seg):
            for j in range(sub):
                q = [pt(i, j), pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j)]
                n = (q[1][0] - q[0][0]).cross(q[3][0] - q[0][0])
                if n.dot(q[0][1]) < 0: q.reverse()
                s.face(mat, [x[0] for x in q], smooth=[x[1] for x in q])

    def bolt(s, c, axis, r=.011):
        a = V(axis).normalized()
        s.tube("zinc", c, V(c) + a * .004, r * 1.5, 12); s.tube("zinc", V(c) + a * .003, V(c) + a * .013, r, 6)

    def strap(s, mat, pts, side, width, t=.004, vscale=6.0):
        """Flat webbing through points; side = direction of its width at every point."""
        pts = [V(p) for p in pts]; L = 0
        for i in range(len(pts) - 1):
            p, q = pts[i], pts[i + 1]; d = q - p
            w = V(side[i]).normalized() * width / 2; w2 = V(side[i + 1]).normalized() * width / 2
            n = d.cross(w).normalized() * t / 2; L2 = L + d.length
            uv = [(0, L * vscale), (1, L * vscale), (1, L2 * vscale), (0, L2 * vscale)]
            A, B, C, D = p - w, p + w, q + w2, q - w2
            f = [A + n, B + n, C + n, D + n]
            if (f[1] - f[0]).cross(f[2] - f[0]).dot(n) < 0: f, uvf = f[::-1], uv[::-1]
            else: uvf = uv
            s.face(mat, f, uvs=uvf)
            b = [x - 2 * n for x in f][::-1]; s.face(mat, b, uvs=uvf[::-1])
            for P0, P1, o in ((A, D, -w), (B, C, w2)):
                e = [P0 - n, P0 + n, P1 + n, P1 - n]
                if (e[1] - e[0]).cross(e[2] - e[0]).dot(o) < 0: e.reverse()
                s.face(mat, e)
            L = L2


def arm_line(s, off=0.0):
    """Centre line of an arm: (half width, y, z) at distance s, stowed."""
    return J.half_width(s), PY - J.front_offset(s) + .035 + off, PZ + s


def frame():
    p = Part("usgrappler_frame")
    plate = [(PY - .035, PZ - .05), (PY + .09, PZ - .07), (PY + .14, PZ - .03), (PY + .135, .74), (PY + .25, .80), (PY + .205, 1.235),
             (PY + .055, 1.235), (PY + .005, .93), (PY - .04, .70)]
    for sx in (-1, 1):
        x = sx * .497
        p.prism("black", [(x, y, z) for y, z in plate], (1, 0, 0), .008)
        ox = x + sx * .004
        for y, z in ((PY + .05, .50), (PY + .05, .57), (PY + .11, .50), (PY + .11, .57), (PY + .03, .82), (PY + .13, .84), (PY + .09, 1.16), (PY + .10, PZ - .02), (PY + .05, PZ - .03)):
            p.bolt((ox, y, z), (sx, 0, 0))
        p.tube("zinc", (ox, PY, PZ), (ox + sx * .012, PY, PZ), .021, 6)                 # pivot bolt
        p.tube("black", (sx * .455, PY, PZ), (sx * .493, PY, PZ), .032, 18)             # pivot boss
        p.prism("black", [(sx * .45, PY + .03, .35), (sx * .45, PY + .45, .41), (sx * .45, PY + .45, .50), (sx * .45, PY + .12, .47), (sx * .45, PY + .03, .44)], (1, 0, 0), .010)
        p.box("black", (sx * .474, PY + .08, .46), (.045, .09, .05))                    # spacer to the rail bracket
        # safety pin with its red flag
        p.tube("zinc", (ox, PY - .005, .62), (ox + sx * .03, PY - .005, .62), .005, 8); p.torus("zinc", (ox + sx * .04, PY - .005, .61), (1, 0, 0), .013, .002)
        p.strap("red", [(ox + sx * .042, PY - .005, .60), (ox + sx * .05, PY - .01, .54), (ox + sx * .046, PY - .004, .47)], [(0, 1, 0)] * 3, .026, .0015)
        # bright strut beside the pivot
        p.tube("zinc", (sx * .435, PY + .02, PZ + .03), (sx * .435, PY + .075, .60), .009, 10); p.tube("dark", (sx * .435, PY + .045, .47), (sx * .435, PY + .08, .62), .015, 12)
    for y, z, r in ((PY + .13, 1.20, .021), (PY + .115, .80, .021), (PY + .09, .50, .019)):
        p.tube("black", (-.495, y, z), (.495, y, z), r, 16)
    # perforated grille with its two slanted stiffeners
    def perf(z0, z1, y0, y1):
        a = [(-.49, y0, z0), (.49, y0, z0), (.49, y1, z1), (-.49, y1, z1)]
        uv = [(q[0] / .0148, q[2] / (.0148 * 222 / 128)) for q in a]
        p.face("perf", a, uvs=uv); p.face("perf", a[::-1], uvs=uv[::-1])
    perf(.805, 1.195, PY + .125, PY + .14); perf(.70, .795, PY + .13, PY + .125)
    for x0, x1 in ((-.17, -.20), (.17, .20)):
        p.tube("black", (x0, PY + .115, .80), (x1, PY + .128, 1.195), .0085, 8)
    # angled cover shelf over the net bay
    p.prism("black", [(0, PY + .12, .765), (0, PY - .01, .715), (0, PY - .012, .685), (0, PY - .006, .685), (0, PY - .003, .709), (0, PY + .12, .757)], (1, 0, 0), .95)
    # net bay floor and back
    p.prism("black", [(0, PY + .10, .545), (0, PY + .01, .545), (0, PY + .01, .535), (0, PY + .10, .535)], (1, 0, 0), .97)
    p.prism("dark", [(0, PY + .105, .545), (0, PY + .105, .74), (0, PY + .10, .74), (0, PY + .10, .545)], (1, 0, 0), .97)
    # release unit and star knob
    p.box("dark", (.385, PY + .045, .60), (.10, .085, .085)); p.tube("dark", (.385, PY + .003, .60), (.385, PY - .012, .60), .012, 10)
    for i in range(5):
        a = 2 * math.pi * i / 5 + .3; c = V((.385 + .016 * math.cos(a), PY - .018, .60 + .016 * math.sin(a)))
        p.tube("dark", c + V((0, .009, 0)), c - V((0, .007, 0)), .0105, 10)
    p.box("zinc", (.27, PY + .03, .655), (.09, .012, .05), Matrix.Rotation(.45, 3, "Y"))
    # central actuator
    p.tube("dark", (.02, PY + .045, .445), (.24, PY + .045, .445), .029, 18); p.tube("zinc", (-.13, PY + .045, .445), (.02, PY + .045, .445), .011, 12)
    p.tube("dark", (.24, PY + .045, .445), (.262, PY + .045, .445), .024, 18); p.box("black", (-.15, PY + .05, .46), (.035, .05, .07)); p.box("black", (.13, PY + .07, .475), (.05, .035, .05))
    # bottom latch hook
    p.tube("black", (-.46, PY + .04, .345), (.46, PY + .04, .345), .014, 12)
    p.prism("black", [(0, PY + .05, .37), (0, PY - .035, .365), (0, PY - .06, .335), (0, PY - .05, .30), (0, PY - .035, .30), (0, PY - .04, .33), (0, PY - .02, .34), (0, PY + .05, .33)], (1, 0, 0), .03)
    t = Part("usgrappler_tetherpack")
    # accordion-folded tether with its rubber bands
    n = 17
    for i in range(n):
        x = -.27 + .30 * i / (n - 1); w = .0035 * math.sin(i * 2.3)
        t.strap("tether", [(x + w, PY + .035, .565 + .004 * (i % 2)), (x - w, PY + .035, .655 - .003 * (i % 3))], [(0, 1, 0)] * 2, .05, .012)
    for x in (-.215, -.03): t.box("dark", (x, PY + .035, .61), (.006, .056, .1))
    p = t
    p.strap("tether", [(-.40, PY + .03, .60), (-.405, PY - .01, .53), (-.41, PY - .03, .45)], [(1, 0, 0)] * 3, .045)
    p.strap("tether", [(0, PY + .03, .585), (.005, PY - .012, .555), (.01, PY - .02, .47), (.02, PY - .03, .42)], [(1, 0, 0)] * 4, .05)


def arms():
    p = Part("usgrappler_arms")
    T = .006
    def channel(s0, s1, sx, d=.07, w=.038, inset=0.0):
        """Folded channel with its open side facing inwards."""
        a, b = arm_line(s0), arm_line(s1)
        A, B = V((sx * (a[0] - inset), a[1], a[2])), V((sx * (b[0] - inset), b[1], b[2]))
        ax = (B - A).normalized(); y = ax.cross(V((1, 0, 0))).normalized() * d / 2; x = V((-sx, 0, 0))
        mid = (A + B) / 2; L = (B - A).length
        def plate(c, u, v): p.prism("black", [c - u - v, c + u - v, c + u + v, c - u + v], ax, L)
        plate(mid, x * T / 2, y)
        plate(mid + x * w / 2 + y * (1 - T / d), x * w / 2, y.normalized() * T / 2)
        plate(mid + x * w / 2 - y * (1 - T / d), x * w / 2, y.normalized() * T / 2)
        return A, B, ax
    for sx in (-1, 1):
        channel(-.02, J.S_ELBOW + .03, sx)
        A, B, ax = channel(J.S_ELBOW - .09, J.S_TIP, sx, .058, .032, .008)
        e = arm_line(J.S_ELBOW); o = V((sx * (e[0] + .002), e[1], e[2]))
        p.bolt(o + V((0, .012, -.045)), (sx, 0, 0)); p.bolt(o + V((0, -.012, .012)), (sx, 0, 0))
        # small strut across the elbow
        p.tube("zinc", (sx * (e[0] - .03), e[1] + .03, e[2] - .10), (sx * (e[0] - .025), e[1] + .032, e[2] + .09), .006, 8)
        p.tube("dark", (sx * (e[0] - .03), e[1] + .03, e[2] - .13), (sx * (e[0] - .028), e[1] + .031, e[2] - .02), .010, 10)
        for s in (.16, .30): q = arm_line(s); p.bolt((sx * (q[0] + .002), q[1], q[2]), (sx, 0, 0), .008)
        q = arm_line(J.S_TIP)
        p.tube("zinc", (sx * (q[0] - .045), q[1], q[2] - .02), (sx * (q[0] + .006), q[1], q[2] - .02), .007, 10)
    e = arm_line(J.S_ELBOW - .03); p.tube("black", (-e[0], e[1], e[2]), (e[0], e[1], e[2]), .018, 16)
    # front plate: closes the bay when stowed, becomes the tray when down
    a, b = arm_line(.05), arm_line(.30); x = J.half_width(.1) - .012
    yf = -.028
    p.prism("black", [(0, a[1] + yf, a[2]), (0, b[1] + yf, b[2]), (0, b[1] + yf + .03, b[2] + .008), (0, b[1] + yf + .03, b[2] + .003), (0, b[1] + yf + .005, b[2] - .004), (0, a[1] + yf + .005, a[2] + .004), (0, a[1] + yf + .035, a[2] + .006), (0, a[1] + yf + .035, a[2])], (1, 0, 0), x * 2)
    for bx in (-.36, -.18, .18, .36): p.bolt((bx, b[1] + yf - .001, b[2] - .03), (0, -1, 0), .006)
    f = Part("usgrappler_netfold")
    for i in range(6):
        y = a[1] + yf + .014 + i * .0075; w = .80 - .03 * (i % 3)
        f.strap("net", [(-w / 2, y, .575 + .006 * (i % 2)), (0, y, .57 + .005 * (i % 3)), (w / 2, y, .577)], [(0, .1, 1)] * 3, .15 - .01 * (i % 2), .006)


def net():
    p = Part("usgrappler_net")
    def node(r, c):
        s = J.NET_S0 + (J.NET_S1 - J.NET_S0) * r / (J.ROWS - 1)
        return V(((c / (J.COLS - 1) * 2 - 1) * (J.half_width(s) - .03), PY - J.front_offset(s) + .02, PZ + s))
    z = V((0, 0, 1))
    for r in range(J.ROWS):
        last = r == J.ROWS - 1
        p.strap("net", [node(r, c) for c in range(J.COLS)], [V((0, (.35, .8, .25)[(c + r) % 3], 1)) if 0 < c < J.COLS - 1 and not last else z for c in range(J.COLS)], .055 if last else .05, .009 if last else .004)
        for c in range(J.COLS - 1) if last else (0, J.COLS - 2):
            a, b = node(r, c), node(r, c + 1)
            for k in ((.3, .7) if last else ((.2,) if c == 0 else (.8,))):
                q = a.lerp(b, k)
                for h in (0, 1):
                    for dx in (-.012, -.004, .004, .012): p.box("stitch", q + V((dx, (1 if h else -1) * (.0052 if last else .0026), 0)), (.0022, .001, .034))
        for c in (0, J.COLS - 1): p.torus("zinc", node(r, c) + V((0, .006, 0)), (0, 1, 0), .03, .0035, 16, 6)
    for c in (0, J.COLS - 1):
        p.strap("net", [node(r, c) + V((0, .004, 0)) for r in range(J.ROWS)], [V((1, 0, 0))] * J.ROWS, .05)
        for r in range(J.ROWS - 1):
            q = node(r, c).lerp(node(r + 1, c), .5) + V((0, .0068, 0))
            for dz in (-.018, -.006, .006, .018): p.box("stitch", q + V((0, 0, dz)), (.034, .001, .0022))
        e = node(J.ROWS - 1, c); sx = -1 if c == 0 else 1
        p.torus("zinc", e + V((sx * .045, 0, 0)), (0, 1, 0), .016, .004); p.tube("zinc", e + V((sx * .05, 0, -.01)), e + V((sx * .04, .01, -.09)), .005, 8)
    # short folded straps that stay at the tray end
    for sx in (-1, 1):
        a = node(0, 0 if sx < 0 else J.COLS - 1)
        p.strap("net", [a, a + V((-sx * .10, -.012, .03)), a + V((-sx * .20, 0, .09))], [(.3, 0, 1)] * 3, .05)


def strap_piece():
    p = Part("usgrappler_strap")     # 1 m tether piece along +Y, stretched at run time
    p.strap("tether", [(0, 0, 0), (0, .5, 0), (0, 1, 0)], [(1, 0, 0)] * 3, .052, .005)


def write_dae(path, names):
    f = lambda v: f"{v:.5f}".rstrip("0").rstrip(".") if abs(v) > 5e-6 else "0"
    o = ['<?xml version="1.0" encoding="utf-8"?>\n<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">\n<asset><contributor><authoring_tool>build_model.py</authoring_tool></contributor><created>2027-01-01T00:00:00</created><modified>2027-01-01T00:00:00</modified><unit meter="1" name="meter"/><up_axis>Z_UP</up_axis></asset>']
    mats = [m for m in MATS if any(t[0] == m for n in names for t in parts[n].tris)]
    o.append("<library_effects>" + "".join(f'<effect id="{PFX}{m}-effect"><profile_COMMON><technique sid="common"><lambert><diffuse><color sid="diffuse">{" ".join(f(c) for c in MATS[m][0])}</color></diffuse></lambert></technique></profile_COMMON></effect>' for m in mats) + "</library_effects>")
    o.append("<library_materials>" + "".join(f'<material id="{PFX}{m}-material" name="{PFX}{m}"><instance_effect url="#{PFX}{m}-effect"/></material>' for m in mats) + "</library_materials>\n<library_geometries>")
    for n in names:
        pos, nor, uvs, idx = {}, {}, {}, {}
        for m, tri in parts[n].tris:
            for c, no, uv in tri:
                k = [d.setdefault(tuple(round(x, 5) for x in v), len(d)) for d, v in ((pos, c), (nor, no), (uvs, uv))]
                idx.setdefault(m, []).extend(k)
        o.append(f'<geometry id="{n}-mesh" name="{n}"><mesh>')
        for tag, d, k, prm in (("positions", pos, 3, "XYZ"), ("normals", nor, 3, "XYZ"), ("map-0", uvs, 2, "ST")):
            o.append(f'<source id="{n}-mesh-{tag}"><float_array id="{n}-mesh-{tag}-array" count="{len(d) * k}">{" ".join(f(x) for v in d for x in v)}</float_array><technique_common><accessor source="#{n}-mesh-{tag}-array" count="{len(d)}" stride="{k}">{"".join(f"""<param name="{q}" type="float"/>""" for q in prm)}</accessor></technique_common></source>')
        o.append(f'<vertices id="{n}-mesh-vertices"><input semantic="POSITION" source="#{n}-mesh-positions"/></vertices>')
        for m, ix in idx.items():
            o.append(f'<triangles material="{PFX}{m}-material" count="{len(ix) // 9}"><input semantic="VERTEX" source="#{n}-mesh-vertices" offset="0"/><input semantic="NORMAL" source="#{n}-mesh-normals" offset="1"/><input semantic="TEXCOORD" source="#{n}-mesh-map-0" offset="2" set="0"/><p>{" ".join(map(str, ix))}</p></triangles>')
        o.append("</mesh></geometry>")
    o.append('</library_geometries>\n<library_visual_scenes><visual_scene id="Scene" name="Scene">')
    for n in names:
        used = [m for m in mats if any(t[0] == m for t in parts[n].tris)]
        o.append(f'<node id="{n}" name="{n}" type="NODE"><matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix><instance_geometry url="#{n}-mesh" name="{n}"><bind_material><technique_common>' + "".join(f'<instance_material symbol="{PFX}{m}-material" target="#{PFX}{m}-material"><bind_vertex_input semantic="UVMap" input_semantic="TEXCOORD" input_set="0"/></instance_material>' for m in used) + '</technique_common></bind_material></instance_geometry></node>')
    o.append('</visual_scene></library_visual_scenes>\n<scene><instance_visual_scene url="#Scene"/></scene>\n</COLLADA>\n')
    open(path, "w", newline="\n").write("\n".join(o))


def blender_scene(names):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm_mats = {}
    for m, (col, rough, metal) in MATS.items():
        x = bpy.data.materials.new(PFX + m); x.use_nodes = True
        b = x.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
        if m == "perf":
            b.inputs["Alpha"].default_value = .45
        bm_mats[m] = x
    for n in names:
        me = bpy.data.meshes.new(n); vs, fs, mi = [], [], []
        used = list(dict.fromkeys(t[0] for t in parts[n].tris))
        for m, tri in parts[n].tris:
            fs.append((len(vs), len(vs) + 1, len(vs) + 2)); vs += [c for c, _, _ in tri]; mi.append(used.index(m))
        me.from_pydata(vs, [], fs)
        for m in used: me.materials.append(bm_mats[m])
        me.polygons.foreach_set("material_index", mi)
        ob = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(ob)
    sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 1100, 800
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .57, .6, 1)
    for loc, e in (((3, -6, 5), 500), ((-4, -5, 3), 250)):
        l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = 3; lo = bpy.data.objects.new("l", l); lo.location = loc
        lo.rotation_euler = (V((0, PY, .7)) - V(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(lo)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); bpy.context.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
    return sc, cam


def render(sc, cam, name, loc, tgt):
    cam.location = loc; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(HERE, "renders", name); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    frame(); arms(); net(); strap_piece()
    body = ["usgrappler_frame", "usgrappler_tetherpack", "usgrappler_arms", "usgrappler_netfold", "usgrappler_net"]
    write_dae(os.path.join(OUT, "usgrappler_tib688.dae"), body)
    # kept out of vehicles/: meshes in there are loaded for skinning and then draw broken as a TSStatic
    strap_out = os.path.join(OUT, "..", "..", "..", "art", "shapes", "usgrappler_tib688"); os.makedirs(strap_out, exist_ok=True)
    write_dae(os.path.join(strap_out, "usgrappler_strap_tib688.dae"), ["usgrappler_strap"])
    print("TRIS", {n: len(parts[n].tris) for n in parts})
    sc, cam = blender_scene(body); ob = bpy.data.objects
    ob["usgrappler_net"].hide_render = True
    render(sc, cam, "stowed.png", (1.9, -4.9, 1.5), (0, PY, .78))
    ob["usgrappler_net"].hide_render = False; ob["usgrappler_netfold"].hide_render = True
    R = Matrix.Translation((0, PY, PZ)) @ Matrix.Rotation(math.radians(96), 4, "X") @ Matrix.Translation((0, -PY, -PZ))
    for n in ("usgrappler_arms", "usgrappler_net"): ob[n].matrix_world = R
    render(sc, cam, "deployed.png", (2.3, -5.4, 1.9), (0, PY - .35, .5))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "usgrappler_tib688.blend"))

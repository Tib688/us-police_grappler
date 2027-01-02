"""Webbing: the arresting net, modelled flat and in its true size, its folded layers in the tray, and the tether.
The plane of the flat net is y = NET_Y; its +y side is the upper one once the arms are down."""
from model_lib import *

W, T = .050, .0034                # webbing, reported "two inch"; thickness estimated
Y = V((0, 1, 0))
C = "ARRESTING_NET"


def path(name, mesh, mat, pts, side, w=W, t=T, sub=1, v0=0.0, scale=1.0, coll=C):
    """Strap through points with one width direction."""
    return strap(name, mesh, coll, mat, pts, [side] * len(pts) if isinstance(side, V) else side, w, t, v0=v0, sub=sub, scale=scale)


def turn(a, d, n, r, k=5):
    """Half turn of a strap that runs along d, round an edge at a, from the side +n to -n."""
    return [a + d * r * math.sin(i * math.pi / k) + n * r * math.cos(i * math.pi / k) for i in range(k + 1)]


def box_stitch(name, mesh, c, along, across, l, w, off):
    """Sewn field, seen on both faces."""
    n = V(along).cross(V(across)).normalized()
    for i, s in enumerate((-1, 1)):
        a = V(along).normalized() * s
        for k in range(4): decal(f"{name}_{i}{k}", mesh, C, "stitch", V(c) + n * s * (off + .0003) + a * l * (k - 1.5) / 4, a, across, l / 4, w, (k / 4, 0, k / 4 + .25, 1))      # in pieces, so that it bends with the strap


def clip(name, mesh, c, along, across, w, t, size=.013):
    """Folded sheet-metal clip over the front edge of the doubled rung."""
    a, b = V(along).normalized(), V(across).normalized(); n = a.cross(b); g = .0011; h, k = w / 2, t / 2 + .0004
    o = [(-.18, k), (h + .0004, k), (h + .0004, -k), (-.18, -k), (-.18, -k - g), (h + g, -k - g), (h + g, k + g), (-.18, k + g)]
    o = [((-.18 * w if p == -.18 else p), q) for p, q in o]
    solid(name, mesh, C, "steel", [V(c) + b * p + n * q for p, q in o], a, size, bevel=0)
    for s in (-1, 1): lathe(f"{name}_rivet{s}", mesh, C, "zinc", V(c) + b * w * .05 + n * s * (k + g * .8), V(c) + b * w * .05 + n * s * (k + g + .0012), [(0, .0032), (.5, .0030), (1, .0016)], 8)


def snap_hook(name, mesh, a, b):
    """Snap hook from the corner ring a to the cable eye b."""
    d = (b - a).normalized(); s = d.cross(Y).normalized(); L = (b - a).length; q = lambda f, o: a + d * L * f + s * o
    sweep(name + "_Body", mesh, C, "zinc", [q(.86, 0), q(.74, -.0055), q(.52, -.0085), q(.22, -.0080), q(.02, -.0045), q(-.04, .0015), q(.03, .0065), q(.15, .0078)], .0030, 8)
    sweep(name + "_Gate", mesh, C, "steel", [q(.15, .0072), q(.34, .0070), q(.55, .0062), q(.70, .0040)], .0019, 6)
    lathe(name + "_Swivel", mesh, C, "steel", q(.80, 0), q(1.0, 0), [(0, .0058), (.45, .0058), (.5, .0045), (.8, .0045), (1, .0032)], 12)


def build_net():
    last = G.ROWS - 1; n = lambda r, c: N[f"ugn{r}_{c}"]; Z = V((0, 0, 1))
    for r in range(G.ROWS):
        lead = r == last; M = f"net_rung{r}"; t = T * 2.1 if lead else T; w = W * 1.04 if lead else W
        mid = [n(r, c) for c in range(2, G.COLS - 2)]
        path(f"Net_Rung{r}_Middle", M, "net", mid, Z, w, t, 2, v0=2 * G.cell(r) / w)
        for e, sx in ((0, -1), (G.END, 1)):
            sd = "R" if e == 0 else "L"; M2 = f"net_end{r}_{e}"; X = V((sx, 0, 0)); a = n(r, e); inner = n(r, 2 if e == 0 else G.END - 2)
            # the rung goes round the side strap and is sewn back on itself
            edge = a + X * (W / 2 + .003); gap = T + .0012
            top = [inner, inner.lerp(a, .50), inner.lerp(a, .66) + Y * gap * .9, edge + Y * gap] + turn(edge, X, Y, gap)[1:-1]
            back = [edge - Y * gap, inner.lerp(a, .66) - Y * gap * .9, inner.lerp(a, .56) - Y * (T * .5 + t * .5), inner.lerp(a, .20) - Y * (T * .5 + t * .5)]
            path(f"Net_Rung{r}_Loop_{sd}", M2, "net", top + back, Z, w, T if not lead else T * 1.35, 2, v0=-.3)
            if lead: path(f"Net_Rung{r}_Doubler_{sd}", M2, "net", [inner + Y * .0016, inner.lerp(a, .62) + Y * .0018], Z, w, T, 2)
            box_stitch(f"Net_Rung{r}_Stitch_{sd}", M2, inner.lerp(a, .39) - Y * (T * .5), X, Z, .072, w * .80, T * 1.02 + (T * .6 if lead else 0))
            if lead:
                for j, f in enumerate((.02, .30, .58)): clip(f"Net_Clip{j}_{sd}", M2, inner.lerp(a, f) - Y * .0015, X, Z, w, T * 3.2)
                # corner: triangular ring in the loop of the side strap, hook to the cable
                h = N["ugc" + ("r" if e == 0 else "l")]; d = (h - a).normalized(); u = d.cross(Y).normalized(); c0 = a + d * .004
                tri = [c0 + u * .026, c0 - u * .026, c0 + d * .030]; pts = []
                for i in range(3):
                    p, q, s = tri[i - 1], tri[i], tri[(i + 1) % 3]; p1, s1 = q + (p - q).normalized() * .007, q + (s - q).normalized() * .007
                    pts += [p1, (p1 + s1) / 4 + q / 2, s1]
                sweep(f"Net_CornerRing_{sd}", M2, C, "zinc", pts, .0032, 7, closed=True); snap_hook(f"Net_SnapHook_{sd}", M2, c0 + d * .030, h)
            else:                     # side strap in pieces from rung to rung, lying between the two layers of the loop
                b = n(r + 1, e); k = (b - a).normalized() * .012
                path(f"Net_SideStrap{r}_{sd}", f"net_side{r}_{e}", "net", [a - k, b + k], V((1, 0, 0)), W * .98, T * 1.15, 5, v0=r * G.PITCH / W)
                decal(f"Net_SideTag{r}_{sd}", f"net_side{r}_{e}", C, "label", a.lerp(b, .5) + Y * (T * .62), V((1, 0, 0)), Z, .030, .015, (0, 0, .5, 1)) if r == 2 and e == 0 else None
        if lead:
            for c in range(2, G.COLS - 3): clip(f"Net_Clip_{c}", f"net_rung{r}", n(r, c).lerp(n(r, c + 1), .5), V((1, 0, 0)), Z, w, t)
    for e, sx in ((0, -1), (G.END, 1)):        # rear loops: webbing folded double along its length and sewn, so it is narrow and round
        sd = "R" if e == 0 else "L"; a = V(G.YOKE); m, b, c = N[f"ugy{e}"], N[f"ugy{e}b"], n(0, e); d = (c - a).normalized(); s1 = d.cross(Y).normalized(); nn = d.cross(s1)
        k = G.TAIL / (c - a).length
        for name, mesh, p, q in ((f"Net_RearLoop_{sd}", f"net_tail{e}", a + d * .012, b), (f"Net_RearLoopEnd_{sd}", f"net_loop{e}", b, c - d * .010)):
            path(name, mesh, "net", [p, (p + q) / 2, q], s1, .021, .0085, 6, scale=k)
            for s in (-1, 1): sweep(f"{name}_Seam{s}", mesh, C, "thread", [p.lerp(q, h / 24) + s1 * (s * .0062) + nn * (.0046 if h % 2 else .0036) for h in range(25)], .0006, 4)
    a = V(G.YOKE)
    for f, rr in ((0, .0042),): ring("Net_YokeRing", "net_tail0", C, a + V((0, 0, -.004)), (1, 0, 0), .031, rr, .52, "steel", up=(0, 1, 0))


def build_packed():
    """One neat folded layer per rung on the tray."""
    y = V((0, 1, 0)); z = V((0, 0, 1)); hx = .395
    for r in range(G.ROWS):
        M = f"netpack{r}"; s = G.PACK_S + G.PACK_PITCH * r; c = V((0, PY - G.front_offset(s) + .0045, PZ + s)); u = V(G.slide_dir()); nn = u.cross(V((1, 0, 0))); nn = nn if nn.y > 0 else -nn
        t = T * (1.5 if r == G.ROWS - 1 else 1); lay = t + .0008; side = (u + nn * .10).normalized(); pts = []
        for k in range(4):            # four runs, each a little shorter, with round folds
            x0 = (-1 if k % 2 == 0 else 1) * (hx - .006 * k); x1 = -x0 * (.999 - .004 * k); q = c + nn * (lay * (k + .5))
            pts += [q + V((x0, 0, 0)), q + V((x0 * .5, 0, 0)) + nn * .0006, q + V((x1 * .5, 0, 0)) - nn * .0003, q + V((x1, 0, 0))]
            if k < 3: pts += [q + V((x1 + math.copysign(.0035, x1), 0, 0)) + nn * lay * .5]
        path(f"NetPack_Rung{r}", M, "net", pts, side, .0415, t, 1)
        for sx in (-1, 1):
            p = c + nn * lay * 2.1 + V((sx * .25, 0, 0)); ring(f"NetPack_Band{r}_{sx}", M, C, p, (1, 0, 0), .0222, .0011, .30, "rubber", up=u)
            box_stitch(f"NetPack_Stitch{r}_{sx}", M, c + nn * lay * 4.05 + V((sx * .335, 0, 0)), (1, 0, 0), u, .060, .034, .0006)
        if r < G.ROWS - 1:            # side straps folded over from layer to layer
            s2 = s + G.PACK_PITCH; c2 = V((0, PY - G.front_offset(s2) + .0045, PZ + s2))
            for sx in (-1, 1): path(f"NetPack_Side{r}_{sx}", M, "net", [c + nn * lay * 4.4 + V((sx * .375, 0, 0)), (c + c2) / 2 + nn * lay * 5.2 + V((sx * .372, 0, 0)), c2 + nn * lay * 4.4 + V((sx * .375, 0, 0))], V((1, 0, 0)), .044, T, 4)


def build_tether():
    for i in range(G.SEGS):
        a, b = ((N[f"ugt{j}_0"] + N[f"ugt{j}_1"]) / 2 for j in (i, i + 1))
        strap(f"Tether_Segment{i:02d}", f"tether{i}", "TETHER", "tether", [a, b], [(0, 1, 0)] * 2, .050, .0040, v0=i * G.EXTENDED / G.SEGS / .051, pleat=.0011, pleats=9, sub=54, scale=2.0)
        for s in (-1, 1): sweep(f"Tether_Seam{i:02d}_{s}", f"tether{i}", "TETHER", "thread", [a.lerp(b, k / 18) + V((0, s * .0215, .0026 * (1 if k % 2 else -1))) for k in range(19)], .0007, 4)
        if i and i % 2 == 0:          # the fold itself: without it the layers of the pack would end in two cut edges
            lathe(f"Tether_Fold{i:02d}", f"tether{i}", "TETHER", "tether", a - Y * .0250, a + Y * .0250, [(0, .0034), (.04, .0042), (.96, .0042), (1, .0034)], 12)
    a = (N["ugt0_0"] + N["ugt0_1"]) / 2; ring("Tether_ReleaseRing", "tether0", "TETHER", a + V((-.004, 0, 0)), (1, 0, 0), .029, .004, .45, "steel", up=(0, 1, 0))
    y = (G.RAIL_Y[0] + G.RAIL_Y[1]) / 2; z0, z1 = G.PACK_TOP - G.PACK_STEP * G.SEGS / 2 - .004, G.PACK_TOP + .003
    for i, x in enumerate((-.215, -.135, -.055)):    # cotton ties round the bundle; they go when the strap is pulled out
        ring(f"Tether_PackTie{i}", "packties", "TETHER", (x, y, (z0 + z1) / 2), (1, 0, 0), .030, .0012, (z1 - z0) / .060 + .03, "thread", up=(0, 1, 0))


def cable(name, mesh, a, b, sag=.0):
    """Steel cable with a pressed eye at both ends."""
    d = (b - a).normalized(); pts = [a.lerp(b, k / 10) + V((0, 0, -sag * math.sin(k / 10 * math.pi))) for k in range(11)]
    sweep(name, mesh, C, "cable", pts, .0027, 8)
    for i, (p, s) in enumerate(((a, d), (b, -d))): lathe(f"{name}_Ferrule{i}", mesh, "FASTENERS", "zinc", p + s * .012, p + s * .030, [(0, .0040), (.08, .0052), (.35, .0052), (.42, .0044), (.5, .0052), (.92, .0052), (1, .0038)], 12); ring(f"{name}_Eye{i}", mesh, C, p + s * .003, Y, .0085, .0023, mat="cable", up=s)


def build_cables():
    for lo, sx in (("r", -1), ("l", 1)):
        eye = (N["uga4" + lo] * .55 + N["uga5" + lo] * .45) + V((-sx * .010, 0, -.012)); hook = N["ugc" + lo]
        cable(f"Cable_Live_{lo.upper()}", f"net_cord_{lo}", eye, hook)
        cable(f"Cable_Loose_{lo.upper()}", f"cord_{lo}", eye, eye + V((-sx * .022, .006, -G.HOOK)))


def build(): build_net(); build_packed(); build_tether(); build_cables()

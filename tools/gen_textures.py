"""Draws every texture of the mod (own work: no photos, no brand marks).
Run: blender -b --python tools/gen_textures.py      (uses Blender's numpy and text rendering)"""
import bpy, os, math
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vehicles", "common", "usgrappler_tib688")
P = "usgrappler_tib688_"
rng = np.random.default_rng(688)


def save(name, a):
    """a: h x w x 3, 0..1, first row on top."""
    a = np.clip(a if a.ndim == 3 else np.repeat(a[..., None], 3, 2), 0, 1)
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False); im.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), np.float32); px[..., :3] = a[::-1]
    im.pixels.foreach_set(px.ravel()); im.filepath_raw = os.path.join(OUT, P + name); im.file_format = "PNG"; im.save()


def noise(n, scale):
    """Tileable band-limited noise, zero mean, unit deviation."""
    f = np.fft.fft2(rng.standard_normal((n, n))); k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n))
    a = np.real(np.fft.ifft2(f * np.exp(-((k - n / scale) / (n / scale * .6)) ** 2)))
    return (a - a.mean()) / a.std()


def normal(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    l = np.sqrt(dx * dx + dy * dy + 1)
    return np.stack([.5 - .5 * dx / l, .5 + .5 * dy / l, .5 + .5 / l], 2)


def lines(n, count, length, width, along=None):
    """Random straight scratches, 0..1. along: main direction in radians, None for all directions."""
    a = np.zeros((n, n))
    for _ in range(count):
        t = rng.uniform(0, math.pi) if along is None else along + rng.normal(0, .06); s = np.linspace(0, 1, int(length * 2)); l = length * rng.uniform(.3, 1)
        x = rng.uniform(0, n) + np.cos(t) * l * s + rng.normal(0, 3) * s * s; y = rng.uniform(0, n) + np.sin(t) * l * s; g = rng.uniform(.3, 1) * np.sin(math.pi * s) ** .5
        for o in np.arange(-width, width + .5, .5): np.maximum.at(a, ((y + o * np.cos(t)).astype(int) % n, (x - o * np.sin(t)).astype(int) % n), g * (1 - abs(o) / (width + .6)))
    return a


def spots(n, scale, share):
    """Irregular patches that cover about this share of the surface, soft edge, 0..1."""
    a = noise(n, scale) + .55 * noise(n, scale * 3) + .35 * noise(n, max(3, scale / 3)); return np.clip((a - np.quantile(a, 1 - share)) * 2.5, 0, 1)


def rgb(c, gray): return gray[..., None] * np.array(c)


def blend(a, b, k): return a * (1 - k[..., None]) + b * k[..., None]


def powder(n=1024):
    """Black powder coat on a used truck: orange peel, fine scratches, chips down to the steel, road dust in the hollows."""
    peel, grain, dust = noise(n, 11), noise(n, 3), np.clip(noise(n, 210) * .5 + noise(n, 60) * .3 + .2, 0, 1)
    fine, deep, chip = lines(n, 260, 150, .4), lines(n, 16, 260, 1.0), spots(n, 9, .0035)
    bare = np.clip(chip + .8 * np.clip(deep - .45, 0, 1), 0, 1); rust = np.clip(spots(n, 14, .012) * 1.2 - bare, 0, 1) * (spots(n, 9, .03) > 0)
    save("powder_n.normal.png", normal(peel * .5 + grain * .25 - 3.2 * bare - 1.0 * deep - .35 * fine, .09))
    save("powder_r.data.png", .60 + .035 * peel + .16 * dust - .10 * fine - .22 * bare + .2 * rust)
    c = rgb((1, 1, 1.03), .135 + .006 * grain + .035 * fine + .05 * deep)
    c = blend(c, rgb((.30, .275, .24), 1 + .08 * grain), dust * .09); c = blend(c, rgb((.44, .44, .45), 1 + .05 * grain), bare); c = blend(c, rgb((.27, .13, .06), 1 + .15 * grain), rust * .55)
    save("powder_b.color.png", c); save("powder_m.data.png", bare * .85)


def steel(n=1024):
    """Zinc-plated hardware: crystal pattern, drawing lines, dull stains and a few rust specks."""
    streak = np.repeat(noise(n, 5)[:1], n, 0) * .55 + noise(n, 30) * .25; fine = lines(n, 420, 190, .4, math.pi / 2)
    best = np.full((n, n), 1e9); tone = np.zeros((n, n)); y, x = np.mgrid[0:n, 0:n]
    for _ in range(150):                                        # crystals: each has its own shade
        cx, cy, v, e, t = rng.uniform(0, n), rng.uniform(0, n), rng.normal(), rng.uniform(.6, 1.5), rng.uniform(0, math.pi)
        dx, dy = (x - cx + n / 2) % n - n / 2, (y - cy + n / 2) % n - n / 2; d = (dx * math.cos(t) + dy * math.sin(t)) ** 2 * e + (dy * math.cos(t) - dx * math.sin(t)) ** 2 / e
        k = d < best; best[k] = d[k]; tone[k] = v
    stain, rust = spots(n, 120, .22), spots(n, 12, .010) * (spots(n, 150, .35) > 0)
    save("steel_n.normal.png", normal(streak * .8 - 1.4 * fine + .25 * tone - 1.2 * rust, .10))
    save("steel_r.data.png", .36 + .035 * tone + .04 * streak + .13 * stain + .10 * fine + .35 * rust)
    c = rgb((1, .995, .97), .74 + .030 * tone + .018 * streak - .07 * fine); c = blend(c, rgb((.62, .63, .62), 1 + .03 * tone), stain * .5); c = blend(c, rgb((.36, .17, .07), 1 + .1 * streak), rust * .8)
    save("steel_b.color.png", c)


def chrome(n=256):
    """Ground and polished rods: very fine lines along the rod, a film of oil and dust."""
    f = lines(n, 160, 120, .3, math.pi / 2); film = np.clip(.5 + .4 * noise(n, 60), 0, 1)
    save("chrome_b.color.png", rgb((1, 1, 1.01), .66 - .05 * f - .07 * film)); save("chrome_r.data.png", .15 + .10 * f + .13 * film)


def webbing(n=1024):
    """Heavy polyester webbing, one strap width across: twill of paired yarns made of fibres, sewn-in edges, fuzz and road dust."""
    y, x = np.mgrid[0:n, 0:n] / n; warp, weft = 26, 20
    col = np.floor(x * warp); u = (x * warp) % 1; v = (y * weft + .25 * (col % 4)) % 1                         # each yarn passes a quarter further on: diagonal ribs
    yarn = np.sqrt(np.maximum(0, 1 - (2 * u - 1) ** 2)); lift = np.clip(np.sin(math.pi * v), 0, 1) ** .5; h = yarn * (.42 + .58 * lift)
    fibre = np.sin((u * 7 + .9 * np.sin(math.pi * v)) * 2 * math.pi) * yarn; edge = np.minimum(x, 1 - x)
    hem = np.clip(edge / .022, 0, 1); h = h * (.35 + .65 * hem) + .05 * fibre; f = noise(n, 3); fuzz = lines(n, 420, 46, .5)
    shade = .46 + .50 * np.clip(h, 0, 1) + .04 * f; dust = np.clip(.30 + .22 * noise(n, 190) + .16 * noise(n, 40), 0, 1) * (1 - .6 * np.clip(h, 0, 1))      # dust settles between the yarns
    save("web_n.normal.png", normal(h + .035 * f + .10 * fuzz, 4.2)); save("web_r.data.png", np.clip(.90 - .16 * np.clip(h, 0, 1) + .06 * dust, 0, 1))
    save("web_ao.data.png", np.clip(.45 + .62 * np.clip(h, 0, 1), 0, 1))
    k = .150 * shade + .030 * fuzz; net = np.stack([k, k, k * 1.05], 2); save("net_b.color.png", blend(net, np.broadcast_to(np.array([.36, .325, .28]), net.shape), .34 * dust))
    base = np.array([.90, .69, .055]); t = shade[..., None] * 1.05 * base + .05 * fuzz[..., None]; stripe = ((np.abs(edge - .13) < .020))[..., None]
    t = np.where(stripe, t * .22, t); save("tether_b.color.png", blend(t, np.broadcast_to(np.array([.33, .28, .20]), t.shape), .42 * dust)); save("red_b.color.png", blend(shade[..., None] * np.array([.74, .045, .04]), np.broadcast_to(np.array([.35, .22, .18]), t.shape), .25 * dust))


def perforated(w=128, h=256):
    y, x = np.mgrid[0:h, 0:w].astype(float); y *= 222 / 256
    d = np.full((h, w), 1e9)
    for cx, cy in ((0, 0), (w, 0), (0, 222), (w, 222), (w / 2, 111)): d = np.minimum(d, np.hypot(x - cx, y - cy))
    save("perf_o.data.png", np.clip((d - 51) / 1.5 + .5, 0, 1))


def stitch(n=512):
    """Rows of W stitches: single thread lengths with a twist, drawn on a cut-out."""
    y, x = np.mgrid[0:n, 0:n] / n; d = np.full((n, n), 1e9); ph = ((y * 7) % 1)
    for i in range(5): d = np.minimum(d, np.abs(x - (.14 + .18 * i) - (np.abs(ph - .5) * 2 * .11 - .055)))
    run = (np.minimum(y, 1 - y) > .05) & (np.minimum(np.abs(ph - .5), np.minimum(ph, 1 - ph)) > .025)
    save("stitch_o.data.png", np.where(run, np.clip((.0165 - d) * 130 + .5, 0, 1), 0))
    k = (.84 - .34 * np.clip(d / .0165, 0, 1) ** 2) * (1 + .10 * np.sin(y * 620 + x * 500)) ; k = k * (1 - .10 * np.clip(noise(n, 80), 0, 2)); save("stitch_b.color.png", np.stack([k, k * .985, k * .94], 2))


def labels():
    """Generic warning label and type plate; wording and layout are our own."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    def mat(c):
        m = bpy.data.materials.new("m"); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
        e = t.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*c, 1); o = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(e.outputs[0], o.inputs[0]); return m
    def rect(x0, y0, x1, y1, c, z=0):
        me = bpy.data.meshes.new("r"); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); me.materials.append(mat(c)); sc.collection.objects.link(bpy.data.objects.new("r", me))
    def text(s, x, y, size, c, align="LEFT"):
        cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = size; cu.align_x = align; cu.offset = .002; cu.materials.append(mat(c)); o = bpy.data.objects.new("t", cu); o.location = (x, y, .1); sc.collection.objects.link(o)
    K, Y, W = (.01, .01, .01), (.95, .55, .0), (.9, .9, .9)
    rect(0, 0, 2, 1, W); rect(0, .70, 2, 1, Y, .01); text("WARNING", 1.24, .76, .22, K, "CENTER")
    me = bpy.data.meshes.new("tri"); me.from_pydata([(.28, .74, .05), (.58, .74, .05), (.43, .97, .05)], [], [(0, 1, 2)]); me.materials.append(mat(K)); sc.collection.objects.link(bpy.data.objects.new("tri", me)); text("!", .43, .755, .2, Y, "CENTER")
    for i, s in enumerate(("ARMS DROP WITHOUT NOTICE.", "STAND CLEAR OF THE FRONT.", "FIT SAFETY PINS FOR SERVICE.")): text(s, .09, .52 - .17 * i, .118, K)
    rect(2, 0, 4, 1, (.45, .45, .47)); rect(2.05, .05, 3.95, .95, (.03, .03, .035), .01)
    for i, s in enumerate(("TIRE NET BUMPER UNIT", "MODEL  TNB-1      MASS  91 kg", "SINGLE-USE NET", "SERIAL  TIB688-0002")): text(s, 2.15, .74 - .2 * i, .115 if i else .15, W)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 4; cam.location = (2, .5, 5); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 1024, 256; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = os.path.join(OUT, P + "label_b.color.png"); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    powder(); steel(); chrome(); webbing(); perforated(); stitch(); labels()
    print("TEXTURES", sorted(f for f in os.listdir(OUT) if f.endswith(".png")))

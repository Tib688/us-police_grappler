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


def powder(n=512):
    peel, grain, dust = noise(n, 9), noise(n, 3), noise(n, 120)
    save("powder_n.normal.png", normal(peel * .5 + grain * .25, .09))
    save("powder_r.data.png", .66 + .035 * peel + .05 * dust)
    c = .165 + .006 * grain + .012 * np.maximum(dust, 0)
    save("powder_b.color.png", np.stack([c, c, c * 1.03], 2))


def steel(n=256):
    streak = np.repeat(noise(n, 6)[:1], n, 0) * .6 + noise(n, 40) * .4; spang = noise(n, 24)
    save("steel_n.normal.png", normal(streak, .12))
    save("steel_r.data.png", .42 + .05 * spang + .04 * streak)
    c = .80 + .035 * spang + .02 * streak
    save("steel_b.color.png", np.stack([c, c, c * 1.015], 2))


def webbing():
    n = 256; y, x = np.mgrid[0:n, 0:n] / n
    warp = 20; weft = 24
    col = np.floor(x * warp); u = (x * warp) % 1; v = (y * weft + .5 * (col % 2)) % 1
    yarn = np.sqrt(np.maximum(0, 1 - (2 * u - 1) ** 2)); h = yarn * (.55 + .45 * np.sin(math.pi * v) ** .6)      # yarns along the strap, passing over and under
    edge = np.minimum(x, 1 - x); h = h * np.clip(edge / .03, .25, 1)
    f = noise(n, 3); shade = .55 + .45 * h + .05 * f
    save("web_n.normal.png", normal(h + .05 * f, 2.2))
    save("web_r.data.png", .88 - .12 * h)
    dirt = noise(n, 90)
    k = .175 * shade + .01 * np.maximum(0, dirt)
    save("net_b.color.png", np.stack([k, k, k * 1.04], 2))
    base = np.array([.93, .74, .07]); t = shade[..., None] * base * (1 - .05 * np.maximum(0, dirt))[..., None]
    stripe = (np.abs(edge - .13) < .018)[..., None]
    save("tether_b.color.png", np.where(stripe, t * .35, t))
    save("red_b.color.png", shade[..., None] * np.array([.74, .05, .05]))


def perforated(w=128, h=256):
    y, x = np.mgrid[0:h, 0:w].astype(float); y *= 222 / 256
    d = np.full((h, w), 1e9)
    for cx, cy in ((0, 0), (w, 0), (0, 222), (w, 222), (w / 2, 111)): d = np.minimum(d, np.hypot(x - cx, y - cy))
    save("perf_o.data.png", np.clip((d - 51) / 1.5 + .5, 0, 1))


def stitch(n=256):
    """Zigzag box stitching, drawn as thread on a cut-out."""
    y, x = np.mgrid[0:n, 0:n] / n; d = np.full((n, n), 1e9); thread = np.zeros((n, n))
    for i in range(5):
        cx = .14 + .18 * i; z = np.abs(((y * 7) % 1) - .5) * 2 * .11 - .055
        e = np.abs(x - cx - z); d = np.minimum(d, e)
    run = (np.minimum(y, 1 - y) > .05)
    save("stitch_o.data.png", np.where(run, np.clip((.017 - d) * 90 + .5, 0, 1), 0))
    k = .80 + .10 * np.sin(y * 190) ; save("stitch_b.color.png", np.stack([k, k, k * .96], 2))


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
    for i, s in enumerate(("TIRE NET BUMPER UNIT", "MODEL  TNB-1      MASS  82 kg", "SINGLE-USE NET", "SERIAL  TIB688-0002")): text(s, 2.15, .74 - .2 * i, .115 if i else .15, W)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 4; cam.location = (2, .5, 5); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 1024, 256; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = os.path.join(OUT, P + "label_b.color.png"); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    powder(); steel(); webbing(); perforated(); stitch(); labels()
    print("TEXTURES", sorted(f for f in os.listdir(OUT) if f.endswith(".png")))

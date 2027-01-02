"""One texture set for all steel parts, computed on the model itself (Cycles): edges where the paint is worn off, scratches,
dust in corners and on upper faces, road dirt low down, a little rust at welds and screws, contact shadows.
Photographed surfaces (scratches, chipped paint, zinc, rust, mud) are laid over it from art/textures_src (CC0, see docs/TEXTURE_SOURCES.md).
unwrap() gives the parts their place in the texture, bake() paints it. Every colour and amount here is artistic, not measured."""
import bpy, math, os
from model_lib import TEX, G

PARTS = ("black", "worn", "zinc", "steel", "plastic", "rubber", "weld")       # materials that go into the common texture
NAME = f"{G.PREFIX}_unit"
MAPS = {"b": "unit_b.color.png", "r": "unit_r.data.png", "m": "unit_m.data.png", "ao": "unit_ao.data.png", "n": "unit_n.normal.png"}

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", "textures_src")
HALF = ("r", "m", "ao")               # soft maps: half the size is enough and keeps the download small


SETS = {"unit": 1.0, "mount": .5}       # texture set -> its size compared with the largest: what fixes the unit to the car has a set of its own


def members(which):
    out = []
    for ob in bpy.data.objects:
        m = ob.get("bng_mesh", "")
        if ob.type == "MESH" and m and ("mount_" in m) == (which == "mount") and not any(k in m for k in ("_net", "tether", "cord", "packties")) and ob.data.materials and all(s.name.removeprefix(G.PREFIX + "_") in PARTS for s in ob.data.materials): out.append(ob)
    return out


def unwrap(which="unit"):
    obs = members(which); dg = bpy.context.evaluated_depsgraph_get(); new = {}
    for ob in obs: new[ob] = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    for ob, me in new.items():
        ob.modifiers.clear(); ob.data = me
        while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
        if not me.uv_layers: me.uv_layers.new(name="UVMap")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs: ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(52), island_margin=0, area_weight=.3, correct_aspect=True, scale_to_bounds=False); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", margin_method="ADD", margin=.0016, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT")
    area = uva = 0
    for ob in obs:
        uv = ob.data.uv_layers.active.data
        for p in ob.data.polygons:
            area += p.area; q = [uv[i].uv for i in p.loop_indices]; uva += abs(sum(q[i - 1].cross(q[i]) for i in range(len(q)))) / 2
    print(f"ATLAS {which} {len(obs)} parts, {area:.2f} m2, fill {uva:.2f}, {math.sqrt(uva / area) * 4096 * SETS[which] / 1000:.2f} px/mm")
    return obs


class Graph:
    """Small helper to write shader maths as formulas."""
    def __init__(s, tree): s.t = tree
    def node(s, kind, **kw):
        n = s.t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else: sock.default_value = v
    def m(s, op, a, b=0.0, c=0.0, clamp=False):
        n = s.node("Math", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): s.put(n.inputs[i], v)
        return n.outputs[0]
    def add(s, a, b): return s.m("ADD", a, b)
    def mul(s, a, b): return s.m("MULTIPLY", a, b)
    def step(s, v, lo, hi):
        n = s.node("MapRange", interpolation_type="SMOOTHSTEP"); s.put(n.inputs[0], v); n.inputs[1].default_value = lo; n.inputs[2].default_value = hi; return n.outputs[0]
    def mix(s, k, a, b):
        n = s.node("Mix", data_type="RGBA"); s.put(n.inputs[0], k)
        for i, v in ((6, a), (7, b)): s.put(n.inputs[i], (*v, 1) if isinstance(v, tuple) else v)
        return n.outputs[2]
    def lerp(s, k, a, b): return s.add(s.mul(s.m("SUBTRACT", 1.0, k), a), s.mul(k, b))
    def noise(s, p, scale, detail=3.0, stretch=None, rot=None):
        if stretch:
            q = s.node("Mapping"); s.put(q.inputs[0], p); q.inputs["Scale"].default_value = stretch; q.inputs["Rotation"].default_value = rot or (0, 0, 0); p = q.outputs[0]
        n = s.node("TexNoise"); s.put(n.inputs["Vector"], p); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; return n.outputs[0]


    def img(s, name, size, p, color=False, turn=(0, 0, 0)):
        """Photographed surface laid on from three sides; size = metres covered by one repeat."""
        im = bpy.data.images.load(os.path.join(SRC, name + ".jpg"), check_existing=True); im.colorspace_settings.name = "sRGB" if color else "Non-Color"
        q = s.node("Mapping"); s.put(q.inputs[0], p); q.inputs["Scale"].default_value = (1 / size,) * 3; q.inputs["Rotation"].default_value = turn
        n = s.node("TexImage", projection="BOX", projection_blend=.25); n.image = im; s.put(n.inputs[0], q.outputs[0]); return n.outputs[0]


# part: colour, roughness, metal, paint wear, dust, rust, scratches, share of its bump
LOOK = {"black": ((.0165, .0168, .0175), .47, 0, 1, .8, .55, 1), "worn": ((.0165, .0168, .0175), .47, 0, 1.0, .8, .6, 1.2), "weld": ((.0175, .0170, .0168), .56, 0, .8, 1, 1.5, .2),
        "zinc": ((.27, .272, .262), .47, 1, 0, .7, .5, .5), "steel": ((.33, .33, .335), .27, 1, 0, .35, .12, .5), "plastic": ((.020, .020, .022), .54, 0, 0, .9, 0, .5), "rubber": ((.015, .015, .015), .84, 0, 0, 1.1, 0, 0)}


def look(name):
    """Procedural surface -> sockets of the maps."""
    col, rough, metal, wear_, dust_, rust_, scr_ = LOOK[name]
    m = bpy.data.materials.new("bake_" + name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); g = Graph(t); geo = g.node("NewGeometry"); P, Nn = geo.outputs["Position"], geo.outputs["Normal"]
    sep = g.node("SeparateXYZ"); g.put(sep.inputs[0], P); z = sep.outputs[2]; sn = g.node("SeparateXYZ"); g.put(sn.inputs[0], Nn); up = sn.outputs[2]
    big, med, fine = g.noise(P, 7), g.noise(P, 46, 5), g.noise(P, 330, 4)
    bev = g.node("Bevel", samples=8); bev.inputs["Radius"].default_value = .0036; dot = g.node("VectorMath", operation="DOT_PRODUCT"); g.put(dot.inputs[0], bev.outputs[0]); g.put(dot.inputs[1], Nn); edge = g.step(g.m("SUBTRACT", 1.0, dot.outputs["Value"]), .004, .10)
    ao = []
    for d in (.014, .075): n = g.node("AmbientOcclusion", samples=12); n.inputs["Distance"].default_value = d; ao.append(n.outputs["AO"])
    near, wide = (g.m("SUBTRACT", 1.0, a) for a in ao)
    sc = g.m("MAXIMUM", g.step(g.noise(P, 1, 2, (420, 9, 14), (.2, .5, .3)), .715, .75), g.step(g.noise(P, 1, 2, (12, 15, 380), (.5, .25, 1.0)), .725, .76)); sc = g.mul(g.mul(sc, g.step(big, .46, .62)), scr_)
    sc = g.m("MINIMUM", g.add(g.mul(sc, .6), g.mul(g.m("MAXIMUM", g.step(g.img("scratches", .42, P), .10, .45), g.mul(g.step(g.img("brushed_scratches", .30, P, turn=(.3, .2, .5)), .16, .5), g.step(med, .45, .6))), scr_ * .9)), 1.0)
    chips = g.step(g.add(g.mul(med, .6), g.mul(fine, .4)), .655, .69)
    wear = g.m("MINIMUM", g.add(g.mul(edge, g.step(g.add(g.mul(med, .65), g.mul(big, .35)), .50, .66)), g.mul(g.m("MAXIMUM", chips, g.mul(g.step(g.img("paint_chips", .55, P, turn=(.2, .1, .8)), .35, .6), .8)), g.step(big, .53, .66))), 1.0); wear = g.m("MINIMUM", g.mul(wear, wear_ * 1.15), 1.0)
    low = g.step(z, .95, .30); spl = g.node("TexVoronoi"); g.put(spl.inputs["Vector"], P); spl.inputs["Scale"].default_value = 75; drops = g.mul(g.step(spl.outputs["Distance"], .26, .17), g.step(g.noise(P, 24), .54, .62))
    dust = g.add(g.mul(wide, .55), g.add(g.mul(g.step(up, .3, 1), .32), g.mul(low, .30))); dust = g.mul(g.mul(dust, g.step(g.add(g.mul(med, .5), g.mul(big, .5)), .33, .66)), dust_)
    dust = g.m("MINIMUM", g.add(dust, g.mul(g.mul(drops, low), .55 * dust_)), .85)
    rust = g.mul(g.step(g.add(g.mul(near, .62), g.add(g.mul(med, .55), g.mul(wear, .16))), .70, .90), rust_); rust = g.m("MINIMUM", rust, .9)
    mud = g.m("MINIMUM", g.mul(g.mul(g.add(g.step(g.img("mud", .50, P), .10, .55), g.mul(g.step(g.img("water_spots", .28, P, turn=(0, 0, .4)), .2, .7), .6)), g.add(.25, g.mul(low, .75))), .75 * dust_), 1.0); film = g.mul(g.step(g.img("dirt_streaks", .70, P), .08, .32), .35 * dust_)
    dust = g.m("MINIMUM", g.add(dust, g.add(mud, film)), .9)
    shade = g.add(.72, g.add(g.mul(med, .30), g.mul(g.img("coat_relief", .33, P), .26))); c0 = g.node("Mix", data_type="RGBA", blend_type="MULTIPLY"); c0.inputs[0].default_value = 1; c0.inputs[6].default_value = (*col, 1); cc = g.node("CombineColor"); [g.put(cc.inputs[i], shade) for i in range(3)]; g.put(c0.inputs[7], cc.outputs[0]); c = c0.outputs[2]
    r = g.add(rough - .10, g.add(g.mul(fine, .08), g.add(g.mul(med, .07), g.mul(g.img("zinc_rough" if name == "zinc" else "brushed_rough" if name == "steel" else "paint_rough", .30, P), .16)))); me = float(metal)
    if metal:                                          # handled metal: darker film in the corners, warm passivation
        if name == "zinc": c = g.mix(.24, c, g.img("zinc_color", .22, P, True))
        c = g.mix(g.mul(g.step(big, .4, .7), .25), c, (col[0] * .98, col[1] * .90, col[2] * .72)); c = g.mix(g.m("MINIMUM", g.mul(near, 1.1), .7), c, (.10, .095, .088)); c = g.mix(g.mul(sc, .5), c, (.52, .52, .51)); r = g.add(r, g.mul(near, .22)); r = g.add(r, g.mul(sc, .10))
    else:
        c = g.mix(g.mul(sc, .55), c, (.085, .084, .082)); r = g.add(r, g.mul(sc, .14))
        if wear_: c = g.mix(g.step(wear, .12, .42), c, (.060, .058, .056)); k = g.step(wear, .42, .66); c = g.mix(k, c, (.20, .195, .185)); me = g.mul(k, .85); r = g.lerp(k, r, .50)
    c = g.mix(rust, c, g.mix(.7, g.mix(fine, (.085, .030, .012), (.21, .085, .032)), g.img("rust_color", .35, P, True))); r = g.lerp(rust, r, .88); me = g.mul(me, g.m("SUBTRACT", 1.0, rust))
    c = g.mix(g.mul(dust, .36), c, g.mix(med, (.100, .090, .078), (.170, .155, .135))); r = g.lerp(g.mul(dust, .8), r, .90); me = g.mul(me, g.m("SUBTRACT", 1.0, g.mul(dust, .7)))
    h = g.add(g.mul(fine, .10 if name != "weld" else .5), g.add(g.mul(wear, -.55), g.add(g.mul(sc, -.5), g.add(g.mul(rust, .35), g.add(g.mul(mud, .9), g.add(g.mul(drops, g.mul(low, .6)), g.mul(g.img("coat_relief", .09, P), .55 if not metal else .15)))))))
    bump = g.node("Bump"); bump.inputs["Strength"].default_value = .55; bump.inputs["Distance"].default_value = .00050; g.put(bump.inputs["Height"], h)
    b2 = g.node("Bevel", samples=8); b2.inputs["Radius"].default_value = .0012; g.put(bump.inputs["Normal"], b2.outputs[0])
    em, out, bs = g.node("Emission"), g.node("OutputMaterial"), g.node("BsdfDiffuse"); g.put(bs.inputs["Normal"], bump.outputs[0]); img = g.node("TexImage"); t.nodes.active = img
    m["ok"] = 1; return m, {"b": c, "r": r, "m": me, "ao": ao[1]}, em, out, bs, img


def bake(obs, size=4096, samples=12, which="unit"):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.refresh_devices()
    for d in pr.devices: d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU"; sc.cycles.samples = samples; sc.cycles.use_denoising = False
    hidden = [o for o in bpy.data.objects if o not in obs and not o.hide_render]; size = int(size * SETS[which])
    for o in hidden: o.hide_render = True              # straps move about: they leave no shadow in the texture
    looks = {k: look(k) for k in PARTS}; copies = []
    for ob in obs:
        c = ob.copy(); c.data = ob.data.copy(); bpy.context.scene.collection.objects.link(c); c.pop("bng_mesh", None); copies.append(c); ob.hide_render = True
        for i, s in enumerate(c.data.materials): c.data.materials[i] = looks[s.name.removeprefix(G.PREFIX + "_")][0]
    bpy.ops.object.select_all(action="DESELECT")
    for c in copies: c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]; bpy.ops.object.join(); one = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for key, file in MAPS.items():
        im = bpy.data.images.new("bake_" + key, size, size, alpha=False, float_buffer=False); im.colorspace_settings.name = "sRGB" if key == "b" else "Non-Color"
        for m, socks, em, out, bs, img in looks.values():
            t = m.node_tree; img.image = im
            if key == "n": t.links.new(bs.outputs[0], out.inputs[0])
            else:
                s = socks[key]; t.links.new(em.outputs[0], out.inputs[0])
                if isinstance(s, bpy.types.NodeSocket): t.links.new(s, em.inputs[0])
                else:
                    for l in list(em.inputs[0].links): t.links.remove(l)
                    em.inputs[0].default_value = (s, s, s, 1)
        bpy.ops.object.bake(type="NORMAL" if key == "n" else "EMIT", margin=16, margin_type="EXTEND", use_clear=True, **({"normal_space": "TANGENT"} if key == "n" else {}))
        if key in HALF: im.scale(size // 2, size // 2)
        sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB" if key in "bn" else "BW"; sc.render.image_settings.color_depth = "8"; sc.render.image_settings.compression = 95
        sc.view_settings.view_transform = "Standard"; path = os.path.join(TEX, f"{G.PREFIX}_{file.replace('unit_', which + '_')}"); im.filepath_raw = path; im.file_format = "PNG"
        if key in "bn": im.save()
        else: sc.view_settings.view_transform = "Raw"; im.save_render(path, scene=sc)
        print("BAKED", key, round(os.path.getsize(path) / 1e6, 1), "MB"); bpy.data.images.remove(im)
    sc.view_settings.view_transform = "Standard"; bpy.data.objects.remove(one)
    for o in hidden + obs: o.hide_render = False
    for m in looks.values(): bpy.data.materials.remove(m[0])


def assign(obs, material):
    for ob in obs:
        for p in ob.data.polygons: p.material_index = 0
        ob.data.materials.clear(); ob.data.materials.append(material)

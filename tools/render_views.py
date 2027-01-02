"""Preview renders of the packed (stowed) pose from the open scene."""
import bpy, math, os
from mathutils import Vector as V
import grappler_spec as G
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", "blender", "renders")
VIEWS = {"stowed_front": ((0, -5.2, 1.05), (0, G.PY, .80), 50), "stowed_three_quarter": ((2.1, -4.7, 1.6), (0, G.PY, .78), 50), "stowed_rear": ((-1.9, .2, 1.5), (0, G.PY, .75), 50),
         "detail_release": ((.75, -3.25, .95), (.25, G.PY, .62), 50), "detail_pivot": ((1.25, -3.1, .55), (.47, G.PY, .47), 60),
         "detail_cylinder": ((.45, -3.3, 1.25), (0, G.PY, .85), 50)}


def run(names=None):
    sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 1200, 900; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 88; sc.render.use_stamp_filename = False  # no local path in the image
    w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.60, .61, .63, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
    st = bpy.data.collections.new("STUDIO"); sc.collection.children.link(st)
    for loc, e, s in (((3, -6, 4.5), 420, 2.5), ((-4, -5, 2.5), 260, 3), ((0, 1.5, 3.5), 200, 2)):
        l = bpy.data.lights.new("Key", "AREA"); l.energy, l.size = e, s; o = bpy.data.objects.new("Key", l); o.location = loc; o.rotation_euler = (V((0, G.PY, .7)) - V(loc)).to_track_quat("-Z", "Y").to_euler(); st.objects.link(o)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); st.objects.link(cam); sc.camera = cam; os.makedirs(OUT, exist_ok=True)
    for o in bpy.data.objects:       # one car's mounting, and the net where it is while the arms are up: folded in its bay
        m = o.get("bng_mesh", "")
        if m == "usgrappler_mount_ARexplorer18" or m.startswith("usgrappler_net") and "pack" not in m: o.hide_render = True
    for n, (loc, tgt, lens) in VIEWS.items():
        if names and n not in names: continue
        cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = os.path.join(OUT, n + ".jpg"); bpy.ops.render.render(write_still=True)

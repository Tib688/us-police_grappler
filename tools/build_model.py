"""Builds the editable Blender project of the tire-net bumper and exports it for BeamNG.
Run: blender -b --python tools/build_model.py -- --bake 4096 [--render]     (without --bake the textures stay as they are:
only for changes that leave the steel parts alone, because every steel part has its place in the common texture)

Every component is its own object with a sensible origin, applied transforms and live bevel modifiers.
The custom property "bng_mesh" says which game mesh an object belongs to; export_dae.py joins them.
Shapes follow published photos of the current unit, scaled from the truck's known size (+-10 % or worse).
There is no brand name or logo anywhere. Axes: BeamNG vehicle space, -Y forward, Z up, metres.
"""
import bpy, bmesh, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_lib import *
import atlas, export_dae, model_net, model_unit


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


DETAIL = 34                          # repeats of the fine paint grain across the common texture


def write_materials():
    """BeamNG PBR materials (version 1.5) from the same table, so Blender and the game agree."""
    import json
    web = f"/vehicles/common/{G.PREFIX}/{G.PREFIX}_"; out = {}
    used = {m.name.removeprefix(G.PREFIX + "_") for o in bpy.data.objects if o.type == "MESH" and o.get("bng_mesh") for m in o.data.materials}
    for name, (base, nrm, rough, metal, op) in MATS.items():
        if name not in used: continue
        s = {"baseColorMap": web + base} if isinstance(base, str) else {"baseColorFactor": [*base, 1]}
        if nrm: s["normalMap"] = web + nrm
        if isinstance(rough, str): s["roughnessMap"] = web + rough
        else: s["roughnessFactor"] = rough
        if isinstance(metal, str): s["metallicMap"] = web + metal
        else: s["metallicFactor"] = metal
        m = {"name": f"{G.PREFIX}_{name}", "mapTo": f"{G.PREFIX}_{name}", "class": "Material", "version": 1.5, "materialTag0": "beamng", "materialTag1": "vehicle", "dynamicCubemap": True, "translucentBlendOp": "None"}
        if name in atlas.SETS: s.update(ambientOcclusionMap=web + atlas.MAPS["ao"].replace("unit_", name + "_"), detailNormalMap=web + "powder_n.normal.png", detailNormalMapStrength=.7, detailScale=[DETAIL * atlas.SETS[name]] * 2)
        if name in ("net", "tether", "red"): s["ambientOcclusionMap"] = web + "web_ao.data.png"
        if op: s["opacityMap"] = web + op; m.update(alphaTest=True, alphaRef=110)
        if name in ("perf", "stitch", "label", "net", "tether", "red"): m["doubleSided"] = True
        out[m["name"]] = {**m, "Stages": [s, {}, {}, {}]}
    open(os.path.join(TEX, "main.materials.json"), "w", newline="\n").write(json.dumps(out, indent=2) + "\n")


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "METERS"
    for c in COLLECTIONS: sc.collection.children.link(bpy.data.collections.new(c))
    model_unit.build(); model_net.build(); build_extra()
    for c in ("COLLISION", "LOD"): bpy.context.view_layer.layer_collection.children[c].hide_viewport = True


if __name__ == "__main__":
    build()
    for which in atlas.SETS:
        steel = atlas.unwrap(which)
        if "--bake" in sys.argv: atlas.bake(steel, int(sys.argv[sys.argv.index("--bake") + 1]), which=which)
        atlas.assign(steel, material(which))
    write_materials()
    tris = export_dae.export(os.path.join(TEX, f"{G.PREFIX}.dae"), G.PREFIX)
    want = {"usgrappler_" + m for m, _ in G.flexbodies()}
    print("MISSING", sorted(want - set(tris)), "EXTRA", sorted(set(tris) - want))
    print("TRIS", sum(tris.values()), {k: v for k, v in sorted(tris.items(), key=lambda q: -q[1])[:8]}, "objects", len(bpy.data.objects))
    if "--render" in sys.argv:
        import render_views; render_views.run()
    os.makedirs(os.path.dirname(BLEND), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, relative_remap=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()

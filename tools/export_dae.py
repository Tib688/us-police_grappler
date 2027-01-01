"""Collada writer (Blender 5 has none). Joins all objects with the same "bng_mesh" property into one game mesh,
with modifiers applied, and writes one DAE. Can be used on the saved .blend after editing it by hand:
    blender -b art/blender/usgrappler_tib688.blend --python tools/export_dae.py"""
import bpy, os, sys

f = lambda v: f"{v:.5f}".rstrip("0").rstrip(".") if abs(v) > 5e-6 else "0"


def collect():
    """mesh name -> material name -> list of (position, normal, uv), three per triangle"""
    dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for ob in bpy.data.objects:
        m = ob.get("bng_mesh")
        if not m or ob.type != "MESH": continue
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); mw = ob.matrix_world; nm = mw.to_3x3().inverted().transposed(); uv = me.uv_layers.active
        for t in me.loop_triangles:
            mat = me.materials[t.material_index].name; dst = out.setdefault(m, {}).setdefault(mat, [])
            for l, v in zip(t.loops, t.vertices): dst.append((tuple(mw @ me.vertices[v].co), tuple((nm @ me.corner_normals[l].vector).normalized()), tuple(uv.data[l].uv) if uv else (0, 0)))
        ev.to_mesh_clear()
    return out


def export(path, prefix):
    parts = collect(); mats = sorted({m for p in parts.values() for m in p})
    o = ['<?xml version="1.0" encoding="utf-8"?>\n<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">\n<asset><contributor><authoring_tool>tools/export_dae.py</authoring_tool></contributor><created>2027-01-01T00:00:00</created><modified>2027-01-01T00:00:00</modified><unit meter="1" name="meter"/><up_axis>Z_UP</up_axis></asset>']
    o.append("<library_effects>" + "".join(f'<effect id="{m}-effect"><profile_COMMON><technique sid="common"><lambert><diffuse><color sid="diffuse">.5 .5 .5 1</color></diffuse></lambert></technique></profile_COMMON></effect>' for m in mats) + "</library_effects>")
    o.append("<library_materials>" + "".join(f'<material id="{m}-material" name="{m}"><instance_effect url="#{m}-effect"/></material>' for m in mats) + "</library_materials>\n<library_geometries>")
    for n, p in parts.items():
        pos, nor, uvs, idx = {}, {}, {}, {}
        for m, verts in p.items():
            ix = idx.setdefault(m, [])
            for c, no, uv in verts: ix += [pos.setdefault(tuple(round(x, 5) for x in c), len(pos)), nor.setdefault(tuple(round(x, 3) for x in no), len(nor)), uvs.setdefault(tuple(round(x, 4) for x in uv), len(uvs))]
        o.append(f'<geometry id="{n}-mesh" name="{n}"><mesh>')
        for tag, d, k, prm in (("positions", pos, 3, "XYZ"), ("normals", nor, 3, "XYZ"), ("map-0", uvs, 2, "ST")):
            o.append(f'<source id="{n}-mesh-{tag}"><float_array id="{n}-mesh-{tag}-array" count="{len(d) * k}">{" ".join(f(x) for v in d for x in v)}</float_array><technique_common><accessor source="#{n}-mesh-{tag}-array" count="{len(d)}" stride="{k}">' + "".join(f'<param name="{q}" type="float"/>' for q in prm) + "</accessor></technique_common></source>")
        o.append(f'<vertices id="{n}-mesh-vertices"><input semantic="POSITION" source="#{n}-mesh-positions"/></vertices>')
        for m, ix in idx.items(): o.append(f'<triangles material="{m}-material" count="{len(ix) // 9}"><input semantic="VERTEX" source="#{n}-mesh-vertices" offset="0"/><input semantic="NORMAL" source="#{n}-mesh-normals" offset="1"/><input semantic="TEXCOORD" source="#{n}-mesh-map-0" offset="2" set="0"/><p>{" ".join(map(str, ix))}</p></triangles>')
        o.append("</mesh></geometry>")
    o.append('</library_geometries>\n<library_visual_scenes><visual_scene id="Scene" name="Scene">')
    for n, p in parts.items():
        o.append(f'<node id="{n}" name="{n}" type="NODE"><matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix><instance_geometry url="#{n}-mesh" name="{n}"><bind_material><technique_common>' + "".join(f'<instance_material symbol="{m}-material" target="#{m}-material"><bind_vertex_input semantic="UVMap" input_semantic="TEXCOORD" input_set="0"/></instance_material>' for m in p) + "</technique_common></bind_material></instance_geometry></node>")
    o.append('</visual_scene></library_visual_scenes>\n<scene><instance_visual_scene url="#Scene"/></scene>\n</COLLADA>\n')
    open(path, "w", newline="\n").write("\n".join(o))
    return {n: sum(len(v) // 3 for v in p.values()) for n, p in parts.items()}


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); import grappler_spec as G
    print(export(os.path.join(here, "..", "vehicles", "common", "usgrappler_tib688", f"{G.PREFIX}.dae"), G.PREFIX))

"""Lists parts that touch nothing: every object of a mesh has to be connected to the others (1.5 mm tolerance).
Run on the saved project: blender -b art/blender/usgrappler_tib688.blend --python tools/check_model.py"""
import bpy, collections
from mathutils import bvhtree, Vector

dg = bpy.context.evaluated_depsgraph_get(); groups = collections.defaultdict(list); bad = 0
for ob in bpy.data.objects:
    m = ob.get("bng_mesh", "")
    if ob.type == "MESH" and m and "_net" not in m and "tether" not in m and "cord" not in m and m not in ("usgrappler_pins", "usgrappler_packties"):
        me = ob.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); v = [ob.matrix_world @ p.co for p in me.vertices]; t = [tuple(q.vertices) for q in me.loop_triangles]
        lo = Vector([min(p[i] for p in v) for i in range(3)]); hi = Vector([max(p[i] for p in v) for i in range(3)]); groups["strut" + m[-2:] if "strut" in m else m].append((ob.name, v, bvhtree.BVHTree.FromPolygons(v, t), lo, hi))
for m in list(groups):                 # what fixes the unit to a car is a mesh of its own, bolted to the frame
    if "mount_" in m: groups[m] += groups["usgrappler_frame"]
for m, obs in groups.items():
    par = list(range(len(obs)))
    def root(i):
        while par[i] != i: i = par[i]
        return i
    for i, a in enumerate(obs):
        for j in range(i):
            b = obs[j]
            if root(i) == root(j) or any(a[3][k] - .0015 > b[4][k] or b[3][k] - .0015 > a[4][k] for k in range(3)): continue
            s, l = (a, b) if len(a[1]) < len(b[1]) else (b, a)
            if a[2].overlap(b[2]) or any(l[2].find_nearest(p, .0015)[0] for p in s[1]) or any(s[2].find_nearest(p, .0015)[0] for p in l[1]): par[root(i)] = root(j)
    parts = collections.defaultdict(list)
    for i, o in enumerate(obs): parts[root(i)].append(o[0])
    for p in sorted(parts.values(), key=len)[:-1]: bad += 1; print("LOOSE", m, p[:8])
print("loose groups:", bad)

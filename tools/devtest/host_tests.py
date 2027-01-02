"""One round per host vehicle: how the unit sits, arms down and up, one catch. Needs the test copy of the game, like ingame_tests.py.
Usage: python host_tests.py [-o results.json] [-p picture folder] [--sit] MODEL [MODEL ...] | all        --sit: only look at the fit"""
import base64, json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import ingame_tests as I, grappler_spec as G
from ingame_tests import lua, v, st, do, wait, ST

LOOK = '''local a=be:getPlayerVehicle(0) local N={} local vd=core_vehicle_manager.getVehicleData(a:getID()).vdata
local c=vec3(a:getPosition()) local f=vec3(a:getDirectionVector()) f.z=0 f:normalize() local r=f:cross(vec3(0,0,1)) local unit,front={},{}
for _,n in pairs(vd.nodes) do local q=vec3(a:getNodeAbsPositionXYZ(n.cid)) local d=q-c local p={d:dot(r),d:dot(f),q.z,tostring(n.name)}
 if p[4]:sub(1,2)=="ug" then unit[p[4]]=p elseif math.abs(p[1])<.62 and p[3]>.25 and p[3]<1.3 and not (n.wheelID) then front[#front+1]=p end end
table.sort(front,function(x,y) return x[2]>y[2] end) local o={} for i=1,14 do o[i]=front[i] end
return jsonEncode({unit=unit,front=o,tilt=math.deg(math.asin(vec3(a:getDirectionVector()).z))})'''


def look(): return json.loads(lua(LOOK))


def back(z, u):
    """Rear edge of the unit's side plates at a height, from its own nodes."""
    p = [(u["ugf1r"][2], u["ugf1r"][1]), (u["ugf2r"][2], u["ugf2r"][1]), (u["ugf3r"][2], u["ugf3r"][1])]
    for (a, b), (c, d) in zip(p, p[1:]):
        if z <= c or c == p[-1][0]: return b + (d - b) * min(1, max(0, (z - a) / (c - a)))


def picture(name, folder, x, y, z, tx, ty, tz, fov=40, scale=.45):
    lua("extensions.load('ui_visibility') ui_visibility.set(false)")
    lua(f'''local a=be:getPlayerVehicle(0) local f=vec3(a:getDirectionVector()) f.z=0 f:normalize() local r=f:cross(vec3(0,0,1)) local p=vec3(a:getPosition()) p.z=0
core_camera.setByName(0,"free") local q=p+r*{x}+f*{y}+vec3(0,0,{z}) local t=p+r*{tx}+f*{ty}+vec3(0,0,{tz}) core_camera.setPosition(0,q) core_camera.setRotation(0,quatFromDir((t-q):normalized(),vec3(0,0,1))) core_camera.setFOV(0,{fov})''')
    time.sleep(.5); I.call("screenshot_image", {"scale": scale})
    for _ in range(15):
        time.sleep(.4); r = I.call("screenshot_image", {"scale": scale})
        if isinstance(r, dict): open(os.path.join(folder, name + ".jpg"), "wb").write(base64.b64decode(r["data"])); return


def sit(model, folder):
    I.call("get_instability"); I.police(model, f"{G.PREFIX}_{G.HOSTS[model]['config']}" if G.HOSTS[model]["config"] else "ugfast"); s = wait(lambda q: q.get("state"), 15); time.sleep(2); d = look(); u = d["unit"]
    gaps = sorted((back(p[2], u) - p[1], p[3], round(p[2], 2)) for p in d["front"])
    if folder:
        y = u["ugpvr"][1]; picture(f"{model}_side", folder, 3.4, y - .1, .9, 0, y - .1, .75); picture(f"{model}_front", folder, -1.7, y + 2.4, 1.35, 0, y - .5, .65)
    w = str(I.call("get_instability"))[:80]
    r = {"state": s.get("state"), "pivot_m": round(u["ugpvr"][2], 3), "top_m": round(u["ugf3r"][2], 3), "gap_m": [(round(a, 3), b, c) for a, b, c in gaps[:3]], "pitch_deg": round(d["tilt"], 2),
         "lean": round(u["ugf3r"][1] - u["ugpvr"][1] + .20, 3), "damage": s.get("damage"), "instability": w}
    return s.get("state") == "STOWED" and .24 < u["ugpvr"][2] < .42 and '"count":0' in w, r


def work(model):
    do("toggleArmed"); v(ST + ".deploy()"); s = wait(lambda q: q["state"] == "DEPLOYED", 4); time.sleep(1); z = {k: round(look()["unit"][k][2], 3) for k in ("uga4r", "ugn5_0", "ugn5_6")}; e = I.net_edge(); v(ST + ".raise()"); r = wait(lambda q: q["state"] == "ARMED", 9)
    ok = s["state"] == "DEPLOYED" and r["state"] == "ARMED" and I.spread(e) and all(.02 < q < .27 for q in z.values())
    tid = I.target("fullsize", 9); I.chase(tid, T=6); line = I.until_done(6); c = st()
    return ok and c["state"] == "CAPTURED", {"down_up": [s["state"], r["state"]], "height_m": z, "net": {k: round(x, 2) for k, x in e.items()}, "catch": I.short(c), "rig": line[:160]}


if __name__ == "__main__":
    a = sys.argv[1:]; out = folder = None
    if "-o" in a: i = a.index("-o"); out = a[i + 1]; del a[i:i + 2]
    if "-p" in a: i = a.index("-p"); folder = a[i + 1]; del a[i:i + 2]
    only = "--sit" in a; a = [x for x in a if x != "--sit"]; res = json.load(open(out)) if out and os.path.isfile(out) else {}
    for m in G.HOSTS if a == ["all"] else a:
        t = time.time()
        try:
            ok, r = sit(m, folder)
            if not only: ok2, r2 = work(m); ok = ok and ok2; r.update(r2)
        except Exception as x: ok, r = False, {"error": repr(x)[:300]}
        res[m] = {"ok": ok, **r}; print("PASS" if ok else "FAIL", m, f"({time.time() - t:.0f} s)", json.dumps(r), flush=True)
        if out: json.dump(res, open(out, "w"), indent=1)

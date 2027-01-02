"""Fits the unit to every configuration of the host vehicles through the question on the screen. Needs the test copy of the game, like ingame_tests.py.
Usage: python equip_tests.py [-o results.json] [-p picture folder] [--work: also catch a car] MODEL[:part of the configuration name] ..."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import ingame_tests as I, host_tests as H, grappler_spec as G
from ingame_tests import lua, call

X = "usGrapplerEquip_tib688"
PARTS = '''local o={} local function walk(n) for s,c in pairs(n.children or {}) do o[s]=c.chosenPartName or "" walk(c) end end local c=core_vehicle_partmgmt.getConfigOfVehicle(be:getPlayerVehicleID(0)) walk(c.partsTree) return jsonEncode({parts=o,paints=c.paints,file=c.partConfigFilename})'''


def parts(): return json.loads(lua(PARTS))
def shown(): return json.loads(lua(f"return jsonEncode({X}.getState())")).get("shown")
def spawn(m, c): lua(f'core_vehicles.replaceVehicle("{m}",{{config="{c}"}})')
def until(f, t):
    end = time.time() + t
    while time.time() < end:
        r = f()
        if r: return r
        time.sleep(.15)
    return f()


def one(m, c, folder=None):
    lua("for _,o in ipairs(getAllVehicles()) do if o:getID()~=be:getPlayerVehicleID(0) then o:delete() end end")      # the car caught before
    spawn(m, c); pid = int(lua("return be:getPlayerVehicleID(0)")); q = until(shown, 12); a = parts(); call("get_instability")
    lua(f"{X}.answer({pid},true)"); time.sleep(.5); s = until(lambda: I.st().get("state"), 10); time.sleep(1.2); b = parts(); again = shown()
    off = set(G.HOSTS[m]["off"]); slot = G.HOSTS[m]["slot"]; part = f"{G.PREFIX}_{m}"
    lost = {k: (v, b["parts"].get(k)) for k, v in a["parts"].items() if b["parts"].get(k) != v and k != slot}
    gone = {k for k in lost if lost[k][1] is None}      # slots that were on the push bar
    other = {k: v for k, v in lost.items() if k not in off and not (k in gone and off & set(x for x in lost))}
    d = H.look(); u = d["unit"]; gap = min((H.back(p[2], u) - p[1], p[3]) for p in d["front"]); w = json.loads(call("get_instability"))["count"]
    if folder: y = u["ugpvr"][1]; H.picture(f"{m}_{c}", folder, -1.9, y + 2.6, 1.4, 0, y - .7, .7)
    ok = q == pid and s == "STOWED" and b["parts"].get(slot) == part and not other and a["paints"] == b["paints"] and again is None and not w and gap[0] > 0 and .22 < u["ugpvr"][2] < .40
    return ok, {"asked": q == pid, "state": s, "changed": {k: lost[k] for k in lost if k in off}, "other_changes": other, "pivot_m": round(u["ugpvr"][2], 3), "gap_m": [round(gap[0], 3), gap[1]], "instability": w}


if __name__ == "__main__":
    a = sys.argv[1:]; out = folder = None
    if "-o" in a: i = a.index("-o"); out = a[i + 1]; del a[i:i + 2]
    if "-p" in a: i = a.index("-p"); folder = a[i + 1]; del a[i:i + 2]
    work = "--work" in a; a = [x for x in a if x != "--work"]; res = {}
    for x in a:
        m, _, want = x.partition(":"); names = json.loads(lua(f'local o={{}} for _,f in ipairs(FS:findFiles("/vehicles/{m}/","*.pc",0,false,false)) do local _,n=path.split(f) o[#o+1]=n:gsub("%.pc$","") end return jsonEncode(o)'))
        for c in sorted(n for n in names if want in n and not n.startswith((G.PREFIX, "ugfast"))):
            t = time.time()
            try:
                ok, r = one(m, c, folder)
                if work: lua(f"extensions.load('{I.RIG}')"); ok2, r2 = H.work(m); ok = ok and ok2; r.update(r2)
            except Exception as e: ok, r = False, {"error": repr(e)[:200]}
            res[f"{m}/{c}"] = {"ok": ok, **r}; print("PASS" if ok else "FAIL", m, c, f"({time.time() - t:.0f} s)", json.dumps(r), flush=True)
            if out: json.dump(res, open(out, "w"), indent=1)
    print(sum(r["ok"] for r in res.values()), "of", len(res))

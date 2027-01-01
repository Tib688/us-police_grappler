"""In-game tests. They drive a running BeamNG.drive through its local test port (-enablemcp, 127.0.0.1:29292).
Setup and meaning of every case: docs/TEST_PLAN.md.   Usage: python ingame_tests.py [-o results.json] CASE [CASE ...] | list"""
import json, os, re, sys, time, urllib.request

ST = "controller.getControllerSafe('usGrappler_tib688')"
RIG = "usGrapplerDev_tib688"
CASES = {}


def call(name, args=None, t=60):
    r = urllib.request.Request("http://127.0.0.1:29292/mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args or {}}}).encode(), {"Content-Type": "application/json"})
    d = json.loads(urllib.request.urlopen(r, timeout=t).read())
    c = d["result"]["content"][0] if "result" in d else {"text": "RPCERR " + str(d["error"])}
    return c.get("text") or c


def lua(code): return call("run_lua", {"code": code})
def veh(i): return f"getObjectByID({i})" if i else "be:getPlayerVehicle(0)"
def v(cmd, i=None): lua(f"{veh(i)}:queueLuaCommand([=[{cmd}]=])")


def ask(expr, i=None):
    """Value of a vehicle Lua expression, as JSON."""
    lua("ugAnswer=nil"); v(f"obj:queueGameEngineLua('ugAnswer='..string.format('%q',jsonEncode({{r={expr}}})))", i)
    for _ in range(40):
        time.sleep(.05); a = lua("return ugAnswer")
        if a and a.startswith("{"): return json.loads(a).get("r")
    return None


def st(i=None): return ask(ST + ".getStatus()", i) or {}


def wait(cond, t, i=None):
    """Poll the status until cond(status) holds. Returns the last status."""
    end = time.time() + t; s = st(i)
    while time.time() < end and not cond(s): time.sleep(.1); s = st(i)
    return s


def police(model="pickup", pc="ugfast"):
    lua("for _,o in ipairs(getAllVehicles()) do if o:getID()~=be:getPlayerVehicleID(0) then o:delete() end end")
    lua(f"extensions.unload('{RIG}') extensions.load('{RIG}')")
    lua(f'core_vehicles.replaceVehicle("{model}",{{config="/vehicles/{model}/{pc}.pc",licenseText=""}})'); time.sleep(2.2)
    return int(lua("return be:getPlayerVehicleID(0)"))


def target(model="fullsize", gap=8, offset=-.75, config=None, turn=False):
    c = f'config="{config}",' if config else ""; q = "" if turn else "quat(0,0,1,0)*"
    i = lua(f'''local a=be:getPlayerVehicle(0) local f=vec3(a:getDirectionVector()) f.z=0 f:normalize() local r=f:cross(vec3(0,0,1))
local p=vec3(a:getPosition())+f*{gap}+r*{offset} local b=core_vehicles.spawnNewVehicle("{model}",{{{c}pos=p,rot={q}quat(a:getRotation()),autoEnterVehicle=false}}) return b:getID()''')
    time.sleep(2.2); return int(i)


def chase(tid, speed=12, closing=3, offset=-.75, brake=.5, thr=.5, T=5):
    lua(f"{RIG}.start({{police=be:getPlayerVehicleID(0),target={tid},speed={speed},closing={closing},offset={offset},policeBrake={brake},targetThrottle={thr},time={T}}})")


def until_done(T):
    end = time.time() + T * 2 + 8
    while time.time() < end and lua(f"return {RIG}.running()") != "false": time.sleep(.3)
    return lua(f"return {RIG}.report(50)").splitlines()[0]


def still(*ids):
    for i in (None, *ids): v("controller.mainController.setGearboxMode('realistic') controller.mainController.shiftToGearIndex(0) input.event('throttle',0,2) input.event('brake',0,2) input.event('parkingbrake',1,2)", i)
    time.sleep(.8)


def capture(pmodel="pickup", tmodel="fullsize", gap=8, **k):
    """Chase until both cars stand still. Returns target id, status, rig summary."""
    police(pmodel); tid = target(tmodel, gap, k.get("offset", -.75), k.pop("config", None)); chase(tid, **k)
    line = until_done(k.get("T", 5)); return tid, st(), line


def jam(tid): return ask("(extensions.usGrapplerJam_tib688 and extensions.usGrapplerJam_tib688.getStatus() or {})", tid) or {}
def short(s): return {k: (round(x, 2) if isinstance(x, float) else x) for k, x in s.items() if k in ("state", "motion", "net", "attached", "rungs", "wheel", "payout", "peak", "integrity", "reason")}
def case(f): CASES[f.__name__] = f; return f
def do(fn, i=None): v(f"{ST}.{fn}()", i); time.sleep(.35); return st(i)


@case
def spawn_stowed():
    """Spawns stowed, latched and quiet"""
    police(); call("get_instability"); time.sleep(2); s = st(); return s["state"] == "STOWED" and s["motion"] == "up" and abs(s["arm"]) < .01 and s["net"] == "new", short(s)


@case
def interlocks():
    """Commands in the wrong order are refused"""
    police(); a = do("deploy"); b = do("releaseTether"); c = do("recoverNet"); d = do("installNet"); e = do("raise")
    ok = all(x["state"] == "STOWED" and x["motion"] == "up" for x in (a, b, c, d, e)); f = do("toggleArmed"); g = do("toggleArmed")
    return ok and f["state"] == "ARMED" and g["state"] == "STOWED", [x["state"] for x in (a, b, c, d, e, f, g)]


@case
def deploy_raise(model="pickup"):
    """Arms drop, tips open, net clears the road; unused net can be folded back"""
    police(model); do("toggleArmed"); v(ST + ".deploy()"); s = wait(lambda q: q["state"] == "DEPLOYED", 4); time.sleep(1)
    h = lua('''local p=be:getPlayerVehicle(0) local m={} for _,n in pairs(core_vehicle_manager.getVehicleData(p:getID()).vdata.nodes) do if n.name then m[n.name]=p:getNodeAbsPositionXYZ(n.cid) end end
local function z(k) local q=vec3(p:getNodeAbsPositionXYZ(usGrappler_tib688.getDevices()[p:getID()].nodes[k])) return q.z end return jsonEncode({tip=z("uga4r"),lead=z("ugn5_0"),mid=z("ugn5_3")})''')
    b = do("deploy"); v(ST + ".raise()"); r = wait(lambda q: q["state"] == "ARMED", 9); h = json.loads(h)
    return s["state"] == "DEPLOYED" and .03 < h["tip"] < .25 and .03 < h["lead"] < .25 and r["state"] == "ARMED" and r["net"] == "new", {"height_m": {k: round(x, 3) for k, x in h.items()}, "after_raise": r["state"]}


@case
def capture_rwd():
    """Rear wheel caught at 45 mph, target at full throttle"""
    tid, s, line = capture(speed=20, closing=3, thr=1, T=10); j = jam(tid); return s["state"] == "CAPTURED" and s["wheel"].startswith("R") and s["attached"] >= 4 and "dist=nil" not in line, {**short(s), "rig": line, "jam": j}


@case
def capture_fast():
    """Capture at 38 m/s (85 mph)"""
    tid, s, line = capture(speed=35, closing=3, thr=0, T=16, brake=.6); return s["state"] == "CAPTURED" and s["integrity"] == "intact", {**short(s), "rig": line}


@case
def capture_left():
    """Left rear wheel"""
    tid, s, line = capture(offset=.75); return s["state"] == "CAPTURED" and s["wheel"] in ("RL", "RLL"), {**short(s), "rig": line}


def other(model, **k):
    k = {"speed": 12, "closing": 3, "thr": .5, "T": 6, **k}; tid, s, line = capture(tmodel=model, **k); return s["state"] == "CAPTURED", {**short(s), "rig": line}


@case
def target_covet():
    """Small front-wheel-drive hatchback"""
    return other("covet", offset=-.7)
@case
def target_sbr():
    """Low sports car with wide rear tires"""
    return other("sbr", offset=-.75)
@case
def target_van():
    """Van"""
    return other("van", offset=-.8)
@case
def target_pickup():
    """Heavy body-on-frame pickup"""
    return other("pickup", offset=-.8, gap=9)
@case
def target_vivace():
    """Modern compact"""
    return other("vivace", offset=-.75)
@case
def target_roamer():
    """SUV, high ride"""
    return other("roamer", offset=-.75)


@case
def roamer_capture():
    """Second police vehicle: Roamer"""
    tid, s, line = capture(pmodel="roamer"); return s["state"] == "CAPTURED" and s["wheel"].startswith("R"), {**short(s), "rig": line}


@case
def roamer_deploy():
    """Roamer: deploy and raise"""
    return deploy_raise("roamer")


@case
def rear_wheel_list():
    """Only rear wheels are ever offered, on 14 different vehicles"""
    out = {}; ok = True
    for m in ("covet", "van", "pickup", "us_semi", "citybus", "md_series", "autobello", "rockbouncer", "bolide", "etk800", "utv", "midtruck", "barstow", "atv"):
        lua("for _,o in ipairs(getAllVehicles()) do if o:getID()~=be:getPlayerVehicleID(0) then o:delete() end end")
        r = lua(f'''local a=be:getPlayerVehicle(0) local b=core_vehicles.spawnNewVehicle("{m}",{{pos=vec3(a:getPosition())+vec3(25,0,1),autoEnterVehicle=false}})
local r=usGrappler_tib688.rearWheels(b:getID()) local o={{}} if r then for _,w in ipairs(r.wheels) do o[#o+1]=w.name end end return jsonEncode(o)''')
        out[m] = json.loads(r); ok = ok and len(out[m]) > 0 and not any(w.startswith("F") for w in out[m])
    return ok, out


def no_capture(offset, turn=False, **k):
    police(); tid = target("fullsize", k.pop("gap", 8), offset, turn=turn); k = {"speed": 9, "closing": 3, "thr": .3, "T": 4, **k}; chase(tid, offset=offset, **k); seen = []
    end = time.time() + k["T"] + 3
    while time.time() < end and lua(f"return {RIG}.running()") != "false": s = st(); seen.append(s["state"]); time.sleep(.1)
    s = st(); return "CAPTURED" not in seen and "CAPTURE_PENDING" not in seen and s["net"] == "new" and not jam(tid), {**short(s), "states": sorted(set(seen))}


@case
def miss_between_wheels():
    """Net passes between the rear wheels: nothing is caught"""
    return no_capture(0, T=2.2, closing=2, gap=8)
@case
def pass_alongside():
    """Police car overtakes one lane over, past rear and front wheel"""
    return no_capture(-3.0, closing=7, T=4)
@case
def front_wheel_oncoming():
    """Car facing the other way: its front wheel reaches the net first and is refused"""
    return no_capture(-.75, turn=True, speed=0, closing=3, thr=0, T=3.5, gap=9)
@case
def stowed_contact():
    """Arms up and bumper pushed into the car: no capture"""
    pid = police(); tid = target("fullsize", 7.5); f = lua("local a=be:getPlayerVehicle(0) local d=vec3(a:getDirectionVector())*4 a:applyClusterVelocityScaleAdd(a:getRefNodeId(),0,d.x,d.y,0) return 1"); time.sleep(2.5); s = st(); return s["state"] == "STOWED" and not jam(tid), short(s)


@case
def service_cycle():
    """Release, refusals, recovery, no reuse of the spent net, timed refit, second deployment"""
    tid, s, _ = capture(); still(tid); log = [("caught", s["state"])]
    def step(n, q): log.append((n, q["state"])); return q
    a = step("install while attached", do("installNet")); b = step("raise while attached", do("raise")); c = step("release", do("releaseTether")); r = step("recover", do("recoverNet"))
    e = step("recovered", wait(lambda q: q["state"] == "NET_SPENT", 6)); jm = jam(tid); f = step("install with arms down", do("installNet")); g = step("arm a spent net", do("toggleArmed"))
    v(ST + ".raise()"); step("raised", wait(lambda q: q["motion"] == "up", 9)); h = step("deploy a spent net", do("deploy")); i = do("installNet")
    for _ in range(20):
        if i["state"] == "RELOADING": break
        time.sleep(.3); i = do("installNet")
    step("install", i); t0 = time.time(); k = step("fitted", wait(lambda q: q["state"] in ("READY", "STOWED"), 14)); dt = time.time() - t0
    do("toggleArmed"); v(ST + ".deploy()"); m = step("second use", wait(lambda q: q["state"] == "DEPLOYED", 4))
    ok = a["state"] == b["state"] == "CAPTURED" and c["state"] == "TETHER_RELEASED" and e["state"] == f["state"] == g["state"] == h["state"] == "NET_SPENT" and h["motion"] == "up" and not jm and k["net"] == "new" and abs(k["length"] - 4.55) < .05 and m["state"] == "DEPLOYED"
    return ok, {"steps": log, "refit_s": round(dt, 1), "tether_after_refit_m": round(k["length"], 2)}


@case
def release_driving():
    """Tether let go under load while moving; net stays on the wheel"""
    police(); tid = target("fullsize"); chase(tid, speed=14, brake=.3, thr=1, T=9); s = wait(lambda q: q["state"] == "CAPTURED" and q["payout"] > 1.5, 12); v(ST + ".releaseTether()"); time.sleep(.5); a = st(); time.sleep(2.5); b = st(); j = jam(tid)
    return a["state"] == "TETHER_RELEASED" and b["tension"] < 50 and b["attached"] >= 4 and len(j) == 1, {"at_release_kN": round(s["tension"] / 1000, 1), **short(b), "distance": b.get("distance"), "jam": j}


@case
def reset_police():
    """Police car reset while holding a car"""
    tid, s, _ = capture(); lua("be:getPlayerVehicle(0):queueLuaCommand('obj:requestReset(RESET_PHYSICS)')"); time.sleep(2); a = st(); return s["state"] == "CAPTURED" and a["state"] == "STOWED" and a["net"] == "new" and abs(a["length"] - 4.55) < .05 and not jam(tid), {**short(a), "length": round(a["length"], 2), "jam": jam(tid)}


@case
def reset_target():
    """Caught car reset"""
    tid, s, _ = capture(); v("obj:requestReset(RESET_PHYSICS)", tid); time.sleep(2); a = st(); return s["state"] == "CAPTURED" and a["state"] == "NET_SPENT" and a["attached"] == 0 and not jam(tid), short(a)


@case
def destroy_target():
    """Caught car deleted"""
    tid, s, _ = capture(); lua(f"getObjectByID({tid}):delete()"); time.sleep(1.5); a = st(); return s["state"] == "CAPTURED" and a["state"] == "NET_SPENT" and a["attached"] == 0, short(a)


@case
def destroy_during_capture():
    """Car deleted in the instant of first contact"""
    police(); tid = target("fullsize"); chase(tid); s = wait(lambda q: q["state"] in ("CAPTURE_PENDING", "CAPTURED"), 8); lua(f"getObjectByID({tid}):delete()"); time.sleep(1.5); a = st(); return a["state"] == "NET_SPENT" and a["attached"] == 0, {"at": s["state"], **short(a)}


@case
def destroy_police():
    """Police car deleted while holding a car: net stays in the wheel, no errors"""
    tid, s, _ = capture(); pid = int(lua("return be:getPlayerVehicleID(0)")); lua(f"be:enterVehicle(0,getObjectByID({tid}))"); time.sleep(.5); lua(f"getObjectByID({pid}):delete()"); time.sleep(1.5); j = jam(tid); n = lua("return tableSize(usGrappler_tib688.getDevices())")
    return s["state"] == "CAPTURED" and len(j) == 1 and n == "0", {"devices_left": n, "jam": j}


@case
def two_units():
    """Two police cars, each with its own target"""
    a = police(); b = target("fullsize", 8); off = 12
    ids = json.loads(lua(f'''local a=be:getPlayerVehicle(0) local f=vec3(a:getDirectionVector()) f.z=0 f:normalize() local r=f:cross(vec3(0,0,1)) local p=vec3(a:getPosition())+r*{off} local R=quat(0,0,1,0)*quat(a:getRotation())
local c=core_vehicles.spawnNewVehicle("roamer",{{config="/vehicles/roamer/ugfast.pc",pos=p,rot=R,autoEnterVehicle=false}}) local d=core_vehicles.spawnNewVehicle("covet",{{pos=p+f*8-r*.7,rot=R,autoEnterVehicle=false}}) return jsonEncode({{c:getID(),d:getID()}})''')); time.sleep(3)
    for i in (None, ids[0]): v(f"{ST}.toggleArmed() {ST}.deploy()", i)
    time.sleep(1.2); lua(f'''local f=vec3(be:getPlayerVehicle(0):getDirectionVector()) f.z=0 f:normalize() for i,s in pairs({{[{a}]=13,[{ids[0]}]=13,[{b}]=10,[{ids[1]}]=10}}) do local o=getObjectByID(i) o:queueLuaCommand("controller.mainController.setGearboxMode('realistic') controller.mainController.shiftToGearIndex(0) input.event('parkingbrake',0,2)") local w=f*s o:applyClusterVelocityScaleAdd(o:getRefNodeId(),0,w.x,w.y,w.z) end''')
    time.sleep(4); s, t = st(), st(ids[0]); return s["state"] == t["state"] == "CAPTURED" and s["target"] == b and t["target"] == ids[1], [short(s), short(t)]


@case
def heavy_load():
    """Medium truck pulling hard: tether holds or its fuse opens, without instability"""
    tid, s, line = capture(tmodel="md_series", gap=10, offset=-.95, speed=12, closing=3, thr=1, T=9, brake=1); return s["state"] in ("CAPTURED", "TETHER_RELEASED", "DEPLOYED", "NET_SPENT"), {**short(s), "rig": line}


@case
def fuse_break():
    """Overload: the tether fuse opens, the unit reports it and nothing else tears"""
    tid, s, _ = capture(); v("for _,b in ipairs(beamstate.tagBeamMap.usgrappler_fuse) do obj:breakBeam(b) end"); time.sleep(1); a = st(); d = do("installNet"); return a["state"] == "TETHER_RELEASED" and a["integrity"] == "failed" and d["state"] == "TETHER_RELEASED", short(a)


@case
def slow_motion():
    """Half simulation speed"""
    police(); tid = target("fullsize"); lua("simTimeAuthority.setInstant(0.5)"); chase(tid, T=5); until_done(10); s = st(); lua("simTimeAuthority.setInstant(1)"); return s["state"] == "CAPTURED", short(s)


@case
def low_fps():
    """Frame rate limited to 12 fps"""
    lua("rawset(_G,'ugF',{settings.getValue('FPSLimiter'),settings.getValue('FPSLimiterEnabled')}) settings.setValue('FPSLimiter',12) settings.setValue('FPSLimiterEnabled',true)")
    try: tid, s, line = capture(T=6); fps = lua("return string.format('%.0f',getConsoleVariable('fps::avg'))")
    finally: lua("settings.setValue('FPSLimiter',ugF[1]) settings.setValue('FPSLimiterEnabled',ugF[2])")
    return s["state"] == "CAPTURED", {**short(s), "fps": fps, "rig": line}


@case
def wheel_without_tread():
    """Vehicle data without tread nodes, without wheels, or not loaded yet"""
    police(); tid = target("fullsize", 20); r = lua(f'''local G=usGrappler_tib688 local d=core_vehicle_manager.getVehicleData({tid}).vdata local keep={{}} for k,w in pairs(d.wheels) do keep[k]=w.treadNodes w.treadNodes=nil end
G.onVehicleResetted({tid}) local a=G.rearWheels({tid}) for k,w in pairs(d.wheels) do w.treadNodes=keep[k] end local W=d.wheels d.wheels=nil G.onVehicleResetted({tid}) local b=G.rearWheels({tid}) d.wheels=W G.onVehicleResetted({tid}) local c=G.rearWheels({tid})
return jsonEncode({{a==false,b==false,c and #c.wheels,G.rearWheels(999999)==false}})'''); return json.loads(r) == [True, True, 2, True], r


@case
def trailer_books():
    """A capture is not booked as a towed trailer"""
    tid, s, _ = capture(); r = lua("return jsonEncode(core_trailerRespawn.getTrailerData())"); return s["state"] == "CAPTURED" and r in ("{}", "[]"), r


@case
def sounds_play():
    """Own sound files load and play"""
    police(); do("toggleArmed"); v(ST + ".deploy()"); time.sleep(.35)
    r = json.loads(lua("local o={} for _,s in pairs(Engine.Audio.getActiveSources()) do if tostring(s.name):find('^usgrappler_') then o[#o+1]={s.name,s.playing,s.total} end end return jsonEncode(o)")); return len(r) >= 10 and sum(1 for q in r if q[1]) >= 2, r


@case
def mission_end():
    """Level left and loaded again: lists are empty, unit works again"""
    tid, s, _ = capture(); lua("extensions.hook('onClientEndMission','/levels/smallgrid/info.json')"); n = lua("return tableSize(usGrappler_tib688.getDevices())"); police(); m = lua("return tableSize(usGrappler_tib688.getDevices())"); a = do("toggleArmed"); return n == "0" and m == "1" and a["state"] == "ARMED", {"after_end": n, "after_spawn": m}


if __name__ == "__main__":
    a = sys.argv[1:]; out = None
    if a[:1] == ["-o"]: out, a = a[1], a[2:]
    if a == ["list"]: print("\n".join(f"{k:24s}{f.__doc__.strip()}" for k, f in CASES.items())); sys.exit()
    for n in a:
        call("get_logs", {"lines": 1}); call("get_instability"); t0 = time.time()
        try: ok, ev = CASES[n]()
        except Exception as e: ok, ev = False, "test script: " + repr(e)
        inst = json.loads(call("get_instability") or "{}").get("count"); errs = [l[:220] for l in call("get_logs").splitlines() if "|E|" in l and re.search("grap|flexMesh|Lua|nan", l, re.I) and "nline" not in l]
        ok = bool(ok) and not inst and not [e for e in errs if "rappler" in e or "FATAL" in e]
        print(f"{'PASS' if ok else 'FAIL'} {n} ({time.time()-t0:.0f} s) {json.dumps(ev)[:700]}" + (f" INSTABILITY {inst}" if inst else "") + (f" ERRORS {errs[:3]}" if errs else ""), flush=True)
        if out:
            d = json.load(open(out)) if os.path.exists(out) else {}
            d[n] = {"what": CASES[n].__doc__.strip(), "ok": ok, "evidence": ev, "instability": inst, "errors": errs[:5], "seconds": round(time.time() - t0)}; json.dump(d, open(out, "w"), indent=1)

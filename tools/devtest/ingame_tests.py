"""In-game tests. They drive a running BeamNG.drive through its local test port (-enablemcp, 127.0.0.1:29292).
Setup and meaning of every case: docs/TEST_PLAN.md.   Usage: python ingame_tests.py [-o results.json] CASE [CASE ...] | list"""
import json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crossings

ST = "controller.getControllerSafe('usGrappler_tib688')"
RIG = "usGrapplerDev_tib688"
CASES = {}
A, B = "ARtahoe21", "ARexplorer18"      # the two police cars; "pickup" and others below are targets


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


def police(model=A, pc="ugfast"):
    lua("for _,o in ipairs(getAllVehicles()) do if o:getID()~=be:getPlayerVehicleID(0) then o:delete() end end")
    lua(f"extensions.unload('{RIG}') extensions.load('{RIG}')")
    lua(f'core_vehicles.replaceVehicle("{model}",{{config="/vehicles/{model}/{pc}.pc",licenseText=""}})'); time.sleep(2.2)
    return int(lua("return be:getPlayerVehicleID(0)"))


def target(model="fullsize", gap=8, offset=-.75, config=None, turn=False):
    c = f'config="{config}",' if config else ""; q = "" if turn else "quat(0,0,1,0)*"
    i = lua(f'''local a=be:getPlayerVehicle(0) local f=vec3(a:getDirectionVector()) f.z=0 f:normalize() local r=f:cross(vec3(0,0,1))
local p=vec3(a:getPosition())+f*{gap}+r*{offset} local b=core_vehicles.spawnNewVehicle("{model}",{{{c}pos=p,rot={q}quat(a:getRotation()),autoEnterVehicle=false}}) return b:getID()''')
    time.sleep(2.2); return int(i)


def chase(tid, speed=12, closing=3, offset=-.75, brake=.5, thr=.5, T=5, swerve=0):
    lua(f"{RIG}.start({{police=be:getPlayerVehicleID(0),target={tid},speed={speed},closing={closing},offset={offset},policeBrake={brake},targetThrottle={thr},time={T},swerve={swerve}}})")


def until_done(T):
    end = time.time() + T * 2 + 8
    while time.time() < end and lua(f"return {RIG}.running()") != "false": time.sleep(.3)
    return lua(f"return {RIG}.report(50)").splitlines()[0]


def recover():
    """Ask for the removal of the net until it is accepted. The slack tether lets both cars roll for about a second, and the unit refuses while they move."""
    for _ in range(12):
        s = do("recoverNet")
        if s["state"] != "TETHER_RELEASED": break
    return s


def still(*ids):
    for i in (None, *ids): v("controller.mainController.setGearboxMode('realistic') controller.mainController.shiftToGearIndex(0) input.event('throttle',0,2) input.event('brake',0,2) input.event('parkingbrake',1,2)", i)
    time.sleep(.8)


def capture(pmodel=A, tmodel="fullsize", gap=8, **k):
    """Chase until both cars stand still. Returns target id, status, rig summary."""
    police(pmodel); tid = target(tmodel, gap, k.get("offset", -.75), k.pop("config", None)); chase(tid, **k)
    line = until_done(k.get("T", 5)); return tid, st(), line


def net_edge():
    """Front corners of the net seen from the truck: reach ahead of the pivots and width, and distance to the arm tips."""
    return json.loads(lua('''local p=be:getPlayerVehicle(0) local d=usGrappler_tib688.getDevices()[p:getID()].nodes local function q(k) return vec3(p:getNodeAbsPositionXYZ(d[k])) end local f=vec3(p:getDirectionVector())
return jsonEncode({reach=((q"ugn5_0"+q"ugn5_12")*.5-q"ugpvr"):dot(f),width=(q"ugn5_0"-q"ugn5_12"):length(),right=(q"ugn5_0"-q"uga4r"):length(),left=(q"ugn5_12"-q"uga4l"):length()})'''))
def spread(e): return e["reach"] > .75 and 1.1 < e["width"] < 1.5 and max(e["right"], e["left"]) < .3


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
def deploy_raise(model=A):
    """Arms drop, tips open, net clears the road; unused net can be folded back"""
    police(model); do("toggleArmed"); v(ST + ".deploy()"); s = wait(lambda q: q["state"] == "DEPLOYED", 4); time.sleep(1)
    h = lua('''local p=be:getPlayerVehicle(0) local m={} for _,n in pairs(core_vehicle_manager.getVehicleData(p:getID()).vdata.nodes) do if n.name then m[n.name]=p:getNodeAbsPositionXYZ(n.cid) end end
local function z(k) local q=vec3(p:getNodeAbsPositionXYZ(usGrappler_tib688.getDevices()[p:getID()].nodes[k])) return q.z end return jsonEncode({tip=z("uga4r"),lead=z("ugn5_0"),mid=z("ugn5_6")})''')
    e = net_edge(); v(ST + ".raise()"); r = wait(lambda q: q["state"] == "ARMED", 9); h = json.loads(h); v(ST + ".deploy()"); wait(lambda q: q["state"] == "DEPLOYED", 4); time.sleep(1); g = net_edge()
    return spread(e) and spread(g) and s["state"] == "DEPLOYED" and .03 < h["tip"] < .25 and .03 < h["lead"] < .25 and r["state"] == "ARMED" and r["net"] == "new", {"height_m": {k: round(x, 3) for k, x in h.items()}, "after_raise": r["state"], "net": {a: round(x, 2) for a, x in e.items()}, "net_second_time": {a: round(x, 2) for a, x in g.items()}}


@case
def capture_rwd():
    """Rear wheel caught at 45 mph, target at full throttle"""
    tid, s, line = capture(speed=20, closing=3, thr=1, T=10); j = jam(tid); return s["state"] == "CAPTURED" and s["wheel"].startswith("R") and s["attached"] >= 4 and "dist=nil" not in line, {**short(s), "rig": line, "jam": j}


@case
def capture_fast():
    """Capture at 36 m/s (80 mph)"""
    tid, s, line = capture(speed=35, closing=3, thr=0, T=16, brake=.6); return s["state"] == "CAPTURED" and s["integrity"] == "intact", {**short(s), "rig": line}


@case
def capture_left():
    """Left rear wheel"""
    tid, s, line = capture(offset=1.3); return s["state"] == "CAPTURED" and s["wheel"] in ("RL", "RLL"), {**short(s), "rig": line}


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
    return other("van", offset=-.8, gap=10)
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
def explorer_capture():
    """Second police vehicle: Explorer"""
    tid, s, line = capture(pmodel=B); return s["state"] == "CAPTURED" and s["wheel"].startswith("R"), {**short(s), "rig": line}


@case
def explorer_deploy():
    """Explorer: deploy and raise"""
    return deploy_raise(B)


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


def watch(tid):
    """Every frame: how near each wheel of the target comes to the front edge of the net, along the road, and how far beside its middle it is then."""
    lua(f'''{RIG}.near={{}} local w=core_vehicle_manager.getVehicleData({tid}).vdata.wheels {RIG}.follow=function() local p,o=be:getPlayerVehicle(0),getObjectByID({tid}) if not o then return end local d=usGrappler_tib688.getDevices()[p:getID()].nodes
local function q(v,k) return vec3(v:getNodeAbsPositionXYZ(k)) end local m=(q(p,d.ugn5_0)+q(p,d.ugn5_12))*.5 local f=vec3(p:getDirectionVector()) local r=f:cross(vec3(0,0,1))
for _,x in pairs(w) do local e=(q(o,x.node1)+q(o,x.node2))*.5-m local a=math.abs(e:dot(f)) local n={RIG}.near[x.name] if not n or a<n[1] then {RIG}.near[x.name]={{a,e:dot(r)}} end end end return 1''')
def near():
    n = json.loads(lua(f"{RIG}.follow=nil return jsonEncode({RIG}.near)")); return {k: [round(a, 2) for a in x] for k, x in sorted(n.items())}


def no_capture(offset, turn=False, reach=(), **k):
    """reach: wheels that must come level with the net (within 0.45 m along the road), otherwise the run proves nothing"""
    police(); tid = target("fullsize", k.pop("gap", 8), offset, turn=turn); k = {"speed": 9, "closing": 3, "thr": .3, "T": 4, **k}; chase(tid, offset=offset, **k); watch(tid); seen = []
    end = time.time() + k["T"] + 3
    while time.time() < end and lua(f"return {RIG}.running()") != "false": s = st(); seen.append(s["state"]); time.sleep(.1)
    s = st(); n = near(); return "CAPTURED" not in seen and "CAPTURE_PENDING" not in seen and s["net"] == "new" and not jam(tid) and all(n[w][0] < .45 for w in reach), {**short(s), "states": sorted(set(seen)), "nearest_wheel_m_along_beside": n}


@case
def miss_between_wheels():
    """Net passes between the rear wheels: nothing is caught"""
    return no_capture(.38, closing=2, T=4, reach=("RL", "RR"))   # the cars' reference points are off centre: .38 puts both on one line
@case
def pass_alongside():
    """Police car overtakes one lane over, past rear and front wheel"""
    return no_capture(-3.0, closing=7, T=4, reach=("FR", "RR"))
@case
def front_wheel_oncoming():
    """Car facing the other way: its front wheel reaches the net first and is refused"""
    return no_capture(-.75, turn=True, speed=0, closing=3, thr=0, T=3.5, gap=9, reach=("FL",))
@case
def drop_on_bumper():
    """Arms dropped onto a bumper: either the net still opens, or the bent tip is reported and the unit refuses to work on"""
    police(); tid = target("van", 7.2, -.8); do("toggleArmed"); v(ST + ".deploy()"); time.sleep(6); s = st(); e = net_edge(); return (s["state"] == "FAULT" and bool(s.get("reason"))) or (s["state"] == "DEPLOYED" and spread(e)), {**short(s), "net": {a: round(x, 2) for a, x in e.items()}}


@case
def arms_on_moving_bumper():
    """Arms lowered late, onto the bumper of a van being closed on: caught, net properly open, or the fault reported (bent tip, arms blocked)"""
    police(); tid = target("van", 8, -.8); chase(tid, offset=-.8, T=4); time.sleep(5); s = st(); e = net_edge()
    return s["state"] == "CAPTURED" or (s["state"] == "FAULT" and re.search("bent|blocked", str(s.get("reason")))) or (s["state"] == "DEPLOYED" and spread(e)), {**short(s), "net": {a: round(x, 2) for a, x in e.items()}}


@case
def lateral_sweep():
    """How far off the target's line the police car may be: 8 approaches from 0 to 1.3 m. All within 1.1 m must catch"""
    r = {}
    for o in (0, -.15, -.3, -.45, -.6, -.95, -1.1, -1.3):
        police(); tid = target("fullsize", 8, o); chase(tid, offset=o, T=4); s = wait(lambda q: q["state"] in ("CAPTURED", "FAULT"), 7); r[o] = [s["state"], s.get("wheel"), s.get("reason")]
    return all(r[o][0] == "CAPTURED" for o in r if o > -1.2), r


@case
def full_service():
    """Shipped configuration with its real times: 30 s removal, 300 s net change"""
    police(pc="usgrappler_tib688_sheriff"); tid = target("fullsize"); chase(tid); until_done(5); still(tid); a = st(); do("releaseTether"); r = recover(); t = time.time()
    b = wait(lambda q: q["state"] == "NET_SPENT", 50); t1 = time.time() - t; v(ST + ".raise()"); wait(lambda q: q["motion"] == "up", 9); do("installNet"); t = time.time()
    c = wait(lambda q: q["state"] == "READY", 420); t2 = time.time() - t; return a["state"] == "CAPTURED" and r["state"] == "RECOVERING" and 25 < t1 < 40 and 290 < t2 < 330 and c["net"] == "new", {"removal_s": round(t1, 1), "change_s": round(t2, 1), "state": c["state"], "net": c["net"]}


@case
def stowed_contact():
    """Arms up and bumper pushed into the car: no capture"""
    pid = police(); tid = target("fullsize", 7.5); f = lua("local a=be:getPlayerVehicle(0) local d=vec3(a:getDirectionVector())*4 a:applyClusterVelocityScaleAdd(a:getRefNodeId(),0,d.x,d.y,0) return 1"); time.sleep(2.5); s = st(); return s["state"] == "STOWED" and not jam(tid), short(s)


@case
def service_cycle():
    """Release, refusals, recovery, no reuse of the spent net, timed refit, second deployment"""
    for _ in range(3):                # now and then the target does not drive off and stands over the arms, which then rightly refuse to go up (see full_service_on_arms)
        tid, s, _ = capture(); still(tid)
        if st()["payout"] > .5: break
    log = [("caught", s["state"])]
    def step(n, q): log.append((n, q["state"], q["motion"], q.get("damage") or "")); return q
    a = step("install while attached", do("installNet")); b = step("raise while attached", do("raise")); c = step("release", do("releaseTether")); r = step("recover", recover())
    e = step("recovered", wait(lambda q: q["state"] == "NET_SPENT", 6)); jm = jam(tid); f = step("install with arms down", do("installNet")); g = step("arm a spent net", do("toggleArmed"))
    v(ST + ".raise()"); step("raised", wait(lambda q: q["motion"] == "up", 9)); h = step("deploy a spent net", do("deploy")); i = do("installNet")
    for _ in range(20):
        if i["state"] == "RELOADING": break
        time.sleep(.3); i = do("installNet")
    step("install", i); t0 = time.time(); k = step("fitted", wait(lambda q: q["state"] in ("READY", "STOWED"), 14)); dt = time.time() - t0
    do("toggleArmed"); v(ST + ".deploy()"); m = step("second use", wait(lambda q: q["state"] == "DEPLOYED", 4)); time.sleep(1); w = net_edge()
    ok = a["state"] == b["state"] == "CAPTURED" and c["state"] == "TETHER_RELEASED" and e["state"] == f["state"] == g["state"] == h["state"] == "NET_SPENT" and h["motion"] == "up" and not jm and k["net"] == "new" and abs(k["length"] - 4.55) < .05 and m["state"] == "DEPLOYED" and spread(w)
    return ok, {"steps": log, "refit_s": round(dt, 1), "tether_after_refit_m": round(k["length"], 2), "second_net": {a: round(x, 2) for a, x in w.items()}}


@case
def stray_net():
    """Used net thrown 300 m away (by the test): it is put back, and a new net can be fitted"""
    far = "(function() local m,o=0,obj:getNodePosition(beamstate.nodeNameMap.ugpvr) for r=0,5 do for c=0,12 do m=math.max(m,(obj:getNodePosition(beamstate.nodeNameMap['ugn'..r..'_'..c])-o):length()) end end return m end)()"
    tid, s, line = capture(); still(tid); do("releaseTether"); recover(); a = wait(lambda q: q["state"] == "NET_SPENT", 20)
    v("for r=0,5 do for c=0,12 do local n=beamstate.nodeNameMap['ugn'..r..'_'..c] obj:setNodePosition(n,obj:getNodePosition(n)+vec3(300,0,50)) end end"); time.sleep(.15); thrown = ask(far); time.sleep(3); back = ask(far)
    v(ST + ".raise()"); wait(lambda q: q["motion"] == "up", 9); v(ST + ".installNet()"); b = wait(lambda q: q["state"] == "STOWED", 45); home = ask(far)
    return a["state"] == "NET_SPENT" and thrown > 100 and back < 35 and b["state"] == "STOWED" and home < 1.2, {"caught": s["state"], "thrown_m": thrown, "after_3_s_m": back, "end": b["state"], "home_m": home}


@case
def fold_cycles():
    """Unused net folded back and dropped again 7 times: it opens every time, and no strap is left outside the tray"""
    police(); do("toggleArmed"); off = []
    for _ in range(7):
        v(ST + ".deploy()"); s = wait(lambda q: q["state"] in ("DEPLOYED", "FAULT"), 3.5); time.sleep(.6); e = net_edge()
        if s["state"] != "DEPLOYED" or not spread(e): return False, {"cycle": len(off), **short(s), "net": e, "furthest_cm": off}
        v(ST + ".raise()"); wait(lambda q: q["state"] in ("ARMED", "FAULT"), 9); off.append(ask("""(function() local m,w=beamstate.nodeNameMap,0 local function P(n) return vec3(obj:getNodePosition(m[n])) end local function H(n) local q=v.data.nodes[m[n]] return q.packX and vec3(q.packX,q.packY,q.packZ) or vec3(q.pos) end
local function frame(G) local o=G("ugpvr") local x=(G("ugpvl")-o):normalized() local y=x:cross(G("ugf3r")-o):normalized() return o,x,y,y:cross(x) end local o,x,y,z=frame(P) local p,a,b,c=frame(H)
for n in pairs(m) do if n:find("^ug[nty]") then local d,e=P(n)-o,H(n)-p w=math.max(w,(vec3(d:dot(x),d:dot(y),d:dot(z))-vec3(e:dot(a),e:dot(b),e:dot(c))):length()) end end return w*100 end)()"""))
    return max(off) < 6, {"furthest_cm": [round(x, 1) for x in off]}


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
local c=core_vehicles.spawnNewVehicle("{B}",{{config="/vehicles/{B}/ugfast.pc",pos=p,rot=R,autoEnterVehicle=false}}) local d=core_vehicles.spawnNewVehicle("covet",{{pos=p+f*8-r*.7,rot=R,autoEnterVehicle=false}}) return jsonEncode({{c:getID(),d:getID()}})''')); time.sleep(3)
    for i in (None, ids[0]): v(f"{ST}.toggleArmed() {ST}.deploy()", i)
    time.sleep(1.2); lua(f'''local f=vec3(be:getPlayerVehicle(0):getDirectionVector()) f.z=0 f:normalize() for i,s in pairs({{[{a}]=13,[{ids[0]}]=13,[{b}]=10,[{ids[1]}]=10}}) do local o=getObjectByID(i) o:queueLuaCommand("controller.mainController.setGearboxMode('realistic') controller.mainController.shiftToGearIndex(0) input.event('parkingbrake',0,2)") local w=f*s o:applyClusterVelocityScaleAdd(o:getRefNodeId(),0,w.x,w.y,w.z) end''')
    time.sleep(4); s, t = st(), st(ids[0]); return s["state"] == t["state"] == "CAPTURED" and s["target"] == b and t["target"] == ids[1], [short(s), short(t)]


@case
def heavy_load():
    """Medium truck pulling hard: tether holds or its fuse opens, without instability"""
    tid, s, line = capture(tmodel="md_series", gap=10, offset=-.95, speed=12, closing=3, thr=1, T=9, brake=1); print("   jam", jam(tid)); return s["state"] in ("CAPTURED", "TETHER_RELEASED", "DEPLOYED", "NET_SPENT"), {**short(s), "rig": line}


def truck(model, config, **k):
    """A heavy vehicle that goes on driving. Returns what the net did and how fast the truck still is at the end."""
    tid, s, line = capture(tmodel=model, config=config, **{**dict(gap=12, offset=-.95, speed=14, closing=3, thr=1, T=14, brake=1), **k})
    return tid, {**short(s), "jam": jam(tid), "kg": ask("obj:calcBeamStats().total_weight", tid), "truck_kmh": round(float(lua(f"return getObjectByID({tid}):getVelocity():length()*3.6"))), "rig": line}


@case
def too_heavy():
    """Loaded 6x4 truck under power against the SUV: it is not held. The net grinds up, or the tether tears"""
    tid, r = truck("us_semi", "/vehicles/us_semi/t83s_dump.pc"); return r["state"] in ("NET_SPENT", "TETHER_RELEASED") or r["truck_kmh"] > 15, r


def crash(model, what, kmh):
    """Straight into a parked obstacle, arms up. Speed lost at the impact, damage of the car, how far the unit was pushed back"""
    q = lambda: json.loads(lua("""local p=be:getPlayerVehicle(0) local d=usGrappler_tib688.getDevices()[p:getID()].nodes local a=(vec3(p:getNodeAbsPositionXYZ(d.ugpvr))+vec3(p:getNodeAbsPositionXYZ(d.ugpvl)))*.5
return jsonEncode{(a-vec3(p:getNodeAbsPositionXYZ(p:getRefNodeId()))):length(),p:getVelocity():length()*3.6,(map.objects[p:getID()] or {}).damage or -1}"""))
    police(model); target(what, 11, 0); a = q(); v("input.event('parkingbrake',0,2)")
    lua(f"local p=be:getPlayerVehicle(0) local f=vec3(p:getDirectionVector())*{kmh / 3.6} p:applyClusterVelocityScaleAdd(p:getRefNodeId(),0,f.x,f.y,0) return 1"); time.sleep(2); b = q()
    return {"kmh": kmh, "kmh_after": round(b[1]), "damage": round(b[2]), "pushed_back_cm": round((a[0] - b[0]) * 100), "integrity": st().get("integrity"), "reason": st().get("reason")}


@case
def crash_holds():
    """Both cars into a parked car at 70 km/h: the unit may bend but stays on"""
    r = {m: crash(m, "fullsize", 70) for m in (A, B)}; return all(x["kmh_after"] < 45 and x["integrity"] == "intact" and not x["reason"] for x in r.values()), r


@case
def heavy_coasting():
    """The same truck without throttle: shows how far the net alone slows it"""
    tid, r = truck("us_semi", "/vehicles/us_semi/t83s_dump.pc", thr=0); return r["state"] in ("CAPTURED", "NET_SPENT", "TETHER_RELEASED"), r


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
    """Frames held back 90 ms each. The game then simulates its maximum of 50 ms per frame, the coarsest step there is"""
    police(); tid = target("fullsize"); lua(f"{RIG}.follow=function() local e=os.clockhp()+0.09 while os.clockhp()<e do end end")
    chase(tid, T=6); until_done(8); s = st(); n = json.loads(lua(f"local r={RIG}.result local n,t=0,0 for _,l in ipairs(r.log) do n=n+1 t=t+l.dt end return jsonEncode({{n/t}})"))[0]; lua(f"{RIG}.follow=nil")
    return s["state"] == "CAPTURED" and n < 21, {**short(s), "frames_per_simulated_second": round(n, 1)}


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
    """Level really left and loaded again while a car is caught"""
    tid, s, _ = capture(); lua('freeroam_freeroam.startFreeroam("/levels/smallgrid/info.json") return 1'); time.sleep(6)
    for _ in range(40):
        time.sleep(1)
        try:
            if int(lua("return be:getPlayerVehicleID(0)")) > 0 and lua("return tostring(core_gamestate.getLoadingStatus and core_gamestate.getLoadingStatus('worldReadyState') or 0)") is not None: break
        except Exception: pass
    time.sleep(3); n = lua("return usGrappler_tib688 and tableSize(usGrappler_tib688.getDevices()) or 0"); lua("extensions.load('ui_visibility')"); police(); m = lua("return tableSize(usGrappler_tib688.getDevices())"); a = do("toggleArmed"); return m == "1" and a["state"] == "ARMED", {"caught_before": s["state"], "devices_after_load": n, "after_spawn": m}


PLAY = """usGrapplerDev_tib688.arms={} usGrapplerDev_tib688.follow=function() local p=be:getPlayerVehicle(0) local d=usGrappler_tib688.getDevices()[p:getID()].nodes local function q(k) return vec3(p:getNodeAbsPositionXYZ(d[k])) end
local o=(q"ugpvr"+q"ugpvl")*.5 local x=(q"ugpvl"-q"ugpvr"):normalized() local y=x:cross(q"ugf3r"-q"ugpvr"):normalized() local z=y:cross(x) local r,low={},9 for i,k in ipairs{"uga2r","uga2l","uga4r","uga4l"} do local e=q(k)-o r[i*3-2],r[i*3-1],r[i*3]=e:dot(x),e:dot(y),e:dot(z) low=math.min(low,q(k).z) end r[13]=low
local A=usGrapplerDev_tib688.arms A[#A+1]=r end return 1"""


def play():
    """Largest movement of elbows and tips against the frame since the last call, in mm: sideways, along, up; and the lowest height of the arms."""
    a = json.loads(lua(f"local a=jsonEncode({RIG}.arms) {RIG}.arms={{}} return a")); r = lambda i: (max(s[i] for s in a) - min(s[i] for s in a)) * 1000
    turns = 0                                  # how often the tips change direction up and down by more than 1 cm: trembling
    for i in (8, 11):
        z = a[0][i]; way = 0; n = 0
        for s in a:
            if way >= 0 and s[i] < z - .01: n += way > 0; way = -1
            elif way <= 0 and s[i] > z + .01: n += way < 0; way = 1
            if way == 0: continue
            if (s[i] - z) * way > 0: z = s[i]
        turns = max(turns, n)
    return {"turns": turns, "elbow_mm": [round(max(r(i), r(i + 3))) for i in range(3)], "tip_mm": [round(max(r(i + 6), r(i + 9))) for i in range(3)], "lowest_cm": round(min(s[12] for s in a) * 100, 1)}


@case
def arms_rigid(model=A, out=False):
    """Lowered arms, 2 s swerving at 16 m/s, then full braking: in the curves they keep clear of the road without trembling, and never give way sideways. Under full braking the tips may touch the road"""
    police(model); do("toggleArmed"); v(ST + ".deploy()"); wait(lambda q: q["state"] == "DEPLOYED", 4); time.sleep(.8)
    if out: v(ST + ".toggleExtend()"); wait(lambda q: q["extension"] >= .399, 4); time.sleep(.3)
    lua("local p=be:getPlayerVehicle(0) local f=vec3(p:getDirectionVector())*16 p:applyClusterVelocityScaleAdd(p:getRefNodeId(),0,f.x,f.y,0) return 1"); v("input.event('parkingbrake',0,2) input.event('throttle',.4,2) input.event('steering',.25,2)"); lua(PLAY); time.sleep(1)
    v("input.event('steering',-.3,2)"); time.sleep(1); a = play(); v("input.event('steering',0,2) input.event('throttle',0,2) input.event('brake',1,2)"); time.sleep(2); b = play(); lua(f"{RIG}.follow=nil return 1"); s = st()
    return a["lowest_cm"] > .5 and a["turns"] <= 3 and max(a["elbow_mm"][0], b["elbow_mm"][0], a["tip_mm"][0], b["tip_mm"][0]) < 10 and s["state"] == "DEPLOYED", {"swerving": a, "braking": b, **short(s)}


@case
def arms_rigid_extended():
    """The same with the cylinder fully out"""
    return arms_rigid(A, True)
@case
def arms_rigid_explorer():
    """The same on the Explorer"""
    return arms_rigid(B)


@case
def extend_cycle(model=A):
    """Cylinder: refused with the arms up, 0.40 m out, stops half way on a second press, pulls in by itself before the arms are raised"""
    police(model); do("toggleArmed"); a = do("toggleExtend"); v(ST + ".deploy()"); wait(lambda q: q["state"] == "DEPLOYED", 4); time.sleep(.8); e0 = net_edge(); v(ST + ".toggleExtend()"); b = wait(lambda q: q["extension"] >= .399, 4); time.sleep(.3); e1 = net_edge()
    v(ST + ".toggleExtend()"); time.sleep(.8); c = do("toggleExtend"); time.sleep(.5); d = st(); v(ST + ".raise()"); r = wait(lambda q: q["state"] == "ARMED", 12); v(ST + ".deploy()"); wait(lambda q: q["state"] == "DEPLOYED", 4); time.sleep(.8); e2 = net_edge()
    return a["extension"] == 0 and b["state"] == "DEPLOYED" and .36 < e1["reach"] - e0["reach"] < .44 and abs(e1["width"] - e0["width"]) < .05 and .05 < c["extension"] < .38 and abs(d["extension"] - c["extension"]) < .002 and r["state"] == "ARMED" and r["extension"] == 0 and spread(e0) and spread(e2), {
        "reach_m": [round(x["reach"], 2) for x in (e0, e1, e2)], "width_m": [round(x["width"], 2) for x in (e0, e1, e2)], "stopped_at": round(c["extension"], 2), "after_raise": r["state"]}


@case
def extend_cycle_explorer():
    """The same on the Explorer"""
    return extend_cycle(B)


def far(model, out, pmodel=A, offset=-.8):
    police(pmodel); tid = target(model, 13, offset); chase(tid, offset=offset, T=8, closing=2.2)
    wait(lambda q: q["state"] == "DEPLOYED", 4)
    if out: v(ST + ".toggleExtend()")
    line = until_done(8); s = st(); g = re.search(r"caughtGap=([\d.]+)", line); return s, float(g.group(1)) if g else None


@case
def extend_capture():
    """Van and long-bed pickup caught with the arms out: the police truck stays further back than with the arms in"""
    r = {}; ok = True
    for m in ("van", "pickup"):
        a, ga = far(m, False); b, gb = far(m, True); r[m] = {"arms_in": [a["state"], ga and round(ga, 2)], "arms_out": [b["state"], gb and round(gb, 2)]}; ok = ok and b["state"] == "CAPTURED" and gb and (not ga or gb - ga > .2)
    return ok, r


@case
def extend_capture_explorer():
    """Explorer, arms out"""
    s, g = far("fullsize", True, B, -.75); return s["state"] == "CAPTURED", {**short(s), "gap": g}


@case
def extend_blocked():
    """Cylinder driven against the tires of a parked car: it stops, nothing bends, and it pulls in again"""
    police(); do("toggleArmed"); v(ST + ".deploy()"); wait(lambda q: q["state"] == "DEPLOYED", 4); time.sleep(.8); tid = target("fullsize", 9, .38); still(tid)   # .38: both cars on one line, so the tires stand in front of the tips
    # put the car 0.2 m in front of the tips, its tires in line with them; spawning it there would make the game move it aside
    lua(f'''local p,o=be:getPlayerVehicle(0),getObjectByID({tid}) local n=usGrappler_tib688.getDevices()[p:getID()].nodes local f=vec3(p:getDirectionVector()) local r=f:cross(vec3(0,0,1)) local function q(x,k) return vec3(x:getNodeAbsPositionXYZ(k)) end local w={{}}
for _,x in pairs(core_vehicle_manager.getVehicleData({tid}).vdata.wheels) do w[x.name]=x end local m=(q(o,w.RR.node1)+q(o,w.RL.node1))*.5-(q(p,n.uga4r)+q(p,n.uga4l))*.5
local c=vec3(o:getPosition())-f*(m:dot(f)-w.RR.radius-.2)-r*m:dot(r) o:setClusterPosRelRot(o:getRefNodeId(),c.x,c.y,c.z,0,0,0,1) return 1'''); time.sleep(.5)
    a = wait(lambda q: q["state"] in ("DEPLOYED", "FAULT"), 6); time.sleep(.5); v(ST + ".toggleExtend()"); time.sleep(2.6); b = st(); v(ST + ".toggleExtend()"); time.sleep(2.4); c = st()
    return a["state"] == "DEPLOYED" and not b["extending"] and .02 < b["extension"] < .39 and b["state"] in ("DEPLOYED", "CAPTURED") and not b.get("reason") and c["extension"] < .01, {"tip_to_tire_before_m": .2, "stopped_at": round(b["extension"], 3), "after": round(c["extension"], 3), **short(c)}


CONTACT = "extensions.usGrapplerContact_tib688"
def crossed(p, t, offset, swerve, on):
    police(p); tid = target(t, 8, offset); v(f"{CONTACT}.clear() {CONTACT}.off={'false' if on else 'true'}"); chase(tid, offset=offset, T=4.5, thr=.7, swerve=swerve, brake=.25); crossings.start(lua, RIG, tid); until_done(4.5)
    s = st(); cut, frames = crossings.stop(lua, RIG); return {"state": s["state"], "frames": frames, **cut}


@case
def strap_contact():
    """Strap pieces that cut through the caught car's bodywork while it pulls straight and aside, with the contact and without it"""
    r = {}; n = [0, 0]
    for a in ((A, "pickup", -.8, 0), (A, "fullsize", -.75, 5), (B, "covet", -.7, -5)) * 2:       # twice: single runs scatter
        for on in (1, 0): x = crossed(*a, on); r.setdefault(f"{a[0]} > {a[1]} {a[3]:+d} m " + ("on" if on else "off"), []).append(x); n[on] += sum(y for k, y in x.items() if k.startswith("target"))
    return n[1] < .5 * n[0], {"with_contact": round(n[1] / 6, 2), "without": round(n[0] / 6, 2), **r}


@case
def key_actions():
    """All eight actions have their keys, and the game has not switched them off. Real key presses: key_press_test.py"""
    police(); r = json.loads(lua("""local o={} for _,d in pairs(core_input_bindings.bindings) do for _,b in ipairs(d.contents.bindings) do if tostring(b.action):find('usgrappler_') and not b.unused then o[b.action]=b.control end end end return jsonEncode(o)"""))
    want = {b["action"].split("__")[-1]: b["control"] for b in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../vehicles/ARtahoe21/inputmaps/keyboard_usgrappler_tib688.json")))["bindings"]}
    got = {k.split("__")[-1]: x for k, x in r.items()}; return got == want, got


def run(names, out=None):
    for n in names:
        call("get_logs", {"lines": 1}); call("get_instability"); t0 = time.time()
        try: ok, ev = CASES[n]()
        except Exception as e: ok, ev = False, "test script: " + repr(e)
        inst = json.loads(call("get_instability") or "{}").get("count"); errs = [l[:260] for l in call("get_logs").splitlines() if "|E|" in l and re.search("grap|flexMesh|Lua|nan", l, re.I) and "nline" not in l]
        # the game's own coupler bookkeeping stops with an error when a vehicle is deleted in the frame it is coupled: listed, not hidden
        stock = [i for i, e in enumerate(errs) if "core/vehicles.lua" in e]; own = [e for i, e in enumerate(errs) if i not in {j + k for j in stock for k in (0, 1, 2)}]
        ok = bool(ok) and not inst and not [e for e in own if "rappler" in e or "FATAL" in e]
        print(f"{'PASS' if ok else 'FAIL'} {n} ({time.time()-t0:.0f} s) {json.dumps(ev)[:700]}" + (f" INSTABILITY {inst}" if inst else "") + (f" ERRORS {errs[:3]}" if errs else ""), flush=True)
        if out:
            d = json.load(open(out)) if os.path.exists(out) else {}
            d[n] = {"what": CASES[n].__doc__.strip(), "ok": ok, "evidence": ev, "instability": inst, "errors": errs[:5], "seconds": round(time.time() - t0)}; json.dump(d, open(out, "w"), indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]; out = None
    if a[:1] == ["-o"]: out, a = a[1], a[2:]
    if a == ["list"]: print("\n".join(f"{k:24s}{f.__doc__.strip()}" for k, f in CASES.items())); sys.exit()
    run(a, out)

"""Two players over BeamMP, simulated in one game. See docs/MULTIPLAYER.md.
Needs BeamMP's own folder lua/vehicle/extensions/BeamMP in the test profile (from the player's BeamMP.zip; not part of this repository).
Usage: python beammp_tests.py [-o results.json] CASE [CASE ...] | list"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ingame_tests as I
from ingame_tests import lua, v, ask, st, chase, until_done, wait, still, do, recover, short, ST, RIG

MP = "usGrapplerDevMp_tib688"
CASES = {}
GAP = 60      # m between the two worlds
def case(f): CASES[f.__name__] = f; return f


def limit(n):
    """Frame rate of the game, also while its window is in the background. Each player's PC adds about one frame of error to the copies."""
    lua(f"for k,x in pairs({{fpsLimitEnabled={str(bool(n)).lower()},fpsLimit={n or 60},fpsLimitBackgroundEnabled=true,fpsLimitBackground={n or 30}}}) do settings.setValue(k,x) end")
def fps(): a = int(lua("return Engine.Render.getFrameId()")); time.sleep(1); return int(lua("return Engine.Render.getFrameId()")) - a


def worlds(pmodel=I.A, tmodel="fullsize", gap=13, offset=-.75, pc="ugfast", rate=60, **net):
    """Ids: police, copy of the target (world A), copy of the police, target (world B)."""
    limit(rate); p = I.police(pmodel, pc); tc = I.target(tmodel, gap, offset)
    lua(f"extensions.unload('{MP}') extensions.load('{MP}')")
    ids = json.loads(lua(f'''local a=be:getPlayerVehicle(0) local f=vec3(a:getDirectionVector()) f.z=0 f:normalize() local r=f:cross(vec3(0,0,1)) local R=quat(0,0,1,0)*quat(a:getRotation())
local c=core_vehicles.spawnNewVehicle("{pmodel}",{{config="/vehicles/{pmodel}/{pc}.pc",pos=vec3(a:getPosition())+r*{GAP},rot=R,autoEnterVehicle=false}})
local d=core_vehicles.spawnNewVehicle("{tmodel}",{{pos=vec3(getObjectByID({tc}):getPosition())+r*{GAP},rot=R,autoEnterVehicle=false}}) return jsonEncode({{c:getID(),d:getID()}})''')); time.sleep(3)
    opts = ",".join(f"{k}={x}" for k, x in net.items()); lua(f"{MP}.start({{police={p},targetCopy={tc},policeCopy={ids[0]},target={ids[1]},{opts}}})"); time.sleep(1.2)
    return p, tc, ids[0], ids[1]


def both(p, c): return st(p), st(c)
def count(): return json.loads(lua(f"return jsonEncode({MP}.count)"))
def error(): return {k: round(x, 2) for k, x in json.loads(lua(f"return jsonEncode({MP}.error())")).items()}
def gaps(): return [round(x, 1) for x in json.loads(lua(f"return jsonEncode({MP}.gaps())"))]
def speed(i): return json.loads(lua(f"return jsonEncode({{vec3(getObjectByID({i}):getVelocity()):length()}})"))[0]
def moved(i, T=2):
    """Way of this car within T seconds, m. Its driver still has a foot on the throttle, so the car jerks on the strap and a single speed says little."""
    q = f"local p=getObjectByID({i}):getPosition() return jsonEncode({{p.x,p.y}})"; a = json.loads(lua(q)); time.sleep(T); b = json.loads(lua(q)); return round(((a[0]-b[0])**2 + (a[1]-b[1])**2) ** .5, 2)
def apart(a, b): return round(json.loads(lua(f"return jsonEncode({{(vec3(getObjectByID({a}):getPosition())-vec3(getObjectByID({b}):getPosition())):length()}})"))[0], 1)
def tied(c, t, T=3):
    """On the other driver's PC the two cars stay within the length of the strap. That driver keeps the throttle and can still swing about on it (without the link: 36 m in 2 s)."""
    return all((time.sleep(1) or apart(c, t)) < 16 for _ in range(T))
def brief(s): return {k: (round(x, 2) if isinstance(x, float) else x) for k, x in s.items() if k in ("state", "motion", "arm", "extension", "wheel", "attached", "payout", "peak", "integrity", "net", "reason")}


@case
def arms_follow():
    """Arms down, cylinder out, stop half way, in, arms up, safe: the copy does the same"""
    p, tc, c, t = worlds(gap=25); log = []
    def check(name, q, T=9):
        end = time.time() + T
        while time.time() < end:
            a, b = both(p, c)
            if q(a) and q(b): break
            time.sleep(.2)
        log.append([name, bool(q(a) and q(b)), a["state"], b["state"], round(b["arm"], 2), round(b["extension"], 2)])
    do("toggleArmed"); check("armed", lambda s: s["state"] == "ARMED")
    v(ST + ".deploy()"); check("down", lambda s: s["state"] == "DEPLOYED" and s["motion"] == "down" and s["arm"] > .9)
    v(ST + ".toggleExtend()"); time.sleep(1); v(ST + ".toggleExtend()"); check("half out", lambda s: .1 < s["extension"] < .35 and not s["extending"]); x = [s["extension"] for s in both(p, c)]
    v(ST + ".toggleExtend()"); check("in", lambda s: s["extension"] == 0)
    v(ST + ".raise()"); check("up", lambda s: s["state"] == "ARMED" and s["motion"] == "up")
    do("toggleArmed"); check("safe", lambda s: s["state"] == "STOWED")
    return all(l[1] for l in log) and abs(x[0] - x[1]) < .01, {"steps": log, "half_out_m": [round(y, 3) for y in x], "net": count()}


def catch(T=6, **k):
    """Chase the real police car against the real target, each in its own world."""
    net = k.pop("net", {}); brake = k.pop("brake", .5); thr = k.pop("thr", .5); off = k.get("offset", -.75)
    p, tc, c, t = worlds(**k, **net)
    lua(f"""local f=vec3(getObjectByID({p}):getDirectionVector()) f.z=0 f:normalize() for i,s in pairs({{[{c}]=15,[{tc}]=12}}) do local o=getObjectByID(i) o:applyClusterVelocityScaleAdd(o:getRefNodeId(),0,f.x*s,f.y*s,0) end
{RIG}.start({{police={p},target={t},speed=12,closing=3,offset={off + GAP},policeBrake={brake},targetThrottle={thr},time={T},swerve=0}})""")
    return p, tc, c, t


def caught(T=9, **k):
    """A catch that has come to rest. Also returns the log of the chase."""
    p, tc, c, t = catch(T, **k); log = []; end = time.time() + T * 2 + 8
    while time.time() < end and lua(f"return {RIG}.running()") != "false":
        a, b = both(p, c); log.append([a["state"], b["state"], b["attached"], round(speed(p), 1), round(speed(t), 1), error(), gaps()]); time.sleep(.3)
    # the automatic gearbox would take a brake held at standstill as reverse; the other driver keeps the throttle
    v("controller.mainController.setGearboxMode('realistic') controller.mainController.shiftToGearIndex(0) input.event('throttle',0,2) input.event('brake',1,2) input.event('parkingbrake',1,2)", p); time.sleep(1)
    return p, tc, c, t, log


def agree(p, c, state, T=6):
    """Wait until the unit and its copy are both in this state."""
    end = time.time() + T
    while time.time() < end:
        a, b = both(p, c)
        if a["state"] == b["state"] == state: return True
        time.sleep(.2)
    return False


def reach(i):
    """Distance of the furthest net point from the frame of this unit, m"""
    return round(ask("(function() local m,o=0,obj:getNodePosition(beamstate.nodeNameMap.ugpvr) for r=0,5 do for c=0,12 do m=math.max(m,(obj:getNodePosition(beamstate.nodeNameMap['ugn'..r..'_'..c])-o):length()) end end return m end)()", i) or -1, 2)


def held(i, tid): return any(x["wheel"] and x["contacts"] for x in I.jam(tid).values())
def result(p, c, t, **more): a, b = both(p, c); return {"police": brief(a), "copy": brief(b), "jam_on_real_target": I.jam(t), "net": count(), "fps": fps(), **more}


@case
def capture():
    """Catch over the network, 50 ms: the other driver's real wheel is braked and their car is stopped"""
    p, tc, c, t, log = caught(); worst = max(max(l[5].values()) for l in log)
    return agree(p, c, "CAPTURED") and held(c, t) and tied(c, t) and (way := moved(t)) < 10, result(p, c, t, way_in_2s_m=way, worst_error_m=worst, log=log[::3])


def whole(i):
    """Share of the unbroken beams that hold this unit on its vehicle and its arms on the frame"""
    return round(ask("(function() local n,a=0,0 for _,b in pairs(v.data.beams) do local g=b.breakGroup if type(g)=='string' and (g:find('usgrappler_mount') or g:find('usgrappler_pivot') or g:find('usgrappler_tip')) then a=a+1 if not obj:beamIsBroken(b.cid) then n=n+1 end end end return n/a end)()", i), 2)


@case
def jolts():
    """Position packets stop for 1.5 s three times after the catch, so BeamMP moves the copies with jolts: both keep the net on the wheel and a whole unit, and the copy's strap is as long as the real one 2 s later"""
    p, tc, c, t = catch(5); ok = agree(p, c, "CAPTURED", 8); o = []
    for _ in range(3):
        lua(f"{MP}.net({{loss=1}})"); time.sleep(1.5); lua(f"{MP}.net({{loss=.02}})"); time.sleep(2); a, b = both(p, c); first = abs(a["payout"] - b["payout"]); t0 = time.time()
        while abs(a["payout"] - b["payout"]) >= .1 and time.time() - t0 < 2: time.sleep(.1); a, b = both(p, c)      # the copy follows a strap that is running out at 2 m/s
        o.append([a["state"], b["state"], a["attached"], b["attached"], round(a["payout"], 2), round(b["payout"], 2), held(c, t), round(first, 2), round(time.time() - t0, 1)])
    w = [whole(p), whole(c)]
    return ok and w == [1, 1] and all(x[0] == x[1] == "CAPTURED" and x[6] and x[2] and x[3] and abs(x[4] - x[5]) < .1 for x in o), {"police_copy_attached_payout_held_behind_m_caught_up_s": o, "whole": w, "net": count()}


@case
def copy_rammed():
    """The copy of the police car is thrown against the other car and the copy of the unit stays whole, as the real one was not hit. Then its arms still go down and out"""
    p, tc, c, t = worlds(gap=14, offset=0); do("toggleArmed"); v(ST + ".deploy()"); agree(p, c, "DEPLOYED")
    lua(f"local o=getObjectByID({c}) local f=vec3(o:getDirectionVector()) o:applyClusterVelocityScaleAdd(o:getRefNodeId(),0,f.x*22,f.y*22,0)"); time.sleep(3); w = [whole(p), whole(c)]
    v(ST + ".toggleExtend()"); time.sleep(4); a, b = both(p, c)
    return w == [1, 1] and abs(a["extension"] - b["extension"]) < .02 and a["extension"] > .3, {"whole": w, "police": brief(a), "copy": brief(b)}


@case
def extend_while_moving():
    """Cylinder in and out while the cars drive, with jitter and lost packets: the copy is never more than a few cm off and does not stutter"""
    p, tc, c, t = worlds(gap=120, offset=0, loss=.15, jitter=.05, delay=.08); do("toggleArmed"); v(ST + ".deploy()"); agree(p, c, "DEPLOYED"); o = []
    v("controller.mainController.setGearboxMode('arcade') input.event('parkingbrake',0,2) input.event('throttle',.35,2)", p)
    v(ST + ".toggleExtend()"); end = time.time() + 6.5; back = False
    while time.time() < end:
        a, b = both(p, c); o.append([round(a["extension"], 3), round(b["extension"], 3)]); time.sleep(.15)
        if not back and a["extension"] >= .4: v(ST + ".toggleExtend()"); back = True
    still(p); worst = max(abs(x - y) for x, y in o)
    return worst < .06 and back and o[-1] == [0, 0], {"worst_m": round(worst, 3), "police_copy": o[::3]}


@case
def capture_no_link():
    """Control: the same chase with the messages of the unit blocked. The other driver feels nothing, so the case above measures the link"""
    lua("ugBlock=true")
    try:
        p, tc, c, t, log = caught(6); way = moved(t)
        return st(c)["state"] == "STOWED" and not held(c, t) and way > 10, result(p, c, t, way_in_2s_m=way)
    finally: lua("ugBlock=nil")


@case
def capture_30_fps():
    """The same catch with both PCs at 30 frames per second, where the copies run further ahead"""
    p, tc, c, t, log = caught(rate=30); worst = max(max(l[5].values()) for l in log)
    return agree(p, c, "CAPTURED") and held(c, t) and tied(c, t) and (way := moved(t)) < 10, result(p, c, t, way_in_2s_m=way, worst_error_m=worst, log=log[::3])


@case
def repeat():
    """Ten catches in a row at 25, 30, 45, 60 and 90 frames per second, with changing delay and side offset"""
    o = []
    for k, r in enumerate((25, 30, 45, 60, 90) * 2):
        p, tc, c, t = catch(5, rate=r, offset=(-.75, -.6, -.9)[k % 3], net={"delay": (.03, .06, .1)[k % 3]}); ok = agree(p, c, "CAPTURED", 7); time.sleep(1)
        o.append([r, (30, 60, 100)[k % 3], st(p)["state"], st(c)["state"], held(c, t)])
    return sum(x[2] == x[3] == "CAPTURED" and x[4] for x in o) == len(o), {"fps_delay_police_copy_wheel": o}


@case
def capture_slow_net():
    """Catch with 150 ms delay, 40 ms jitter and 10 % lost position packets"""
    p, tc, c, t, log = caught(net={"delay": .15, "jitter": .04, "loss": .1}); worst = max(max(l[5].values()) for l in log)
    return agree(p, c, "CAPTURED") and held(c, t) and tied(c, t) and (way := moved(t)) < 10, result(p, c, t, way_in_2s_m=way, worst_error_m=worst, log=log[::3])


@case
def full_service(onto=False):
    """Catch, release, remove the net, the other driver drives off, lift the arms, fit a new net: the copy and the other driver's wheel follow each step"""
    p, tc, c, t, log = caught(); s = []
    if onto:   # the truck drives up until the caught car stands over its lowered arms
        v("input.event('parkingbrake',0,2) input.event('brake',0,2) controller.mainController.setGearboxMode('arcade') input.event('throttle',.45,2)", p); end = time.time() + 12
        while time.time() < end and apart(c, t) > 5.1: time.sleep(.1)
    still(p, t); time.sleep(1)
    def step(name, ok): s.append([name, bool(ok), *[x["state"] for x in both(p, c)], held(c, t), reach(p), reach(c), apart(c, t)])
    step("caught", agree(p, c, "CAPTURED") and held(c, t))
    v(ST + ".releaseTether()"); step("released", agree(p, c, "TETHER_RELEASED") and held(c, t) and st(c)["integrity"] == "released")
    recover(); ok = agree(p, c, "NET_SPENT", 45); time.sleep(.5); step("removed", ok and not held(c, t))
    # a car that ended up on the arms holds them down: the officer backs out from under it, in arcade mode the brake is reverse
    near = apart(c, t)
    if near < 9:
        v("input.event('parkingbrake',0,2) controller.mainController.setGearboxMode('arcade') input.event('brake',.6,2)", p); end = time.time() + 10
        while time.time() < end and apart(c, t) < 9.5: time.sleep(.2)
        still(p); time.sleep(1); step("backed out", apart(c, t) > 9)
    # the other driver drives off: proves that the wheel is free
    a = json.loads(lua(f"local p=getObjectByID({t}):getPosition() return jsonEncode({{p.x,p.y}})"))
    v("input.event('parkingbrake',0,2) input.event('brake',0,2) controller.mainController.setGearboxMode('arcade') input.event('throttle',.5,2)", t); time.sleep(3)
    b = json.loads(lua(f"local p=getObjectByID({t}):getPosition() return jsonEncode({{p.x,p.y}})")); way = ((a[0]-b[0])**2 + (a[1]-b[1])**2) ** .5
    v("input.event('throttle',0,2) input.event('brake',1,2)", t); time.sleep(2)
    still(t); time.sleep(1); step("drives off", way > 3)
    v(ST + ".raise()"); wait(lambda x: x["motion"] == "up", 9); q = wait(lambda x: x["motion"] == "up", 5, c); step("arms up", q["motion"] == "up")
    v(ST + ".installNet()"); ok = agree(p, c, "STOWED", 45); far = [reach(p), reach(c)]; step("new net", ok and st(c)["net"] == "new" and abs(far[0] - far[1]) < .1)
    return all(x[1] for x in s), {"steps": s, "apart_before_m": near, "net_reach_m": far, "net": count()}


@case
def full_service_on_arms():
    """The same with the caught car standing over the lowered arms: the officer has to back out first"""
    return full_service(onto=True)


@case
def second_catch():
    """After a net change the unit catches the same driver again"""
    r = full_service()
    if not r[0]: return r
    p, tc, c, t = [int(x) for x in lua(f"local o={{}} for id,x in pairs({MP}.cars()) do o[(x.sid=='0-0' and 0 or 2)+(x.own and 1 or 2)]=id end return table.concat({{o[1],o[4],o[2],o[3]}},' ')").split()]
    for i in (p, t): v("input.event('parkingbrake',0,2) controller.mainController.setGearboxMode('arcade')", i)
    lua(f"""local a=getObjectByID({p}) local f=vec3(a:getDirectionVector()) f.z=0 f:normalize() local r=f:cross(vec3(0,0,1)) local b=getObjectByID({t}) local o=vec3(a:getPosition())+f*13+r*({GAP}-.75) o.z=b:getPosition().z
b:setPositionNoPhysicsReset(o) return 1"""); time.sleep(3)
    lua(f"""local f=vec3(getObjectByID({p}):getDirectionVector()) f.z=0 f:normalize() for i,s in pairs({{[{c}]=15,[{tc}]=12}}) do local o=getObjectByID(i) o:applyClusterVelocityScaleAdd(o:getRefNodeId(),0,f.x*s,f.y*s,0) end
{RIG}.start({{police={p},target={t},speed=12,closing=3,offset={GAP - .75},policeBrake=.5,targetThrottle=.5,time=7,swerve=0}})"""); until_done(7)
    return agree(p, c, "CAPTURED") and held(c, t), result(p, c, t)


@case
def tether_tears():
    """The fuse of the police driver's unit opens (opened by the test): the copy lets go as well, the net stays on the wheel"""
    p, tc, c, t, log = caught(T=5)
    v("for _,b in ipairs(beamstate.tagBeamMap.usgrappler_fuse) do obj:breakBeam(b) end"); ok = agree(p, c, "TETHER_RELEASED")
    return ok and held(c, t), result(p, c, t)


@case
def net_ground_up():
    """The net on the police driver's PC is worn through by a heavy wheel (reported by the test): the copy lets go as well and the other driver's wheel is free"""
    p, tc, c, t, log = caught(T=5); before = held(c, t)
    v(f"controller.getControllerSafe('usGrappler_tib688').onNetTorn()"); ok = agree(p, c, "NET_SPENT"); time.sleep(.5)
    return before and ok and not held(c, t) and not held(p, tc), result(p, c, t)


@case
def capture_other_cars():
    """Catch with another police car and a small car that keeps pulling: on the other driver's PC the two stay tied together"""
    p, tc, c, t, log = caught(pmodel=I.B, tmodel="covet", offset=-.7, brake=1); d = []
    for _ in range(4): d.append(apart(c, t)); time.sleep(1)
    return agree(p, c, "CAPTURED") and held(c, t) and max(d) < 16, result(p, c, t, distance_m=d, worst_error_m=max(max(l[5].values()) for l in log))


@case
def hard_pull():
    """Police car brakes fully, the other driver keeps full throttle: both PCs agree on how it ends"""
    p, tc, c, t, log = caught(brake=1, thr=1); time.sleep(1); a, b = both(p, c)
    return a["state"] == b["state"] and a["state"] in ("CAPTURED", "TETHER_RELEASED") and held(c, t), result(p, c, t, way_in_2s_m=moved(t), worst_error_m=max(max(l[5].values()) for l in log), log=log[::3])


@case
def copy_reset():
    """The copy of the police car is reset alone, as after a teleport: it takes up the running catch again"""
    p, tc, c, t, log = caught(); still(p, t); lua(f"getObjectByID({c}):resetBrokenFlexMesh() getObjectByID({c}):queueLuaCommand('obj:requestReset(RESET_PHYSICS)')"); time.sleep(.3); s0 = st(c)
    ok = agree(p, c, "CAPTURED", 8); q = wait(lambda x: x["motion"] == "down", 6, c); time.sleep(1)
    return ok and q["motion"] == "down" and held(c, t), result(p, c, t, just_after=brief(s0))


def home(i): return wait(lambda x: x["state"] == "STOWED" and x["motion"] == "up" and x["payout"] < .05 and x["integrity"] == "intact", 8, i)      # intact: the net is folded, about 1 s after a reset


@case
def copy_arms_blocked():
    """On the other PC a car stands in the way of the falling arms, on the police driver's PC it does not: the arms still come up again together"""
    p, tc, c, t = worlds(gap=25); lua(f"""local a=getObjectByID({c}) local f=vec3(a:getDirectionVector()) f.z=0 f:normalize()
core_vehicles.spawnNewVehicle("fullsize",{{pos=vec3(a:getPosition())+f*5.6,rot=quat(0,0,1,0)*quat(a:getRotation()),autoEnterVehicle=false}}) return 1"""); time.sleep(2)
    do("toggleArmed"); v(ST + ".deploy()"); time.sleep(3); a, b = both(p, c); v(ST + ".raise()"); wait(lambda x: x["motion"] == "up", 9); q = wait(lambda x: x["motion"] == "up", 6, c)
    return a["state"] == "DEPLOYED" and b["arm"] < .9 and q["motion"] == "up" and agree(p, c, "ARMED"), {"lowered": [round(a["arm"], 2), round(b["arm"], 2)], "raised": [brief(x) for x in both(p, c)]}


@case
def police_reset():
    """The police driver resets their car during a catch: the other driver's wheel is free again, the copy is ready for use"""
    p, tc, c, t, log = caught(T=5); lua(f"{MP}.reset({p})"); time.sleep(.5); home(p); q = home(c); r = [reach(p), reach(c)]
    return agree(p, c, "STOWED") and q["payout"] < .05 and q["motion"] == "up" and abs(r[0] - r[1]) < .1 and not held(c, t) and not held(p, tc), result(p, c, t, net_reach_m=r)


@case
def police_reset_missed():
    """The same, but the other PC never hears of the reset: its copy puts everything back by itself"""
    p, tc, c, t, log = caught(T=5); lua(f"getObjectByID({p}):queueLuaCommand('obj:requestReset(RESET_PHYSICS)')"); time.sleep(.5); home(p); q = home(c); r = [reach(p), reach(c)]
    return agree(p, c, "STOWED") and q["payout"] < .05 and q["motion"] == "up" and abs(r[0] - r[1]) < .1 and not held(c, t), result(p, c, t, net_reach_m=r)


@case
def target_reset():
    """The caught driver resets their car: both units see that the net is lost, nothing stays on the wheel"""
    p, tc, c, t, log = caught(T=5); lua(f"{MP}.reset({t})"); ok = agree(p, c, "NET_SPENT"); time.sleep(1.5)
    return ok and not held(c, t) and not held(p, tc), result(p, c, t)


@case
def target_leaves():
    """The caught driver leaves the session: their cars disappear"""
    p, tc, c, t, log = caught(T=5); lua(f"{MP}.stop() for _,i in ipairs({{{t},{tc}}}) do getObjectByID(i):delete() end"); ok = wait(lambda x: x["state"] == "NET_SPENT", 5)["state"] == "NET_SPENT"
    return ok, {"police": brief(st(p)), "copy": brief(st(c))}


@case
def copy_is_passive():
    """Keys used on another player's police car do nothing, and a copy never looks for a wheel by itself"""
    p, tc, c, t = worlds(gap=25); a = []
    for f in ("toggleArmed", "deploy", "toggleExtend", "raise", "releaseTether", "recoverNet", "installNet"): a.append(do(f, c)["state"])
    v(f"{ST}.offer({t},'RR','x')", c); time.sleep(.5); q = st(c); d = lua(f"return tostring(extensions.usGrappler_tib688 ~= nil)")
    return set(a) == {"STOWED"} and q["state"] == "STOWED" and not q.get("target"), {"states": a, "copy": brief(q)}


if __name__ == "__main__":
    a = sys.argv[1:]; out = None
    if a[:1] == ["-o"]: out, a = a[1], a[2:]
    if a == ["list"]: print("\n".join(f"{k:24s}{f.__doc__.strip()}" for k, f in CASES.items())); sys.exit()
    I.CASES.clear(); I.CASES.update(CASES)
    try: I.run(a, out)
    finally: limit(0)

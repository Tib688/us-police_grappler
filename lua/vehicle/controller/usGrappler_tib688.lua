-- Police tire-net bumper: state machine, arms, net retainers, tether and couplers.
-- The mechanism itself is JBeam (see docs/PHYSICS.md). This file only does what the officer, the latch,
-- the retainers and the release unit do, and it reads the real beam forces.
-- usGrappler_tib688 (GE) decides which wheel the net may take; the engine's couplers decide if it did.
-- TUNED marks game values that are not published specifications.

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1000

local min, max, abs = math.min, math.max, math.abs

local ROWS, COLS, SEGS = 6, 7, 14
local STORED, EXTENDED = 4.55, 9.1   -- m, reported 15 ft stitched and 30 ft extended

local LATCH_SPRING, LATCH_DAMP = 160000, 250
local TIE_SPRING, TIE_DAMP = 4000, 8
local PACK_SPRING, PACK_DAMP = 3000, 6
local HOOK_SPRING, HOOK_DAMP = 20000, 14
local RELEASE_SPRING, RELEASE_DAMP = 300000, 20
local PIVOT_TO_TIP = 1.07            -- m, with the tips swung out
local HOOK = 0.14                    -- m, cable between arm tip and net corner
local TIP_BENT = 0.88                -- share of the pivot-to-tip distance below which a tip counts as bent, TUNED
local LOWER_TIMEOUT = 5              -- s before a drop that does not finish counts as blocked, TUNED
local RAISE_SPEED = 0.28             -- m/s of the check link: an officer lifting the arms, TUNED
local RAISE_LIMIT = 4000             -- N per link, more means something holds the arms down, TUNED
local HOOK_RELEASE = 700             -- N at an arm tip: the snap hook lets go, TUNED
local TIE_RELEASE = 450              -- N per retainer strap of the rear rung, TUNED
local PACK_RELEASE = 260             -- N per tie around the folded tether, TUNED

local COUPLER_RADIUS = 0.15          -- m, webbing has to come this close to the tread, TUNED
local COUPLER_STRENGTH = 30000       -- N per contact point, TUNED
local COUPLER_LOCK, COUPLER_SPEED = 0.03, 20
local LATCH_INTERVAL = 0.06          -- s, repeating sooner restarts the engine's latching
local MIN_COUPLERS, MIN_RUNGS = 4, 2 -- confirmed contacts needed before the capture counts, TUNED
local MAX_COUPLERS = 18
local PENDING_TIME = 1.5             -- s to reach that minimum
local MAX_ATTEMPTS = 3
local WRAP_TIME = 4                  -- s after the capture during which more webbing may bite
local LOST_DISTANCE = 250            -- m, a released net further away than this is given up

local S = {STOWED = "STOWED", ARMED = "ARMED", DEPLOYING = "DEPLOYING", DEPLOYED = "DEPLOYED", RAISING = "RAISING",
  CAPTURE_PENDING = "CAPTURE_PENDING", CAPTURED = "CAPTURED", TETHER_RELEASED = "TETHER_RELEASED", NET_SPENT = "NET_SPENT",
  RECOVERING = "RECOVERING", RELOADING = "RELOADING", READY = "READY", FAULT = "FAULT"}

-- every legal change of state; anything else is refused and logged
local NEXT = {
  STOWED = {ARMED = true, FAULT = true},
  ARMED = {STOWED = true, DEPLOYING = true, FAULT = true},
  DEPLOYING = {DEPLOYED = true, RAISING = true, FAULT = true},
  DEPLOYED = {RAISING = true, CAPTURE_PENDING = true, NET_SPENT = true, FAULT = true},
  RAISING = {ARMED = true, DEPLOYING = true, FAULT = true},
  CAPTURE_PENDING = {DEPLOYED = true, CAPTURED = true, NET_SPENT = true, FAULT = true},
  CAPTURED = {TETHER_RELEASED = true, NET_SPENT = true, FAULT = true},
  TETHER_RELEASED = {RECOVERING = true, NET_SPENT = true},
  RECOVERING = {TETHER_RELEASED = true, NET_SPENT = true},
  NET_SPENT = {RELOADING = true},
  RELOADING = {NET_SPENT = true, READY = true},
  READY = {STOWED = true, ARMED = true},
  FAULT = {RAISING = true},
}

local config = {reloadTime = 300, recoverTime = 30, clearance = 0.13}
local state, stateTime = S.STOWED, 0
local reason                          -- text for the last fault or failure
local beams = {}                      -- tag -> beam cids
local net, tether = {}, {}            -- node cids: net[row][col], tether[i][edge]
local webbing, webbingHome = {}, {}   -- all strap nodes and their packed positions
local rowOf = {}
local geo = {}
local arm = {motion = "up", fraction = 0, link = 0, open = 0}
local ties, pack, hooks = {}, {}, {}  -- true while a retainer still holds
local tetherHeld, tetherBroken = true, false
local seek                            -- {id, wheel, tag}: wheel offered by GE
local target                          -- {id, wheel, count, rungs}: wheel with confirmed contact
local attached = {}                   -- net cid -> target cid
local attempts, latchTimer, offerTimer = 0, 0, 0
local measured = {tension = 0, peak = 0, payout = 0, distance = 0, speed = 0}
local progress = 0                    -- 0..1 of a running recovery or net change
local home                            -- timer while straps are put back in the tray
local webbingGone, packed = false, true -- strap taken away / straps lie folded in the tray
local damage                          -- text of a broken part, cleared by a vehicle reset only
local meshesShown
local statusTimer = 0
local menuAdded = false

local function message(text) guihooks.message(text, 5, "usGrappler_tib688") end

local function geCall(fn, ...)
  local a = {}
  for i = 1, select("#", ...) do a[i] = serialize((select(i, ...))) end
  obj:queueGameEngineLua(string.format("if extensions.usGrappler_tib688 then extensions.usGrappler_tib688.%s(%d%s) end", fn, objectId, #a > 0 and ("," .. table.concat(a, ",")) or ""))
end

local function toTarget(id, fn, args)
  obj:queueObjectLuaCommand(id, string.format("extensions.load('usGrapplerJam_tib688') extensions.usGrapplerJam_tib688.%s(%d%s)", fn, objectId, args or ""))
end

-- own sound files, one 3D source each, fixed to the part that makes the noise
local SOUND_NODE = {lock = "ugf5", release = "ugf5", strut = "uga6r", hinge = "ugpvr", stop = "uga2", net = "uga1", tension = "ugt0_0", payout = "ugt0_0",
  snap = "ugt0_0", reload = "ugf1"}
local sources = {}

local function initSounds()
  for name, node in pairs(SOUND_NODE) do
    sources[name] = sources[name] or obj:createSFXSource("/vehicles/common/usgrappler_tib688/sounds/" .. name .. ".ogg", "AudioDefault3D", "usgrappler_" .. name, beamstate.nodeNameMap[node] or 0)
  end
end

local function sound(name, volume, pitch)
  local s = sources[name]
  if not s then return end
  obj:setVolumePitch(s, volume or 0.8, pitch or 1)
  obj:stopSFX(s)
  obj:playSFX(s)
end

local function setState(new, why)
  if new == state then return true end
  if not NEXT[state][new] then
    log("E", "usGrappler_tib688", "refused " .. state .. " -> " .. new)
    return false
  end
  log("I", "usGrappler_tib688", state .. " -> " .. new .. (why and (" (" .. why .. ")") or ""))
  state, stateTime, reason = new, 0, why
  geCall("onState", new, target and target.id or 0)
  statusTimer = 0
  return true
end

local function springs(list, spring, damp)
  for i = 1, #(list or {}) do obj:setBeamSpringDamp(list[i], spring, damp, -1, -1) end
end

local function stress(list)
  local m = 0
  for i = 1, #list do m = max(m, abs(obj:getBeamStress(list[i]))) end
  return m
end

local function pos(name) return vec3(obj:getNodePosition(beamstate.nodeNameMap[name])) end
local function homePos(name) return vec3(v.data.nodes[beamstate.nodeNameMap[name]].pos) end

-- arms --------------------------------------------------------------------------------------------

-- distance frame top -> elbow once the arm has turned by angle a (radians) about the pivot line
local function checkLength(a)
  local g, c, s = geo, math.cos(a), math.sin(a)
  local y, z = g.ry * c - g.rz * s, g.ry * s + g.rz * c
  return math.sqrt(g.dx * g.dx + (g.py + y - g.ay) ^ 2 + (g.pz + z - g.az) ^ 2)
end

-- a real unit is fitted so that the tips stop just above the road
local function fitDrop()
  local p = pos("ugpvr") + vec3(obj:getPosition())
  local h = p.z - obj:getSurfaceHeightBelow(p)
  local a = math.rad(96)
  if h > 0.1 and h < 0.9 then a = math.rad(90) + math.asin(clamp((h - 0.05 - config.clearance) / PIVOT_TO_TIP, 0, 0.3)) end
  geo.open = checkLength(a)
end

local function holdLatch(on) springs(beams.usgrappler_latch, on and LATCH_SPRING or 0, on and LATCH_DAMP or 0) end

local function setLinks(length)
  arm.link = length
  for _, b in ipairs(beams.usgrappler_check) do obj:setBeamLength(b, length) end
end

-- link bars and pull-out cords are driven by the turning arms, so their length is a function of the arm position
local function followArms()
  local len = 0
  for _, b in ipairs(beams.usgrappler_check) do len = len + obj:getBeamLength(b) end
  local f = clamp((len / #beams.usgrappler_check - geo.shut) / (geo.open - geo.shut), 0, 1.1)
  arm.fraction = f
  local t = clamp((f - 0.45) / 0.45, 0, 1)
  t = t * t * (3 - 2 * t)
  arm.open = t
  for i, b in ipairs(beams.usgrappler_tiplink) do obj:setBeamLength(b, geo.tip0[i] + t * geo.tipOut) end
  local k = clamp((f - 0.2) / 0.75, 0, 1)
  for i, b in ipairs(beams.usgrappler_cord) do
    obj:setBeamLength(b, geo.cord0[i] + (HOOK - geo.cord0[i]) * k)
  end
end

local function holdTie(r, on)
  ties[r] = on
  springs(beams["usgrappler_tie" .. r], on and TIE_SPRING or 0, on and TIE_DAMP or 0)
end

local function holdPack(i, on)
  pack[i] = on
  springs(beams["usgrappler_pack" .. i], on and PACK_SPRING or 0, on and PACK_DAMP or 0)
end

local function holdHook(i, on)
  hooks[i] = on
  obj:setBeamSpringDamp(beams.usgrappler_hook[i], 0, 0, on and HOOK_SPRING or 0, on and HOOK_DAMP or 0)
end

local function holdTether(on)
  tetherHeld = on
  springs(beams.usgrappler_release, on and RELEASE_SPRING or 0, on and RELEASE_DAMP or 0)
end

local function netAboard()
  return state == S.STOWED or state == S.ARMED or state == S.DEPLOYING or state == S.DEPLOYED or state == S.RAISING or state == S.READY
end

local function speed() return obj:getVelocity():length() end

local function toggleArmed()
  if state == S.STOWED or state == S.READY then
    if setState(S.ARMED) then message("Tire net armed") sound("lock") end
  elseif state == S.ARMED then
    if setState(S.STOWED) then message("Tire net safe") sound("lock") end
  elseif netAboard() then message("Raise the arms before making it safe")
  else message("No usable net on board") end
end

local function deploy()
  if state == S.STOWED or state == S.READY then message("Arm the tire net first") return end
  if state ~= S.ARMED and state ~= S.RAISING then
    if not netAboard() then message("No usable net on board") end
    return
  end
  if home then return end
  if damage then message("Tire net damaged: " .. damage) return end
  if state == S.ARMED then fitDrop() end
  if not setState(S.DEPLOYING) then return end
  holdLatch(false)
  setLinks(geo.open)
  arm.motion = "lowering"
  sound("release") sound("strut")
end

local function raise()
  if state == S.CAPTURE_PENDING or state == S.CAPTURED then message("Release the tether first") return end
  if arm.motion ~= "down" and arm.motion ~= "lowering" then return end
  if speed() > 1.5 then message("Stop before lifting the arms") return end
  if damage then message("Tire net damaged: " .. damage) return end
  if state == S.DEPLOYED or state == S.DEPLOYING or state == S.FAULT then
    if not setState(S.RAISING) then return end
  end
  arm.motion = "raising"
  arm.link = geo.shut + arm.fraction * (geo.open - geo.shut)
  sound("hinge")
end

local function toggleDeploy()
  if arm.motion == "down" or arm.motion == "lowering" then raise() else deploy() end
end

-- packed strap positions, carried along with the frame and the arms
local function frameOf(get)
  local o = get("ugpvr")
  local x = (get("ugpvl") - o):normalized()
  local z = x:cross(get("ugf3r") - o):normalized()
  return o, x, z, z:cross(x)
end

local function packWebbing()
  local o, x, y, z = frameOf(pos)
  local ho, hx, hy, hz = frameOf(homePos)
  for i, cid in ipairs(webbing) do
    local d = webbingHome[i] - ho
    obj:setNodePosition(cid, o + x * d:dot(hx) + y * d:dot(hy) + z * d:dot(hz))
  end
  for _, b in ipairs(beams.usgrappler_tether) do obj:setBeamLengthRefRatio(b, 1) end
end

-- couplers let go a little after detachCoupler and a moved node lands one step late,
-- so the straps are moved after a pause and the retainers tighten gradually
local function startHoming()
  for r = 0, ROWS - 1 do holdTie(r, false) end
  for i = 1, SEGS do holdPack(i, false) end
  for i = 1, 2 do holdHook(i, false) end
  holdTether(false)
  home = {t = 0}
end

local function updateHoming(dt)
  if not home then return end
  home.t = home.t + dt
  if home.t > 0.2 and not home.moved then
    home.moved = true
    packWebbing()
  elseif home.t > 0.27 then
    local k = clamp((home.t - 0.27) / 0.5, 0, 1) ^ 2
    for r = 0, ROWS - 1 do springs(beams["usgrappler_tie" .. r], max(50, k * TIE_SPRING), TIE_DAMP) end
    for i = 1, SEGS do springs(beams["usgrappler_pack" .. i], max(50, k * PACK_SPRING), PACK_DAMP) end
    springs(beams.usgrappler_release, max(50, k * RELEASE_SPRING), RELEASE_DAMP)
    if k >= 1 then
      home = nil
      for r = 0, ROWS - 1 do holdTie(r, true) end
      for i = 1, SEGS do holdPack(i, true) end
      for i = 1, 2 do holdHook(i, true) end
      holdTether(true)
      packed = true
      followArms()
      if state == S.RAISING then setState(S.ARMED) end
    end
  end
end

-- a part is broken or bent: the unit is out of use until the vehicle is repaired
local function setDamage(text)
  if damage then return end
  damage = text
  message("Tire net damaged: " .. damage)
  log("W", "usGrappler_tib688", damage)
  -- a broken bracket does not open the net round the wheel, so a capture goes on
  if NEXT[state].FAULT and state ~= S.CAPTURE_PENDING and state ~= S.CAPTURED then setState(S.FAULT, damage) end
end

-- arms that fall on a bumper can fold a tip back; the net is not spread then
local function checkTips()
  for side, name in pairs({r = "right", l = "left"}) do
    if (pos("uga4" .. side) - pos("ugpv" .. side)):length() < geo.reach * TIP_BENT then setDamage(name .. " arm tip bent") end
  end
end

local function updateArms(dt)
  if arm.motion == "lowering" then
    if arm.fraction > 0.93 and stateTime > 0.15 then
      arm.motion = "down"
      sound("stop")
      if state == S.DEPLOYING then setState(S.DEPLOYED) end
    elseif stateTime > LOWER_TIMEOUT and state == S.DEPLOYING then
      arm.motion = "down"
      setState(S.FAULT, "arms blocked")
      message("Arms blocked")
    end
  elseif arm.motion == "raising" then
    if stress(beams.usgrappler_check) > RAISE_LIMIT then
      arm.motion = "down"
      if state == S.RAISING then setState(S.FAULT, "arms held down") end
      message("The arms are held down")
      return
    end
    setLinks(max(geo.shut, arm.link - RAISE_SPEED * dt))
    if arm.link <= geo.shut and arm.fraction < 0.04 then
      arm.motion = "up"
      holdLatch(true)
      sound("lock")
      if state == S.RAISING then startHoming() end   -- the officer folds the unused net back
    end
  end
  if state == S.DEPLOYED and not damage and stateTime > 0.3 then checkTips() end
  -- the front plate has opened far enough: the folded net is free to be pulled out
  if arm.motion == "lowering" and arm.fraction > 0.3 and ties[1] then
    packed = false
    for r = 1, ROWS - 1 do holdTie(r, false) end
    sound("net")
  end
end

-- net and wheel -----------------------------------------------------------------------------------

local function dropLatching()
  for _, row in pairs(net) do
    for _, cid in pairs(row) do
      if not attached[cid] then obj:detachCoupler(cid, 0) end
    end
  end
end

-- let go of the wheel altogether. The jam ends only where the net really leaves the wheel.
local function letGoOfWheel()
  for cid in pairs(attached) do obj:detachCoupler(cid, 0) end
  table.clear(attached)
  if seek then toTarget(seek.id, "untag") end
  if target then toTarget(target.id, "release") end
  seek, target = nil, nil
end

-- GE: this rear wheel is in front of the net now. Only its tread carries our tag.
local function offer(id, wheel, tag)
  if state ~= S.DEPLOYED or attempts >= MAX_ATTEMPTS then return end
  offerTimer = 0.3
  if seek and seek.id == id and seek.wheel == wheel then return end
  if seek then toTarget(seek.id, "untag") end
  seek = {id = id, wheel = wheel, tag = tag}
  toTarget(id, "tag", string.format(",%q,%q", wheel, tag))
  latchTimer = 0
end

local function contacts()
  local n, rungs = 0, {}
  for cid in pairs(attached) do n = n + 1 rungs[rowOf[cid]] = true end
  return n, tableSize(rungs)
end

local function netStillHung() return ties[0] and hooks[1] and hooks[2] end

local function captureFailed(why)
  attempts = attempts + 1
  letGoOfWheel()
  log("W", "usGrappler_tib688", "capture attempt " .. attempts .. " failed: " .. why)
  if netStillHung() and attempts < MAX_ATTEMPTS then
    setState(S.DEPLOYED, why)
  else
    setState(S.NET_SPENT, "net pulled off without holding")
    message("The net came off without holding")
  end
end

local function onCouplerAttached(nodeId, obj2id, obj2nodeId)
  if not rowOf[nodeId] or not seek or obj2id ~= seek.id then return end
  attached[nodeId] = obj2nodeId
  if state == S.DEPLOYED then setState(S.CAPTURE_PENDING) end
  local n, rungs = contacts()
  if state == S.CAPTURE_PENDING and n >= MIN_COUPLERS and rungs >= MIN_RUNGS then
    target = {id = seek.id, wheel = seek.wheel}
    if setState(S.CAPTURED) then
      message("Net caught the rear wheel")
      sound("tension")
    end
  end
  if state == S.CAPTURED then
    target.count, target.rungs = n, rungs
    toTarget(target.id, "jam", string.format(",%q,%d", target.wheel, n))
  end
end

local function onCouplerDetached(nodeId)
  if not attached[nodeId] then return end
  attached[nodeId] = nil
  if target then
    target.count, target.rungs = contacts()
    toTarget(target.id, "jam", string.format(",%q,%d", target.wheel, target.count))
  end
end

local function updateCapture(dt)
  if seek and (state == S.DEPLOYED or state == S.CAPTURE_PENDING or (state == S.CAPTURED and stateTime < WRAP_TIME)) then
    latchTimer = latchTimer - dt
    if latchTimer <= 0 and tableSize(attached) < MAX_COUPLERS then
      latchTimer = LATCH_INTERVAL
      for _, row in pairs(net) do
        for _, cid in pairs(row) do
          if not attached[cid] then obj:attachCoupler(cid, seek.tag, COUPLER_STRENGTH, COUPLER_RADIUS, COUPLER_LOCK, COUPLER_SPEED, 0) end
        end
      end
    end
  end
  if state == S.DEPLOYED and seek then
    offerTimer = offerTimer - dt
    if offerTimer <= 0 then
      dropLatching()
      toTarget(seek.id, "untag")
      seek = nil
    end
  elseif state == S.CAPTURE_PENDING then
    if stateTime > PENDING_TIME then captureFailed("too few contacts") end
  elseif state == S.CAPTURED then
    if stateTime >= WRAP_TIME and seek then
      dropLatching()
      seek = nil
    end
    if tableSize(attached) == 0 then
      letGoOfWheel()
      setState(S.NET_SPENT, "net torn off")
      message("The net tore off the wheel")
    elseif tetherBroken then
      M.releaseTether("tether failed")
    end
  end
end

-- physics step: retainers give way one by one as the net and the tether are pulled out
local function update(dt)
  if arm.motion ~= "up" then followArms() end
  if state ~= S.CAPTURED and state ~= S.CAPTURE_PENDING and state ~= S.TETHER_RELEASED then return end
  for i = 1, 2 do
    if hooks[i] and abs(obj:getBeamStress(beams.usgrappler_hook[i])) > HOOK_RELEASE then holdHook(i, false) end
  end
  if ties[0] and stress(beams.usgrappler_tie0) > TIE_RELEASE then holdTie(0, false) end
  for i = SEGS, 1, -1 do
    if pack[i] and stress(beams["usgrappler_pack" .. i]) > PACK_RELEASE then holdPack(i, false) end
  end
  if tetherHeld then
    local b = beams.usgrappler_tether
    local f = max(0, obj:getBeamStress(b[1])) + max(0, obj:getBeamStress(b[2]))
    measured.now = f
    if f > measured.peak then measured.peak = f end
  end
end

local function updateTether(dt)
  local rest = 0
  for _, b in ipairs(beams.usgrappler_tether) do rest = rest + obj:getBeamRestLength(b) end
  measured.length = rest * 0.5
  measured.payout = max(0, measured.length - STORED)
  measured.tension = measured.tension + ((tetherHeld and measured.now or 0) - measured.tension) * min(1, dt * 12)
  if state == S.CAPTURED then
    if measured.payout > (measured.lastPayout or 0) + 0.15 then
      measured.lastPayout = measured.payout
      sound("payout", 0.5 + 0.5 * min(1, measured.tension / 10000), 0.94 + 0.12 * math.random())
    end
  end
end

local function releaseTether(why)
  if state ~= S.CAPTURED then
    if state == S.CAPTURE_PENDING then message("Nothing confirmed on the wheel yet") end
    return
  end
  holdTether(false)
  for i = 1, SEGS do holdPack(i, false) end
  for i = 1, 2 do holdHook(i, false) end
  holdTie(0, false)
  dropLatching()
  if seek then toTarget(seek.id, "untag") end
  seek = nil
  measured.now = 0
  setState(S.TETHER_RELEASED, why)
  message(why and "Tether failed" or "Tether released")
  sound(why and "snap" or "release")
end

-- used and new nets -------------------------------------------------------------------------------

local function recoverNet()
  if state == S.CAPTURED or state == S.CAPTURE_PENDING then message("Release the tether first") return end
  if state ~= S.TETHER_RELEASED then
    if netAboard() then message("The net has not been used") end
    return
  end
  if speed() > 0.5 or measured.speed > 0.5 then message("Both vehicles have to stand still") return end
  if measured.distance > 15 then message("Too far from the net") return end
  progress = 0
  if setState(S.RECOVERING) then message("Removing the net from the wheel") end
end

local function installNet()
  if state ~= S.NET_SPENT then
    if state == S.RELOADING then message("A new net is being fitted")
    elseif netAboard() then message("The fitted net has not been used")
    else message("Recover the used net first") end
    return
  end
  if target or next(attached) then message("The net is still on a wheel") return end
  if arm.motion ~= "up" then message("Raise the arms first") return end
  if speed() > 0.3 then message("Stop before fitting a new net") return end
  if damage then message("Tire net damaged: " .. damage) return end
  progress = 0
  if setState(S.RELOADING) then
    webbingGone = true
    message(string.format("Fitting a new net (%d s)", config.reloadTime))
    sound("reload")
  end
end

local function updateService(dt)
  if webbingGone and not packed and not home and arm.motion == "up" and speed() < 0.3 then startHoming() end
  if state == S.TETHER_RELEASED then
    if measured.distance > LOST_DISTANCE then
      -- the wheel keeps its jam: in reality the net stays in it
      for cid in pairs(attached) do obj:detachCoupler(cid, 0) end
      table.clear(attached)
      toTarget(target.id, "abandon")
      target, webbingGone = nil, true
      setState(S.NET_SPENT, "net left on the other vehicle")
    end
  elseif state == S.RECOVERING then
    if speed() > 0.5 or measured.speed > 0.5 then
      setState(S.TETHER_RELEASED, "moved")
      message("Net removal interrupted")
      return
    end
    progress = progress + dt / config.recoverTime
    if progress >= 1 then
      letGoOfWheel()
      webbingGone = true
      setState(S.NET_SPENT, "net recovered")
      message("Used net removed. It cannot be used again")
    end
  elseif state == S.RELOADING then
    if speed() > 0.3 then
      setState(S.NET_SPENT, "moved while fitting")
      message("Net change interrupted")
      return
    end
    progress = progress + dt / config.reloadTime
    if progress >= 1 and packed then
      webbingGone = false
      tetherBroken, attempts = false, 0
      measured.peak, measured.tension, measured.now, measured.lastPayout = 0, 0, 0, 0
      setState(S.READY)
      message("New net fitted")
      sound("lock")
    end
  elseif state == S.READY and stateTime > 3 then
    setState(S.STOWED)
  end
end

-- GE tells the distance to the caught vehicle and its speed, and when it disappears
local function targetInfo(distance, sp) measured.distance, measured.speed = distance, sp end

local function targetGone()
  if not seek and not target then return end
  table.clear(attached)
  seek, target = nil, nil
  if state == S.CAPTURE_PENDING or state == S.CAPTURED or state == S.TETHER_RELEASED or state == S.RECOVERING then
    setState(S.NET_SPENT, "other vehicle gone")
  end
end

local function onDamage(id)
  local b = v.data.beams[id]
  if not b then return end
  if b.tag == "usgrappler_fuse" or b.tag == "usgrappler_release" then
    if tetherHeld and not tetherBroken then
      tetherBroken = true
      log("W", "usGrappler_tib688", string.format("tether broke between %s and %s", v.data.nodes[b.id1].name, v.data.nodes[b.id2].name))
    end
  elseif type(b.breakGroup) == "string" and b.breakGroup:find("^usgrappler_") and not damage then
    setDamage(b.breakGroup:gsub("usgrappler_", ""):gsub("_r$", " right"):gsub("_l$", " left") .. " broken")
  end
end

-- information -------------------------------------------------------------------------------------

local LABEL = {STOWED = "Stowed, safe", ARMED = "Armed", DEPLOYING = "Arms dropping", DEPLOYED = "Net down", RAISING = "Arms lifting",
  CAPTURE_PENDING = "Contact", CAPTURED = "Wheel caught", TETHER_RELEASED = "Tether released", NET_SPENT = "Net used",
  RECOVERING = "Removing net", RELOADING = "Fitting new net", READY = "New net ready", FAULT = "Fault"}

local function getStatus()
  local n, rungs = contacts()
  return {state = state, label = LABEL[state], reason = damage or reason, armed = netAboard() and state ~= S.STOWED and state ~= S.READY,
    motion = arm.motion, arm = arm.fraction, tips = arm.open,
    net = netAboard() and "new" or state == S.FAULT and "check" or "used", target = (target or seek) and (target or seek).id, wheel = (target or seek) and (target or seek).wheel,
    confirmed = target ~= nil, attached = n, needed = MIN_COUPLERS, rungs = rungs,
    tension = measured.tension, peak = measured.peak, payout = measured.payout, length = measured.length, maxLength = EXTENDED,
    integrity = tetherBroken and "failed" or tetherHeld and "intact" or "released", hung = netStillHung() and true or false,
    distance = target and measured.distance or nil, progress = (state == S.RECOVERING or state == S.RELOADING) and progress or nil,
    remaining = state == S.RELOADING and (1 - progress) * config.reloadTime or state == S.RECOVERING and (1 - progress) * config.recoverTime or nil}
end

local function showStatus()
  local s = getStatus()
  message(string.format("Tire net: %s%s. Net %s, tether %s, %.1f m out", s.label, s.reason and (" - " .. s.reason) or "", s.net, s.integrity, s.payout or 0))
end

-- Loose parts that are not on the vehicle at the moment are hidden: the straps while there is no net on this vehicle
-- or in a wheel, the thread round the folded tether once it is pulled out, the safety pins while the unit is armed.
local function updateMeshes()
  local straps = not webbingGone
  local thread = straps and pack[SEGS / 2] and true or false
  local pins = arm.motion == "up" and not (netAboard() and state ~= S.STOWED and state ~= S.READY)
  local key = (straps and 1 or 0) + (thread and 2 or 0) + (pins and 4 or 0)
  if key ~= meshesShown then
    meshesShown = key
    geCall("showMeshes", straps, thread, pins)
  end
end

local function updateGFX(dt)
  stateTime = stateTime + dt
  updateArms(dt)
  updateCapture(dt)
  updateTether(dt)
  updateHoming(dt)
  updateService(dt)
  updateMeshes()
  electrics.values.usgrappler_armed = (state ~= S.STOWED and state ~= S.READY and netAboard()) and 1 or 0
  electrics.values.usgrappler_deployed = arm.fraction
  statusTimer = statusTimer - dt
  if statusTimer <= 0 and playerInfo.firstPlayerSeated then
    statusTimer = 0.1
    guihooks.trigger("UsGrapplerStatus", getStatus())
  end
end

local function addMenu()
  if menuAdded then return end
  menuAdded = true
  core_quickAccess.addEntry({level = "/root/playerVehicle/vehicleFeatures/", generator = function(entries)
    local function add(id, title, icon, fn)
      table.insert(entries, {title = title, icon = icon, uniqueID = "usgrappler_" .. id, onSelect = function() fn() return {"reload"} end})
    end
    if netAboard() then
      local safe = state == S.STOWED or state == S.READY
      add("arm", safe and "Tire net: arm" or "Tire net: make safe", safe and "lockClosed" or "lockOpened", toggleArmed)
    end
    add("deploy", arm.motion == "up" and "Tire net: deploy" or "Tire net: raise arms", "jointUnlocked", toggleDeploy)
    if state == S.CAPTURED then add("release", "Tire net: release tether", "jointUnlocked", releaseTether) end
    if state == S.TETHER_RELEASED then add("recover", "Tire net: remove used net", "wrench", recoverNet) end
    if state == S.NET_SPENT then add("install", "Tire net: fit new net", "wrench", installNet) end
  end})
end

-- start and reset ---------------------------------------------------------------------------------

local function resetState()
  letGoOfWheel()
  state, stateTime, reason = S.STOWED, 0, nil
  arm.motion, arm.fraction, arm.open = "up", 0, 0
  tetherBroken, attempts, home, progress, meshesShown = false, 0, nil, 0, nil
  webbingGone, packed, damage = false, true, nil
  measured = {tension = 0, peak = 0, payout = 0, distance = 0, speed = 0, now = 0, length = STORED, lastPayout = 0}
  for r = 0, ROWS - 1 do holdTie(r, true) end
  for i = 1, SEGS do holdPack(i, true) end
  for i = 1, 2 do holdHook(i, true) end
  holdTether(true)
  holdLatch(true)
  setLinks(geo.shut)
  followArms()
  geCall("onState", state, 0)
  updateMeshes()
end

local function init(data)
  config.reloadTime = max(1, tonumber(data.reloadTime) or 300)
  config.recoverTime = max(1, tonumber(data.recoverTime) or 30)
  config.clearance = tonumber(data.clearance) or 0.13
  beams = {}
  for tag, list in pairs(beamstate.tagBeamMap) do
    if tostring(tag):find("^usgrappler_") then beams[tag] = list end
  end
  local map = beamstate.nodeNameMap
  table.clear(webbing) table.clear(webbingHome) table.clear(rowOf)
  for r = 0, ROWS - 1 do
    net[r] = {}
    for c = 0, COLS - 1 do
      local cid = map["ugn" .. r .. "_" .. c]
      net[r][c], rowOf[cid] = cid, r
    end
  end
  for name, cid in pairs(map) do
    if tostring(name):find("^ug[ntyc][%drl]") then
      webbing[#webbing + 1] = cid
      webbingHome[#webbingHome + 1] = vec3(v.data.nodes[cid].pos)
    end
  end
  local a, p, e = homePos("ugf3r"), homePos("ugpvr"), homePos("uga3r")
  geo = {dx = e.x - a.x, ay = a.y, az = a.z, py = p.y, pz = p.z, ry = e.y - p.y, rz = e.z - p.z, tip0 = {}, cord0 = {}}
  geo.reach = (homePos("uga4r") - p):length()
  geo.shut = checkLength(0)
  geo.open = checkLength(math.rad(96))
  geo.tipOut = data.tipOut or 0.078
  for i, b in ipairs(beams.usgrappler_tiplink) do geo.tip0[i] = obj:getBeamRefLength(b) end
  for i, b in ipairs(beams.usgrappler_cord) do geo.cord0[i] = obj:getBeamRefLength(b) end
  obj:queueGameEngineLua("extensions.load('usGrappler_tib688')")
  geCall("register", map)
  addMenu()
  resetState()
end

M.init = init
M.initSounds = initSounds
M.reset = resetState
M.update = update
M.updateGFX = updateGFX
M.beamBroken = onDamage
M.onCouplerAttached = onCouplerAttached
M.onCouplerDetached = onCouplerDetached

-- operator
M.toggleArmed = toggleArmed
M.toggleDeploy = toggleDeploy
M.deploy = deploy
M.raise = raise
M.releaseTether = function(why) releaseTether(type(why) == "string" and why or nil) end
M.recoverNet = recoverNet
M.installNet = installNet
M.showStatus = showStatus
M.getStatus = getStatus

-- GE extension
M.offer = offer
M.targetInfo = targetInfo
M.targetGone = targetGone

return M

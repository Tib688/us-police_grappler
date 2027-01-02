-- Police tire-net bumper: state machine, arms, net retainers, tether and couplers.
-- The mechanism itself is JBeam (see docs/PHYSICS.md). This file only does what the officer, the latch,
-- the retainers and the release unit do, and it reads the real beam forces.
-- usGrappler_tib688 (GE) decides which wheel the net may take; the engine's couplers decide if it did.
-- TUNED marks game values that are not published specifications.

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1000

local min, max, abs = math.min, math.max, math.abs

local ROWS, COLS, SEGS = 6, 13, 26
local STORED, EXTENDED = 4.55, 9.1   -- m, reported 15 ft stitched and 30 ft extended

local LATCH_SPRING, LATCH_DAMP = 160000, 250
local TIE_SPRING, TIE_DAMP = 4000, 8
local PACK_SPRING, PACK_DAMP = 3000, 6
local PACK_OFF = 0.06                 -- m a folded strap node may be away from its place. The tray is about 11 cm deep, a strap in front of it is 8 cm or more off
local HOOK_SPRING, HOOK_DAMP = 20000, 14
local RELEASE_SPRING, RELEASE_DAMP = 300000, 20
local PIVOT_TO_TIP = 1.07            -- m, with the tips swung out
local HOOK = 0.11                    -- m, cable between arm tip and net corner
local TIP_BENT = 0.88                -- share of the pivot-to-tip distance below which a tip counts as bent, TUNED
local LOWER_TIMEOUT = 5              -- s before a drop that does not finish counts as blocked, TUNED
local LOCK_SPRING, LOCK_DAMP = 60000, 300   -- per beam: holds the lowered arms down on their stops, TUNED
local LOCK_LIMIT = 900               -- N per beam (six of them); a kerb or the road can still push the arms up, TUNED
local LOCK_RETURN = 0.5              -- m/s, pressing the arms down again after such a push, TUNED
local EXTEND_SPEED = 0.2             -- m/s of the cylinder, TUNED
local EXTEND_LIMIT = 6000            -- N, the cylinder stops when something blocks it, TUNED
local FUSE_LOAD = 22000              -- N per strap edge at the yoke: the tether tears off there, TUNED
local LOAD_TIME = 0.01                -- s over which strap loads are averaged, TUNED
local EXTEND_LIFT = 0.15             -- m more road clearance per metre of stroke: long arms dip further when the truck leans, TUNED
local EXTEND_UNFOLD = 0.01           -- m of stroke from which the last fold of the tether has to come out of the pack
local RAISE_SPEED = 0.28             -- m/s of the check link: an officer lifting the arms, TUNED
local RAISE_LIMIT = 4000             -- N per link, more means something holds the arms down, TUNED
local HOOK_RELEASE = 700             -- N at an arm tip: the snap hook lets go, TUNED
local TIE_RELEASE = 450              -- N per retainer strap of the rear rung, TUNED
local PACK_RELEASE = 260             -- N per tie around the folded tether, TUNED

local COUPLER_RADIUS = 0.15          -- m, webbing has to come this close to the tread, TUNED
local COUPLER_STRENGTH = 60000       -- N per contact point, TUNED. More than both edges of the fuse, so the net never peels off before the tether tears
local COUPLER_LOCK, COUPLER_SPEED = 0.03, 20
local LATCH_INTERVAL = 0.06          -- s, repeating sooner restarts the engine's latching
local MIN_COUPLERS, MIN_RUNGS = 4, 2 -- confirmed contacts needed before the capture counts, TUNED
local MAX_COUPLERS = 18
local PENDING_TIME = 1.5             -- s to reach that minimum
local MAX_ATTEMPTS = 3
local WRAP_TIME = 4                  -- s after the capture during which more webbing may bite
local LOOSE_TIME, LOOSE_MAX = 0.06, 1 -- s, m: between two players (BeamMP) each PC has the other car a little ahead or behind. The reach grows by this way, TUNED
local LOOSE_KEEP, LOOSE_LOST = 8, 2.5 -- contacts kept up on another player's wheel, and s without any before the net counts as torn off, TUNED
local LOOSE_LOAD_TIME = 0.06         -- s, averaging of the fuse load there: BeamMP moves cars with jolts that no strap would feel, TUNED
local LOOSE_TOUGH = 3                -- the unit holds this much more while another player's car is in play, for the same reason, TUNED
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

local config = {reloadTime = 300, recoverTime = 30, clearance = 0.13,
  keepClear = {goal = 0.06, brake = 0.06, ahead = 0.1, wait = 0.8, down = 0.06, pace = 14}}   -- m over the road, m more at full braking, s looked ahead, s held, rad/s down, 1/s: how briskly. TUNED
local state, stateTime = S.STOWED, 0
local reason                          -- text for the last fault or failure
local beams = {}                      -- tag -> beam cids
local net, tether = {}, {}            -- node cids: net[row][col], tether[i][edge]
local webbing, webbingHome = {}, {}   -- all strap nodes and their packed positions
local fold                            -- guides of the net between tray and arm tips (extension usGrapplerFold)
local rowOf = {}
local geo = {}
local arm = {motion = "up", fraction = 0, link = 0, open = 0}
local ext = {pos = 0, target = 0, dir = -1, force = 0, step = 0}   -- cylinder: metres out, where it is going
local kin = {slide = {}, tip = {}, lock = {}, rod = {}}   -- beams whose length follows the mechanism
local ties, pack, hooks = {}, {}, {}  -- true while a retainer still holds
local tetherHeld, tetherBroken = true, false
local seek                            -- {id, wheel, tag}: wheel offered by GE
local target                          -- {id, wheel, count, rungs}: wheel with confirmed contact
local attached = {}                   -- net cid -> target cid
local attempts, latchTimer, offerTimer = 0, 0, 0
local measured = {tension = 0, peak = 0, payout = 0, distance = 0, speed = 0, now = 0}
local progress = 0                    -- 0..1 of a running recovery or net change
local home                            -- timer while straps are put back in the tray
local STRAY = 30 -- m, a hidden strap point further away than this is put back
local webbingGone, packed = false, true -- strap taken away / straps lie folded in the tray
local damage                          -- text of a broken part, cleared by a vehicle reset only
local meshesShown
local statusTimer = 0
local menuAdded = false
local fuseLoad = {}                   -- N on each strap edge of the yoke, averaged over LOAD_TIME
local contact                         -- strap contact with bodywork (extension usGrapplerContact)
local leader                          -- BeamMP: what the real unit on its driver's PC is doing. Only on copies
local catches, dropped = 0, nil       -- number of the last contact, and the one a copy has given up
local lostTime = 0                    -- s without contact on another player's wheel
local toughness = 1                   -- factor on the strength of brackets, pivots and tips
local netLeft = false                 -- the used net stayed on the other vehicle

-- BeamMP: this vehicle is driven on another PC, so its unit follows and decides nothing
local function isCopy() return v.mpVehicleType == "R" end

local function message(text) if not isCopy() then guihooks.message(text, 5, "usGrappler_tib688") end end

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
  snap = "ugt0_0", reload = "ugf1", cylinder = "uga1"}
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
  if isCopy() then return false end
  if new == state then return true end
  if not NEXT[state][new] then
    log("E", "usGrappler_tib688", "refused " .. state .. " -> " .. new)
    return false
  end
  log("I", "usGrappler_tib688", state .. " -> " .. new .. (why and (" (" .. why .. ")") or ""))
  state, stateTime, reason = new, 0, why
  if new == S.CAPTURE_PENDING then catches = catches + 1 end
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

-- Distance from a frame point to a point of the sliding part, both given in the upright pose, once the cylinder is
-- out by e and the arms have turned by angle a (radians) about the pivot line.
local function turnedLength(f, p, a, e)
  local c, s = math.cos(a), math.sin(a)
  local y, z = p.y - geo.pivot.y + geo.slide.y * e, p.z - geo.pivot.z + geo.slide.z * e
  return math.sqrt((p.x - f.x) ^ 2 + (geo.pivot.y + y * c - z * s - f.y) ^ 2 + (geo.pivot.z + y * s + z * c - f.z) ^ 2)
end

local function checkLength(a, e) return turnedLength(geo.top, geo.elbow, a, e) end

-- angle of the lowered arms: the further out the tips, the flatter
local function dropAngle(e)
  if not geo.rise then return math.rad(96) end
  return math.rad(90) + math.asin(clamp((geo.rise - EXTEND_LIFT * e) / (PIVOT_TO_TIP + e), 0, 0.3)) - geo.lift
end

-- a real unit is fitted so that the tips stop just above the road
-- Every PC computes its own damage. A copy is pushed about by BeamMP, so its brackets must not break by themselves: one player
-- would see the unit torn off and the other would not. What breaks on the real unit reaches the copy through BeamMP's break groups.
local function setTough(k)
  if toughness == k then return end
  toughness = k
  for _, b in pairs(v.data.beams) do
    local g = b.breakGroup
    if type(g) == "string" and (g:find("^usgrappler_mount") or g:find("^usgrappler_pivot") or g:find("^usgrappler_brace") or g:find("^usgrappler_ram") or g:find("^usgrappler_tip")) and tonumber(b.beamStrength) and b.beamStrength < 1e9 then
      obj:setBeamStrength(b.cid, b.beamStrength * k)
      if tonumber(b.beamDeform) and b.beamDeform < 1e9 then obj:setBeamDeform(b.cid, b.beamDeform * k) end
    end
  end
end

local function fitDrop()
  local p = pos("ugpvr") + vec3(obj:getPosition())
  local h = p.z - obj:getSurfaceHeightBelow(p)
  geo.rise = h > 0.1 and h < 0.9 and h - 0.05 - config.clearance or nil
  geo.lift, geo.hold, geo.speed, geo.low = 0, 0, 0, nil
  geo.open = checkLength(dropAngle(ext.pos), ext.pos)
end

local function holdLatch(on) springs(beams.usgrappler_latch, on and LATCH_SPRING or 0, on and LATCH_DAMP or 0) end

-- angle of the arms from the triangle pivot, top of the frame, elbow, for a given length of the check links
function arm.angleAt(length)
  local ty, tz = geo.top.y - geo.pivot.y, geo.top.z - geo.pivot.z
  local ey, ez = geo.elbow.y - geo.pivot.y + geo.slide.y * ext.pos, geo.elbow.z - geo.pivot.z + geo.slide.z * ext.pos
  local a2, b2, d2 = ty * ty + tz * tz, ey * ey + ez * ez, length ^ 2 - (geo.elbow.x - geo.top.x) ^ 2
  return max(0, math.acos(clamp((a2 + b2 - d2) / (2 * math.sqrt(a2 * b2)), -1, 1)) - math.acos(clamp((ty * ey + tz * ez) / math.sqrt(a2 * b2), -1, 1)) * geo.ahead)
end

-- a point of the arms (fixed part) after a turn about the pivot line
function arm.turned(p, a)
  local c, s, y, z = math.cos(a), math.sin(a), p.y - geo.pivot.y, p.z - geo.pivot.z
  return vec3(p.x, geo.pivot.y + y * c - z * s, geo.pivot.z + y * s + z * c)
end

-- check links and rams stop the arms at the same angle
local function setLinks(length)
  arm.link = length
  for _, b in ipairs(beams.usgrappler_check) do obj:setBeamLength(b, length) end
  local way = (arm.turned(kin.ram.arm, arm.angleAt(length)) - kin.ram.frame):length()
  for _, b in ipairs(beams.usgrappler_ram) do obj:setBeamLength(b, way) end
end

-- barrel and rod of every strut and ram point at each other, whatever the angle of the arms
function arm.alignRods(a)
  if kin.rodAngle and abs(a - kin.rodAngle) < 2e-4 then return end
  kin.rodAngle = a
  for i = 1, #kin.rod do
    local k = kin.rod[i]
    local d = arm.turned(k.other, k.onArm and -a or a) - k.own      -- in the frame of the part that carries this end
    d = k.own + d * (k.out / d:length())
    obj:setBeamLength(k.beam, (d - k.hold):length())
  end
end

-- The lowered arms rest on the check links. This keeps them from bouncing up again, with a limited force:
-- the same six beams as the latch, their rest length gives way as soon as one is pushed harder than the limit.
local function lockDown(on)
  arm.locked = on
  if on then
    for _, k in ipairs(kin.lock) do
      k.goal = turnedLength(k.frame, k.point, dropAngle(ext.pos), ext.pos)
      k.rest = min(k.goal, obj:getBeamLength(k.beam))
      obj:setBeamLength(k.beam, k.rest)
    end
  else
    for _, k in ipairs(kin.lock) do obj:setBeamLength(k.beam, k.home) end
  end
  springs(beams.usgrappler_latch, on and LOCK_SPRING or 0, on and LOCK_DAMP or 0)
end

local function updateLock(dt)
  for i = 1, #kin.lock do
    local k = kin.lock[i]
    local rest = min(k.goal, obj:getBeamLength(k.beam) + LOCK_LIMIT / LOCK_SPRING, k.rest + LOCK_RETURN * dt)
    if rest ~= k.rest then
      k.rest = rest
      obj:setBeamLength(k.beam, rest)
    end
  end
end

-- A truck that leans in a curve or dives under the brakes would press the arm tips onto the road. The check links, which also lift the
-- arms, take them up by just as much as that needs and let them down again. Nothing happens on a straight approach. A game feature, like
-- the cylinder: no real unit with it was found. All values TUNED.
function arm.keepClear(dt)
  if state ~= S.DEPLOYED or arm.motion ~= "down" or damage then return end
  local low = 1
  for _, n in ipairs({"uga4r", "uga4l"}) do
    local p = pos(n) + vec3(obj:getPosition())
    low = min(low, p.z - obj:getSurfaceHeightBelow(p + vec3(0, 0, 0.3)))
  end
  local reach = PIVOT_TO_TIP + ext.pos
  low = low - max(0, dropAngle(ext.pos) + geo.lift - arm.angle) * reach   -- where the lower tip would be without the lift, from the angle the arms really have
  geo.sink = (geo.sink or 0) + (clamp((low - (geo.low or low)) / max(dt, 0.001), -1, 0) - (geo.sink or 0)) * min(1, dt * 20)
  geo.low = low
  local c = config.keepClear
  local dive = obj:getVelocity():length() > 3 and clamp(electrics.values.brake or 0, 0, 1) * c.brake or 0      -- the nose goes down faster than it can be measured and answered
  local want = low > -0.5 and stateTime > 0.3 and clamp((c.goal + dive + 0.1 * ext.pos - low - geo.sink * c.ahead) / reach, 0, 0.2) or 0
  -- one smooth movement up, held for a moment and then slowly down again: following every move of the springs would make the arms tremble
  if want >= (geo.hold or 0) then geo.hold, geo.held = want, 0
  else
    geo.held = geo.held + dt
    if geo.held > c.wait then geo.hold = max(want, geo.hold - c.down * dt) end
  end
  local h = min(dt, 0.05)
  geo.speed = (geo.speed or 0) + (c.pace * c.pace * (geo.hold - geo.lift) - 2 * c.pace * (geo.speed or 0)) * h
  local new = clamp(geo.lift + geo.speed * h, 0, 0.25)
  if abs(new - geo.lift) < 1e-4 then return end
  geo.lift = new
  local a = dropAngle(ext.pos)
  geo.open = checkLength(a, ext.pos)
  setLinks(geo.open)
  for _, k in ipairs(kin.lock) do k.goal = turnedLength(k.frame, k.point, a, ext.pos) end
end

-- cylinder out by e: every beam between the fixed and the sliding part gets the length it has there
local function setSlide(e)
  ext.pos = e
  local sy, sz = geo.slide.y * e, geo.slide.z * e
  for i = 1, #kin.slide do
    local k = kin.slide[i]
    obj:setBeamLength(k.beam, math.sqrt(k.x * k.x + (k.y + sy) ^ 2 + (k.z + sz) ^ 2))
  end
end

local function slideForce()
  local f = 0
  for i = 1, #kin.slide do
    local k = kin.slide[i]
    f = f + obj:getBeamStress(k.beam) * (k.y * geo.slide.y + k.z * geo.slide.z + ext.pos) / obj:getBeamLength(k.beam)
  end
  return f
end

local function stopExtension()
  ext.target = ext.pos
  if sources.cylinder then obj:stopSFX(sources.cylinder) end
end

-- link bars and pull-out cords are driven by the turning arms, so their length is a function of the arm position
local function followArms()
  local len = 0
  for _, b in ipairs(beams.usgrappler_check) do len = len + obj:getBeamLength(b) end
  local f = clamp((len / #beams.usgrappler_check - geo.shut) / (geo.open - geo.shut), 0, 1.1)
  arm.fraction = f
  arm.angle = arm.angleAt(len / #beams.usgrappler_check)
  arm.alignRods(arm.angle)
  local t = clamp((f - 0.45) / 0.45, 0, 1)
  t = t * t * (3 - 2 * t)
  if abs(t - arm.open) > 1e-5 or t == 0 then
    arm.open = t
    local c, s = math.cos(t * geo.tipSwing), math.sin(t * geo.tipSwing)
    for i = 1, #kin.tip do         -- the tip turns about the elbow pin, which is parallel to the y axis
      local k = kin.tip[i]
      obj:setBeamLength(k.beam, math.sqrt((k.hx + k.side * (k.x * c + k.z * s)) ^ 2 + k.y * k.y + (k.hz + k.z * c - k.x * s) ^ 2))
    end
  end
  for _, b in ipairs(beams.usgrappler_cord) do obj:setBeamLength(b, HOOK + fold.way * 1.1) end
end

local function holdTie(r, on)
  ties[r] = on
  springs(beams["usgrappler_tie" .. r], on and TIE_SPRING or 0, on and TIE_DAMP or 0)
end

local packBeams = {}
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
  if isCopy() then return end
  if state == S.STOWED or state == S.READY then
    if setState(S.ARMED) then message("Tire net armed") sound("lock") end
  elseif state == S.ARMED then
    if setState(S.STOWED) then message("Tire net safe") sound("lock") end
  elseif netAboard() then message("Raise the arms before making it safe")
  else message("No usable net on board") end
end

local function dropArms()
  holdLatch(false)
  setLinks(geo.open)
  arm.motion = "lowering"
  sound("release") sound("strut")
end

local function liftArms()
  lockDown(false)
  if netAboard() then fold.hold(false) end    -- a used net lies somewhere else: guides to it would tear at the arms
  if not pack[SEGS] and netAboard() then      -- the last folds of the tether came out with the cylinder
    fold.pullTether({packBeams[SEGS - 1], packBeams[SEGS]}, PACK_SPRING, PACK_DAMP)
    pack[SEGS - 1], pack[SEGS] = true, true
  end
  arm.motion = "raising"
  arm.link = geo.shut + arm.fraction * (geo.open - geo.shut)
  sound("hinge")
end

local function deploy()
  if isCopy() then return end
  if state == S.STOWED or state == S.READY then message("Arm the tire net first") return end
  if state ~= S.ARMED and state ~= S.RAISING then
    if not netAboard() then message("No usable net on board") end
    return
  end
  if home then return end
  if damage then message("Tire net damaged: " .. damage) return end
  if state == S.ARMED then fitDrop() end
  if setState(S.DEPLOYING) then dropArms() end
end

local function raise()
  if isCopy() then return end
  if state == S.CAPTURE_PENDING or state == S.CAPTURED then message("Release the tether first") return end
  if arm.motion ~= "down" and arm.motion ~= "lowering" then return end
  if speed() > 1.5 then message("Stop before lifting the arms") return end
  if damage then message("Tire net damaged: " .. damage) return end
  if ext.pos > 0 then              -- the arms only fit in front of the grille when they are short
    if not ext.thenRaise then message("Pulling the arms in first") sound("cylinder") end
    ext.target, ext.dir, ext.thenRaise = 0, -1, true
    return
  end
  if state == S.DEPLOYED or state == S.DEPLOYING or state == S.FAULT then
    if not setState(S.RAISING) then return end
  end
  liftArms()
end

local function toggleDeploy()
  if arm.motion == "down" or arm.motion == "lowering" then raise() else deploy() end
end

-- cylinder out, in, or stop where it is
local function toggleExtend()
  if isCopy() then return end
  if damage then message("Tire net damaged: " .. damage) return end
  if arm.motion ~= "down" or state == S.FAULT then message("Lower the arms first") return end
  ext.thenRaise = false
  if ext.target ~= ext.pos then
    stopExtension()
    message(string.format("Arms stopped at %d cm", ext.pos * 100 + 0.5))
    return
  end
  ext.dir = ext.pos <= 0 and 1 or ext.pos >= config.stroke and -1 or -ext.dir
  ext.target = ext.dir > 0 and config.stroke or 0
  message(ext.dir > 0 and "Arms extending" or "Arms pulling in")
  sound("cylinder")
end

-- physics side of the cylinder, 500 times a second
local function moveSlide(dt)
  ext.force = ext.force + (slideForce() - ext.force) * min(1, dt * 30)
  if ext.force * ext.dir < -EXTEND_LIMIT and not isCopy() then   -- a copy goes where the real one is
    ext.blocked = true
    stopExtension()
    return
  end
  local d = ext.target - ext.pos
  local way = EXTEND_SPEED * dt * (isCopy() and 1.6 or 1)
  setSlide(abs(d) <= way and ext.target or ext.pos + (d > 0 and 1 or -1) * way)
  local a = dropAngle(ext.pos)
  geo.open = checkLength(a, ext.pos)
  setLinks(geo.open)
  for _, k in ipairs(kin.lock) do k.goal = turnedLength(k.frame, k.point, a, ext.pos) end
end

local function updateExtension()
  if ext.pos > EXTEND_UNFOLD and pack[SEGS] then
    holdPack(SEGS, false)
    holdPack(SEGS - 1, false)
  end
  if ext.blocked then
    ext.blocked, ext.thenRaise = false, false
    message("The arms are blocked")
  elseif ext.thenRaise and ext.pos <= 0 then
    ext.thenRaise = false
    raise()
  end
end

-- packed strap positions, carried along with the frame and the arms
local function frameOf(get)
  local o = get("ugpvr")
  local x = (get("ugpvl") - o):normalized()
  local z = x:cross(get("ugf3r") - o):normalized()
  return o, x, z, z:cross(x)
end

-- puts every strap node that is further than "off" from its place back there, returns how many
local function packWebbing(off)
  local o, x, y, z = frameOf(pos)
  local ho, hx, hy, hz = frameOf(homePos)
  local moved = 0
  for i, cid in ipairs(webbing) do
    local d = webbingHome[i] - ho
    local p = o + x * d:dot(hx) + y * d:dot(hy) + z * d:dot(hz)
    if (vec3(obj:getNodePosition(cid)) - p):length() > off then
      obj:setNodePosition(cid, p)
      moved = moved + 1
    end
  end
  return moved
end

-- couplers let go a little after detachCoupler and a moved node lands one step late,
-- so the straps are moved after a pause and the retainers tighten gradually
local function startHoming()
  for r = 0, ROWS - 1 do holdTie(r, false) end
  for i = 1, SEGS do holdPack(i, false) end
  for i = 1, 2 do holdHook(i, false) end
  holdTether(false)
  fold.set(fold.ALL, 0)
  fold.seat(0)
  home = {t = 0}
end

local function updateHoming(dt)
  if not home then return end
  home.t = home.t + dt
  if home.t > 0.2 and not home.moved then
    home.moved = true
    packWebbing(0)
    for _, b in ipairs(beams.usgrappler_tether) do obj:setBeamLengthRefRatio(b, 1) end
  elseif home.t > 0.27 then
    local k = clamp((home.t - 0.27) / 0.5, 0, 1) ^ 2
    for r = 0, ROWS - 1 do springs(beams["usgrappler_tie" .. r], max(50, k * TIE_SPRING), TIE_DAMP) end
    fold.seat(k)
    for i = 1, SEGS do springs(beams["usgrappler_pack" .. i], max(50, k * PACK_SPRING), PACK_DAMP) end
    springs(beams.usgrappler_release, max(50, k * RELEASE_SPRING), RELEASE_DAMP)
    if k >= 1 then
      -- a node caught on the wrong side of the tray would block the arms at the next drop
      home.tries = (home.tries or 0) + 1
      if packWebbing(PACK_OFF) > 0 and home.tries < 8 then
        home.t = 0.6
        return
      end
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
  if damage or isCopy() then return end
  damage = text
  message("Tire net damaged: " .. damage)
  log("W", "usGrappler_tib688", damage)
  -- a broken bracket does not open the net round the wheel, so a capture goes on
  if NEXT[state].FAULT and state ~= S.CAPTURE_PENDING and state ~= S.CAPTURED then setState(S.FAULT, damage) end
end

-- arms that fall on a bumper can fold a tip back; the net is not spread then
local function checkTips()
  for side, name in pairs({r = "right", l = "left"}) do
    if (pos("uga4" .. side) - pos("ugpv" .. side)):length() < geo.reach * TIP_BENT + ext.pos then setDamage(name .. " arm tip bent") end
  end
end

local function updateArms(dt)
  if arm.motion == "lowering" then
    if arm.fraction > 0.93 and stateTime > 0.15 then
      arm.motion = "down"
      lockDown(true)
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
      lockDown(false)
      holdLatch(true)
      sound("lock")
      if state == S.RAISING then
        if fold.way >= fold.ALL and packWebbing(0.12) == 0 then
          packed = true
          setState(S.ARMED)
        else startHoming() end                     -- something kept a strap from getting back into the tray
      end
    end
  end
  if state == S.DEPLOYED and not damage and stateTime > 0.3 then checkTips() end
  -- the front plate has opened far enough: the folded net is free to be pulled out
  if arm.motion == "lowering" and arm.fraction > 0.3 and packed then
    packed = false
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

-- GE: this rear wheel is in front of the net now. Only its tread carries our tag. loose: another player drives that vehicle
local function offer(id, wheel, tag, loose)
  if state ~= S.DEPLOYED or attempts >= MAX_ATTEMPTS or isCopy() then return end
  offerTimer = 0.3
  if seek and seek.id == id and seek.wheel == wheel then return end
  if seek then toTarget(seek.id, "untag") end
  seek = {id = id, wheel = wheel, tag = tag, loose = loose}
  if loose then setTough(LOOSE_TOUGH) end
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
    fold.hold(true)
  else
    setState(S.NET_SPENT, "net pulled off without holding")
    message("The net came off without holding")
  end
end

local function onCouplerAttached(nodeId, obj2id, obj2nodeId)
  if not rowOf[nodeId] or not seek or obj2id ~= seek.id then return end
  attached[nodeId] = obj2nodeId
  if isCopy() then return end
  if state == S.DEPLOYED and setState(S.CAPTURE_PENDING) then
    for r = 1, ROWS - 1 do holdTie(r, false) end      -- the wheel takes the net along
  end
  local n, rungs = contacts()
  if state == S.CAPTURE_PENDING and n >= MIN_COUPLERS and rungs >= MIN_RUNGS then
    target, lostTime = {id = seek.id, wheel = seek.wheel, loose = seek.loose}, 0
    if setState(S.CAPTURED) then
      message("Net caught the rear wheel")
      sound("tension")
    end
  end
  if state == S.CAPTURED then
    target.count, target.rungs = target.loose and max(target.count or 0, n) or n, rungs
    n = target.count
    toTarget(target.id, "jam", string.format(",%q,%d,%s", target.wheel, n, tostring(isCopy())))
  end
end

local function onCouplerDetached(nodeId)
  if not attached[nodeId] then return end
  attached[nodeId] = nil
  if target and target.loose and state == S.CAPTURED then return end   -- a jolt of BeamMP, the net bites again (updateCapture)
  if target and not isCopy() then
    target.count, target.rungs = contacts()
    toTarget(target.id, "jam", string.format(",%q,%d,%s", target.wheel, target.count, tostring(isCopy())))
  end
end

local function updateCapture(dt)
  if seek and (state == S.DEPLOYED or state == S.CAPTURE_PENDING or (state == S.CAPTURED and (stateTime < WRAP_TIME or seek.loose and tableSize(attached) < LOOSE_KEEP))) then
    latchTimer = latchTimer - dt
    if latchTimer <= 0 and tableSize(attached) < MAX_COUPLERS then
      latchTimer = LATCH_INTERVAL
      local radius = seek.loose and min(LOOSE_MAX, (state == S.CAPTURED and 0.5 or COUPLER_RADIUS) + LOOSE_TIME * speed()) or COUPLER_RADIUS
      for _, row in pairs(net) do
        for _, cid in pairs(row) do
          if not attached[cid] then obj:attachCoupler(cid, seek.tag, COUPLER_STRENGTH, radius, COUPLER_LOCK, COUPLER_SPEED, 0) end
        end
      end
    end
  end
  if isCopy() then return end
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
    if stateTime >= WRAP_TIME and seek and not seek.loose then
      dropLatching()
      seek = nil
    end
    lostTime = next(attached) and 0 or lostTime + dt
    if lostTime > (target and target.loose and LOOSE_LOST or 0) then
      letGoOfWheel()
      setState(S.NET_SPENT, "net torn off")
      message("The net tore off the wheel")
    elseif tetherBroken then
      M.releaseTether("tether failed")
    end
  end
end

-- caught vehicle: its wheel was loaded so heavily that it went on turning and melted the webbing
function M.onNetTorn()
  if state ~= S.CAPTURED or isCopy() then return end
  letGoOfWheel()
  setState(S.NET_SPENT, "net ground up by a heavy wheel")
  message("Vehicle too heavy: the net tore")
end

-- GE: shape of a vehicle the straps can touch, and where the caught one is now
local function contactBody(key, owner, hull) contact.setBody(key, hull, owner) end
local function contactPose(owner, ...) contact.setPose("target", owner, ...) end

-- points that are kept out of bodywork: both edges of the tether, every net strap, each at its nodes and half way between
local function contactPoints()
  local map, list = beamstate.nodeNameMap, {}
  local function strap(a, b)
    list[#list + 1] = {a = map[a], b = map[b], f = 0}
    list[#list + 1] = {a = map[a], b = map[b], f = 0.5}
  end
  for i = 0, SEGS - 1 do
    for k = 0, 1 do strap("ugt" .. i .. "_" .. k, "ugt" .. i + 1 .. "_" .. k) end
  end
  for _, e in ipairs({0, COLS - 1}) do
    strap("ugt" .. SEGS .. "_0", "ugy" .. e)
    strap("ugy" .. e, "ugy" .. e .. "b")
    strap("ugy" .. e .. "b", "ugn0_" .. e)
    for r = 0, ROWS - 2 do strap("ugn" .. r .. "_" .. e, "ugn" .. r + 1 .. "_" .. e) end
  end
  for r = 0, ROWS - 1 do
    for c = 0, COLS - 2 do strap("ugn" .. r .. "_" .. c, "ugn" .. r .. "_" .. c + 1) end
  end
  return list
end

local function strapsOut() return state == S.CAPTURED or state == S.CAPTURE_PENDING or state == S.TETHER_RELEASED or state == S.RECOVERING end

-- physics step: retainers give way one by one as the net and the tether are pulled out
local function update(dt)
  if arm.motion ~= "up" then
    if not home and (netAboard() or state == S.FAULT) then
      fold.update(dt, arm.motion == "down" or arm.motion == "lowering" and (arm.fraction > 0.3 or fold.way < fold.ALL), arm.angle)
    end
    followArms()
    if arm.locked then updateLock(dt) end
    if ext.target ~= ext.pos then
      ext.step = ext.step + dt
      if ext.step >= 0.002 then moveSlide(ext.step) ext.step = 0 end
    end
  end
  if not strapsOut() then return end
  contact.update(dt)
  for i = 1, 2 do
    if hooks[i] and abs(obj:getBeamStress(beams.usgrappler_hook[i])) > HOOK_RELEASE then holdHook(i, false) end
  end
  if ties[0] and stress(beams.usgrappler_tie0) > TIE_RELEASE then holdTie(0, false) end
  local n = 0
  for i = SEGS, 1, -1 do           -- the pack opens from its free end, so only the next few ties can be loaded
    if pack[i] then
      n = n + 1
      if stress(packBeams[i]) > PACK_RELEASE then holdPack(i, false) end
      if n == 4 then break end
    end
  end
  if tetherHeld then
    local b, k = beams.usgrappler_tether, min(1, dt / LOAD_TIME)
    local f = max(0, obj:getBeamStress(b[1])) + max(0, obj:getBeamStress(b[2]))
    measured.now = measured.now + (f - measured.now) * k
    if measured.now > measured.peak then measured.peak = measured.now end
    -- the yoke tears when one of its edges stays overloaded
    local fuse = beams.usgrappler_fuse
    for i = 1, #fuse do
      fuseLoad[i] = (fuseLoad[i] or 0) + (max(0, obj:getBeamStress(fuse[i])) - (fuseLoad[i] or 0)) * (target and target.loose and min(1, dt / LOOSE_LOAD_TIME) or k)
      if fuseLoad[i] > FUSE_LOAD and not isCopy() then
        fuseLoad[i] = 0
        for j = 1, #fuse do obj:breakBeam(fuse[j]) end
        break
      end
    end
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

local function cutTether()
  holdTether(false)
  for i = 1, SEGS do holdPack(i, false) end
  for i = 1, 2 do holdHook(i, false) end
  holdTie(0, false)
  dropLatching()
  if seek then toTarget(seek.id, "untag") end
  seek = nil
  measured.now = 0
end

local function releaseTether(why)
  if isCopy() then return end
  if state ~= S.CAPTURED then
    if state == S.CAPTURE_PENDING then message("Nothing confirmed on the wheel yet") end
    return
  end
  cutTether()
  setState(S.TETHER_RELEASED, why)
  message(why and "Tether failed" or "Tether released")
  sound(why and "snap" or "release")
end

-- used and new nets -------------------------------------------------------------------------------

local function recoverNet()
  if isCopy() then return end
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
  if isCopy() then return end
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

-- the net stays wound on the wheel of a vehicle that is out of reach
local function leaveNet()
  for cid in pairs(attached) do obj:detachCoupler(cid, 0) end
  table.clear(attached)
  if target then toTarget(target.id, "abandon") end
  target, webbingGone, netLeft = nil, true, true
end

local strayTimer = 0
local function updateService(dt)
  -- a used net squeezed out between two cars can be thrown away. It is hidden then, but would stretch the vehicle over kilometres
  strayTimer = strayTimer + dt
  if strayTimer > 1 then
    strayTimer = 0
    if webbingGone and not packed and not home then packWebbing(STRAY) end
  end
  if webbingGone and not packed and not home and arm.motion == "up" and speed() < 0.3 then startHoming() end
  if isCopy() then return end
  if state == S.TETHER_RELEASED then
    if measured.distance > LOST_DISTANCE then
      leaveNet()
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
      webbingGone, netLeft = false, false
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
  if isCopy() then dropped = leader and leader.catch return end
  if state == S.CAPTURE_PENDING or state == S.CAPTURED or state == S.TETHER_RELEASED or state == S.RECOVERING then
    setState(S.NET_SPENT, "other vehicle gone")
  end
end

local function onDamage(id)
  if isCopy() then return end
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

-- several players over BeamMP -----------------------------------------------------------------------

-- What the unit is doing, for its copies on other PCs: a table, the vehicle it has hold of, and a text that changes
-- whenever they should know at once.
local function lead()
  if isCopy() then return end
  local hold = strapsOut() and (target or seek) or nil
  local d = {state = state, motion = arm.motion, out = ext.pos, to = ext.target, rise = geo.rise, catch = catches, wheel = hold and hold.wheel,
    payout = measured.payout, count = target and target.count or 0, gone = webbingGone, left = netLeft, progress = progress, damage = damage, reason = reason}
  return d, hold and hold.id, table.concat({state, arm.motion, ext.target, catches, tostring(hold and hold.wheel), tostring(webbingGone), tostring(damage), math.floor(d.count / 5), math.floor(d.payout * 4)}, "|")
end

-- the same on the other side: BeamMP hands over the table and the vehicle under the number it has here
local function follow(d, id)
  if not isCopy() or type(d) ~= "table" or not S[d.state] then return end
  d.id = type(id) == "number" and id > 0 and id or nil
  if leader then d.shown, d.held, d.sliding, d.strap = leader.shown, leader.held, leader.sliding, leader.strap end
  d.age = 0
  leader = d
end

-- The strap of a copy is as long as the real one, or the two players would see the cars at different distances.
-- The stitching opens from the truck end, as it does on the real one.
local function setTether(out)
  for i, b in ipairs(beams.usgrappler_tether) do
    obj:setBeamLength(b, STORED / SEGS * (1 + clamp(out * SEGS / STORED - math.floor((i - 1) / 2), 0, 1)))
  end
end

local function updateCopy(dt)
  if not isCopy() then return end
  setTough(1000)
  local d = leader
  if not d then return end
  d.age = d.age + dt
  -- arms
  local down = d.motion == "down" or d.motion == "lowering"
  if down and (arm.motion == "up" or arm.motion == "raising") then
    if not home then
      geo.rise, geo.lift, geo.hold, geo.speed, geo.low = d.rise, 0, 0, 0, nil
      geo.open = checkLength(dropAngle(ext.pos), ext.pos)
      dropArms()
    end
  elseif arm.motion == "down" or (arm.motion == "lowering" and not down) then   -- here something may have blocked them half way
    -- where the real cylinder is by now, so that both show the same length also half way and after a lost message
    local to, out = down and clamp(d.to or 0, 0, config.stroke) or 0, clamp(d.out or 0, 0, config.stroke)
    local way = EXTEND_SPEED * d.age
    ext.target = abs(to - out) <= way and to or out + (to > out and way or -way)
    ext.dir = to >= out and 1 or -1
    if (ext.target ~= to) ~= (d.sliding or false) then
      d.sliding = ext.target ~= to
      if d.sliding then sound("cylinder") elseif sources.cylinder then obj:stopSFX(sources.cylinder) end
    end
    if not down and ext.pos <= 0 then liftArms() end
  end
  -- net
  local onWheel = d.state == S.CAPTURE_PENDING or d.state == S.CAPTURED or d.state == S.TETHER_RELEASED or d.state == S.RECOVERING
  if not onWheel and (target or seek or next(attached)) then
    if d.left then leaveNet() end
    letGoOfWheel()
  end
  if onWheel and ties[1] then                 -- the wheel takes the net along here too
    for r = 1, ROWS - 1 do holdTie(r, false) end
  elseif d.state == S.DEPLOYED and not ties[1] and not home then
    for r = 1, ROWS - 1 do ties[r] = true end
    fold.hold(true)
  end
  if d.state ~= state then
    state, stateTime = d.state, 0
    statusTimer = 0
    if state == S.CAPTURED then sound("tension") end
    if netAboard() then measured.peak, measured.tension, measured.now, measured.lastPayout = 0, 0, 0, 0 end
  end
  if onWheel and d.id and d.wheel and not target and d.catch ~= dropped then
    target = {id = d.id, wheel = d.wheel, loose = true}
    if state == S.CAPTURE_PENDING or state == S.CAPTURED then
      seek = {id = d.id, wheel = d.wheel, tag = "ugnet" .. objectId, loose = true}
      toTarget(d.id, "tag", string.format(",%q,%q", d.wheel, seek.tag))
      latchTimer = 0
    end
  end
  -- The driver of the real unit knows how well the net holds. The wheel is braked accordingly even if the copy of the net hangs
  -- a little beside it.
  if target and state ~= S.CAPTURE_PENDING and target.count ~= d.count then
    target.count = d.count
    toTarget(target.id, "jam", string.format(",%q,%d,true", target.wheel, d.count))
  end
  if onWheel and tetherHeld and (d.payout or 0) > 0 then
    d.strap = clamp(d.payout, (d.strap or measured.payout) - 2 * dt, (d.strap or measured.payout) + 2 * dt)
    setTether(d.strap)
  end
  if (state == S.TETHER_RELEASED or state == S.RECOVERING) and tetherHeld then cutTether() sound("release") end
  reason, damage, progress = d.reason, d.damage, d.progress or 0
  if d.gone then webbingGone = true elseif packed then webbingGone = false end
  if netAboard() and arm.motion == "up" and not packed and not home then startHoming() end   -- also on the move: nobody waits for a copy
  if leader.shown ~= state or leader.held ~= (target and target.id or 0) then
    leader.shown, leader.held = state, target and target.id or 0
    geCall("onState", state, leader.held, true)
  end
end

-- information -------------------------------------------------------------------------------------

local LABEL = {STOWED = "Stowed, safe", ARMED = "Armed", DEPLOYING = "Arms dropping", DEPLOYED = "Net down", RAISING = "Arms lifting",
  CAPTURE_PENDING = "Contact", CAPTURED = "Wheel caught", TETHER_RELEASED = "Tether released", NET_SPENT = "Net used",
  RECOVERING = "Removing net", RELOADING = "Fitting new net", READY = "New net ready", FAULT = "Fault"}

local function getStatus()
  local n, rungs = contacts()
  return {state = state, label = LABEL[state], reason = damage or reason, armed = netAboard() and state ~= S.STOWED and state ~= S.READY,
    motion = arm.motion, arm = arm.fraction, tips = arm.open, extension = ext.pos, stroke = config.stroke, extending = ext.target ~= ext.pos, push = ext.force,
    net = netAboard() and "new" or state == S.FAULT and "check" or "used", target = (target or seek) and (target or seek).id, wheel = (target or seek) and (target or seek).wheel,
    confirmed = target ~= nil, attached = n, needed = MIN_COUPLERS, rungs = rungs,
    tension = measured.tension, peak = measured.peak, payout = measured.payout, length = measured.length, maxLength = EXTENDED,
    integrity = tetherBroken and "failed" or tetherHeld and "intact" or "released", hung = netStillHung() and true or false,
    distance = target and measured.distance or nil, progress = (state == S.RECOVERING or state == S.RELOADING) and progress or nil,
    remaining = state == S.RELOADING and (1 - progress) * config.reloadTime or state == S.RECOVERING and (1 - progress) * config.recoverTime or nil}
end

local function showStatus()
  local s = getStatus()
  message(string.format("Tire net: %s%s. Net %s, tether %s, %.1f m out, arms %d cm out", s.label, s.reason and (" - " .. s.reason) or "", s.net, s.integrity, s.payout or 0, ext.pos * 100 + 0.5))
end

-- Loose parts that are not on the vehicle at the moment are hidden: the straps while there is no net on this vehicle
-- or in a wheel, the thread round the folded tether once it is pulled out, the safety pins while the unit is armed.
local function updateMeshes()
  local straps = not webbingGone
  local thread = straps and pack[SEGS / 2] and true or false
  local pins = arm.motion == "up" and not (netAboard() and state ~= S.STOWED and state ~= S.READY)
  local docked = home and ROWS or fold.docked
  local hooked = hooks[1] and hooks[2] and fold.way < 0.02 and not home or false
  local key = (straps and 1 or 0) + (thread and 2 or 0) + (pins and 4 or 0) + (hooked and 8 or 0) + docked * 16
  if key ~= meshesShown then
    meshesShown = key
    geCall("showMeshes", straps, thread, pins, docked, hooked)
  end
end

local function updateGFX(dt)
  stateTime = stateTime + dt
  updateCopy(dt)
  updateArms(dt)
  arm.keepClear(dt)
  updateExtension()
  fold.updateTether(dt, state == S.RAISING)
  updateCapture(dt)
  if strapsOut() then contact.scan(dt, attached) end
  updateTether(dt)
  updateHoming(dt)
  updateService(dt)
  updateMeshes()
  electrics.values.usgrappler_armed = (state ~= S.STOWED and state ~= S.READY and netAboard()) and 1 or 0
  electrics.values.usgrappler_deployed = math.floor(arm.fraction * 50 + 0.5) / 50   -- in steps: BeamMP sends every change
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
    if isCopy() then return end
    local function add(id, title, icon, fn)
      table.insert(entries, {title = title, icon = icon, uniqueID = "usgrappler_" .. id, onSelect = function() fn() return {"reload"} end})
    end
    if netAboard() then
      local safe = state == S.STOWED or state == S.READY
      add("arm", safe and "Tire net: arm" or "Tire net: make safe", safe and "lockClosed" or "lockOpened", toggleArmed)
    end
    add("deploy", arm.motion == "up" and "Tire net: deploy" or "Tire net: raise arms", "jointUnlocked", toggleDeploy)
    if arm.motion == "down" then add("extend", ext.target ~= ext.pos and "Tire net: stop cylinder" or ext.pos > 0 and ext.dir > 0 and "Tire net: pull arms in" or "Tire net: extend arms", "jointUnlocked", toggleExtend) end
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
  ext = {pos = 0, target = 0, dir = -1, force = 0, step = 0}
  setSlide(0)
  lockDown(false)
  tetherBroken, attempts, home, progress, meshesShown = false, 0, nil, 0, nil
  webbingGone, packed, damage = false, false, nil
  netLeft, leader, dropped = false, nil, nil
  measured = {tension = 0, peak = 0, payout = 0, distance = 0, speed = 0, now = 0, length = STORED, lastPayout = 0}
  fuseLoad = {}
  lostTime = 0
  if toughness ~= 1 then toughness = 0 setTough(1) end
  startHoming()                     -- the vehicle data has the net spread flat; fold it into the tray
  holdLatch(true)
  setLinks(geo.shut)
  followArms()
  geCall("onState", state, 0)
  updateMeshes()
end

-- Geometry of the beams that are driven, from the upright pose in the vehicle data.
local function initMechanism()
  local nodes = v.data.nodes
  local function ends(cid, pattern)   -- the two ends, the one whose name fits the pattern last
    local b = v.data.beams[cid]
    local p, q = nodes[b.id1], nodes[b.id2]
    if tostring(p.name):find(pattern) then p, q = q, p end
    return vec3(p.pos), vec3(q.pos), tostring(q.name)
  end
  kin = {slide = {}, tip = {}, lock = {}, rod = {}, ram = {frame = homePos("ugf7r"), arm = homePos("ugamr")}}
  for _, cid in ipairs(beams.usgrappler_rod) do
    local p, q, name = ends(cid, "^ug[sr][br]")
    local own, other = unpack(({ugsb = {"ugf6", "uga6"}, ugsr = {"uga6", "ugf6"}, ugrb = {"ugf7", "ugam"}, ugrr = {"ugam", "ugf7"}})[name:sub(1, 4)])
    local o = homePos(own .. name:sub(-1))
    kin.rod[#kin.rod + 1] = {beam = cid, hold = p, own = o, other = homePos(other .. name:sub(-1)), out = (q - o):length(), onArm = own:sub(1, 3) == "uga"}
  end
  for _, cid in ipairs(beams.usgrappler_slide) do
    local p, q = ends(cid, "^uga[239]")
    kin.slide[#kin.slide + 1] = {beam = cid, x = q.x - p.x, y = q.y - p.y, z = q.z - p.z}
  end
  for _, cid in ipairs(beams.usgrappler_tiplink) do
    local p, q, name = ends(cid, "^uga[45]")
    local pin = homePos("uga2" .. name:sub(-1))
    local side = q.x > 0 and 1 or -1
    kin.tip[#kin.tip + 1] = {beam = cid, side = side, x = (q.x - pin.x) * side, z = q.z - pin.z, y = q.y - p.y, hx = pin.x - p.x, hz = pin.z - p.z}
  end
  for _, cid in ipairs(beams.usgrappler_latch) do
    local p, q = ends(cid, "^uga")
    kin.lock[#kin.lock + 1] = {beam = cid, frame = p, point = q, home = (q - p):length(), goal = 0, rest = 0}
  end
end

local function init(data)
  config.reloadTime = max(1, tonumber(data.reloadTime) or 300)
  config.recoverTime = max(1, tonumber(data.recoverTime) or 30)
  config.clearance = tonumber(data.clearance) or 0.13
  config.stroke = tonumber(data.stroke) or 0.4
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
      local n = v.data.nodes[cid]
      webbingHome[#webbingHome + 1] = n.packX and vec3(n.packX, n.packY, n.packZ) or vec3(n.pos)
    end
  end
  geo = {lift = 0, top = homePos("ugf3r"), pivot = homePos("ugpvr"), elbow = homePos("uga3r"), slide = vec3(0, data.slideY or 0, data.slideZ or 1)}
  geo.reach = (homePos("uga4r") - geo.pivot):length()
  geo.shut = checkLength(0, 0)
  geo.open = checkLength(dropAngle(0), 0)
  arm.angle = 0
  -- the elbow stands ahead of the top of the frame (1) or behind it (-1)
  geo.ahead = (geo.top.y - geo.pivot.y) * (geo.elbow.z - geo.pivot.z) > (geo.elbow.y - geo.pivot.y) * (geo.top.z - geo.pivot.z) and 1 or -1
  geo.tipSwing = data.tipSwing or 0.44
  for i = 1, SEGS do packBeams[i] = beams["usgrappler_pack" .. i] end
  initMechanism()
  extensions.load("usGrapplerFold_tib688")
  fold = extensions.usGrapplerFold_tib688
  fold.setup(beams, ROWS, {yoke = {"ugt" .. SEGS .. "_0", "ugt" .. SEGS .. "_1"}, pivot = "ugpvr",
    loops = {{"ugn0_0", "ugy0", "ugy0b"}, {"ugn0_12", "ugy12", "ugy12b"}}})
  extensions.load("usGrapplerContact_tib688")
  extensions.load("usGrapplerNet_tib688")
  contact = extensions.usGrapplerContact_tib688
  local p, q = vec3(v.data.nodes[map.ugpvr].pos), vec3(v.data.nodes[map.ugf2l].pos)
  contact.setPoints(contactPoints(), map.ugpvr, p + vec3(-0.02, -0.04, -0.05), q + vec3(0.02, 0.1, 0.05))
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
M.toggleExtend = toggleExtend
M.releaseTether = function(why) releaseTether(type(why) == "string" and why or nil) end
M.recoverNet = recoverNet
M.installNet = installNet
M.showStatus = showStatus
M.getStatus = getStatus

-- BeamMP
M.lead = lead
M.follow = follow

-- GE extension
M.offer = offer
M.contactBody = contactBody
M.contactPose = contactPose
M.targetInfo = targetInfo
M.targetGone = targetGone

return M

-- Police tire-net bumper: arms, net clips and energy-absorbing tether.
-- Detection of the target wheel is done in GE Lua (usGrappler_tib688.lua) because
-- only GE sees both vehicles in the same frame.
-- Values marked TUNED are game tuning, not published specifications.

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1000

local logTag = "usGrappler_tib688"
local min, max, abs = math.min, math.max, math.abs

local DEPLOY_TIME = 0.9      -- s, TUNED (no published figure)
local RAISE_TIME = 3.0       -- s, TUNED
local TETHER_LENGTH = 9.1    -- m, 30 ft, published
local TETHER_SPRING = 30000  -- N/m per leg, TUNED
local TETHER_DAMP = 60       -- Ns/m per leg, TUNED
local PAYOUT_FORCE = 10000   -- N total, energy-absorbing payout, TUNED
local BREAK_FORCE = 60000    -- N total, TUNED
local CLIP_FORCE = 900       -- N per clip beam, TUNED
local RETRY_TIME = 0.15       -- s between latch attempts, TUNED
local CLIP_SPRING, CLIP_DAMP = 12000, 30
local LATCH_SPRING, LATCH_DAMP = 250000, 400
local LEASH = 14             -- m, past this a released net is taken out of the simulation

-- stowed -> deployed angle of the arms, and geometry needed to drive the actuator
local ARM_LENGTH = 1.02      -- m, pivot to tip, same as tools/gen_jbeam.py
local TIP_CLEARANCE = 0.13   -- m above the road before the arms sag a few cm, TUNED
local deployAngle = math.rad(96)

local state            -- "stowed" | "lowering" | "deployed" | "raising"
local armed = false
local netState = "ready"  -- "ready" | "caught" | "spent"
local armFraction = 0  -- 0 stowed, 1 deployed
local act, latch, clips, tether = {}, {}, {}, {}
local clipsHeld = true
local paidOut = 0
local tetherForce, peakForce = 0, 0
local target = nil     -- {id, wheel, count}
local attached = {}
local pending = {}        -- [net cid] = {target cid, radius}, retried until the tread node comes round
local netNodes, netHome = {}, {}
local edgeCids = {}
local stepActive = false
local actGeo = {}
local retryTimer = 0
local reloadPending = false
local leashTimer = 0
local homeMoved = false
local homeTimer = nil    -- counts down to moving the net nodes back to the arms
local sentPaidOut = 0
local menuAdded = false

local function message(text)
  guihooks.message(text, 4, "usGrappler_tib688")
end

local function geCall(fn, args)
  obj:queueGameEngineLua(string.format("if extensions.usGrappler_tib688 then extensions.usGrappler_tib688.%s(%d, %s) end", fn, objectId, args))
end

-- folded net behind the front plate while stowed, open net once the arms are on their way down
local shown
local function updateMeshes()
  local want = (netState == "gone" or netState == "fitting") and "none" or (netState ~= "ready" or armFraction > 0.15) and "net" or "fold"
  if want ~= shown then
    shown = want
    geCall("showNet", string.format("%q", want))
  end
end

local function tagged(tag)
  return beamstate.tagBeamMap[tag] or {}
end

-- actuator length when the arms have turned by angle a around the pivot line
local function actuatorLength(g, a)
  local c, s = math.cos(a), math.sin(a)
  -- forward is -Y: an upright arm falls towards -Y
  local y = g.ry * c - g.rz * s
  local z = g.ry * s + g.rz * c
  local dy, dz = g.py + y - g.ay, g.pz + z - g.az
  return math.sqrt(g.dx * g.dx + dy * dy + dz * dz)
end

local function applyArms()
  local f = armFraction
  local eased = f * f * (3 - 2 * f)
  for i = 1, #act do
    obj:setBeamLength(act[i], actuatorLength(actGeo[i], eased * deployAngle))
  end
end

local function setLatch(on)
  for i = 1, #latch do
    obj:setBeamSpringDamp(latch[i], on and LATCH_SPRING or 0, on and LATCH_DAMP or 0, -1, -1)
  end
end

local function setClips(on)
  clipsHeld = on
  for i = 1, #clips do
    obj:setBeamSpringDamp(clips[i], on and CLIP_SPRING or 0, on and CLIP_DAMP or 0, -1, -1)
  end
end

local function setTether(on)
  for i = 1, #tether do
    obj:setBeamSpringDamp(tether[i], on and TETHER_SPRING or 0, on and TETHER_DAMP or 0, -1, -1)
  end
  stepActive = on
end

local function notifyGE(what)
  geCall("onState", string.format("%q, %s", what, serialize(edgeCids)))
end

-- A real unit is fitted so the arms stop just above the road; the trucks here sit at different heights.
local function fitDeployAngle()
  local p = vec3(obj:getNodePosition(beamstate.nodeNameMap.ugpvr)) + vec3(obj:getPosition())
  local h = p.z - obj:getSurfaceHeightBelow(p)
  if h > 0.1 and h < 0.9 then
    deployAngle = math.rad(90) + math.asin(clamp((h - 0.05 - TIP_CLEARANCE) / ARM_LENGTH, 0, 0.3))
  end
end

local function toggleArmed()
  armed = not armed
  message(armed and "Tire net armed" or "Tire net safe")
end

local function setDeployed(want)
  if want then
    if not armed then message("Arm the tire net first") return end
    if state == "stowed" or state == "raising" then
      if state == "stowed" then fitDeployAngle() end
      setLatch(false)
      state = "lowering"
      if sounds then sounds.playSoundOnceFollowNode("event:>Vehicle>Hydraulics>Release_01", netNodes[1], 0.6) end
    end
  elseif state == "deployed" or state == "lowering" then
    state = "raising"
    notifyGE("idle")
  end
end

local function toggleDeploy()
  setDeployed(not (state == "deployed" or state == "lowering"))
end

local function freeTarget()
  if not target then return end
  for cid in pairs(attached) do obj:detachCoupler(cid, 0) end
  obj:queueObjectLuaCommand(target.id, string.format(
    "if extensions.usGrapplerJam_tib688 then extensions.usGrapplerJam_tib688.release(%d, %d) end", objectId, target.wheel))
  table.clear(attached)
  table.clear(pending)
  target = nil
end

-- Real unit: the third switch drops the tether only; the net stays jammed in the wheel.
local function releaseTether(reason)
  if netState ~= "caught" then return end
  setTether(false)
  geCall("showTether", "nil")
  netState = "spent"
  message(reason or "Tether released")
  notifyGE("idle")
end

-- put the net nodes back between the arms, whatever angle the arms are at
local function moveNetHome()
  local function frame(pos)
    local o = pos(beamstate.nodeNameMap.ugpvr)
    local x = (pos(beamstate.nodeNameMap.ugpvl) - o):normalized()
    local z = x:cross(pos(beamstate.nodeNameMap.uga3r) - o):normalized()
    return o, x, z:cross(x), z
  end
  local o, x, y, z = frame(function(cid) return vec3(obj:getNodePosition(cid)) end)
  local lo, lx, ly, lz = frame(function(cid) return vec3(v.data.nodes[cid].pos) end)
  for i, cid in ipairs(netNodes) do
    local d = netHome[i] - lo
    obj:setNodePosition(cid, o + x * d:dot(lx) + y * d:dot(ly) + z * d:dot(lz))
  end
end

-- couplers let go a little after detachCoupler, so the move itself waits
local function placeNetHome()
  setClips(false)
  homeTimer = 0.2
end

local function reloadNet()
  if homeTimer then reloadPending = true return end
  if netState == "ready" or netState == "fitting" then return end
  if obj:getVelocity():length() > 1 then message("Stop before fitting a new net") return end
  freeTarget()
  setTether(false)
  geCall("showTether", "nil")
  if armFraction > 0 then
    state, reloadPending = "raising", true
    return
  end
  reloadPending = false
  placeNetHome()
  netState, paidOut, peakForce = "fitting", 0, 0
end

local function attachPending()
  for cid, l in pairs(pending) do
    obj:attachExternalCoupler(cid, target.id, l[1], 60000, l[2], 0.05, 1000, 0)
  end
end

local function addMenu()
  if menuAdded then return end
  menuAdded = true
  core_quickAccess.addEntry({level = "/root/playerVehicle/vehicleFeatures/", generator = function(entries)
    local down = state == "deployed" or state == "lowering"
    table.insert(entries, {title = armed and "Tire net: make safe" or "Tire net: arm", icon = armed and "lockOpened" or "lockClosed", uniqueID = "usgrappler_arm", onSelect = function() M.toggleArmed() return {"reload"} end})
    table.insert(entries, {title = down and "Tire net: raise" or "Tire net: deploy", icon = "jointUnlocked", uniqueID = "usgrappler_deploy", onSelect = function() M.toggleDeploy() return {"reload"} end})
    if netState == "caught" then
      table.insert(entries, {title = "Tire net: release tether", icon = "jointUnlocked", uniqueID = "usgrappler_release", onSelect = function() M.releaseTether() return {"reload"} end})
    end
    if netState ~= "ready" then
      table.insert(entries, {title = "Tire net: fit new net", icon = "wrench", uniqueID = "usgrappler_reload", onSelect = function() M.reloadNet() return {"reload"} end})
    end
  end})
end

-- called from GE: pairs = { {netNodeName, targetNodeCid}, ... }
local function capture(targetId, wheelIndex, links)
  if netState ~= "ready" or state ~= "deployed" then return end
  netState = "caught"
  target = {id = targetId, wheel = wheelIndex, count = 0}
  for _, l in ipairs(links) do
    local cid = beamstate.nodeNameMap[l[1]]
    if cid then
      pending[cid] = {l[2], l[3] or 0.3}
    end
  end
  attachPending()
  retryTimer = RETRY_TIME
  paidOut = 0
  for i = 1, #tether do paidOut = max(paidOut, obj:getBeamLength(tether[i])) end
  setTether(true)
  sentPaidOut = paidOut
  geCall("showTether", string.format("%.2f", paidOut))
  message("Net caught a wheel")
  log("I", logTag, "capture: target " .. targetId .. " wheel " .. wheelIndex .. " links " .. #links)
end

local function onCouplerAttached(nodeId, obj2id, obj2nodeId)
  if target and obj2id == target.id then
    attached[nodeId] = obj2nodeId
    pending[nodeId] = nil
    target.count = target.count + 1
  end
end

local function onCouplerDetached(nodeId)
  attached[nodeId] = nil
end

-- physics step: software rope. Tension only, pays out at a constant force until the
-- full length is out, then holds until it breaks.
local function update(dt)
  if not stepActive then return end
  local total, longest = 0, 0
  for i = 1, #tether do
    local len = obj:getBeamLength(tether[i])
    total = total + max(0, len - paidOut) * TETHER_SPRING
    longest = max(longest, len)
  end
  if total > PAYOUT_FORCE and paidOut < TETHER_LENGTH then
    paidOut = min(TETHER_LENGTH, paidOut + (total - PAYOUT_FORCE) / (TETHER_SPRING * #tether))
  end
  for i = 1, #tether do
    obj:setBeamLength(tether[i], min(obj:getBeamLength(tether[i]), paidOut))
  end
  tetherForce = total
  if total > peakForce then peakForce = total end
end

local function updateGFX(dt)
  if state == "lowering" then
    armFraction = min(1, armFraction + dt / DEPLOY_TIME)
    applyArms()
    if armFraction >= 1 then state = "deployed"; if netState == "ready" then notifyGE("hunting") end end
  elseif state == "raising" then
    armFraction = max(0, armFraction - dt / RAISE_TIME)
    applyArms()
    if armFraction <= 0 then
      state = "stowed"
      setLatch(true)
      if reloadPending then reloadNet() end
    end
  end
  if netState == "caught" then
    -- repeating the call restarts the engine's latching, so give each try some time
    retryTimer = retryTimer - dt
    if retryTimer <= 0 then retryTimer = RETRY_TIME attachPending() end
    if clipsHeld then
      for i = 1, #clips do
        if abs(obj:getBeamStress(clips[i])) > CLIP_FORCE then setClips(false) break end
      end
    end
    if tetherForce > BREAK_FORCE then releaseTether("Tether snapped") end
  end
  if netState == "spent" and target then
    -- the engine keeps our net nodes tied to the other car: let go once it drives away
    leashTimer = leashTimer + dt
    if leashTimer > 0.25 then
      leashTimer = 0
      if obj:getNodePosition(netNodes[1]):length() > LEASH then
        for cid in pairs(attached) do obj:detachCoupler(cid, 0) end
        table.clear(attached)
        target = nil
        netState = "gone"
        placeNetHome()
      end
    end
  end
  if stepActive and abs(paidOut - sentPaidOut) > 0.02 then
    sentPaidOut = paidOut
    geCall("showTether", string.format("%.2f", paidOut))
  end
  if homeTimer then
    homeTimer = homeTimer - dt
    if homeTimer <= 0 and not homeMoved then
      homeMoved = true
      moveNetHome()
    elseif homeTimer < -0.05 and homeTimer > -0.6 then
      -- the move lands a step late, so the clips tighten gradually afterwards
      local k = clamp((-homeTimer - 0.05) / 0.5, 0, 1)
      for i = 1, #clips do obj:setBeamSpringDamp(clips[i], 200 + k * k * (CLIP_SPRING - 200), CLIP_DAMP, -1, -1) end
    elseif homeTimer <= -0.6 then
      homeTimer, homeMoved = nil, false
      setClips(true)
      if netState == "fitting" then netState = "ready" message("New net fitted") end
      if reloadPending and armFraction <= 0 then reloadNet() end
    end
  end
  updateMeshes()
  electrics.values.usgrappler_armed = armed and 1 or 0
  electrics.values.usgrappler_deployed = armFraction
  electrics.values.usgrappler_tether = paidOut
  electrics.values.usgrappler_force = stepActive and tetherForce or 0
end

local function resetState()
  state, armed, netState, armFraction = "stowed", false, "ready", 0
  paidOut, tetherForce, peakForce = 0, 0, 0
  reloadPending, sentPaidOut, shown, homeTimer, homeMoved = false, 0, nil, nil, false
  freeTarget()
  setTether(false)
  geCall("showTether", "nil")
  setClips(true)
  setLatch(true)
  applyArms()
  updateMeshes()
  notifyGE("idle")
end

local function init(jbeamData)
  deployAngle = math.rad(jbeamData.deployAngle or 96)
  act, latch = tagged("usgrappler_act"), tagged("usgrappler_latch")
  clips, tether = tagged("usgrappler_clip"), tagged("usgrappler_tether")
  table.clear(netNodes) table.clear(netHome) table.clear(actGeo) table.clear(edgeCids)
  local pv = v.data.nodes[beamstate.nodeNameMap.ugpvr].pos
  for i, cid in ipairs(act) do
    local b = v.data.beams[cid]
    local na, np = v.data.nodes[b.id1], v.data.nodes[b.id2]
    if tostring(na.name):find("^uga") then na, np = np, na end  -- the engine may reorder beam ends
    local a, p = na.pos, np.pos
    actGeo[i] = {dx = p.x - a.x, ay = a.y, az = a.z, py = pv.y, pz = pv.z, ry = p.y - pv.y, rz = p.z - pv.z}
  end
  for _, n in pairs(v.data.nodes) do
    if n.name and tostring(n.name):find("^ugn%d") then
      netNodes[#netNodes + 1] = n.cid
      netHome[#netHome + 1] = vec3(n.pos)
    end
  end
  for name, cid in pairs(beamstate.nodeNameMap) do
    if tostring(name):find("^ugn%d") or name == "ugf1" then edgeCids[name] = cid end
  end
  obj:queueGameEngineLua("extensions.load('usGrappler_tib688')")
  addMenu()
  resetState()
end

local function getStatus()
  return {state = state, armed = armed, net = netState, arm = armFraction, paidOut = paidOut,
    force = tetherForce, peak = peakForce, attached = tableSize(attached), pending = tableSize(pending), clips = clipsHeld,
    target = target and target.id}
end

M.init = init
M.reset = resetState
M.update = update
M.updateGFX = updateGFX
M.onCouplerAttached = onCouplerAttached
M.onCouplerDetached = onCouplerDetached
M.toggleArmed = toggleArmed
M.toggleDeploy = toggleDeploy
M.setDeployed = setDeployed
M.releaseTether = releaseTether
M.reloadNet = reloadNet
M.capture = capture
M.getStatus = getStatus

return M

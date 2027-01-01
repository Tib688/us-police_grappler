-- Development rig, not shipped: two players over BeamMP, in one game.
-- World A is the police driver's PC, world B the other driver's PC, a fixed distance beside it. Each world holds one real car and the
-- copy of the other one. BeamMP's own vehicle scripts run in all four cars (they have to be installed in the test profile, they are
-- not part of this repository); this file stands in for its network part: delay, jitter, lost position packets, vehicle numbers.
local M = {}
local cars = {}                       -- game id -> {sid, own, world, twin, d}
local queue = {}
local net = {delay = 0.05, jitter = 0.01, loss = 0.02, rate = 0.02}
local clock, tick, syncTick = 0, 0, 0
M.count = {messages = 0, bytes = 0, teleports = 0}

local function other(id) local c = cars[id] return c and c.twin end
local function inWorld(sid, world) for id, c in pairs(cars) do if c.sid == sid and c.world == world then return id end end return -1 end
local function post(fn) queue[#queue + 1] = {at = clock + net.delay + math.random() * net.jitter, fn = fn} end

local G = {}
G.MPVehicleGE = {
  onVehicleReady = function() end, sendBeamstate = function() M.count.couplers = (M.count.couplers or 0) + 1 end,
  getServerVehicleID = function(id) return cars[id] and cars[id].sid end, isOwn = function(id) return cars[id] and cars[id].own or false end
}
G.positionGE = {
  sendVehiclePosRot = function(data, id)
    local c = cars[id]
    if not c or not c.own or math.random() < net.loss then return end
    local p = jsonDecode(data)
    p.pos[1], p.pos[2], p.pos[3] = p.pos[1] + c.d.x, p.pos[2] + c.d.y, p.pos[3] + c.d.z
    local text = jsonEncode(p)
    post(function() be:sendToMailbox("vehPosPckt" .. c.sid, text) end)
  end,
  -- same steps as BeamMP's function of this name
  setPositionRotationVelocity = function(id, data)
    local veh = getObjectByID(id)
    if not veh then return end
    M.count.teleports = M.count.teleports + 1
    local now, was = vec3(veh:getVelocity()), data.vehVel
    if math.abs(now.x) + math.abs(now.y) + math.abs(now.z) > (math.abs(was.x) + math.abs(was.y) + math.abs(was.z)) * 5 then return end
    local ref = veh:getRefNodeId()
    local rot = quatFromDir(-vec3(veh:getDirectionVector()), vec3(veh:getDirectionVectorUp())):inversed() * data.rot
    veh:setClusterPosRelRot(ref, data.pos.x, data.pos.y, data.pos.z, rot.x, rot.y, rot.z, rot.w)
    local vel = data.vel - now:rotated(rot)
    veh:applyClusterVelocityScaleAdd(ref, 1, vel.x, vel.y, vel.z)
    veh:queueLuaCommand(string.format("velocityVE.setAngularVelocity(%f,%f,%f,%f,%f,%f,1,%d)", vel.x, vel.y, vel.z, data.rvel.x, data.rvel.y, data.rvel.z, data.noCounter or 0))
  end
}
-- what one car sends arrives in its copy as a call of the same BeamMP script
local function relay(call)
  return function(data, id)
    local c = cars[id]
    if c and c.own then post(function() local veh = getObjectByID(c.twin) if veh then veh:queueLuaCommand(string.format(call, string.format("%q", data))) end end) end
  end
end
G.nodesGE = {
  sendNodes = function() end, sendBreakGroups = relay("if nodesVE then nodesVE.applyBreakGroups(%s) end"),
  sendControllerData = function(data, id)
    local c = cars[id]
    if not c or not c.own or ugBlock then return end
    M.count.messages, M.count.bytes = M.count.messages + 1, M.count.bytes + #data
    M.last = data
    local d = jsonDecode(data)
    if d.vehID then d.vehID = cars[d.vehID] and cars[d.vehID].sid end
    data = jsonEncode(d)
    post(function()
      local e = jsonDecode(data)
      local veh = getObjectByID(c.twin)
      if not veh then return end
      if e.vehID then e.vehID = inWorld(e.vehID, cars[c.twin].world) end
      veh:queueLuaCommand(string.format("if controllerSyncVE then controllerSyncVE.applyControllerData(%q) end", jsonEncode(e)))
    end)
  end
}
G.MPInputsGE = {sendInputs = relay("if MPInputsVE then MPInputsVE.applyInputs(%s) end")}
G.MPElectricsGE = {sendElectrics = relay("if MPElectricsVE then MPElectricsVE.applyElectrics(%s) end")}
for _, n in ipairs({"MPPowertrainGE", "MPControllerGE"}) do G[n] = setmetatable({}, {__index = function() return function() end end}) end

-- o = {police, targetCopy, policeCopy, target, delay, jitter, loss}
function M.start(o)
  for k in pairs(net) do net[k] = o[k] or net[k] end
  for k, t in pairs(G) do rawset(_G, k, t) end
  local d = vec3(getObjectByID(o.policeCopy):getPosition()) - vec3(getObjectByID(o.police):getPosition())
  cars = {
    [o.police] = {sid = "0-0", own = true, world = 1, twin = o.policeCopy, d = d}, [o.policeCopy] = {sid = "0-0", world = 2, twin = o.police},
    [o.target] = {sid = "1-0", own = true, world = 2, twin = o.targetCopy, d = -d}, [o.targetCopy] = {sid = "1-0", world = 1, twin = o.target}
  }
  queue, M.count = {}, {messages = 0, bytes = 0, teleports = 0}
  for id, c in pairs(cars) do
    getObjectByID(id):queueLuaCommand(string.format("extensions.loadModulesInDirectory('lua/vehicle/extensions/BeamMP') extensions.loadModulesInDirectory('lua/vehicle/extensions/BeamMP/syncedControllers') MPVehicleVE.setVehicleType('%s') MPVehicleVE.setServerID('%s') positionVE.setPing(%f) positionVE.setGameSpeed(1)",
      c.own and "L" or "R", c.sid, net.delay))   -- each player's ping to the server; the way from one to the other is half of both
  end
end

function M.onUpdate(dtReal, dtSim)
  clock = clock + dtSim
  if not next(cars) or dtSim <= 0 then return end
  local rest = {}
  for _, q in ipairs(queue) do if q.at <= clock then q.fn() else rest[#rest + 1] = q end end
  queue = rest
  tick = tick + dtSim
  if tick >= net.rate then
    tick = 0
    for id, c in pairs(cars) do
      local veh = getObjectByID(id)
      if veh and c.own then veh:queueLuaCommand("if positionVE and controllerSyncVE then positionVE.getVehicleRotation() controllerSyncVE.getControllerData() MPInputsVE.getInputs() MPElectricsVE.check() nodesVE.getBreakGroups() end") end
    end
  end
end

-- a driver resets their car: BeamMP resets the copy as well
function M.reset(id)
  local c = cars[id]
  getObjectByID(id):queueLuaCommand("obj:requestReset(RESET_PHYSICS)")
  post(function()
    local veh, own = getObjectByID(c.twin), getObjectByID(id)
    if not veh then return end
    local p, r = vec3(own:getPosition()) + c.d, quatFromDir(-vec3(own:getDirectionVector()), vec3(own:getDirectionVectorUp()))
    veh:queueLuaCommand("extensions.hook('onBeamMPVehicleReset')")
    veh:setPositionRotation(p.x, p.y, p.z, r.x, r.y, r.z, r.w)
    veh:resetBrokenFlexMesh()
  end)
end

-- how far each copy is from where its real car is, in metres
function M.error()
  local o = {}
  for id, c in pairs(cars) do
    if c.own then o[c.sid] = (vec3(getObjectByID(id):getPosition()) + c.d - vec3(getObjectByID(c.twin):getPosition())):length() end
  end
  return o
end
-- distance between the two cars along the police car's heading, in each world
function M.gaps()
  local o = {}
  for id, c in pairs(cars) do
    if c.sid == "0-0" then
      local a, b = getObjectByID(id), getObjectByID(inWorld("1-0", c.world))
      o[c.world] = (vec3(b:getPosition()) - vec3(a:getPosition())):dot(vec3(a:getDirectionVector()))
    end
  end
  return o
end
function M.net(o) for k, x in pairs(o) do net[k] = x end end
function M.cars() return cars end
function M.stop() cars, queue = {}, {} end
return M

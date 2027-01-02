-- Finds the rear wheel a deployed net may take, and keeps the books when vehicles come and go.
-- It never attaches anything: it tells the police vehicle which wheel is in front of the net, and the
-- physics engine's couplers decide whether webbing and tread really meet.
local M = {}

local RANGE = 12              -- m, vehicles further away are not looked at
local AHEAD, BEHIND = 1.3, 0.7   -- m, part of the path in front of / behind the net edge in which a wheel is offered
local SIDE_MARGIN = 0.10      -- m, the tire centre has to be this far inside the net edge
local MIN_ALIGN = 0.64        -- cosine of the largest angle between both vehicles (50 degrees)
local MAX_TILT = 0.5          -- vertical part of the axle direction; more means the car lies on its side
local AXLE_GAP = 0.5          -- m, wheels closer together than this belong to one axle
local INFO_INTERVAL = 0.2
local LEAD, LAST = "ugn5_", "12"   -- front rung of the net and its last node

local devices = {}            -- police id -> {nodes, webbing, state, target, trailer}
local rearCache = {}          -- vehicle id -> rear wheels (false: none usable)
local infoTimer = 0

local function nodePos(veh, cid) return vec3(veh:getNodeAbsPositionXYZ(cid)) end

local function valid(p) return p.x == p.x and p.y == p.y and p.z == p.z and math.abs(p.x) + math.abs(p.y) + math.abs(p.z) < 1e7 end

local function unit(p)
  local l = p:length()
  return valid(p) and l > 1e-4 and p / l or nil
end

local function toPolice(id, fn, args)
  local veh = getObjectByID(id)
  if veh then veh:queueLuaCommand(string.format("local g = controller.getControllerSafe('usGrappler_tib688') if g.%s then g.%s(%s) end", fn, fn, args or "")) end
end

-- Rear wheels from the vehicle's own design data: only axles in the rear half count, measured along the
-- direction the car faces. Needs two axles and a tire with tread nodes.
local function findRearWheels(id)
  local data = core_vehicle_manager.getVehicleData(id)
  local vd = data and data.vdata
  if not vd or not vd.wheels or not vd.nodes or not vd.refNodes or not vd.refNodes[0] then return false end
  local ref, back = vd.nodes[vd.refNodes[0].ref], vd.nodes[vd.refNodes[0].back]
  local fwd = ref and back and unit(vec3(ref.pos) - vec3(back.pos))
  if not fwd then return false end
  local list, lo, hi = {}, math.huge, -math.huge
  for _, w in pairs(vd.wheels) do
    local a, b = w.node1 and vd.nodes[w.node1], w.node2 and vd.nodes[w.node2]
    if w.name and a and b and type(w.radius) == "number" and w.radius > 0.1 then
      local along = (vec3(a.pos) + vec3(b.pos)):dot(fwd) * 0.5
      lo, hi = math.min(lo, along), math.max(hi, along)
      list[#list + 1] = {name = w.name, node1 = w.node1, node2 = w.node2, radius = w.radius, along = along, tread = type(w.treadNodes) == "table" and next(w.treadNodes) ~= nil}
    end
  end
  if #list < 2 or hi - lo < AXLE_GAP then return false end
  local rear = {}
  for _, w in ipairs(list) do
    if w.along < (lo + hi) * 0.5 and w.tread then rear[#rear + 1] = w end
  end
  return rear[1] and {wheels = rear, ref = vd.refNodes[0].ref, back = vd.refNodes[0].back} or false
end

local function rearWheels(id)
  if rearCache[id] == nil then
    rearCache[id] = findRearWheels(id)
    if not rearCache[id] then log("D", "usGrappler_tib688", "vehicle " .. id .. " has no rear wheel a net can take") end
  end
  return rearCache[id]
end

-- Frame of the net opening. "Forward" comes from the pivot line of the frame, not from the soft net.
local function netFrame(veh, n)
  local r, l = nodePos(veh, n[LEAD .. "0"]), nodePos(veh, n[LEAD .. LAST])
  local right = unit(nodePos(veh, n.ugpvr) - nodePos(veh, n.ugpvl))
  if not right or not valid(r) or not valid(l) then return end
  local fwd = unit(vec3(0, 0, 1):cross(right))
  if not fwd then return end
  return (r + l) * 0.5, fwd, right, (r - l):length() * 0.5
end

-- BeamMP: another player drives this vehicle, here is only a copy of it
local function isOtherPlayers(id)
  local mp = rawget(_G, "MPVehicleGE")
  return mp and mp.getServerVehicleID and mp.getServerVehicleID(id) and not mp.isOwn(id) or false
end

local function findWheel(police, id, n)
  local mid, fwd, right, half = netFrame(police, n)
  if not mid or half < 0.3 then return end
  local best, bestId, bestGap
  for _, other in ipairs(getAllVehicles()) do
    local oid = other:getID()
    if oid ~= id and other:getActive() and vec3(other:getPosition()):squaredDistance(mid) < RANGE * RANGE then
      local rear = rearWheels(oid)
      local heading = rear and unit(nodePos(other, rear.ref) - nodePos(other, rear.back))
      if heading and heading:dot(fwd) > MIN_ALIGN then
        for _, w in ipairs(rear.wheels) do
          local a, b = nodePos(other, w.node1), nodePos(other, w.node2)
          local axle = unit(b - a)
          if axle and math.abs(axle.z) < MAX_TILT then
            local c = (a + b) * 0.5
            local d = c - mid
            local bottom = c.z - w.radius
            -- where the tread is as high above the road as the net edge
            local h = clamp(mid.z - bottom, 0.02, w.radius)
            local gap = d:dot(fwd) - math.sqrt(math.max(0, w.radius * w.radius - (w.radius - h) ^ 2))
            if math.abs(d:dot(right)) < half - SIDE_MARGIN and gap < AHEAD and gap > -BEHIND and mid.z > bottom - 0.3 and mid.z < c.z + 0.1 then
              if not best or gap < bestGap then best, bestId, bestGap = w, oid, gap end
            end
          end
        end
      end
    end
  end
  return best, bestId
end

-- The game books every pair of coupled cars as towing car and trailer, and would hitch them up again at the next
-- reset. core_trailerRespawn sends onTrailerAttached right after such an entry: if our webbing made it, it is taken
-- out again, and a real trailer that was there before is put back.
local function isNetNode(id, cid)
  local d = devices[id]
  return d and d.webbing[cid] or false
end

local function onTrailerAttached(id1, id2)
  if not (devices[id1] or devices[id2]) then return end
  local reg = core_trailerRespawn.getTrailerData()
  for _, id in ipairs({id1, id2}) do
    local info = reg[id]
    if type(info) == "table" and (isNetNode(id, info.node) or isNetNode(info.trailerId, info.trailerNode)) then
      local real = devices[id] and devices[id].trailer
      reg[id] = real and getObjectByID(real.trailerId) and real or nil
    end
  end
end

local function onCouplerDetached(id1, id2, node1, node2)
  for id, d in pairs(devices) do
    local t = d.trailer
    if t and ((id == id1 and t.node == node1) or (id == id2 and t.node == node2)) then d.trailer = nil end
  end
end

local function rememberTrailer(id)
  local reg = core_trailerRespawn and core_trailerRespawn.getTrailerData()[id]
  if type(reg) == "table" and not isNetNode(id, reg.node) then devices[id].trailer = reg end
end

-- what the strap contact needs: the shape of both vehicles once, then the position of the caught one in every frame
local ON_WHEEL = {CAPTURE_PENDING = true, CAPTURED = true, TETHER_RELEASED = true, RECOVERING = true}

local function sendShapes(id, d, oid)
  if not d.ownShape then
    d.ownShape = true
    local hull = extensions.usGrapplerHull_tib688.get(id, false)
    if hull then toPolice(id, "contactBody", "'own',0," .. hull) end
  end
  if d.shapeOf ~= oid then
    d.shapeOf = oid
    local hull = extensions.usGrapplerHull_tib688.get(oid, true)
    if hull then toPolice(id, "contactBody", "'target'," .. oid .. "," .. hull) end
  end
end

local function sendPose(police, id, d)
  local other = d.shapeOf and getObjectByID(d.shapeOf)
  if not other then return end
  local o, x, y, z = extensions.usGrapplerHull_tib688.pose(d.shapeOf)
  if not o or not valid(o) then return end
  local v = vec3(other:getVelocity()) - vec3(police:getVelocity())
  toPolice(id, "contactPose", d.shapeOf .. "," .. serialize(o - nodePos(police, d.nodes.ugpvr)) .. "," .. serialize(x) .. "," .. serialize(y) .. "," .. serialize(z) .. "," .. serialize(v))
end

local function onUpdate(dtReal, dtSim)
  infoTimer = infoTimer + dtReal
  local sendInfo = infoTimer > INFO_INTERVAL
  if sendInfo then infoTimer = 0 end
  for id, d in pairs(devices) do
    local police = getObjectByID(id)
    if police and dtSim > 0 and ON_WHEEL[d.state] then sendPose(police, id, d) end
    if not police then
      devices[id] = nil
    elseif not d.copy and (d.state == "DEPLOYED" or d.state == "CAPTURE_PENDING") then
      if dtSim > 0 then
        local w, oid = findWheel(police, id, d.nodes)
        if w then
          if d.state == "DEPLOYED" then rememberTrailer(id) end
          sendShapes(id, d, oid)
          toPolice(id, "offer", string.format("%d,%q,%q,%s", oid, w.name, "ugnet" .. id, tostring(isOtherPlayers(oid))))
        end
      end
    elseif sendInfo and d.target and d.target > 0 then
      local other = getObjectByID(d.target)
      if other then
        local from = nodePos(police, d.nodes.ugpvr)
        toPolice(id, "targetInfo", string.format("%.2f,%.2f", (vec3(other:getPosition()) - from):length(), vec3(other:getVelocity()):length()))
      else
        d.target = nil
        toPolice(id, "targetGone")
      end
    end
  end
end

-- calls from the controller
local function register(id, nodes)
  local d = {nodes = {}, webbing = {}, state = "STOWED"}
  for name, cid in pairs(nodes) do
    name = tostring(name)
    if name:find("^ug") then d.nodes[name] = cid end
    if name:find("^ug[nty]%d") then d.webbing[cid] = true end
  end
  if not (d.nodes[LEAD .. "0"] and d.nodes[LEAD .. LAST] and d.nodes.ugpvr and d.nodes.ugpvl) then
    log("E", "usGrappler_tib688", "vehicle " .. id .. ": net nodes missing, detection off")
    return
  end
  devices[id] = d
end

-- copy: the unit belongs to another player (BeamMP). It looks for no wheel, its net is told which one to take
local function onState(id, state, target, copy)
  local d = devices[id]
  if not d then return end
  d.state, d.target, d.copy = state, target, copy
  if copy and ON_WHEEL[state] and target > 0 then
    rememberTrailer(id)
    sendShapes(id, d, target)
  end
end

-- docked: rungs that lie folded in the tray; they are drawn as folded layers. hooked: the cables still hold the net
local function showMeshes(id, straps, thread, pins, docked, hooked)
  local veh = getObjectByID(id)
  local data = core_vehicle_manager.getVehicleData(id)
  if not veh or not data or not data.vdata then return end
  for _, f in pairs(data.vdata.flexbodies or {}) do
    local mesh = tostring(f.mesh)
    local on
    local kind, row = mesh:match("^usgrappler_net_?(%a+)_?(%d*)")
    row = tonumber(row) or 0
    if kind == "pack" then on = straps and row < docked
    elseif kind == "cord" then on = straps and hooked
    elseif kind == "side" then on = straps and row + 1 >= docked
    elseif kind == "tail" then on = straps
    elseif kind == "loop" then on = straps and docked < 6      -- its end lies under the folded layers
    elseif kind then on = straps and row >= docked
    elseif mesh:find("^usgrappler_cord") then on = not (straps and hooked)
    elseif mesh:find("^usgrappler_tether") then on = straps
    elseif mesh == "usgrappler_packties" then on = thread
    elseif mesh == "usgrappler_pins" then on = pins end
    if on ~= nil then veh:setMeshAlpha(on and 1 or 0, mesh, false) end
  end
end

-- a vehicle was changed, reset or removed
local function forget(id)
  rearCache[id] = nil
  for pid, d in pairs(devices) do
    if d.shapeOf == id then d.shapeOf = nil end
    if d.target == id then
      d.target = nil
      toPolice(pid, "targetGone")
    end
  end
end

-- the police vehicle is gone: its net stays in the wheel, without an owner
local function onVehicleDestroyed(id)
  forget(id)
  local d = devices[id]
  if not d then return end
  local other = d.target and d.target > 0 and getObjectByID(d.target)
  if other then other:queueLuaCommand(string.format("if extensions.usGrapplerJam_tib688 then extensions.usGrapplerJam_tib688.abandon(%d) end", id)) end
  devices[id] = nil
end

local function onClientEndMission()
  table.clear(devices)
  table.clear(rearCache)
end

M.onUpdate = onUpdate
M.onTrailerAttached = onTrailerAttached
M.onCouplerDetached = onCouplerDetached
M.onVehicleSpawned = forget
M.onVehicleResetted = forget
M.onVehicleDestroyed = onVehicleDestroyed
M.onClientEndMission = onClientEndMission
M.onExtensionLoaded = function()
  setExtensionUnloadMode(M, "manual")
  extensions.load("usGrapplerHull_tib688")
end
M.register = register
M.onState = onState
M.showMeshes = showMeshes
M.rearWheels = rearWheels
M.getDevices = function() return devices end
return M

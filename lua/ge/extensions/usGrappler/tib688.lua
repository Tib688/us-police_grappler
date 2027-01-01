-- Finds the tire the deployed net is pushed under and links net rows to tread nodes.
local M = {}

local RANGE = 12          -- m, vehicles further away are ignored
local ROW_COUNT, COL_COUNT = 7, 5
local PIECES = 10          -- strap pieces drawn between the two cars
local STRAP = "/art/shapes/usgrappler_tib688/usgrappler_strap_tib688.dae"
local MESH = {net = {net = 1, fold = 0, none = 0}, netfold = {net = 0, fold = 1, none = 0}}
local hunting = {}        -- [vehicle id] = {name -> node cid}
local cids = {}           -- same table, kept for the tether
local straps = {}         -- [vehicle id] = {paidOut, objects}

local function nodePos(veh, cid) return vec3(veh:getNodeAbsPositionXYZ(cid)) end

-- net frame in world space: leading edge ends, forward and right
local function netFrame(veh, n)
  local r, l = nodePos(veh, n["ugn6_0"]), nodePos(veh, n["ugn6_4"])
  local back = (nodePos(veh, n["ugn0_0"]) + nodePos(veh, n["ugn0_4"])) * 0.5
  local mid = (r + l) * 0.5
  local right = (r - l)
  local half = right:length() * 0.5
  right:normalize()
  local fwd = mid - back
  fwd.z = 0
  fwd:normalize()
  return mid, fwd, right, half
end

local function tryWheel(police, n, other, w, mid, fwd, right, half, closing, dt)
  if not w.treadNodes or not w.node1 or not w.radius then return false end
  local c1, c2 = nodePos(other, w.node1), nodePos(other, w.node2)
  local c = (c1 + c2) * 0.5
  local rel = c - mid
  local lat = rel:dot(right)
  if math.abs(lat) > half then return false end
  -- the tire meets the net where its tread is as high as the net above the road
  local h = clamp(mid.z - (c.z - w.radius), 0.02, w.radius)
  if mid.z < c.z - w.radius - 0.25 or mid.z > c.z then return false end
  local reach = math.sqrt(math.max(0, w.radius * w.radius - (w.radius - h) ^ 2))
  local gap = rel:dot(fwd) - reach
  if gap > 0.04 + math.max(0, closing) * dt or gap < -0.9 then return false end

  -- tread nodes ordered by how soon they pass the rear-bottom contact point while rolling forward
  local axle = (c2 - c1):normalized()
  local rear = -fwd
  local down = vec3(0, 0, -1)
  local contact = math.atan2(-(reach), w.radius - h)  -- angle from "down", negative = behind
  local nodes = {}
  for _, tn in pairs(w.treadNodes) do
    local cid = type(tn) == "table" and tn.cid or tn
    local p = nodePos(other, cid) - c
    local a = math.atan2(p:dot(fwd), p:dot(down))     -- 0 = bottom, + = ahead of the axle
    local ahead = a - contact
    if ahead < 0 then ahead = ahead + 2 * math.pi end
    nodes[#nodes + 1] = {cid = cid, ahead = ahead, side = p:dot(axle)}
  end
  -- two net columns nearest to the tire
  local cols = {}
  for col = 0, COL_COUNT - 1 do
    local p = nodePos(police, n["ugn6_" .. col])
    cols[#cols + 1] = {col = col, d = (p - c):dot(axle), off = math.abs((p - c):dot(axle))}
  end
  table.sort(cols, function(a, b) return a.off < b.off end)
  local a, b = cols[1], cols[2]
  if a.d > b.d then a, b = b, a end
  local rowStep = (nodePos(police, n["ugn6_2"]) - nodePos(police, n["ugn0_2"])):length() / (ROW_COUNT - 1)
  local links, used = {}, {}
  for k = 0, ROW_COUNT - 1 do
    local want = k * rowStep / w.radius
    for s, col in ipairs({a.col, b.col}) do
      local best, bd
      for i, t in ipairs(nodes) do
        if not used[i] and ((s == 1) == (t.side < 0)) then
          local d = math.abs(t.ahead - want)
          if not bd or d < bd then best, bd = i, d end
        end
      end
      if best then
        used[best] = true
        links[#links + 1] = {string.format("ugn%d_%d", ROW_COUNT - 1 - k, col), nodes[best].cid, 0.8 + 0.15 * k}
      end
    end
  end
  return links
end

local realTrailer = {}   -- police id -> trailer entry it had before the catch

local function isNetNode(id, cid)
  for name, c in pairs(cids[id] or {}) do
    if c == cid and name:find("^ugn") then return true end
  end
  return false
end

-- The net is held by couplers, and the game books every coupled car as a trailer. A reset would then
-- try to hitch the caught car up again, so entries made by net nodes are taken out. A real trailer stays.
local function forgetNetAsTrailer()
  if not core_trailerRespawn then return end
  local reg = core_trailerRespawn.getTrailerData()
  for id, info in pairs(reg) do
    if type(info) == "table" then
      if isNetNode(id, info.node) then
        local real = realTrailer[id]
        reg[id] = real and getObjectByID(real.trailerId) and real or nil
      elseif isNetNode(info.trailerId, info.trailerNode) then
        reg[id] = nil
      end
    end
  end
end

local function onCouplerAttached()
  forgetNetAsTrailer()
end

local function onCouplerDetached(id1, id2, node1, node2)
  for id, real in pairs(realTrailer) do
    if (id == id1 and real.node == node1) or (id == id2 and real.node == node2) then realTrailer[id] = nil end
  end
end

local function onUpdate(dtReal, dtSim)
  forgetNetAsTrailer()
  for id, n in pairs(hunting) do
    local police = getObjectByID(id)
    if not police then
      hunting[id] = nil
    else
      local mid, fwd, right, half = netFrame(police, n)
      local pv = vec3(police:getVelocity())
      for _, other in ipairs(getAllVehicles()) do
        local oid = other:getID()
        if oid ~= id and other:getActive() and (vec3(other:getPosition()) - mid):length() < RANGE then
          local vd = core_vehicle_manager.getVehicleData(oid)
          local wheels = vd and vd.vdata and vd.vdata.wheels
          local closing = (pv - vec3(other:getVelocity())):dot(fwd)
          for wi, w in pairs(wheels or {}) do
            local links = tryWheel(police, n, other, w, mid, fwd, right, half, closing, dtSim)
            if links then
              hunting[id] = nil
              local reg = core_trailerRespawn and core_trailerRespawn.getTrailerData()[id]
              realTrailer[id] = type(reg) == "table" and reg or nil
              police:queueLuaCommand(string.format("controller.getControllerSafe('usGrappler_tib688').capture(%d, %d, %s)", oid, wi, serialize(links)))
              other:queueLuaCommand(string.format("extensions.load('usGrapplerJam_tib688') extensions.usGrapplerJam_tib688.jam(%d, %d)", id, wi))
              log("I", "usGrappler_tib688", string.format("vehicle %d caught wheel %s of %d", id, tostring(w.name), oid))
              return
            end
          end
        end
      end
    end
  end
end

local function onState(id, what, nodes)
  cids[id] = nodes
  hunting[id] = what == "hunting" and nodes or nil
end

local function showNet(id, what)
  local veh = getObjectByID(id)
  if not veh then return end
  for mesh, alpha in pairs(MESH) do veh:setMeshAlpha(alpha[what], "usgrappler_" .. mesh, false) end
end

local function dropStrap(id)
  local st = straps[id]
  if not st then return end
  for _, o in ipairs(st.objects) do o:delete() end
  straps[id] = nil
  local veh = getObjectByID(id)
  if veh then veh:setMeshAlpha(1, "usgrappler_tetherpack", false) end
end

local function showTether(id, paidOut)
  if not paidOut then dropStrap(id) return end
  local st = straps[id]
  if not st then
    st = {objects = {}}
    for i = 1, PIECES do
      local o = createObject("TSStatic")
      o:setField("shapeName", 0, STRAP)
      o:setField("collisionType", 0, "None")
      o:setField("decalType", 0, "None")
      o:setField("dynamic", 0, "true")
      o.canSave = false
      o:registerObject("")
      st.objects[i] = o
    end
    straps[id] = st
  end
  st.paidOut = paidOut
  local veh = getObjectByID(id)
  if veh then veh:setMeshAlpha(paidOut > 4 and 0 or 1, "usgrappler_tetherpack", false) end
end

-- the strap is drawn as a shallow parabola that rests on the road when slack
local function onPreRender()
  for id, st in pairs(straps) do
    local veh, n = getObjectByID(id), cids[id]
    if not veh or not n then
      dropStrap(id)
    else
      local a, b = nodePos(veh, n.ugf1), vec3(0, 0, 0)
      for c = 1, 3 do b = b + nodePos(veh, n["ugn0_" .. c]) * (1 / 3) end
      local span = (b - a):length()
      local sag = math.sqrt(math.max(0, 3 * math.max(0, st.paidOut - span) * span / 8))
      local function at(t)
        local p = a + (b - a) * t
        p.z = p.z - 4 * sag * t * (1 - t)
        if t > 0 and t < 1 then p.z = math.max(p.z, be:getSurfaceHeightBelow(vec3(p.x, p.y, math.max(a.z, b.z) + 0.5)) + 0.02) end
        return p
      end
      local p = at(0)
      for i, o in ipairs(st.objects) do
        local q = at(i / PIECES)
        local d = q - p
        local len = d:length()
        if len > 0.001 then
          local r = quatFromDir(d / len, vec3(0, 0, 1))
          o:setPosRot(p.x, p.y, p.z, r.x, r.y, r.z, r.w)
          o:setScale(vec3(1, len, 1))
        end
        p = q
      end
    end
  end
end

local function onVehicleDestroyed(id)
  hunting[id], cids[id] = nil, nil
  dropStrap(id)
end

local function onClientEndMission()
  table.clear(hunting) table.clear(cids) table.clear(straps)
end

local function onExtensionUnloaded()
  for _, id in ipairs(tableKeys(straps)) do dropStrap(id) end
end

local function onExtensionLoaded() setExtensionUnloadMode(M, "manual") end

M.onCouplerAttached = onCouplerAttached
M.onCouplerDetached = onCouplerDetached
M.onUpdate = onUpdate
M.onState = onState
M.onPreRender = onPreRender
M.showNet = showNet
M.showTether = showTether
M.onClientEndMission = onClientEndMission
M.onExtensionUnloaded = onExtensionUnloaded
M.onVehicleDestroyed = onVehicleDestroyed
M.onExtensionLoaded = onExtensionLoaded
M.isHunting = function(id) return hunting[id] ~= nil end
return M

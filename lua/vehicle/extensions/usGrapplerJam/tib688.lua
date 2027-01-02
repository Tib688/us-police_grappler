-- Runs in the caught vehicle. Marks the tread of the wheel a net may take, and brakes that wheel as the
-- webbing winds up between tire, axle and body. One entry per police vehicle, so several nets can work at once.
local M = {}

local SLACK = 0.2 * 2 * math.pi       -- rad the wheel turns before the webbing tightens, TUNED
local FULL = 1.1 * 2 * math.pi        -- rad until the wrap is at its tightest, TUNED
local GRIP = 0.45                     -- growth of the wrap friction per radian (rope round a drum), TUNED
local MAX_TORQUE = 9000               -- Nm at full wrap, TUNED
-- A wheel that goes on turning against the wound-up net heats the webbing until it melts through. Warming polyester by 235 K (1.3 kJ/kg K)
-- and melting it takes about 0.37 MJ/kg; if 0.4 kg of the 4.7 kg lies where it rubs, that is 0.15 MJ. ESTIMATE, not a figure of the maker.
-- The wheel of a car locks after about 0.03 MJ (measured in the game); the heavily loaded, driven wheel of a big truck goes on and grinds the net up.
local WEAR = 150000                   -- J
-- A caught wheel that is locked and dragged rubs the webbing under the tire along the road, harder the more weight is on the wheel.
-- RUB is the share of that friction work which the webbing takes instead of the rubber, TUNED.
local RUB, ROAD = 0.1, 0.8
local FULL_CONTACTS = 8               -- confirmed contact points for full strength, TUNED

local marks = {}                      -- owner -> {wheel data, tag}
local jams = {}                       -- owner -> jam
local presses = {}                    -- pull of the straps on the bodywork, collected until the next frame
local bodyNodes

local function findWheel(name)
  for i, wd in pairs(wheels.wheels) do
    if wd.name == name then return wd, i end
  end
end

local function setTags(wd, tag)
  for _, cid in pairs(wd.treadNodes or {}) do
    obj:setNodeTag(type(cid) == "table" and cid.cid or cid, tag)
  end
end

local function untag(owner)
  if marks[owner] then
    setTags(marks[owner].wheel, "")
    marks[owner] = nil
  end
end

local function tag(owner, name, text)
  untag(owner)
  for _, m in pairs(marks) do if m.wheel.name == name then return end end   -- another net already works on this wheel
  for _, j in pairs(jams) do if j.wheel.name == name then return end end
  local wd = findWheel(name)
  if not wd or not wd.treadNodes or not next(wd.treadNodes) then
    log("W", "usGrapplerJam_tib688", "no tread nodes on wheel " .. tostring(name))
    return
  end
  marks[owner] = {wheel = wd, tag = text}
  setTags(wd, text)
end

-- shaft devices rewrite wheel.frictionTorque from their own friction every physics step,
-- so the drag goes into the device; a wheel without one takes it directly
local function setDrag(j, torque)
  local t, k = j.device or j.wheel, j.device and "friction" or "frictionTorque"
  t[k] = (t[k] or 0) + torque - j.torque     -- only our own share changes
  j.torque = torque
end

-- copy: the unit belongs to another player. Their PC decides when the net is worn out, or the two would let go at different times.
local function jam(owner, name, contacts, copy)
  local j = jams[owner]
  if not j then
    -- late message of a net that is already gone or left behind
    if contacts == 0 or jams["left" .. tostring(owner) .. name] then return end
    local wd = findWheel(name)
    if not wd then return end
    local device
    for _, d in pairs(powertrain.getDevices()) do
      if d.wheel == wd and d.friction then device = d end
    end
    j = {wheel = wd, device = device, torque = 0, turned = 0, name = name}
    jams[owner] = j
    log("I", "usGrapplerJam_tib688", "net in wheel " .. name)
    if playerInfo.firstPlayerSeated then guihooks.message("A police tire net caught your rear wheel", 6, "usGrapplerJam_tib688") end
  end
  j.contacts, j.copy = contacts, copy
  j.most = math.max(j.most or 0, contacts)
end

local function release(owner)
  untag(owner)
  if jams[owner] then
    setDrag(jams[owner], 0)
    jams[owner] = nil
  end
end

-- the police vehicle is gone but its net stays wound round the wheel
local function abandon(owner)
  untag(owner)
  if jams[owner] then
    jams[owner].copy = nil
    jams[owner].contacts = jams[owner].most   -- the couplers went with the police vehicle, the webbing did not
    jams["left" .. tostring(owner) .. jams[owner].name] = jams[owner]
    jams[owner] = nil
  end
end

-- A strap bends round the bodywork at (x, y, z) in design coordinates and presses on it with the force (fx, fy, fz).
-- The four nearest body nodes share it.
local function press(x, y, z, fx, fy, fz) presses[#presses + 1] = {vec3(x, y, z), vec3(fx, fy, fz)} end

local function applyPresses(dt)
  if not bodyNodes then
    local wheel = {}
    for _, wd in pairs(wheels.wheels) do
      for _, key in ipairs({"treadNodes", "nodes", "hubNodes", "hubSideNodes"}) do
        for _, n in pairs(type(wd[key]) == "table" and wd[key] or {}) do wheel[type(n) == "table" and n.cid or n] = true end
      end
    end
    bodyNodes = {}
    for _, n in pairs(v.data.nodes) do
      if n.cid and n.collision ~= false and not wheel[n.cid] then bodyNodes[#bodyNodes + 1] = {cid = n.cid, pos = vec3(n.pos)} end
    end
  end
  for _, p in ipairs(presses) do
    local best = {}
    for _, n in ipairs(bodyNodes) do
      local d = n.pos:squaredDistance(p[1])
      if #best < 4 or d < best[4].d then
        local i = #best < 4 and #best + 1 or 4
        while i > 1 and best[i - 1].d > d do best[i] = best[i - 1] i = i - 1 end
        best[i] = {cid = n.cid, d = d}
      end
    end
    for _, b in ipairs(best) do obj:applyForceVectorTime(b.cid, p[2] / #best, dt) end
  end
  table.clear(presses)
end

local function updateGFX(dt)
  if presses[1] then applyPresses(dt) end
  for owner, j in pairs(jams) do
    j.turned = j.turned + math.abs(j.wheel.angularVelocity or 0) * dt
    local w = j.wheel
    local skid = math.max(0, obj:getVelocity():length() - math.abs(w.angularVelocity or 0) * w.radius)
    local load = (j.contacts or 0) > 0 and math.max(0, w.downForce or 0) or 0
    j.load = (j.load or load) + (load - (j.load or load)) * math.min(1, 3 * dt)
    j.work = (j.work or 0) + (j.torque * math.abs(w.angularVelocity or 0) + RUB * ROAD * load * skid) * dt
    local wrap = clamp(j.turned - SLACK, 0, FULL - SLACK)
    local k = (math.exp(GRIP * wrap) - 1) / (math.exp(GRIP * (FULL - SLACK)) - 1)
    local left = j.copy and 1 or clamp((WEAR - j.work) / (0.25 * WEAR), 0, 1)      -- the last quarter: strap after strap parts
    setDrag(j, left * k * MAX_TORQUE * clamp((j.contacts or 0) / FULL_CONTACTS, 0, 1))
    if left == 0 and not j.torn then
      j.torn = true
      log("I", "usGrapplerJam_tib688", "net ground up in wheel " .. j.name)
      if type(owner) == "number" then
        obj:queueObjectLuaCommand(owner, "local c = controller.getControllerSafe('usGrappler_tib688') if c and c.onNetTorn then c.onNetTorn() end")
      end
    end
  end
end

local function onReset()
  for _, j in pairs(jams) do setDrag(j, 0) end
  for owner in pairs(marks) do
    setTags(marks[owner].wheel, "")
    marks[owner] = nil
  end
  table.clear(jams)
  table.clear(presses)
end

local function getStatus()
  local o = {}
  for owner, j in pairs(jams) do o[tostring(owner)] = {wheel = j.name, torque = j.torque, turned = j.turned, contacts = j.contacts, work = j.work, load = j.load} end
  return o
end

M.tag = tag
M.untag = untag
M.jam = jam
M.release = release
M.press = press
M.abandon = abandon
M.updateGFX = updateGFX
M.onReset = onReset
M.onExtensionUnloaded = onReset
M.getStatus = getStatus
return M

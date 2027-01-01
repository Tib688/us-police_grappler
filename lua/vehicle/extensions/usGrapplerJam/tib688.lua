-- Runs in the caught vehicle: the net winds round the tire and locks that one wheel.
local M = {}

local JAM_START = 0.35 * 2 * math.pi  -- rad turned before the webbing tightens, TUNED
local JAM_FULL = 1.1 * 2 * math.pi    -- rad turned when the wheel is locked, TUNED
local JAM_TORQUE = 9000               -- Nm, TUNED
local jams = {}

-- Shaft devices rewrite wheel.frictionTorque from their own friction every physics step,
-- so the drag has to go into the device; free wheels take it directly.
local function findDevice(w)
  for _, d in pairs(powertrain.getDevices()) do
    if d.wheel == w and d.friction then return d end
  end
end

local function setTorque(j, torque)
  if j.device then j.device.friction = j.base + torque else j.wheel.frictionTorque = j.base + torque end
end

local function jam(ownerId, wheelIndex)
  local w = wheels.wheels[wheelIndex]
  if not w or jams[wheelIndex] then return end
  local d = findDevice(w)
  jams[wheelIndex] = {owner = ownerId, turned = 0, wheel = w, device = d, base = d and d.friction or w.frictionTorque or 0}
  log("I", "usGrapplerJam_tib688", "net in wheel " .. tostring(w.name))
end

local function release(ownerId, wheelIndex)
  local j = jams[wheelIndex]
  if not j or j.owner ~= ownerId then return end
  setTorque(j, 0)
  jams[wheelIndex] = nil
end

local function updateGFX(dt)
  for _, j in pairs(jams) do
    j.turned = j.turned + math.abs(j.wheel.angularVelocity or 0) * dt
    local k = clamp((j.turned - JAM_START) / (JAM_FULL - JAM_START), 0, 1)
    setTorque(j, k * k * JAM_TORQUE)
  end
end

local function onReset()
  for _, j in pairs(jams) do setTorque(j, 0) end
  table.clear(jams)
end

M.jam = jam
M.release = release
M.updateGFX = updateGFX
M.onReset = onReset
return M

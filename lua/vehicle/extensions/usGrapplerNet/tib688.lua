-- Link to BeamMP. Does nothing without it. See docs/MULTIPLAYER.md.
-- The unit of the player who drives the police vehicle is the only one that decides anything. It sends what it is doing,
-- not which key was pressed, and the copies of that vehicle on other PCs follow. BeamMP carries the message as a call of the
-- controller function "follow" and turns the vehicle number in "vehID" into the number the same vehicle has on the other PC.
local M = {}

local NAME = "usGrappler_tib688"
local HOLD, BUSY, IDLE = 0.25, 1, 5   -- s between repeats: for players who join later, for copies that were reset, for lost messages

local sync                            -- BeamMP's controllerSyncVE once "follow" is registered
local sent, timer = nil, 0

-- BeamMP calls this hook when its vehicle extensions are ready
local function register()
  local s = rawget(_G, "controllerSyncVE")
  if not s or not s.addControllerTypes or not s.sendControllerData then return end
  s.addControllerTypes({[NAME] = {follow = {
    storeState = true,
    receiveFunction = function(data)
      local own = s.OGcontrollerFunctionsTable[data.controllerName]
      if own and own.follow then own.follow(data.variables, data.vehID) end
    end
  }}})
  sync, sent, timer = s, nil, 0
end

local function updateGFX(dt)
  if not sync or v.mpVehicleType ~= "L" then return end
  timer = timer - dt
  local what, vehicle, key = controller.getControllerSafe(NAME).lead()
  if not what or (key == sent and timer > 0) then return end
  sent, timer = key, what.state == "STOWED" and IDLE or (what.state == "CAPTURED" or what.out ~= what.to) and HOLD or BUSY
  sync.sendControllerData({controllerName = NAME, functionName = "follow", variables = what, vehID = vehicle})
end

M.onBeamMPLoadControllerSyncFunctions = register
M.updateGFX = updateGFX
M.onReset = function() sent = nil end
return M

-- Asks at the top of the screen whether the police grappler should be fitted, when the player takes out a vehicle there is an
-- adapter for. Works with every configuration and livery: only the slot of the unit and the push bar change, all else stays.
-- A vehicle has an adapter when vehicles/<model>/usgrappler_tib688.json exists (written by tools/gen_jbeam.py).
local M = {}

local SHOW_TIME = 20          -- s the question stays on the screen
local SETTLE = 0.8            -- s after the vehicle appeared
local HUD = "usgrappler-equip-tib688"

local waiting = {}            -- vehicle id -> seconds since it appeared, not asked yet
local asked = {}              -- vehicle id -> true: answered or timed out, until another vehicle or configuration is chosen
local shown, left             -- vehicle the question on the screen is about, seconds left

local function adapterOf(veh)
  local a = jsonReadFile("/vehicles/" .. veh:getJBeamFilename() .. "/usgrappler_tib688.json")
  return type(a) == "table" and a.slot and a.part and a or nil
end

local function findSlot(node, id)
  for slot, child in pairs(node and node.children or {}) do
    if slot == id then return child end
    local found = findSlot(child, id)
    if found then return found end
  end
end

-- the unit's slot in the present configuration, or nothing if it is missing or already holds the unit
local function freeSlot(id, adapter)
  local config = core_vehicle_partmgmt.getConfigOfVehicle(id)
  local slot = config and findSlot(config.partsTree, adapter.slot)
  return slot and slot.chosenPartName ~= adapter.part and slot or nil
end

-- BeamMP: nil = the server has not confirmed this vehicle yet, false = another player's
local function isMine(id)
  local mp, core = rawget(_G, "MPVehicleGE"), rawget(_G, "MPCoreNetwork")
  if not mp or not (core and core.isMPSession and core.isMPSession()) then return true end
  if not mp.getServerVehicleID(id) then return nil end
  return mp.isOwn(id) and true or false
end

-- parts are bought in career mode, and missions bring their own vehicles
local function isFreeplay()
  if career_career and career_career.isActive() then return false end
  return not (gameplay_missions_missionManager and gameplay_missions_missionManager.getForegroundMissionId())
end

local SHOW_JS = [[(function(){
var old=document.getElementById('%s');if(old)old.remove();
var e=document.createElement('div');e.id='%s';
e.innerHTML=`<style>
#%s{position:fixed;top:2.2vh;left:50%%;transform:translateX(-50%%);z-index:2147483000;pointer-events:auto;display:flex;align-items:center;gap:1.6vh;padding:1.1vh 1.2vh 1.3vh 1.8vh;
 max-width:94vw;box-sizing:border-box;overflow:hidden;border-radius:.9vh;border:1px solid #3f8cff;background:#0b1f3f;color:#fff;font:600 1.75vh/1.25 "Overpass","Noto Sans",sans-serif;box-shadow:0 .5vh 1.8vh rgba(0,0,0,.4)}
#%s button{font:inherit;color:#fff;border:1px solid #5b7db3;border-radius:.6vh;background:transparent;padding:.75vh 1.7vh;cursor:pointer;white-space:nowrap}
#%s button:hover{background:#1c3a6b}
#%s button.yes{background:#1f6fff;border-color:#1f6fff}
#%s button.yes:hover{background:#4a8bff}
#%s i{position:absolute;left:0;bottom:0;height:.35vh;width:100%%;background:#3f8cff;transform-origin:left;animation:ugeq %ds linear forwards}
@keyframes ugeq{to{transform:scaleX(0)}}
</style><span>Do you want to equip the police grappler?</span><button class="yes" tabindex="-1">Equip</button><button class="no" tabindex="-1">No thanks</button><i></i>`;
var tell=function(yes){e.remove();bngApi.engineLua('if usGrapplerEquip_tib688 then usGrapplerEquip_tib688.answer(%d,'+yes+') end')};
e.querySelector('.yes').onclick=function(){tell(true)};e.querySelector('.no').onclick=function(){tell(false)};
document.body.appendChild(e)})();]]

local function hide()
  if shown then be:queueJS("(function(){var e=document.getElementById('" .. HUD .. "');if(e)e.remove()})();") end
  shown, left = nil, nil
end

local function show(id)
  shown, left = id, SHOW_TIME
  be:queueJS(string.format(SHOW_JS, HUD, HUD, HUD, HUD, HUD, HUD, HUD, HUD, SHOW_TIME, id))
end

-- Fits the unit to the player's vehicle the way the parts menu does it. Livery, colours and all other parts stay.
local function equip(id)
  local veh = getObjectByID(id)
  local adapter = veh and adapterOf(veh)
  if not adapter or be:getPlayerVehicleID(0) ~= id or not freeSlot(id, adapter) then return false end
  local tree = deepcopy(core_vehicle_partmgmt.getConfigOfVehicle(id).partsTree)
  for _, name in ipairs(adapter.off or {}) do
    local slot = findSlot(tree, name)
    if slot then slot.chosenPartName, slot.children = "", nil end
  end
  local slot = findSlot(tree, adapter.slot)
  slot.chosenPartName, slot.children = adapter.part, nil
  core_vehicle_partmgmt.setPartsTreeConfig(tree, true)
  -- the other players get the changed vehicle at once, also with BeamMP's automatic sync switched off
  local mp = rawget(_G, "MPVehicleGE")
  if mp and mp.sendVehicleEdit and mp.getServerVehicleID(id) then mp.sendVehicleEdit(id) end
  return true
end

local function answer(id, yes)
  if id ~= shown then return end
  hide()
  asked[id] = true
  if yes and equip(id) then ui_message("Police grappler fitted", 4, "usGrappler_tib688") end
end

local function onVehicleSpawned(id)
  if not asked[id] then waiting[id] = 0 end
end

-- another vehicle or configuration was chosen for the same player: a new question
local function onVehicleReplaced(id)
  if shown == id then hide() end
  asked[id], waiting[id] = nil, 0
end

local function onVehicleDestroyed(id)
  if shown == id then hide() end
  asked[id], waiting[id] = nil, nil
end

local function onUpdate(dtReal)
  local id = be:getPlayerVehicleID(0)
  if shown then
    left = left - dtReal
    if left <= 0 then asked[shown] = true end
    if left <= 0 or id ~= shown then
      if not asked[shown] then waiting[shown] = SETTLE end   -- the player changed to another vehicle: ask when they come back
      hide()
    end
    return
  end
  if not waiting[id] then return end
  waiting[id] = waiting[id] + dtReal
  if waiting[id] < SETTLE then return end
  local mine = isMine(id)
  if mine == nil then return end
  waiting[id] = nil
  local veh = mine and isFreeplay() and getObjectByID(id)
  local adapter = veh and adapterOf(veh)
  if adapter and freeSlot(id, adapter) then show(id) end
end

local function onClientEndMission()
  hide()
  table.clear(waiting)
  table.clear(asked)
end

M.onUpdate = onUpdate
M.onVehicleSpawned = onVehicleSpawned
M.onVehicleReplaced = onVehicleReplaced
M.onVehicleDestroyed = onVehicleDestroyed
M.onClientEndMission = onClientEndMission
M.onExtensionUnloaded = hide
M.answer = answer
M.getState = function() return {shown = shown, left = left} end
return M

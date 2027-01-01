-- Development test rig, not shipped in the mod: two-car pursuit with logging.
local M = {showSeg = false}  -- M.seg= rest ratio/stress of each tether segment
local run

local function latHeading(veh, lane)
  local p, f = veh:getPosition(), veh:getDirectionVector()
  return (vec3(p) - run.origin):dot(run.right) - lane, vec3(f):dot(run.right)
end

local function drive(veh, lane, throttle, brake)
  local e, h = latHeading(veh, lane)
  local steer = clamp(-(0.06 * e + 1.2 * h), -0.4, 0.4)
  veh:queueLuaCommand(string.format("input.event('steering',%f,2) input.event('throttle',%f,2) input.event('brake',%f,2) input.event('parkingbrake',0,2)", steer, throttle, brake))
end

-- o = {police, target, speed, closing, gap, offset, policeBrake, targetThrottle, time, swerve}   swerve: metres the caught car pulls aside
function M.start(o)
  M.st = nil   -- otherwise the last run's status ends the new chase at once
  local a, b = getObjectByID(o.police), getObjectByID(o.target)
  run = tableMerge({t = 0, log = {}, phase = "approach"}, o)
  local f = vec3(a:getDirectionVector()) f.z = 0 f:normalize()
  run.fwd, run.right, run.origin = f, f:cross(vec3(0, 0, 1)), vec3(a:getPosition())
  for _, x in ipairs({{a, o.speed + o.closing}, {b, o.speed}}) do
    local vel = f * x[2]
    x[1]:applyClusterVelocityScaleAdd(x[1]:getRefNodeId(), 0, vel.x, vel.y, vel.z)
    x[1]:queueLuaCommand("if controller.mainController.setGearboxMode then controller.mainController.setGearboxMode('arcade') end")
  end
  a:queueLuaCommand("local g=controller.getControllerSafe('usGrappler_tib688') if g.getStatus().state=='STOWED' then g.toggleArmed() end g.deploy()")
end

function M.onUpdate(dtReal, dtSim)
  if M.follow then M.follow() end
  if not run or dtSim <= 0 then return end
  local a, b = getObjectByID(run.police), getObjectByID(run.target)
  if not a or not b then run = nil return end
  run.t = run.t + dtSim
  local va, vb = vec3(a:getVelocity()):dot(run.fwd), vec3(b:getVelocity()):dot(run.fwd)
  a:queueLuaCommand("local s=controller.getControllerSafe('usGrappler_tib688').getStatus() obj:queueGameEngineLua('usGrapplerDev_tib688.st='..string.format('%q',jsonEncode(s)))")
  a:queueLuaCommand("local o={} for i=1,28,2 do local b=beamstate.tagBeamMap.usgrappler_tether[i] o[#o+1]=string.format('%.1f/%.0f',obj:getBeamRestLength(b)/obj:getBeamRefLength(b),obj:getBeamStress(b)/100) end obj:queueGameEngineLua('usGrapplerDev_tib688.seg='..string.format('%q',table.concat(o,' ')))")
  b:queueLuaCommand("local s={} for i,w in pairs(wheels.wheels) do s[#s+1]=string.format('%s %.1f/%.0f',w.name,w.angularVelocity*w.wheelDir,w.frictionTorque) end obj:queueGameEngineLua('usGrapplerDev_tib688.wh='..string.format('%q',table.concat(s,' ')))")
  local st = M.st and jsonDecode(M.st) or {}
  if not run.caughtGap and (st.state == "CAPTURED" or st.state == "CAPTURE_PENDING") then run.caughtGap = (vec3(b:getPosition()) - vec3(a:getPosition())):dot(run.fwd) end   -- first contact
  if st.state == "CAPTURED" and run.phase == "approach" then run.phase = "hold" run.caughtAt = run.t run.offset = run.offset + (run.swerve or 0) run.v0 = va run.pos0 = vec3(a:getPosition()) end
  if run.phase == "approach" then
    drive(a, 0, clamp((run.speed + run.closing - va) * 0.3, 0, 1), 0)
    drive(b, run.offset, clamp((run.speed - vb) * 0.3, 0, 1), 0)
  else
    local held = run.t - run.caughtAt
    drive(a, 0, 0, held > 0.6 and run.policeBrake or 0)
    drive(b, run.offset, run.targetThrottle, 0)
    if va < 0.3 and vb < 0.5 and not run.stop then run.stop = run.t run.dist = (vec3(a:getPosition()) - run.pos0):length() end
  end
  run.log[#run.log + 1] = {t = run.t, va = va, vb = vb, gap = (vec3(b:getPosition()) - vec3(a:getPosition())):dot(run.fwd), st = st, wh = M.wh, seg = M.seg, dt = dtSim}
  if run.t > run.time or (run.stop and run.t > run.stop + 1.5) then M.result = run run = nil end
end

function M.report(step)
  local r = M.result or run
  if not r then return "none" end
  local o = {string.format("phase=%s caughtAt=%s v0=%s stop=%s dist=%s caughtGap=%s", r.phase, tostring(r.caughtAt), tostring(r.v0), tostring(r.stop), tostring(r.dist), tostring(r.caughtGap))}
  local nextT = 0
  for _, l in ipairs(r.log) do
    if l.t >= nextT then
      nextT = l.t + (step or 0.5)
      o[#o + 1] = string.format("t%.2f va%.1f vb%.1f gap%.1f %s %s att%s/%s out%.2f F%.0f pk%.0f %s | %s", l.t, l.va, l.vb, l.gap, tostring(l.st.state), tostring(l.st.wheel), tostring(l.st.attached), tostring(l.st.rungs), l.st.payout or 0, l.st.tension or 0, l.st.peak or 0, tostring(l.st.integrity), tostring(l.wh) .. (M.showSeg and (' || ' .. tostring(l.seg)) or ''))
    end
  end
  return table.concat(o, "\n")
end
function M.running() return run ~= nil end
return M

-- Contact between the straps and bodywork, in the police vehicle. See lua/ge/extensions/usGrapplerHull for the reason.
-- A point of a strap that gets inside the shape of a vehicle is pushed out to the nearest outside face by a damped
-- spring; the other vehicle gets the opposite force. The shape is the undamaged one: a torn-off bumper still holds a strap.
local M = {}

local min, max, abs, floor = math.min, math.max, math.abs, math.floor

local STIFF = 120000          -- N/m per point, TUNED
local DAMP = 35               -- Ns/m per point, TUNED
local DEEPEST = 0.30          -- m, a point further in is not pushed: it lies inside the wheel house or under the floor
local PUSH_LIMIT = 0.075      -- m, the force does not grow beyond this depth
local OUT_SPEED = 2.5         -- m/s, a point leaving faster than this is not pushed any more
local NEAR = {target = 0.15, own = 0.05}   -- m round the body in which a point is checked in every physics step
local WHEEL_ROOM = 0.10       -- m round the tire that stay free, for the net wound on it
local WHEEL_INSIDE = 0.30     -- m inboard of the tire that stay free

local points = {}             -- {a, b, f}: point at a + (b - a) * f between two strap nodes
local bodies = {}             -- "target" / "own" -> {hull, O, X, Y, Z, V}
local base                    -- node the positions are measured from
local active = {}
local bay                       -- {lo, hi}: box of the net bay in design coordinates. Straps packed in it are not pushed by the other vehicle
local stats = {}              -- key -> {frames, points more than 3 cm inside, deepest}, for the tests

local function setPoints(list, baseNode, lo, hi) points, base, bay = list, baseNode, {lo, hi} end

local function inBay(own, d)
  if not own or not own.O then return false end
  d = d - own.O
  local x, y, z = d:dot(own.X), d:dot(own.Y), d:dot(own.Z)
  return x > bay[1].x and x < bay[2].x and y > bay[1].y and y < bay[2].y and z > bay[1].z and z < bay[2].z
end

local function setBody(key, hull, owner)
  bodies[key] = hull and {hull = hull, owner = owner, sum = {0, 0, 0}, at = {0, 0, 0}, load = 0, time = 0} or nil
end

-- pose of the other vehicle, measured from our base node in world directions, with its speed relative to that node
local function setPose(key, owner, o, x, y, z, v)
  local b = bodies[key]
  if not b or b.owner ~= owner then return end
  b.O, b.X, b.Y, b.Z, b.V = vec3(o), vec3(x), vec3(y), vec3(z), vec3(v)
end

-- value of a grid at (a, b) in metres, between the cell centres
local function look(g, none, cell, a, b)
  local u, w = (a - g.a) / cell - 0.5, (b - g.b) / cell - 0.5
  local i, j = floor(u), floor(w)
  if i < -1 or j < -1 or i >= g.na or j >= g.nb then return end
  local fu, fw, s, t = u - i, w - j, 0, 0
  for di = 0, 1 do
    for dj = 0, 1 do
      local p, q = i + di, j + dj
      if p >= 0 and q >= 0 and p < g.na and q < g.nb then
        local x = g[p * g.nb + q + 1]
        if x ~= none then
          local k = (di == 0 and 1 - fu or fu) * (dj == 0 and 1 - fw or fw)
          s, t = s + x * k, t + k
        end
      end
    end
  end
  if t > 0.25 then return s / t * 0.001 end
end

-- depth below the nearest face and the axis that leads out: 1 = x, 2 = y, 3 = z, with its sign
local function depth(h, x, y, z, margin)
  for i = 1, #h.wheels do
    local w = h.wheels[i]
    local side = w.x > 0 and 1 or -1
    if (x - w.x) * side > -w.w - WHEEL_INSIDE and (y - w.y) ^ 2 + (z - w.z) ^ 2 < (w.r + WHEEL_ROOM) ^ 2 then return end
  end
  local left = look(h.left, h.none, h.cell, y, z)
  if not left or x > left + margin then return end
  local right = look(h.right, h.none, h.cell, y, z)
  if not right or x < right - margin then return end
  local back = look(h.back, h.none, h.cell, x, z)
  local s = h.rear and 1 or -1
  if not back or (back - y) * s < -margin then return end
  local down = look(h.down, h.none, h.cell, x, y)
  if not down or z < down - margin then return end
  local d, axis, sign = left - x, 1, 1
  if x - right < d then d, axis, sign = x - right, 1, -1 end
  if (back - y) * s < d then d, axis, sign = (back - y) * s, 2, s end
  if z - down < d then d, axis, sign = z - down, 3, -1 end
  return d, axis, sign
end

local function ownPose(b)
  local r, n = v.data.refNodes[0], v.data.nodes
  local function basis(get)
    local o = get(r.ref)
    local y = (get(r.back) - o):normalized()
    local z = get(r.up) - o
    z = (z - y * z:dot(y)):normalized()
    return o, y:cross(z), y, z
  end
  b.rest = b.rest or {basis(function(k) return vec3(n[k].pos) end)}
  local o0, a0, b0, c0 = unpack(b.rest)
  local o, p, q, s = basis(function(k) return vec3(obj:getNodePosition(k)) end)
  local function turn(x, y, z) return p * (a0.x * x + a0.y * y + a0.z * z) + q * (b0.x * x + b0.y * y + b0.z * z) + s * (c0.x * x + c0.y * y + c0.z * z) end
  b.X, b.Y, b.Z = turn(1, 0, 0), turn(0, 1, 0), turn(0, 0, 1)
  b.O = o - b.X * o0.x - b.Y * o0.y - b.Z * o0.z - vec3(obj:getNodePosition(base))
  b.V = vec3(0, 0, 0)
end

-- once per frame: which points are near a body, and the reaction on the other vehicle
local function scan(dt, attached)
  table.clear(active)
  if not base then return end
  local o = vec3(obj:getNodePosition(base))
  local own = bodies.own
  if own then ownPose(own) end
  for key, b in pairs(bodies) do
    if b.O then
      local s, inside = stats[key] or {frames = 0, inside = 0, deepest = 0, far = 0}, 0
      stats[key] = s
      for i = 1, #points do
        local p = points[i]
        if not (attached[p.a] and attached[p.b]) then
          local q = vec3(obj:getNodePosition(p.a)) * (1 - p.f) + vec3(obj:getNodePosition(p.b)) * p.f - o
          local d = q - b.O
          local deep = not (key == "target" and inBay(own, q)) and depth(b.hull, d:dot(b.X), d:dot(b.Y), d:dot(b.Z), NEAR[key])
          if deep and deep < DEEPEST then
            if not M.off then active[#active + 1] = {p = p, b = b} end
            if deep > 0.03 then
              inside = inside + 1
              s.deepest = max(s.deepest, deep)
            end
          elseif deep then s.far = s.far + 1 end
        end
      end
      s.frames, s.inside = s.frames + 1, s.inside + inside
      if b.load > 0 and key ~= "own" and b.time > 0 then
        local k = 1 / b.load
        obj:queueObjectLuaCommand(b.owner, string.format("if extensions.usGrapplerJam_tib688 then extensions.usGrapplerJam_tib688.press(%.3f,%.3f,%.3f,%.1f,%.1f,%.1f) end",
          b.at[1] * k, b.at[2] * k, b.at[3] * k, -b.sum[1] / b.time, -b.sum[2] / b.time, -b.sum[3] / b.time))
      end
    end
    b.load, b.time = 0, 0
    for i = 1, 3 do b.sum[i], b.at[i] = 0, 0 end
  end
end

-- physics step
local function update(dt)
  if not next(bodies) then return end
  for _, b in pairs(bodies) do
    if b.O then
      b.O = b.O + b.V * dt
      b.time = b.time + dt
    end
  end
  if #active == 0 then return end
  local o = vec3(obj:getNodePosition(base))
  local vo = vec3(obj:getNodeVelocityVector(base))
  for i = 1, #active do
    local p, b = active[i].p, active[i].b
    local d = vec3(obj:getNodePosition(p.a)) * (1 - p.f) + vec3(obj:getNodePosition(p.b)) * p.f - o - b.O
    local x, y, z = d:dot(b.X), d:dot(b.Y), d:dot(b.Z)
    local deep, axis, sign = depth(b.hull, x, y, z, 0)
    if deep and deep < DEEPEST then
      local n = (axis == 1 and b.X or axis == 2 and b.Y or b.Z) * sign
      local speed = (vec3(obj:getNodeVelocityVector(p.a)) * (1 - p.f) + vec3(obj:getNodeVelocityVector(p.b)) * p.f - vo - b.V):dot(n)
      if speed < OUT_SPEED then
        local f = max(0, STIFF * min(deep, PUSH_LIMIT) - DAMP * speed)
        if p.f < 1 then obj:applyForceVector(p.a, n * (f * (1 - p.f))) end
        if p.f > 0 then obj:applyForceVector(p.b, n * (f * p.f)) end
        b.load = b.load + f * dt
        b.sum[1], b.sum[2], b.sum[3] = b.sum[1] + n.x * f * dt, b.sum[2] + n.y * f * dt, b.sum[3] + n.z * f * dt
        b.at[1], b.at[2], b.at[3] = b.at[1] + x * f * dt, b.at[2] + y * f * dt, b.at[3] + z * f * dt
      end
    end
  end
end

local function clear()
  bodies.target = nil
  table.clear(active)
  table.clear(stats)
end

M.setPoints = setPoints
M.setBody = setBody
M.setPose = setPose
M.scan = scan
M.update = update
M.clear = clear
-- depth of a node of this vehicle in its own shape, for the tests
M.probe = function(cid)
  local b = bodies.own
  if not b or not b.O then return end
  local d = vec3(obj:getNodePosition(cid)) - vec3(obj:getNodePosition(base)) - b.O
  return depth(b.hull, d:dot(b.X), d:dot(b.Y), d:dot(b.Z), 0.5)
end
M.status = function()
  local o = {active = #active, stats = stats}
  for k, b in pairs(bodies) do o[k] = {pose = b.O ~= nil, force = b.time > 0 and b.load / b.time or 0} end
  return o
end
return M

-- Shape of a vehicle's bodywork for the strap contact (lua/vehicle/extensions/usGrapplerContact).
-- The engine tests nodes against triangles only, so a tight strap can saw through the edge of a panel between two of
-- its nodes. The contact therefore needs to know where the body is. It gets that from the vehicle's own collision
-- triangles, undamaged: how far they reach to both sides, to the rear, to the front and down, on a 5 cm grid.
local M = {}

local CELL = 0.05
local STEP = 0.035            -- m between sample points on a triangle
local REACH = 0.45            -- m of bodywork kept beyond the axle
local NONE = -9999            -- mm, no bodywork in this cell

local hulls = {}              -- vehicle id -> {rear = text, front = text}

local function wheelNodes(vd)
  local set = {}
  for _, w in pairs(vd.wheels or {}) do
    for _, key in ipairs({"treadNodes", "nodes", "hubNodes", "hubSideNodes"}) do
      for _, n in pairs(type(w[key]) == "table" and w[key] or {}) do set[type(n) == "table" and n.cid or n] = true end
    end
  end
  return set
end

local function axles(vd)
  local list, lo, hi = {}, math.huge, -math.huge
  for _, w in pairs(vd.wheels or {}) do
    local a, b = w.node1 and vd.nodes[w.node1], w.node2 and vd.nodes[w.node2]
    if a and b and type(w.radius) == "number" then
      local c = (vec3(a.pos) + vec3(b.pos)) * 0.5
      lo, hi = math.min(lo, c.y), math.max(hi, c.y)
      list[#list + 1] = {x = c.x, y = c.y, z = c.z, r = w.radius, w = (w.tireWidth or 0.2) * 0.5}
    end
  end
  return list, lo, hi
end

-- a grid over two axes, each cell holds the outermost value of the third
local function grid(a0, a1, b0, b1, sign)
  local g = {a = a0, b = b0, na = math.floor((a1 - a0) / CELL) + 1, nb = math.floor((b1 - b0) / CELL) + 1, sign = sign}
  for i = 1, g.na * g.nb do g[i] = NONE end
  return g
end

local function put(g, a, b, value)
  local i, j = math.floor((a - g.a) / CELL), math.floor((b - g.b) / CELL)
  if i < 0 or j < 0 or i >= g.na or j >= g.nb then return end
  local k = i * g.nb + j + 1
  local mm = math.floor(value * 1000 + 0.5)
  if g[k] == NONE or mm * g.sign > g[k] * g.sign then g[k] = mm end
end

-- gaps of one or two cells between panels count as closed
local function close(g)
  for _ = 1, 2 do
    local add = {}
    for i = 1, g.na - 2 do
      for j = 1, g.nb - 2 do
        local k = i * g.nb + j + 1
        if g[k] == NONE then
          for _, d in ipairs({1, g.nb}) do
            if g[k - d] ~= NONE and g[k + d] ~= NONE then add[k] = math.floor((g[k - d] + g[k + d]) * 0.5) end
          end
        end
      end
    end
    for k, x in pairs(add) do g[k] = x end
  end
end

local function build(vd, rear)
  local list, lo, hi = axles(vd)
  if #list == 0 then return end
  local skip = wheelNodes(vd)
  local tri, x0, x1, y0, y1, z0, z1 = {}, math.huge, -math.huge, math.huge, -math.huge, math.huge, -math.huge
  for _, t in pairs(vd.triangles or {}) do
    local a, b, c = vd.nodes[t.id1], vd.nodes[t.id2], vd.nodes[t.id3]
    if a and b and c and not (skip[t.id1] or skip[t.id2] or skip[t.id3]) and t.triangleType ~= 2 and t.triangleType ~= "NONCOLLIDABLE"
      and not (tostring(a.name):find("^ug") or tostring(b.name):find("^ug") or tostring(c.name):find("^ug")) then
      local p, q, r = a.pos, b.pos, c.pos
      -- the front of a vehicle is at -y
      if rear and math.max(p.y, q.y, r.y) > hi - REACH or not rear and math.min(p.y, q.y, r.y) < lo + REACH then
        tri[#tri + 1] = {p, q, r}
        for _, n in ipairs({p, q, r}) do
          x0, x1, y0, y1, z0, z1 = math.min(x0, n.x), math.max(x1, n.x), math.min(y0, n.y), math.max(y1, n.y), math.min(z0, n.z), math.max(z1, n.z)
        end
      end
    end
  end
  if #tri == 0 then return end
  if rear then y0 = math.max(y0, hi - REACH) else y1 = math.min(y1, lo + REACH) end
  z1 = math.min(z1, z0 + 1.6)
  local left, right, back, down = grid(y0, y1, z0, z1, 1), grid(y0, y1, z0, z1, -1), grid(x0, x1, z0, z1, rear and 1 or -1), grid(x0, x1, y0, y1, -1)
  for _, t in ipairs(tri) do
    local p, q, r = t[1], t[2], t[3]
    local n = math.ceil(math.max(vec3(p):distance(vec3(q)), vec3(q):distance(vec3(r)), vec3(r):distance(vec3(p))) / STEP)
    for i = 0, n do
      for j = 0, n - i do
        local u, w = i / n, j / n
        local s = 1 - u - w
        local x, y, z = p.x * s + q.x * u + r.x * w, p.y * s + q.y * u + r.y * w, p.z * s + q.z * u + r.z * w
        if y >= y0 and y <= y1 and z <= z1 then
          put(left, y, z, x) put(right, y, z, x) put(back, x, z, y) put(down, x, y, z)
        end
      end
    end
  end
  local out = {cell = CELL, none = NONE, rear = rear, wheels = {}}
  for name, g in pairs({left = left, right = right, back = back, down = down}) do
    close(g)
    out[name] = g
  end
  for _, w in ipairs(list) do
    if w.y > y0 - w.r and w.y < y1 + w.r then out.wheels[#out.wheels + 1] = w end
  end
  return serialize(out)
end

-- text of the hull table, built once per vehicle. Front half for the police vehicle itself, rear half for the others.
local function get(id, rear)
  local key = rear and "rear" or "front"
  hulls[id] = hulls[id] or {}
  if hulls[id][key] == nil then
    local data = core_vehicle_manager.getVehicleData(id)
    hulls[id][key] = data and data.vdata and build(data.vdata, rear) or false
  end
  return hulls[id][key]
end

-- Directions of the design axes x, y, z in the world, and the reference node, from the four reference nodes.
local function pose(id)
  local veh, data = getObjectByID(id), core_vehicle_manager.getVehicleData(id)
  local ref = data and data.vdata and data.vdata.refNodes and data.vdata.refNodes[0]
  if not veh or not ref then return end
  local nodes = data.vdata.nodes
  local function basis(get)
    local o = get(ref.ref)
    local y = (get(ref.back) - o):normalized()
    local z = get(ref.up) - o
    z = (z - y * z:dot(y)):normalized()
    return o, y:cross(z), y, z
  end
  local o0, a0, b0, c0 = basis(function(n) return vec3(nodes[n].pos) end)
  local o, a, b, c = basis(function(n) return vec3(veh:getNodeAbsPositionXYZ(n)) end)
  local function turn(x, y, z) return a * (a0.x * x + a0.y * y + a0.z * z) + b * (b0.x * x + b0.y * y + b0.z * z) + c * (c0.x * x + c0.y * y + c0.z * z) end
  local X, Y, Z = turn(1, 0, 0), turn(0, 1, 0), turn(0, 0, 1)
  return o - X * o0.x - Y * o0.y - Z * o0.z, X, Y, Z
end

local function forget(id) hulls[id] = nil end

M.get = get
M.pose = pose
M.onVehicleSpawned = forget
M.onVehicleDestroyed = forget
M.onClientEndMission = function() table.clear(hulls) end
return M

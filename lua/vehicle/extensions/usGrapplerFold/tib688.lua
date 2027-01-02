-- The net on its way between the tray and the arm tips, in the police vehicle.
-- Each rung is guided along one path: with the whole net towards the tray, then folded into its place there. The same path is used
-- both ways, so no strap hangs on the road while an officer lifts the arms and folds the net back. The guides are springs
-- between the strap nodes and the arms: a tire or a bumper still moves the net, and at a capture the controller lets go of them.
-- The places come from the vehicle data (packX.., openX.. of a node), in the frame of the upright arms.
local M = {}

local min, max, abs = math.min, math.max, math.abs
local PITCH = 0.18                     -- m between two rungs
local ROOM = 0.20                      -- m of way in which a rung that reaches the tray is folded, TUNED
local SWAP = 0.3                       -- share of that way from which a rung is drawn as a folded layer instead of a crushed strap
local IN, OUT = 0.85, 3.2              -- m/s: folding the net back while the arms go up, and the net coming out as they drop, TUNED
local GAIN = 22                        -- m/s2: the net gathers speed, a jerk would be felt by the arms, TUNED
local STEP = 0.001                     -- s between two changes of the guides
local FOLDED, FOLDED_DAMP = 4000, 8    -- guides of the folded and of the moving net, TUNED
local SPREAD, SPREAD_DAMP = 1500, 5    -- of the spread net: loose enough for a tire to push it, TUNED
local TETHER_TIME = 0.9                -- s to put the last folds of the tether back

local SEAT, SEAT_DAMP = 4000, 8        -- of the guides to the back of the arms, TUNED

local seats = {}                       -- those guides: without them the others, nearly in one plane, could lead a strap to the wrong side of the front plate
local guides = {}                      -- {beam, row, pack, open (places of the node), anchor}
local FRONT, FIRM = 4, 3                -- the two front rungs reach far beyond the guides' anchors: their ends need firmer ones, or they swing down to the road
local held = {}                        -- guides of the strap ends, beam -> true
local rows = {}                        -- row -> its beams
local tether                           -- beams of the last folds of the tether: {beam, from, home}
local step, pace, count = 0, 0, 6
local turned = 0                       -- rad: how far the arms were turned at the last change
local yoke, pivot                      -- end of the folded tether and pivot of the arms, in the vehicle
local ends = {}                        -- rear corners of the net: {pack, open}

M.ALL, M.way, M.docked = 1, 1, 6       -- ALL: way from spread to packed. way: how far the net is from being spread. docked: rungs folded in the tray

local function set(way, angle)
  angle = angle or turned
  M.way = way
  local docked, blend, shift = 0, {}, {}
  for r = 0, count - 1 do
    local b = clamp((way - PITCH * r) / ROOM, 0, 1)
    if b > SWAP then docked = docked + 1 end
    blend[r], shift[r] = b * b * (3 - 2 * b), min(way, PITCH * r)
  end
  M.docked = docked
  turned = angle
  local corner = blend[0]
  local c, s = math.cos(angle), math.sin(angle)
  for i = 1, #guides do
    local g = guides[i]
    local b, p, o, a = blend[g.row], g.pack, g.open, g.anchor
    if g.along then                  -- rear loops: on the straight line from the end of the tether, which stays with the truck, to the corner of the net
      local y, z = yoke.y - pivot.y, yoke.z - pivot.z
      local k, e, f = g.along, ends[g.side], 1 - g.along
      local x = yoke.x * f + (e.open.x + (e.pack.x - e.open.x) * corner) * k - a.x
      local v = (pivot.y + y * c + z * s) * f + (e.open.y + (e.pack.y - e.open.y) * corner) * k - a.y
      local w = (pivot.z + z * c - y * s) * f + (e.open.z + (e.pack.z - e.open.z) * corner) * k - a.z
      obj:setBeamLength(g.beam, math.sqrt(x * x + v * v + w * w))
    else
    local x = o.x + (p.x - o.x) * b - a.x
    local y = o.y + (p.y - o.y) * b - a.y
    local z = o.z - shift[g.row]
    z = z + (p.z - z) * b - a.z
    obj:setBeamLength(g.beam, math.sqrt(x * x + y * y + z * z))
    end
  end
end

-- k: 0..1. Off while the net is spread, because it then moves out with the cylinder and these guides do not
local function seat(k)
  for i = 1, #seats do obj:setBeamSpringDamp(seats[i], k * SEAT, k > 0 and SEAT_DAMP or 0, -1, -1) end
end

-- The rear rung stays clipped to the arms as firmly as ever, the others get loose guides while the net is spread
local function hold(spread)
  seat(spread and 0 or 1)
  for r = 1, count - 1 do
    for _, b in ipairs(rows[r]) do       -- the ends stay strapped to the arms, only the middle is loose
      local loose, firm = spread and not held[b], spread and r >= FRONT and FIRM or 1
      obj:setBeamSpringDamp(b, loose and SPREAD or FOLDED * firm, loose and SPREAD_DAMP or FOLDED_DAMP * firm ^ 0.5, -1, -1)
    end
  end
end

-- physics step. out: the net goes, or is, out
local function update(dt, out, angle)
  local goal = out and 0 or M.ALL
  if M.way == goal then
    pace = 0
    if abs(angle - turned) > 0.01 then set(M.way, angle) end
    return
  end
  step = step + dt
  if step < STEP then return end
  if M.way >= M.ALL then hold(false) end
  pace = out and min(OUT, pace + GAIN * step) or max(-IN, min(0, pace) - GAIN * 0.2 * step)
  set(clamp(M.way - pace * step, 0, M.ALL), angle)
  step = 0
  if M.way == 0 then hold(true) end
end

-- the last folds of the tether, pulled out by the cylinder, go back into the pack
local function pullTether(list, spring, damp)
  tether = {t = 0}
  for _, beams in ipairs(list) do
    for _, b in ipairs(beams) do
      tether[#tether + 1] = {beam = b, from = obj:getBeamLength(b), home = obj:getBeamRefLength(b)}
      obj:setBeamLength(b, obj:getBeamLength(b))
      obj:setBeamSpringDamp(b, spring, damp, -1, -1)
    end
  end
end

local function updateTether(dt, raising)
  if not tether then return end
  tether.t = raising and min(1, tether.t + dt / TETHER_TIME) or 1
  for _, k in ipairs(tether) do obj:setBeamLength(k.beam, k.from + (k.home - k.from) * tether.t) end
  if tether.t >= 1 then tether = nil end
end

local function places(n) return {pack = vec3(n.packX, n.packY, n.packZ), open = vec3(n.openX, n.openY, n.openZ)} end

-- names: nodes of the yoke (end of the tether), of the pivot, and side -> {corner node, nodes of its rear loop from the yoke on}
local function setup(beams, n, names)
  count = n
  M.ALL = PITCH * (n - 1) + ROOM
  local byName = {}
  for _, node in pairs(v.data.nodes) do if node.name then byName[node.name] = node end end
  yoke = (vec3(byName[names.yoke[1]].pos) + vec3(byName[names.yoke[2]].pos)) * 0.5
  pivot = vec3(byName[names.pivot].pos)
  local loop = {}
  for side, l in ipairs(names.loops) do
    ends[side] = places(byName[l[1]])
    for i = 2, #l do loop[l[i]] = {side, (i - 1) / #l} end
  end
  table.clear(guides)
  table.clear(seats)
  table.clear(held)
  for r = 0, n - 1 do
    rows[r] = beams["usgrappler_tie" .. r]
    for _, cid in ipairs(beams["usgrappler_seat" .. r]) do seats[#seats + 1] = cid end
    for _, list in ipairs({rows[r], beams["usgrappler_seat" .. r]}) do for _, cid in ipairs(list) do
      local b = v.data.beams[cid]
      local p, a = v.data.nodes[b.id1], v.data.nodes[b.id2]
      if not p.packX then p, a = a, p end
      local g, l = places(p), loop[p.name]
      g.beam, g.row, g.anchor = cid, r, vec3(a.pos)
      if p.name:find("^ugn%d_0$") or p.name:find("^ugn%d_12$") then held[cid] = true end
      if l then g.side, g.along = l[1], l[2] end
      guides[#guides + 1] = g
    end end
  end
  tether, step, pace, turned = nil, 0, 0, 0
end

M.setup = setup
M.set = set
M.hold = hold
M.seat = seat
M.update = update
M.pullTether = pullTether
M.updateTether = updateTether
return M

-- The net on its way between the tray and the arm tips, in the police vehicle.
-- Each rung is guided along one path: with the whole net towards the tray, then folded into its place there. The same path is used
-- both ways, so no strap hangs on the road while an officer lifts the arms and folds the net back. The guides are springs
-- between the strap nodes and the arms: a tire or a bumper still moves the net, and at a capture the controller lets go of them.
-- The places come from the vehicle data (packX.., openX.. of a node), in the frame of the upright arms.
local M = {}

local min, max = math.min, math.max
local PITCH = 0.18                     -- m between two rungs
local ROOM = 0.20                      -- m of way in which a rung that reaches the tray is folded, TUNED
local IN, OUT = 0.85, 3.2              -- m/s: folding the net back while the arms go up, and the net coming out as they drop, TUNED
local GAIN = 22                        -- m/s2: the net gathers speed, a jerk would be felt by the arms, TUNED
local STEP = 0.001                     -- s between two changes of the guides
local FOLDED, FOLDED_DAMP = 4000, 8    -- guides of the folded and of the moving net, TUNED
local SPREAD, SPREAD_DAMP = 1500, 5    -- of the spread net: loose enough for a tire to push it, TUNED
local TETHER_TIME = 0.9                -- s to put the last folds of the tether back

local guides = {}                      -- {beam, row, pack, open (places of the node), anchor}
local rows = {}                        -- row -> its beams
local tether                           -- beams of the last folds of the tether: {beam, from, home}
local step, pace, count = 0, 0, 6

M.ALL, M.way, M.docked = 1, 1, 6       -- ALL: way from spread to packed. way: how far the net is from being spread. docked: rungs folded in the tray

local function set(way)
  M.way = way
  local docked, blend, shift = 0, {}, {}
  for r = 0, count - 1 do
    local b = clamp((way - PITCH * r) / ROOM, 0, 1)
    if b >= 1 then docked = docked + 1 end
    blend[r], shift[r] = b * b * (3 - 2 * b), min(way, PITCH * r)
  end
  M.docked = docked
  for i = 1, #guides do
    local g = guides[i]
    local b, p, o, a = blend[g.row], g.pack, g.open, g.anchor
    local x = o.x + (p.x - o.x) * b - a.x
    local y = o.y + (p.y - o.y) * b - a.y
    local z = o.z - shift[g.row]
    z = z + (p.z - z) * b - a.z
    obj:setBeamLength(g.beam, math.sqrt(x * x + y * y + z * z))
  end
end

-- The rear rung stays clipped to the arms as firmly as ever, the others get loose guides while the net is spread
local function hold(spread)
  for r = 1, count - 1 do
    for _, b in ipairs(rows[r]) do obj:setBeamSpringDamp(b, spread and SPREAD or FOLDED, spread and SPREAD_DAMP or FOLDED_DAMP, -1, -1) end
  end
end

-- physics step. out: the net goes, or is, out
local function update(dt, out)
  local goal = out and 0 or M.ALL
  if M.way == goal then pace = 0 return end
  step = step + dt
  if step < STEP then return end
  if M.way >= M.ALL then hold(false) end
  pace = out and min(OUT, pace + GAIN * step) or max(-IN, min(0, pace) - GAIN * 0.2 * step)
  set(clamp(M.way - pace * step, 0, M.ALL))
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

local function setup(beams, n)
  count = n
  M.ALL = PITCH * (n - 1) + ROOM
  table.clear(guides)
  for r = 0, n - 1 do
    rows[r] = beams["usgrappler_tie" .. r]
    for _, cid in ipairs(rows[r]) do
      local b = v.data.beams[cid]
      local p, a = v.data.nodes[b.id1], v.data.nodes[b.id2]
      if not p.packX then p, a = a, p end
      guides[#guides + 1] = {beam = cid, row = r, pack = vec3(p.packX, p.packY, p.packZ), open = vec3(p.openX, p.openY, p.openZ), anchor = vec3(a.pos)}
    end
  end
  tether, step, pace = nil, 0, 0
end

M.setup = setup
M.set = set
M.hold = hold
M.update = update
M.pullTether = pullTether
M.updateTether = updateTether
return M

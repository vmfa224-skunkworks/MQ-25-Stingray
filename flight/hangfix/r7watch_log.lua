-- VMFA-224 Skunkworks, coffeeware: see LICENSE
-- Copyright (C) 2026 VMFA-224 Skunkworks contributors
-- HANGTEST logger, R7 watch version (2026-12-23), read only; built from hangtest_log.lua. Lines go to dcs.log, tag HANGTEST.
-- Every second: BEAT, then one W line. Five times a second: an F line (same fields) while the aircraft is low in the air or fast on the ground / deck.
-- rx / rz / rs (deck missions): meters ahead of the ship's origin, meters to starboard, speed over the deck. ias = estimate from speed and height, no wind.
local MISSION, SHIP, LOW = '@MISSION@', '@SHIP@', @LOW@     -- LOW: height above ground or sea for the F lines (deck missions: the deck is about 20 m up)
local UNIT, REF, FAST, TIME_UP = 'MQ-25', { x = 10602.4, z = 13251.7 }, 20, 1500
local ARGS = { 0, 1, 2, 4, 6, 8, 9, 10, 11, 12, 15, 16, 17, 18, 21, 25, 85 }
local said, shut, landed, seen, finished, argsLogged = {}, false, false, false, false, false

local function log(s) env.info('HANGTEST ' .. s) end
local function guard(what, f, ...)         -- runs f; logs the first error of each kind
  local ok, r = pcall(f, ...)
  if ok then return r end
  if not said[what] then said[what] = true; pcall(log, string.format('ERROR in=%s t=%.2f %s', what, timer.getTime(), tostring(r))) end
end
local function len(v) return math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z) end
local function say(s) trigger.action.outText(s, 30) end

local function line(kind, u, t)
  local p, v, air = u:getPosition(), u:getVelocity(), u:inAir()
  local h, spd = p.p.y, len(v)
  local agl = h - land.getHeight({ x = p.p.x, y = p.p.z })
  local ias = spd * math.max(0, 1 - 2.25577e-5 * math.max(h, 0)) ^ 2.128
  local place
  local s = SHIP ~= '' and Unit.getByName(SHIP)
  if s and s:isExist() then
    local q, w = s:getPosition(), s:getVelocity()
    local dx, dz = p.p.x - q.p.x, p.p.z - q.p.z
    place = string.format('rx=%.1f rz=%.1f rs=%.1f', dx * q.x.x + dz * q.x.z, dx * q.z.x + dz * q.z.z, len({ x = v.x - w.x, y = 0, z = v.z - w.z }))
  else place = string.format('dist=%.0f', math.sqrt((p.p.x - REF.x) ^ 2 + (p.p.z - REF.z) ^ 2)) end
  local a, fold = {}, nil
  for i, n in ipairs(ARGS) do
    local ok, x = pcall(function() return u:getDrawArgumentValue(n) end)
    ok = ok and type(x) == 'number'
    a[i] = 'a' .. n .. '=' .. (ok and string.format('%.2f', x) or '-')
    if n == 8 and ok then fold = x end
    if not argsLogged then argsLogged = true; log(string.format('ARGS t=%.2f readable=%s', t, ok and 'yes' or 'no (' .. tostring(x) .. ')')) end
  end
  log(string.format('%s t=%.2f u=%s air=%d spd=%.1f ias=%.1f vy=%.2f agl=%.1f hdg=%.0f pit=%.1f bank=%.1f %s %s', kind, t, UNIT, air and 1 or 0, spd, ias, v.y, agl,
    math.deg(math.atan2(p.x.z, p.x.x)) % 360, math.deg(math.asin(math.max(-1, math.min(1, p.x.y)))), math.deg(math.atan2(-p.z.y, p.y.y)), place, table.concat(a, ' ')))
  return fold
end

local function finish(tag, t, text)
  finished = true
  log(string.format('%s t=%.2f landed=%s shut_down=%s', tag, t, tostring(landed), tostring(shut))); say(text)
end

local function beat(_, t)
  guard('beat', function() log(string.format('BEAT t=%.2f', timer.getTime())) end)
  guard('unit', function()
    local now, u = timer.getTime(), Unit.getByName(UNIT)
    if not u or not u:isExist() then return log(string.format('W t=%.2f u=%s exists=0', now, UNIT)) end
    local fold = line('W', u, now)
    if landed and fold and fold >= 0.95 and not seen then
      seen = true; log(string.format('SEEN t=%.2f landed and folded', now))
      if not finished then say('R7 watch: landed, wings folded. The rest is only taxiing and parking: you can quit now, or wait.') end
    end
  end)
  guard('finish', function()
    local now = timer.getTime()
    if finished then return end
    if shut then finish('DONE', now, 'R7 watch finished: the MQ-25 has shut down. You can quit.')
    elseif now >= TIME_UP then finish('TIMEUP', now, 'R7 watch: 25 minutes are over and the log is complete. You can quit.') end
  end)
  return t + 1.0
end

local function fast(_, t)
  guard('fast', function()
    local u = Unit.getByName(UNIT)
    if not u or not u:isExist() then return end
    local p = u:getPoint()
    local agl = p.y - land.getHeight({ x = p.x, y = p.z })
    if agl > LOW then return end
    if u:inAir() or len(u:getVelocity()) > FAST then line('F', u, timer.getTime()) end
  end)
  return t + 0.2
end

local WANT = {}
for _, n in ipairs({ 'TAKEOFF', 'RUNWAY_TAKEOFF', 'RUNWAY_TOUCH', 'LAND', 'ENGINE_STARTUP', 'ENGINE_SHUTDOWN', 'CRASH', 'DEAD', 'PILOT_DEAD', 'LANDING_QUALITY_MARK' }) do
  local id = world.event['S_EVENT_' .. n]; if id then WANT[id] = n end
end
local handler = {}
function handler:onEvent(e)
  guard('event', function()
    local what = e and WANT[e.id]; if not what then return end
    local ok, name = pcall(function() return e.initiator:getName() end); name = ok and tostring(name) or '?'
    log(string.format('EVENT t=%.2f %s u=%s%s', e.time or timer.getTime(), what, name, e.comment and ' comment=' .. tostring(e.comment) or ''))
    if name ~= UNIT then return end
    if what == 'RUNWAY_TOUCH' or what == 'LAND' then landed = true elseif what == 'ENGINE_SHUTDOWN' then shut = true end
  end)
end

guard('start', function()
  local ok, x = pcall(function() return Unit.getByName(UNIT):getTypeName() end)
  log(string.format('START mission=%s types=%s:%s t=%.2f', MISSION, UNIT, ok and tostring(x) or 'not yet', timer.getTime()))
end)
guard('handler', world.addEventHandler, handler)
guard('timer', timer.scheduleFunction, beat, nil, timer.getTime() + 1.0)
guard('timer', timer.scheduleFunction, fast, nil, timer.getTime() + 1.1)

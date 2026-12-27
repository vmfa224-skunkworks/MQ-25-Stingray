-- VMFA-224 Skunkworks, coffeeware: see LICENSE
-- Copyright (C) 2026 VMFA-224 Skunkworks contributors
-- HANGTEST logger (2026-12-23), read only. Owner: "instrument the logs so i don't have to record". Lines go to dcs.log, tag HANGTEST.
-- Every second: BEAT first, then one W line per MQ-25. The last BEAT brackets a freeze to one second; if a W line is missing after it, that unit's reading hung.
local MISSION, UNITS, REF = '224_HangTest_C2_mq25g', { 'FINAL', 'TAKEOFF' }, { x = 10602.4, z = 13251.7 }
local ARGS = { 0, 4, 8, 9, 190, 191, 194, 195, 196, 198 }
local TIME_UP = 1500                       -- s; the message comes then in any case
local said, shut, air_since, finished, argsLogged = {}, false, nil, false, false

local function log(s) env.info('HANGTEST ' .. s) end
local function guard(what, f, ...)         -- runs f; logs the first error of each kind
  local ok, r = pcall(f, ...)
  if ok then return r end
  if not said[what] then said[what] = true; pcall(log, string.format('ERROR in=%s t=%.2f %s', what, timer.getTime(), tostring(r))) end
end

local function unitLine(name, t)
  local u = Unit.getByName(name)
  if not u or not u:isExist() then return log(string.format('W t=%.2f u=%s exists=0', t, name)) end
  local p, v = u:getPosition(), u:getVelocity()
  local air = u:inAir()
  local spd = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
  local agl = p.p.y - land.getHeight({ x = p.p.x, y = p.p.z })
  local dist = math.sqrt((p.p.x - REF.x) ^ 2 + (p.p.z - REF.z) ^ 2)
  local a = {}
  for i, n in ipairs(ARGS) do
    local ok, x = pcall(function() return u:getDrawArgumentValue(n) end)
    a[i] = 'a' .. n .. '=' .. ((ok and type(x) == 'number') and string.format('%.2f', x) or '-')
    if not argsLogged then argsLogged = true; log(string.format('ARGS t=%.2f readable=%s', t, (ok and type(x) == 'number') and 'yes' or 'no (' .. tostring(x) .. ')')) end
  end
  log(string.format('W t=%.2f u=%s type=%s exists=1 air=%d spd=%.1f agl=%.1f dist=%.0f hdg=%.0f %s', t, name, u:getTypeName(), air and 1 or 0, spd, agl, dist,
    math.deg(math.atan2(p.x.z, p.x.x)) % 360, table.concat(a, ' ')))
  if name == 'TAKEOFF' then air_since = air and (air_since or t) or nil end
end

local function finish(tag, t)
  finished = true
  log(string.format('%s t=%.2f first_shut_down=%s second_airborne=%s', tag, t, tostring(shut), tostring(air_since ~= nil)))
  trigger.action.outText('Hang test C2 finished: no freeze. You can quit.', 30)
end

local function beat(_, t)
  guard('beat', function() log(string.format('BEAT t=%.2f', timer.getTime())) end)
  for _, n in ipairs(UNITS) do guard('unit ' .. n, unitLine, n, timer.getTime()) end
  guard('finish', function()
    local now = timer.getTime()
    if finished then return end
    if shut and air_since and now - air_since >= 60 then finish('DONE', now) elseif now >= TIME_UP then finish('TIMEUP', now) end
  end)
  return t + 1.0
end

local WANT = {}
for _, n in ipairs({ 'TAKEOFF', 'RUNWAY_TAKEOFF', 'RUNWAY_TOUCH', 'LAND', 'ENGINE_STARTUP', 'ENGINE_SHUTDOWN', 'CRASH', 'DEAD', 'PILOT_DEAD' }) do
  local id = world.event['S_EVENT_' .. n]; if id then WANT[id] = n end
end
local handler = {}
function handler:onEvent(e)
  guard('event', function()
    local what = e and WANT[e.id]; if not what then return end
    local ok, name = pcall(function() return e.initiator:getName() end); name = ok and tostring(name) or '?'
    log(string.format('EVENT t=%.2f %s u=%s', e.time or timer.getTime(), what, name))
    if what == 'ENGINE_SHUTDOWN' and name == 'FINAL' then shut = true end
  end)
end

guard('start', function()
  local types = {}
  for i, n in ipairs(UNITS) do local ok, x = pcall(function() return Unit.getByName(n):getTypeName() end); types[i] = n .. ':' .. (ok and tostring(x) or 'not yet') end
  log(string.format('START mission=%s types=%s t=%.2f', MISSION, table.concat(types, ','), timer.getTime()))
end)
guard('handler', world.addEventHandler, handler)
guard('timer', timer.scheduleFunction, beat, nil, timer.getTime() + 1.0)

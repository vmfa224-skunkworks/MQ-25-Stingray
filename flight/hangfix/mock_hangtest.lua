-- VMFA-224 Skunkworks, coffeeware: see LICENSE
-- Copyright (C) 2026 VMFA-224 Skunkworks contributors
-- mock mission environment for hangtest_log.lua. lua5.1 mock_hangtest.lua normal|noargs|error|timeup|crash
local mode = arg[1] or 'normal'; local T, q, H, out = 0, {}, nil, {}
env = { info = function(s) out[#out + 1] = s; print(string.format('%7.2f  %s', T, s)) end }
timer = { getTime = function() return T end, scheduleFunction = function(f, a, t) q[#q + 1] = { f, a, t } end }
world = { event = { S_EVENT_TAKEOFF = 3, S_EVENT_LAND = 4, S_EVENT_CRASH = 5, S_EVENT_DEAD = 8, S_EVENT_PILOT_DEAD = 9, S_EVENT_ENGINE_STARTUP = 18, S_EVENT_ENGINE_SHUTDOWN = 19, S_EVENT_RUNWAY_TAKEOFF = 54, S_EVENT_RUNWAY_TOUCH = 55, S_EVENT_SHOT = 1 },
  addEventHandler = function(h) H = h end }
land = { getHeight = function(p) if mode == 'error' then error('land call failed') end return 160 end }
trigger = { action = { outText = function(s, n) print(string.format('%7.2f  SCREEN %ds: %s', T, n, s)) end } }
local function mk(name, airf)
  local u = { getName = function() return name end, getTypeName = function() return 'V224_MQ25G' end, isExist = function() return not (mode == 'crash' and name == 'FINAL' and T > 200) end, inAir = airf,
    getVelocity = function() return { x = 30, y = -3, z = 68 } end, getPosition = function() return { p = { x = 5798 + 30 * T, y = 770 - 3 * math.min(T, 200), z = 2256 + 68 * T }, x = { x = .4, y = 0, z = .916 } } end }
  if mode ~= 'noargs' then u.getDrawArgumentValue = function(_, n) return n == 190 and 1 or n / 1000 end end
  return u
end
local U = { FINAL = mk('FINAL', function() return T < 200 end), TAKEOFF = mk('TAKEOFF', function() return mode ~= 'timeup' and T > 725 end) }
Unit = { getByName = function(n) return U[n] end }
local EV = { { 195.4, 55, 'FINAL' }, { 205, 4, 'FINAL' }, { 300, 1, 'FINAL' }, { 463, 18, 'TAKEOFF' }, { 660, 19, 'FINAL' }, { 724, 54, 'TAKEOFF' }, { 735, 3, 'TAKEOFF' } }
dofile((arg[0]:gsub('mock_hangtest', 'hangtest_log')))
local err
for i = 1, 16000 do
  T = i / 10
  while EV[1] and EV[1][1] <= T do local e = table.remove(EV, 1); H:onEvent({ id = e[2], time = e[1], initiator = U[e[3]] }) end
  for k = #q, 1, -1 do if q[k][3] <= T then local n = q[k][1](q[k][2], q[k][3]); if n then q[k][3] = n else table.remove(q, k) end end end
end
H:onEvent(nil); H:onEvent({ id = 8 })
local seen, dup, beats, long = {}, 0, 0, 0
for _, s in ipairs(out) do if seen[s] then dup = dup + 1 end seen[s] = true; if s:find('BEAT') then beats = beats + 1 end long = math.max(long, #s) end
print(string.format('MOCK %s: %d lines, %d beats, %d identical lines, longest %d characters', mode, #out, beats, dup, long))

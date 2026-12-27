-- VMFA-224 Skunkworks, coffeeware: see LICENSE
-- Copyright (C) 2026 VMFA-224 Skunkworks contributors
-- mock for a rendered r7watch_log.lua: lua5.1 mock_r7watch.lua SCRIPT normal|noargs|error|noshut|gone
local mode = arg[2] or 'normal'; local T, q, H, out = 0, {}, nil, {}
env = { info = function(s) out[#out + 1] = s; print(string.format('%7.2f  %s', T, s)) end }
timer = { getTime = function() return T end, scheduleFunction = function(f, a, t) q[#q + 1] = { f, a, t } end }
world = { event = { S_EVENT_TAKEOFF = 3, S_EVENT_LAND = 4, S_EVENT_CRASH = 5, S_EVENT_DEAD = 8, S_EVENT_PILOT_DEAD = 9, S_EVENT_ENGINE_STARTUP = 18, S_EVENT_ENGINE_SHUTDOWN = 19, S_EVENT_LANDING_QUALITY_MARK = 36, S_EVENT_RUNWAY_TAKEOFF = 54, S_EVENT_RUNWAY_TOUCH = 55 }, addEventHandler = function(h) H = h end }
land = { getHeight = function() if mode == 'error' then error('land call failed') end return 160 end }
trigger = { action = { outText = function(s, n) print(string.format('%7.2f  SCREEN %ds: %s', T, n, s)) end } }
local up = function() return T > 292 and T < 820 end
local h = function() return up() and 160 + math.min(1300, 5 * (T - 292), 5 * (820 - T)) or 161.5 end
local r = math.rad
local ship = { isExist = function() return true end, getPosition = function() return { p = { x = 5000, y = 0, z = 9000 }, x = { x = math.cos(r(238.6)), y = 0, z = math.sin(r(238.6)) }, z = { x = -math.sin(r(238.6)), y = 0, z = math.cos(r(238.6)) } } end, getVelocity = function() return { x = 12.86 * math.cos(r(238.6)), y = 0, z = 12.86 * math.sin(r(238.6)) } end }
local spd = function() return up() and 111 or ((T > 280 and T <= 292) or (T >= 820 and T < 845)) and 45 or 5 end
local u = { getName = function() return 'MQ-25' end, getTypeName = function() return 'V224_MQ25M' end, isExist = function() return not (mode == 'gone' and T > 500) end, inAir = function() return up() end,
  getPoint = function() return { x = 10000, y = h(), z = 13000 } end, getVelocity = function() return { x = spd(), y = 0, z = 0 } end,
  getPosition = function() local b, p = r(30), r(5); return { p = { x = 10000, y = h(), z = 13000 }, x = { x = math.cos(p), y = math.sin(p), z = 0 }, y = { x = 0, y = math.cos(b), z = math.sin(b) }, z = { x = 0, y = -math.sin(b), z = math.cos(b) } } end }
if mode ~= 'noargs' then u.getDrawArgumentValue = function(_, n) if n == 8 then return T > 870 and 1 or 0 end return n / 100 end end
Unit = { getByName = function(n) return n == 'MQ-25' and u or n == 'CVN-71' and ship or nil end }
local EV = { { 27, 18 }, { 291, 54 }, { 820.4, 55 }, { 831, 4 }, { 832, 36, 'LSO: GRADE:--- : WIRE# 3' }, { 1270, 19 } }
dofile(arg[1])
for i = 1, 31000 do
  T = i / 20
  while EV[1] and EV[1][1] <= T do local e = table.remove(EV, 1); if not (e[2] == 19 and mode == 'noshut') then H:onEvent({ id = e[2], time = e[1], initiator = u, comment = e[3] }) end end
  for k = #q, 1, -1 do if q[k][3] <= T then local n = q[k][1](q[k][2], q[k][3]); if n then q[k][3] = n else table.remove(q, k) end end end
end
H:onEvent(nil); H:onEvent({ id = 8 })
local seen, dup, c, long = {}, 0, { B = 0, W = 0, F = 0 }, 0
for _, s in ipairs(out) do if seen[s] then dup = dup + 1 end seen[s] = true; local k = s:sub(10, 10); if c[k] then c[k] = c[k] + 1 end long = math.max(long, #s) end
print(string.format('MOCK %s: %d beats, %d W, %d F, %d identical lines, longest %d characters', mode, c.B, c.W, c.F, dup, long))

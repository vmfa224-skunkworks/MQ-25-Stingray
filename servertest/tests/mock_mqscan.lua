-- VMFA-224 Skunkworks, coffeeware: see LICENSE
-- Copyright (C) 2026 VMFA-224 Skunkworks contributors
-- off-line mock for mqscan_chunk.lua. usage: lua5.1 tests/mock_mqscan.lua mqscan_chunk.lua deck|runway
-- deck: a ship steaming at 12.86 m/s on heading 238.6; two aircraft park on it, taxi, cat shot, pattern, trap, taxi clear.
-- runway: no ship unit; the same profile on a field at 160 m (as the hose kit's mock).
local MODE = arg[2] or 'deck'
local out = {}
env = { info = function(s) out[#out + 1] = s end }
local T = 0
timer = { getTime = function() return T end }
local sched = {}
function timer.scheduleFunction(f, a, t) sched[#sched + 1] = { f = f, a = a, t = t } end
local handlers = {}
world = { event = { S_EVENT_ENGINE_STARTUP = 18, S_EVENT_ENGINE_SHUTDOWN = 19, S_EVENT_TAKEOFF = 3, S_EVENT_LAND = 4, S_EVENT_BIRTH = 15,
                    S_EVENT_CRASH = 5, S_EVENT_DEAD = 8, S_EVENT_RUNWAY_TAKEOFF = 54, S_EVENT_RUNWAY_TOUCH = 55, S_EVENT_UNIT_LOST = 30,
                    S_EVENT_PILOT_DEAD = 9, S_EVENT_LANDING_QUALITY_MARK = 36, S_EVENT_REFUELING = 7 },
          addEventHandler = function(h) handlers[#handlers + 1] = h end, removeEventHandler = function() end }
local GROUND = MODE == 'deck' and -3500 or 160           -- sea bed far below the water on the deck run
land = { getHeight = function() return GROUND end }
atmosphere = { getWind = function() return { x = 0, y = 0, z = 0 } end, getTemperatureAndPressure = function() return 300, 101325 end }
Airbase = { getByName = function(n) return { getPoint = function() return { x = 0, y = 160, z = 0 } end } end }
local H = math.rad(238.6)
local FX = { x = math.cos(H), y = 0, z = math.sin(H) }   -- DCS: x north, z east
local FZ = { x = -math.sin(H), y = 0, z = math.cos(H) }
local VS = MODE == 'deck' and 12.86 or 0
local DECKH = MODE == 'deck' and 20.1 or 160
local ship = { getName = function() return 'CTL CVN' end }
function ship:isExist() return true end
function ship:getPosition() return { p = { x = FX.x * VS * T, y = 0, z = FZ.z * 0 + FX.z * VS * T }, x = FX, y = { x = 0, y = 1, z = 0 }, z = FZ } end
function ship:getVelocity() return { x = FX.x * VS, y = 0, z = FX.z * VS } end
-- relative profile: speed along the deck axis relative to the ship, vy, height above the deck, in the air
local function profile(t)
  if t < 30 then return 0, 0, 0, false end
  if t < 100 then return 4, 0, 0, false end           -- taxi
  if t < 103 then return 40, 0, 0, false end          -- cat stroke
  if t < 400 then return 90, 5, math.min(1480, (t - 103) * 5), true end
  if t < 700 then return 100, 0, 1480, true end
  if t < 1000 then return 55, -4.9, math.max(0.5, 1480 - (t - 700) * 4.93), true end
  if t < 1002 then return 20, 0, 0, false end         -- trap rollout
  if t < 1060 then return 3.5, 0, 0, false end        -- taxi clear
  return 0, 0, 0, false
end
local function mk(name, typ, delay)
  local u = { name = name }
  function u:isExist() return T >= delay and T < 1300 end
  function u:getTypeName() return typ end
  function u:getDesc() return { massEmpty = 15307, fuelMassMax = 5624, massMax = 27216, speedMax = 180 } end
  function u:getFuel() return 0.7 - T * 1e-5 end
  function u:inAir() local _, _, _, a = profile(T - delay) return a end
  function u:getVelocity() local s, vy = profile(T - delay) return { x = FX.x * (VS + s), y = vy, z = FX.z * (VS + s) } end
  function u:getPosition() local _, _, h = profile(T - delay)
    local sp = ship:getPosition().p
    return { p = { x = sp.x + FX.x * 50 + FZ.x * 10, y = DECKH + h, z = sp.z + FX.z * 50 + FZ.z * 10 },
             x = { x = FX.x * math.cos(0.1), y = math.sin(0.1), z = FX.z * math.cos(0.1) }, y = { x = -FX.x * math.sin(0.1), y = math.cos(0.1), z = -FX.z * math.sin(0.1) }, z = FZ } end
  function u:getDrawArgumentValue(a) local tt = T - delay if a == 0 then return (tt > 110 and tt < 900) and 0 or 1 end if a == 9 then error('boom') end if a == 85 then return 0.745 end if a == 41 then return (T * 0.2) % 1 end if a == 1100 then error('out of range') end return 0 end
  function u:getName() return name end
  return u
end
local units = { ['GROUND N'] = mk('GROUND N', 'C2A_Greyhound', 0), ['GROUND S'] = mk('GROUND S', 'S-3B Tanker', 240), ['GROUND T'] = mk('GROUND T', 'V224_MQ25LA', 0) }
if MODE == 'deck' then units['CTL CVN'] = ship end
Unit = { getByName = function(n) local u = units[n] if u and u:isExist() then return u end return nil end }
local DLL_DIR, BENCH = 'x', false
local f = assert(loadfile(arg[1]))
local res = f()
assert(tostring(res):find('^groundscan running'), res)
assert(tostring(res):find(MODE), res)
local function fire(id, name, extra) local e = { id = id, initiator = units[name] } for k, v in pairs(extra or {}) do e[k] = v end for _, h in ipairs(handlers) do h:onEvent(e) end end
while T < 1400 do
  T = T + 0.1
  T = math.floor(T * 10 + 0.5) / 10
  if T == 25 then fire(18, 'GROUND N') end
  if T == 103 then fire(3, 'GROUND N', { place = ship }) end
  if T == 1000 then fire(4, 'GROUND N', { place = ship }) fire(36, 'GROUND N', { place = ship, comment = 'LSO: GRADE:C : _LULX_ _LULIM_  WIRE# 3' }) fire(77, 'GROUND N') end
  if T == 600 then fire(4, {}) fire(4, nil) end
  if T == 650 then units['RCV T'] = mk('RCV T', 'FA-18C_hornet', 0) fire(7, 'RCV T') units['RCV T'] = nil end
  for _, s in ipairs(sched) do if s.t and T >= s.t then s.t = s.f(s.a, T) end end
end
if os.getenv("DUMP") then local fh = io.open(os.getenv("DUMP"), "w") for _, l in ipairs(out) do fh:write("2026-12-23 00:00:00.000 INFO    SCRIPTING (Main): " .. l .. "\n") end fh:close() end
local n = { W = 0, PHASE = 0, EVENT = 0, ERR = 0, DESC = 0, S = 0 }
local phases = {}
for _, l in ipairs(out) do
  if l:find('^HGS W ') then n.W = n.W + 1 end
  if l:find('^HGS S ') then n.S = n.S + 1 end
  if l:find('^HGS PHASE') then n.PHASE = n.PHASE + 1 if l:find('GROUND N') then phases[#phases + 1] = l:match('%-> (%S+)') end end
  if l:find('^HGS EVENT') or l:find('^HGS DESC') or l:find('not present') or l:find('run:') then print(l) end
  if l:find('ERROR') then n.ERR = n.ERR + 1 print(l) end
  if l:find('^HGS DESC') then n.DESC = n.DESC + 1 end
end
print('GROUND N phases: ' .. table.concat(phases, ' > '))
for _, l in ipairs(out) do if l:find('^HGS W t=60%.00 u=GROUND N') or l:find('^HGS W t=800%.00 u=GROUND N') or l:find('^HGS S t=6%.00') then print(l) end end
local nf, f1 = 0, nil
for _, l in ipairs(out) do if l:find('^HGS F ') then nf = nf + 1 f1 = f1 or l end end
print('F lines=' .. nf, f1 or '')
print(string.format('W=%d S=%d PHASE=%d ERR=%d DESC=%d status=%s', n.W, n.S, n.PHASE, n.ERR, n.DESC, v224_hgs_status()))
assert(n.ERR == 0 and n.W > 2000 and n.DESC == 3)
assert(table.concat(phases, ' > ') == 'parked-cold > started > taxi > takeoff-roll > airborne-climb > pattern > approach > landing-roll > taxi-in > shut', 'phase order')
if MODE == 'deck' then
  assert(n.S > 200, 'ship lines')
  local w = nil
  for _, l in ipairs(out) do if l:find('^HGS W t=60%.00 u=GROUND N') then w = l end end
  assert(w:find('rx=50%.0 rz=10%.0 rh=20%.1 rs=4%.00'), 'ship frame: ' .. w)
  assert(w:find('agl=20%.1 '), 'height above the water, not the sea bed: ' .. w)
  local s = nil
  for _, l in ipairs(out) do if l:find('^HGS S ') then s = l break end end
  assert(s:find('hdg=238%.6 spd=12%.86 wod=12%.86 woda=0%.0') or s:find('woda=%-0%.0'), 'ship line: ' .. s)
else
  assert(n.S == 0)
end
local sc = {} for _, l in ipairs(out) do if l:find('^HGS ARGSCAN GROUND N') and not l:find('scheduled') then sc[#sc + 1] = l end end
for _, l in ipairs(sc) do print(l:sub(1, 150)) end
assert(#sc == 6, 'three scans x (nonzero + moved): ' .. #sc)
assert(sc[2]:find('ground%-roll') and sc[4]:find('air%-gear%-up') and sc[4]:find('moved 41:') and sc[6]:find('air%-gear%-down'), 'scan states')
local rf = false for _, l in ipairs(out) do if l:find('^HGS EVENT REFUELING RCV T') then rf = true end end assert(rf, 'receiver event logged')
print('MOCK PASS ' .. MODE)

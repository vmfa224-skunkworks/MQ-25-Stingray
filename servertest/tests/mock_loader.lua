-- VMFA-224 Skunkworks, coffeeware: see LICENSE
-- Copyright (C) 2026 VMFA-224 Skunkworks contributors
-- off-line mock for serverB/zz_mq25servertest_loader.lua: an ours-mission that loads paused, a client leaving (pause again), and a foreign mission.
local out = {}
log = { INFO = 1, write = function(tag, _, s) out[#out + 1] = tag .. ' ' .. s end }
lfs = { writedir = function() return 'X\\' end }
local T, RT, paused, groups, injected, setp = 0, 100, true, {}, nil, 0
DCS = { getCurrentMission = function() return { mission = { coalition = { blue = { country = { { plane = { group = groups.plane }, vehicle = { group = groups.vehicle } } } } } } } end,
        isMultiplayer = function() return true end, isServer = function() return true end, getModelTime = function() return T end, getRealTime = function() return RT end,
        getPause = function() return paused end, setPause = function(v) paused = v setp = setp + 1 end, setUserCallbacks = function(c) CB = c end }
net = { dostring_in = function(state, code) if code:find('^return') then return 'status ok' end injected = code return 'groundscan running, mock', true end, get_player_list = function() return { 1 } end }
local realopen = io.open
io.open = function(p, m) if p == 'X\\Scripts\\mq25servertest\\mqscan_chunk.lua' then return realopen(arg[2], 'rb') end return nil end
dofile(arg[1])
local function run(seconds) for i = 1, seconds * 60 do RT = RT + 1 / 60 if not paused then T = T + 1 / 60 end CB.onSimulationFrame() end end
-- 1. our mission, loads paused
groups = { plane = { { name = 'GROUND N' } }, vehicle = { { name = 'HOSEGROUNDSCAN1' } } }
CB.onSimulationStart() run(30)
assert(paused == false and setp == 1, 'unpaused once') assert(injected and #injected > 1000, 'chunk injected')
-- 2. a client leaves: DCS pauses; the loader unpauses again
paused = true run(2) assert(paused == false and setp == 2)
-- 3. a foreign mission that loads paused stays paused
injected = nil groups = { plane = { { name = 'Texaco' } }, vehicle = {} } paused = true T = 0
CB.onSimulationStop() CB.onSimulationStart() run(30)
assert(paused == true and injected == nil and setp == 2, 'foreign mission untouched')
for _, l in ipairs(out) do if not l:find('HB model') and not l:find('FRAME frames') then print(l) end end
local n = 0 for _, l in ipairs(out) do if l:find('HB model') then n = n + 1 end end
print('heartbeats', n) assert(n >= 5)
print('LOADER MOCK PASS')

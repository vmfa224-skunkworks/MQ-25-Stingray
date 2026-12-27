-- VMFA-224 Skunkworks, coffeeware: see LICENSE
-- Copyright (C) 2026 VMFA-224 Skunkworks contributors
-- zz_mq25servertest_loader.lua (TEMPORARY TEST, 2026-12-23, v1) - loader of the MQ-25 server-tests session for the
-- test server B dev server (owner 2026-12-23: use the other test server). Goes in Saved Games\DCS.<server>\Scripts\Hooks.
-- Remove it when the MQ-25 server tests are done. Pattern taken from the hose session's probe 4 loader on test server A (its file is
-- not used here and not touched).
-- Does NOTHING (one log line per mission) unless ALL of: multiplayer, this machine is the server, and the mission holds
-- the vehicle group HOSEGROUNDSCAN1 and the plane group GROUND N (the marker pair of the 224_MQ25ServerTest_* missions).
-- On such a mission:
--   * it UNPAUSES the mission (test server B loads paused and pauses again when the last client leaves) and keeps it
--     unpaused while that mission runs: these are AI-only flights that nobody has to join. Any other mission: untouched.
--   * 5 s of mission time in, it reads Scripts\mq25servertest\mqscan_chunk.lua FROM DISK (so a changed file takes effect
--     at the next mission load), logs its size and checksum and runs it in the mission-scripting state ('server').
--     The chunk is a read-only logger. File missing = one log line, nothing else.
--   * a heartbeat line every 5 s real time (HGS HB model=.. real=..) and the server's frame time every 10 s (MQST FRAME).
-- dcs.log tag MQST. No F10 menu, no chat, no sockets, no file writes.
local DIR = lfs.writedir() .. 'Scripts\\mq25servertest\\'
local CHUNK, MARKER, UNIT, READY = 'mqscan_chunk.lua', 'HOSEGROUNDSCAN1', 'GROUND N', '^groundscan running'
local cb = {}
local ours, done, running, hb, fr, unpauses = nil, false, false, nil, nil, 0   -- ours: nil = not decided, false = not our mission, true = ours
local function hlog(s) log.write('MQST', log.INFO, s) end
local function reset() ours, done, running, hb, fr, unpauses = nil, false, false, nil, nil, 0 end
local function groupsOf()
  local okm, cm = pcall(DCS.getCurrentMission)
  local m = okm and type(cm) == 'table' and cm.mission
  local seen = {}
  if type(m) == 'table' and type(m.coalition) == 'table' then
    for _, c in pairs(m.coalition) do
      for _, country in ipairs(c.country or {}) do
        for _, kind in ipairs({ 'plane', 'vehicle' }) do
          for _, g in ipairs((country[kind] and country[kind].group) or {}) do seen[tostring(g.name)] = true end
        end
      end
    end
  end
  return seen
end
local function readFile(path)
  local okO, f = pcall(io.open, path, 'rb')
  if not okO or not f then return nil end
  local okR, s = pcall(f.read, f, '*a')
  pcall(f.close, f)
  return okR and type(s) == 'string' and s or nil
end
local function checksum(s)
  local sum = 0
  for i = 1, #s, 4096 do
    local b = { s:byte(i, math.min(#s, i + 4095)) }
    for j = 1, #b do sum = (sum + b[j]) % 4294967296 end
  end
  return sum
end
function cb.onSimulationStart() reset() end
function cb.onSimulationStop() reset() end
local function decide()
  local seen = groupsOf()
  if not (seen[MARKER] and seen[UNIT]) then ours = false hlog('not an MQ-25 server-test mission (' .. MARKER .. ' + ' .. UNIT .. '): doing nothing') return end
  if not DCS.isMultiplayer() then ours = false hlog('single player: doing nothing') return end
  if not DCS.isServer() then ours = false hlog('not the server: doing nothing') return end
  ours = true
  hlog('MQ-25 server-test mission: this loader keeps it unpaused and injects ' .. CHUNK)
end
local function keepRunning()
  local okP, p = pcall(DCS.getPause)
  if okP and p == true then
    unpauses = unpauses + 1
    pcall(DCS.setPause, false)
    if unpauses <= 20 then hlog('mission was paused: unpaused it (' .. unpauses .. ')') end
  end
end
local function meter()
  local okR, rt = pcall(DCS.getRealTime)
  rt = okR and tonumber(rt)
  if not rt then return end
  if fr.last then
    local dt = rt - fr.last
    fr.n, fr.sum = fr.n + 1, fr.sum + dt
    if dt > fr.max then fr.max = dt end
    if #fr.samp < 8000 then fr.samp[#fr.samp + 1] = dt end
  end
  fr.last = rt
  fr.nextLog = fr.nextLog or rt + 10
  if rt >= fr.nextLog then
    local p99 = 0
    if #fr.samp > 0 then table.sort(fr.samp) p99 = fr.samp[math.max(1, math.ceil(0.99 * #fr.samp))] end
    local okS, status = pcall(net.dostring_in, 'server', 'return (v224_hgs_status and v224_hgs_status()) or "no status"')
    local okL, list = pcall(net.get_player_list)
    hlog(string.format('FRAME frames=%d mean=%.2fms max=%.2fms p99=%.2fms (sample %d) players=%d %s', fr.n, fr.n > 0 and fr.sum / fr.n * 1000 or 0,
      fr.max * 1000, p99 * 1000, #fr.samp, (okL and type(list) == 'table') and math.max(0, #list - 1) or -1, okS and tostring(status) or ('status error: ' .. tostring(status))))
    fr.n, fr.sum, fr.max, fr.samp, fr.nextLog = 0, 0, 0, {}, rt + 10
  end
end
function cb.onSimulationFrame()
  if ours == false then return end
  local ok, err = pcall(function()
    if ours == nil then decide() if not ours then return end end
    keepRunning()
    if not done then
      if DCS.getModelTime() < 5 then return end
      done = true
      local src = readFile(DIR .. CHUNK)
      if not src then hlog('chunk file missing or unreadable, nothing runs: ' .. DIR .. CHUNK) return end
      hlog(string.format('chunk %s: %d bytes, checksum %d', DIR .. CHUNK, #src, checksum(src)))
      local okI, res, flag = pcall(net.dostring_in, 'server', src)
      hlog('inject: ' .. tostring(okI) .. ' | ' .. tostring(res) .. ' | ' .. tostring(flag))
      running = okI and tostring(res):find(READY) ~= nil
      hb = 0
      if running then fr = { n = 0, sum = 0, max = 0, samp = {}, last = nil, nextLog = nil } hlog('FRAME meter on') end
      return
    end
    if fr then meter() end
    if hb then
      local okR, rt = pcall(DCS.getRealTime)
      rt = okR and tonumber(rt)
      if rt and rt >= hb then
        hb = rt + 5
        local okM, mt = pcall(DCS.getModelTime)
        log.write('HGS', log.INFO, string.format('HB model=%.2f real=%.2f', okM and tonumber(mt) or -1, rt))
      end
    end
  end)
  if not ok then ours = false hlog('hook error, doing nothing more this mission: ' .. tostring(err)) end
end
DCS.setUserCallbacks(cb)
hlog('MQ-25 server-test loader v1 loaded (acts only on the server, on missions with groups ' .. MARKER .. ' + ' .. UNIT .. ')')

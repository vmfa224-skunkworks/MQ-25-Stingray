-- VMFA-224 Skunkworks, coffeeware: see LICENSE
-- Copyright (C) 2026 VMFA-224 Skunkworks contributors
-- mqscan_chunk.lua v1.4 (2026-12-23, MQ-25 server-tests session; v1 = run 9, v1.1 = runs 10 and 11, v1.2 = runs 12 and 13, v1.3 = runs 14 and 15, kept as mqscan_v1*_chunk.lua)
--   v1.4 (refueling contacts): the 1 Hz line also carries 43 44 72 950 951 952 (hose; read only); world events started by units named
--         RCV N / RCV S / RCV T (receivers) are logged too (REFUELING, REFUELING_STOP), without a watch line for them.
--   v1.3 (remodel session 14:0x, control-surface scoping): the 1 Hz line also carries 11 12 (ailerons) 13 14 15 16 (elevators) 17 18 (rudders). - READ-ONLY flight logger for AI test aircraft on the
-- test server: runway runs AND carrier deck runs. Plain mission-scripting calls, NO DLL, never writes anything to a unit
-- or to mission state. dcs.log tag HGS, line formats kept readable by the hose kit's tools (flightscan2 fields first).
-- Descends from (hose project)/mp-probe/flightscan2_chunk.lua (hose session, 2026-12-23); that file is untouched.
--
-- Mode is decided at load: if a unit named SHIP exists the run is a DECK run (positions and ground speeds are taken
-- relative to the ship); otherwise it is a RUNWAY run measured against airbase BASE.
--
--   once per unit: HGS DESC <unit> type=.. massEmpty=.. fuelMassMax=.. massMax=..
--   every 1 s per unit:
--     HGS W t= u= phase= tas= ias= gs= vy= agl= alt= pitch= aoa= hdg= fuel= mass= dist= x= z= bank= rx= rz= rh= rs= <args>
--       tas = speed through the air (wind removed), ias = tas*sqrt(density/1.225), gs = world-frame speed, m/s; vy m/s;
--       pitch/aoa/hdg/bank degrees; fuel = fraction of internal; mass kg; dist = horizontal distance to the ship (deck run)
--       or to BASE (runway run), m; x z = map position.
--       Deck run only (else 0): rx = metres ahead (+) of the ship's origin along its heading, rz = metres to starboard (+),
--       rh = metres above the ship's origin (waterline), rs = speed relative to the ship, m/s.
--       args: 0 3 5 gear, 1 4 6 struts, 2 nose-wheel steering, 8 wing fold, 9 10 flaps, 21 speed brake, 25 hook,
--             85 launch bar, 555 (the C-2A's second fold argument), 42 (refueling hose out, read only).
--   v1.2 (remodel session 12:56, for a turbine that keeps turning with the gear down): the 1 Hz line also carries 41 79 280 306 307
--         338 339 340 341 76 77 101..110; and per unit three FULL reads of arguments 0..1023 by plain calls (128 per 0.25 s, 2 s a
--         read), each repeated 5 s later: 'ground-roll' (5 s after it first moves at 3 m/s), 'air-gear-up' (30 s after the gear is
--         up) and 'air-gear-down' (20 s after the gear is down again in the air). Lines:
--           HGS ARGSCAN <unit> <state> t=.. nonzero i:v i:v ...      (first read; several lines of at most 40 pairs)
--           HGS ARGSCAN <unit> <state> t=.. moved i:v1>v2 ...        (second read against the first)
--   v1.1: third unit GROUND T; fuel to 5 decimals; a deck-run aircraft that is not on the ship yet (delayed start: it waits at
--         its mission-file position in the sea) is not logged until it is within 500 m; runway fast lines from 10 m/s.
--   5 a second near the ground or the deck (see fastWanted):
--     HGS F t= u= air= gs= ias= vy= agl= pitch= aoa= x= z= rx= rz= rh= rs= 1= 4= 6= 2= 25= 85=
--   every 5 s on a deck run: HGS S t= ship= x= z= hdg= spd= wod= woda=   (wind over deck m/s; woda = degrees off the bow, + from starboard)
--   HGS PHASE changes; HGS EVENT <name> <unit> ... for EVERY world event one of the watched units starts
--     (place= and comment= added when the event has them: the comment of LANDING_QUALITY_MARK is the game's own LSO grade).
local function log(s) env.info('HGS ' .. s) end

local function main()
  local NAMES = { 'GROUND N', 'GROUND S', 'GROUND T' }
  local SHIP = 'CTL CVN'
  local BASE = 'Andersen AFB'
  local EVONLY = { ['RCV N'] = true, ['RCV S'] = true, ['RCV T'] = true }
  local WATCH = { 0, 3, 5, 1, 4, 6, 2, 8, 9, 10, 21, 25, 85, 555, 42, 43, 44, 72, 950, 951, 952, 11, 12, 13, 14, 15, 16, 17, 18, 41, 79, 280, 306, 307, 338, 339, 340, 341, 76, 77, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110 }
  local FAST_ARGS = { 1, 4, 6, 2, 25, 85 }
  local FAST_EVERY, FAST_AGL, FAST_MAX, FAST_ROLL = 0.2, 40, 9000, 10          -- FAST_MAX = cap on fast lines per unit
  local DECK_NEAR, DECK_BELOW, DECK_MOVE = 3000, 200, 3          -- deck run: 5 Hz in the air within 3 km and below 200 m; on deck when moving 3 m/s or more
  local W_EVERY, S_EVERY = 1, 5
  local TAXI_V, ROLL_V, PATTERN_AGL, APPROACH_AGL, SHUT_AFTER = 0.5, 15, 1200, 900, 20

  local REC = { dead = false, handler = nil }
  local old = rawget(_G, 'V224HOSE_GROUNDSCAN')
  if type(old) == 'table' then
    old.dead = true
    if old.handler then pcall(world.removeEventHandler, old.handler) end
    log('previous groundscan instance retired')
  end
  V224HOSE_GROUNDSCAN = REC

  local function U(name)
    local ok, u = pcall(Unit.getByName, name)
    if not (ok and u) then return nil end
    local ok2, ex = pcall(u.isExist, u)
    if ok2 and ex then return u end
  end
  local function dot(a, b) return a.x * b.x + a.y * b.y + a.z * b.z end

  local deck = U(SHIP) ~= nil
  local base = nil
  if not deck then
    local ok, ab = pcall(Airbase.getByName, BASE)
    if ok and ab then local ok2, p = pcall(ab.getPoint, ab) if ok2 and type(p) == 'table' then base = p end end
    log('runway run: airbase ' .. BASE .. ' ' .. (base and string.format('x=%.0f z=%.0f alt=%.0f', base.x, base.z, base.y) or 'NOT FOUND (dist = -1)'))
  else
    log('deck run: ship unit ' .. SHIP .. ' found; positions and ground speeds are relative to it')
  end

  -- ship state for this instant (deck run): position, axes, velocity. nil if the ship is gone.
  local function shipState()
    local s = U(SHIP)
    if not s then return nil end
    local okP, pos = pcall(s.getPosition, s)
    local okV, v = pcall(s.getVelocity, s)
    if not (okP and type(pos) == 'table' and type(pos.p) == 'table' and type(pos.x) == 'table' and type(pos.z) == 'table') then return nil end
    v = (okV and type(v) == 'table') and v or { x = 0, y = 0, z = 0 }
    return { p = pos.p, fx = pos.x, fz = pos.z, v = v, hdg = math.deg(math.atan2(pos.x.z, pos.x.x)) % 360, spd = math.sqrt(dot(v, v)) }
  end

  local S = {}
  for _, n in ipairs(NAMES) do S[n] = { phase = nil, F = {}, stopT = nil, desc = nil, missing = false, lines = 0, fast = 0 } end
  local lines = 0

  local function state(u, sh)
    local okP, pos = pcall(u.getPosition, u)
    local okV, v = pcall(u.getVelocity, u)
    local okA, air = pcall(u.inAir, u)
    if not (okP and type(pos) == 'table' and type(pos.p) == 'table') then return nil end
    local p = pos.p
    v = (okV and type(v) == 'table') and v or { x = 0, y = 0, z = 0 }
    local okG, gh = pcall(land.getHeight, { x = p.x, y = p.z })
    gh = (okG and tonumber(gh)) or 0
    if gh < 0 then gh = 0 end                                   -- sea bed: height above the water instead
    local w = { x = 0, y = 0, z = 0 }
    local okW, wv = pcall(atmosphere.getWind, p)
    if okW and type(wv) == 'table' then w = wv end
    local a = { x = v.x - w.x, y = v.y - w.y, z = v.z - w.z }
    local tas = math.sqrt(dot(a, a))
    local rho = 1.225
    local okT, T, P = pcall(atmosphere.getTemperatureAndPressure, p)
    if okT and tonumber(T) and tonumber(P) and T > 0 then rho = P / (287.05 * T) end
    local aoa, pitch, hdg, bank = 0, 0, 0, 0
    if type(pos.x) == 'table' and type(pos.y) == 'table' then
      pitch = math.deg(math.asin(math.max(-1, math.min(1, pos.x.y))))
      hdg = math.deg(math.atan2(pos.x.z, pos.x.x)) % 360
      if tas > 5 then aoa = math.deg(math.atan2(-dot(a, pos.y), dot(a, pos.x))) end
      if type(pos.z) == 'table' then bank = math.deg(math.atan2(-pos.z.y, pos.y.y)) end
    end
    local okF, fuel = pcall(u.getFuel, u)
    fuel = okF and tonumber(fuel) or -1
    local dist, rx, rz, rh, rs = -1, 0, 0, 0, 0
    local spd = math.sqrt(dot(v, v))
    local gspd = spd                                            -- the speed the ground phases look at
    if sh then
      local d = { x = p.x - sh.p.x, y = p.y - sh.p.y, z = p.z - sh.p.z }
      rx, rz, rh = dot(d, sh.fx), dot(d, sh.fz), d.y
      dist = math.sqrt(d.x * d.x + d.z * d.z)
      local r = { x = v.x - sh.v.x, y = v.y - sh.v.y, z = v.z - sh.v.z }
      rs = math.sqrt(dot(r, r))
      gspd = rs
    elseif base then
      dist = math.sqrt((p.x - base.x) ^ 2 + (p.z - base.z) ^ 2)
    end
    return { spd = spd, gspd = gspd, tas = tas, ias = tas * math.sqrt(rho / 1.225), vy = v.y, agl = p.y - gh, alt = p.y,
             air = okA and air == true, aoa = aoa, pitch = pitch, hdg = hdg, bank = bank, fuel = fuel, dist = dist,
             x = p.x, z = p.z, rx = rx, rz = rz, rh = rh, rs = rs }
  end

  local function label(R, st, t)
    local F = R.F
    if st.air then
      F.airborne = true
      if st.agl >= PATTERN_AGL then F.pattern = true end
      if not F.pattern then return 'airborne-climb' end
      if F.approach or (st.vy < -2 and st.agl < APPROACH_AGL) then F.approach = true return 'approach' end
      return 'pattern'
    end
    if not F.airborne then
      if st.gspd >= ROLL_V then F.taxied = true return 'takeoff-roll' end
      if st.gspd >= TAXI_V or F.taxied then F.taxied = true return 'taxi' end
      return F.started and 'started' or 'parked-cold'
    end
    if st.gspd >= ROLL_V and not F.taxiIn then return 'landing-roll' end
    if st.gspd >= TAXI_V then F.taxiIn = true R.stopT = nil return 'taxi-in' end
    if not F.taxiIn then F.taxiIn = true end
    R.stopT = R.stopT or t
    if t - R.stopT >= SHUT_AFTER then return 'shut' end
    return 'taxi-in'
  end

  local function describe(name, R, u)
    local okT, ty = pcall(u.getTypeName, u)
    local okD, d = pcall(u.getDesc, u)
    d = (okD and type(d) == 'table') and d or {}
    R.desc = { massEmpty = tonumber(d.massEmpty), fuelMassMax = tonumber(d.fuelMassMax) }
    local function n(x) return tonumber(x) and string.format('%.1f', x) or '-' end
    log(string.format('DESC %s type=%s massEmpty=%s fuelMassMax=%s massMax=%s speedMax=%s Hmax=%s NyMax=%s VyMax=%s', name, tostring(okT and ty),
      n(d.massEmpty), n(d.fuelMassMax), n(d.massMax), n(d.speedMax), n(d.Hmax), n(d.NyMax), n(d.VyMax)))
  end

  local function args(u, list)
    local parts = {}
    for _, a in ipairs(list) do
      local okA, v = pcall(u.getDrawArgumentValue, u, a)
      parts[#parts + 1] = string.format('%d=%s', a, (okA and type(v) == 'number') and string.format('%.3f', v) or '-')
    end
    return table.concat(parts, ' ')
  end

  -- full argument reads (v1.2). One job at a time per unit; a job reads 0..1023 in 8 slices, then again 5 s later.
  local SCAN_N, SCAN_SLICE, SCAN_GAP = 1024, 128, 5
  local function scanStep(job, t)
    if REC.dead then return nil end
    local ok, err = pcall(function()
      local u = U(job.name)
      if not u then job.done = true log('ARGSCAN ' .. job.name .. ' ' .. job.state .. ' unit gone, scan dropped') return end
      local buf = job.pass == 1 and job.a or job.b
      for i = job.i, math.min(SCAN_N - 1, job.i + SCAN_SLICE - 1) do
        local okA, v = pcall(u.getDrawArgumentValue, u, i)
        buf[i] = (okA and type(v) == 'number') and v or 0
      end
      job.i = job.i + SCAN_SLICE
      if job.i < SCAN_N then return end
      local parts = {}
      local function flush(kind) if #parts > 0 then log(string.format('ARGSCAN %s %s t=%.1f %s %s', job.name, job.state, t, kind, table.concat(parts, ' '))) parts = {} end end
      if job.pass == 1 then
        for i = 0, SCAN_N - 1 do
          if math.abs(job.a[i]) > 0.0005 then parts[#parts + 1] = string.format('%d:%.3f', i, job.a[i]) if #parts >= 40 then flush('nonzero') end end
        end
        if #parts == 0 then log(string.format('ARGSCAN %s %s t=%.1f nonzero (none)', job.name, job.state, t)) end
        flush('nonzero')
        job.pass, job.i, job.wait = 2, 0, t + SCAN_GAP
      else
        local n = 0
        for i = 0, SCAN_N - 1 do
          if math.abs(job.b[i] - job.a[i]) > 0.0005 then n = n + 1 parts[#parts + 1] = string.format('%d:%.3f>%.3f', i, job.a[i], job.b[i]) if #parts >= 30 then flush('moved') end end
        end
        if n == 0 then log(string.format('ARGSCAN %s %s t=%.1f moved (none)', job.name, job.state, t)) end
        flush('moved')
        job.done = true
      end
    end)
    if not ok then job.done = true log('ARGSCAN ERROR ' .. job.name .. ' ' .. job.state .. ': ' .. tostring(err)) end
    if job.done then return nil end
    if job.wait then local w = job.wait job.wait = nil return w end
    return t + 0.25
  end
  local function startScan(R, name, state, t, delay)
    R.scans = R.scans or {}
    if R.scans[state] then return end
    local job = { name = name, state = state, pass = 1, i = 0, a = {}, b = {} }
    R.scans[state] = job
    timer.scheduleFunction(scanStep, job, t + delay)
    log(string.format('ARGSCAN %s %s scheduled for t=%.0f', name, state, t + delay))
  end
  -- which state is this unit in: called once a second with the gear argument
  local function scanTriggers(R, name, st, t, gear)
    if not st.air and st.gspd >= 3 and not R.F.airborne then startScan(R, name, 'ground-roll', t, 5) end
    if st.air then
      if gear ~= nil and gear < 0.01 then R.gearWasUp = true startScan(R, name, 'air-gear-up', t, 30) end
      if R.gearWasUp and gear ~= nil and gear > 0.99 then startScan(R, name, 'air-gear-down', t, 20) end
    end
  end

  local function watch(name, t, sh)
    local R = S[name]
    local u = U(name)
    if not u then
      if not R.missing then R.missing = true log(string.format('%s not present at t=%.2f (waiting or gone), phase=%s', name, t, tostring(R.phase))) end
      return
    end
    R.missing = false
    if not R.desc then describe(name, R, u) end
    local st = state(u, sh)
    if not st then return end
    if deck and not st.air and not R.F.airborne and st.dist > 500 then
      if not R.waiting then R.waiting = true log(string.format('%s is not on the ship yet at t=%.2f (%.0f m away, delayed start): not logged until it is', name, t, st.dist)) end
      return
    end
    local ph = label(R, st, t)
    if ph ~= R.phase then
      log(string.format('PHASE t=%.2f %s %s -> %s (tas %.1f m/s, agl %.0f m)', t, name, tostring(R.phase), ph, st.tas, st.agl))
      R.phase = ph
    end
    local mass = -1
    if R.desc.massEmpty and R.desc.fuelMassMax and st.fuel >= 0 then mass = R.desc.massEmpty + st.fuel * R.desc.fuelMassMax end
    R.lines, lines = R.lines + 1, lines + 1
    local okG, gear = pcall(u.getDrawArgumentValue, u, 0)
    local okS, errS = pcall(scanTriggers, R, name, st, t, okG and tonumber(gear) or nil)
    if not okS then log('SCAN TRIGGER ERROR ' .. name .. ': ' .. tostring(errS)) end
    log(string.format('W t=%.2f u=%s phase=%s tas=%.2f ias=%.2f gs=%.2f vy=%.2f agl=%.1f alt=%.1f pitch=%.2f aoa=%.2f hdg=%.1f fuel=%.5f mass=%.0f dist=%.0f x=%.1f z=%.1f bank=%.1f rx=%.1f rz=%.1f rh=%.1f rs=%.2f %s',
      t, name, ph, st.tas, st.ias, st.spd, st.vy, st.agl, st.alt, st.pitch, st.aoa, st.hdg, st.fuel, mass, st.dist, st.x, st.z, st.bank,
      st.rx, st.rz, st.rh, st.rs, args(u, WATCH)))
  end

  local nextShip = 0
  local function shipLine(t, sh)
    if not sh or t < nextShip then return end
    nextShip = t + S_EVERY
    local w = { x = 0, y = 0, z = 0 }
    local okW, wv = pcall(atmosphere.getWind, { x = sh.p.x, y = sh.p.y + 20, z = sh.p.z })
    if okW and type(wv) == 'table' then w = wv end
    local r = { x = w.x - sh.v.x, y = 0, z = w.z - sh.v.z }      -- air moving over the deck
    local along, across = dot(r, sh.fx), dot(r, sh.fz)           -- along < 0 = coming from ahead
    log(string.format('S t=%.2f ship=%s x=%.1f z=%.1f hdg=%.1f spd=%.2f wod=%.2f woda=%.1f', t, SHIP, sh.p.x, sh.p.z, sh.hdg, sh.spd,
      math.sqrt(along * along + across * across), math.deg(math.atan2(-across, -along))))
  end

  local function tick(_, t)
    if REC.dead then return nil end
    local sh = nil
    if deck then
      local okS, s = pcall(shipState)
      sh = okS and s or nil
      local okL, err = pcall(shipLine, t, sh)
      if not okL then log('SHIP LINE ERROR (next tick goes on): ' .. tostring(err)) end
    end
    for _, name in ipairs(NAMES) do
      local ok, err = pcall(watch, name, t, sh)
      if not ok then log('TICK ERROR ' .. name .. ' (next tick goes on): ' .. tostring(err)) end
    end
    return t + W_EVERY
  end

  local fastLines = 0
  local function fastWanted(st)
    if deck then
      if st.air then return st.dist >= 0 and st.dist < DECK_NEAR and st.rh < DECK_BELOW end
      return st.gspd >= DECK_MOVE
    end
    return (st.air and st.agl < FAST_AGL) or ((not st.air) and st.spd >= FAST_ROLL)
  end
  local function fastOne(name, t, sh)
    local R = S[name]
    if R.fast >= FAST_MAX then return end
    local u = U(name)
    if not u then return end
    local st = state(u, sh)
    if not st or not fastWanted(st) then return end
    if deck and not st.air and not R.F.airborne and st.dist > 500 then return end
    fastLines, R.fast = fastLines + 1, R.fast + 1
    if R.fast == FAST_MAX then log('fast lines for ' .. name .. ' stop here (cap ' .. FAST_MAX .. ')') end
    log(string.format('F t=%.2f u=%s air=%d gs=%.2f ias=%.2f vy=%.2f agl=%.2f pitch=%.2f aoa=%.2f x=%.1f z=%.1f rx=%.1f rz=%.1f rh=%.2f rs=%.2f %s',
      t, name, st.air and 1 or 0, st.spd, st.ias, st.vy, st.agl, st.pitch, st.aoa, st.x, st.z, st.rx, st.rz, st.rh, st.rs, args(u, FAST_ARGS)))
  end
  local function fast(_, t)
    if REC.dead then return nil end
    local sh = nil
    if deck then local okS, s = pcall(shipState) sh = okS and s or nil end
    for _, name in ipairs(NAMES) do
      local ok, err = pcall(fastOne, name, t, sh)
      if not ok then log('FAST ERROR ' .. name .. ' (next tick goes on): ' .. tostring(err)) end
    end
    return t + FAST_EVERY
  end

  local EV = {}
  for k, v in pairs(world.event) do if type(k) == 'string' and type(v) == 'number' then EV[v] = (k:gsub('^S_EVENT_', '')) end end
  local h = {}
  function h:onEvent(e)
    if REC.dead or type(e) ~= 'table' then return end
    local ok, err = pcall(function()
      local okN, who = pcall(function() return e.initiator:getName() end)
      if not (okN and (S[who] or EVONLY[who])) then return end
      local name = EV[e.id] or ('ID' .. tostring(e.id))
      local R = S[who] or { F = {}, phase = 'receiver' }
      local t = timer.getTime()
      if name == 'ENGINE_STARTUP' and not R.F.started then R.F.started = true end
      local st = nil
      local u = U(who)
      if u then
        local sh = nil
        if deck then local okS, s = pcall(shipState) sh = okS and s or nil end
        local okS, s = pcall(state, u, sh)
        if okS then st = s end
      end
      local extra = ''
      local okP, place = pcall(function() return e.place:getName() end)
      if okP and place then extra = extra .. ' place=' .. tostring(place):gsub('%s', '_') end
      if type(e.comment) == 'string' then extra = extra .. ' comment=[' .. e.comment:gsub('[\r\n]', ' ') .. ']' end
      log(string.format('EVENT %s %s t=%.2f phase=%s%s%s', name, who, t, tostring(R.phase),
        st and string.format(' tas=%.2f ias=%.2f gs=%.2f vy=%.2f agl=%.1f aoa=%.2f pitch=%.2f fuel=%.4f x=%.1f z=%.1f rx=%.1f rz=%.1f rh=%.2f rs=%.2f',
          st.tas, st.ias, st.spd, st.vy, st.agl, st.aoa, st.pitch, st.fuel, st.x, st.z, st.rx, st.rz, st.rh, st.rs) or '', extra))
    end)
    if not ok then log('EVENT ERROR ' .. tostring(err)) end
  end
  REC.handler = h
  world.addEventHandler(h)
  v224_hgs_status = function()
    local o = {}
    for _, n in ipairs(NAMES) do o[#o + 1] = n .. '=' .. tostring(S[n].phase) end
    return 'mqscan1.4 ' .. (deck and 'deck ' or 'runway ') .. table.concat(o, ' ') .. ' lines=' .. lines .. ' fast=' .. fastLines
  end
  timer.scheduleFunction(tick, nil, timer.getTime() + W_EVERY)
  timer.scheduleFunction(fast, nil, timer.getTime() + W_EVERY + 0.1)
  log('groundscan running: mqscan v1.4 (' .. (deck and ('deck run, ship ' .. SHIP) or ('runway run, ' .. BASE)) .. '), units ' .. table.concat(NAMES, ', ') .. ', 1 Hz watch + 5 Hz near the ground or deck, no DLL, read only')
  return 'groundscan running, mqscan1.4, ' .. (deck and 'deck' or 'runway') .. ', no dll'
end

local ok, res = pcall(main)
if not ok then log('START ERROR, nothing runs: ' .. tostring(res)) return 'start error: ' .. tostring(res) end
return res

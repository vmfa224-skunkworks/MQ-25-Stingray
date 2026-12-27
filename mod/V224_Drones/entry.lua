-- VMFA-224 Skunkworks, coffeeware: see LICENSE
-- Copyright (C) 2026 VMFA-224 Skunkworks contributors
-- V224 Drones, cut down to the MQ-25 for this repository: the shared drone() template and the V224_MQ25 block.
-- The full file (other drone types) belongs to a separate mod of the same author. model/remodel/entry_r4.py turns this text into the released definition.
-- The template follows DCS conventions for AI aircraft; see NOTICE.md.

declare_plugin("V224 Drones",
{
	displayName   = _("V224 Drones"),
	shortName     = "V224 Drones",
	installed     = true,
	dirName       = current_mod_path,
	version       = "0.23",
	state         = "installed",
	developerName = "VMFA-224",
	info          = _("AI drones: MQ-25 tanker. Own model + liveries."),
})

mount_vfs_model_path(current_mod_path .. "/Shapes")
mount_vfs_texture_path(current_mod_path .. "/Textures")
mount_vfs_liveries_path(current_mod_path .. "/Liveries")   -- per-type livery folders (2026-12-16)

local function thrust_table(p0, m_zero, lapse)
	-- lapse (optional, per type): {{M, fraction of p0}, ...} - MQ-25 0.22 turbofan table (owner 12-16: "190 ias is way too slow")
	if lapse then
		local t = {}
		for _, r in ipairs(lapse) do t[#t + 1] = {r[1], p0 * r[2], p0 * r[2]} end
		return t
	end
	-- simple jet-style table, N; thrust falls to 0 at m_zero
	return {
		{0.0,            p0,        p0},
		{m_zero * 0.25,  p0 * 0.85, p0 * 0.85},
		{m_zero * 0.5,   p0 * 0.6,  p0 * 0.6},
		{m_zero * 0.75,  p0 * 0.3,  p0 * 0.3},
		{m_zero,         0,         0},
	}
end


local function drone(d)
	local t = {
		Name             = d.name,
		DisplayName      = _(d.display),
		Picture          = "MQ-9_Reaper.png",
		Rate             = d.rate or 5,
		Shape            = d.shape,
		shape_table_data = {{
			file = d.shape; life = d.life;   -- 0.7: back to d.life (0.6 life=1 run: no gun fired at anything)
			 vis = 3; desrt = 'Fighter-1-crush';   -- 0.22: ED's generic crash wreck (S-3B); 'self' made DCS look for a missing destroyed shape fire = { 30, 1 };
			username = d.name; index = WSTYPE_PLACEHOLDER; classname = "lLandPlane";
			positioning = "BYNORMAL"; drawonmap = true;
		}},
		mapclasskey       = "P0091000064",   -- tanker map symbol
		attribute         = {wsType_Air, wsType_Airplane, wsType_Fighter, WSTYPE_PLACEHOLDER, "UAVs"},
		country_of_origin = "IRN",

		M_empty = d.m_empty, M_nominal = d.m_nominal, M_max = d.m_max, M_fuel_max = d.fuel,
		H_max = d.h_max, average_fuel_consumption = d.fuel_rate, CAS_min = 600,
		V_opt = d.v_opt, V_take_off = d.v_to or 30, V_land = d.v_to or 30,
		V_max_sea_level = d.v_max, V_max_h = d.v_max, Vy_max = d.vy or 10, Mach_max = d.mach_max,
		Ny_min = -1, Ny_max = d.ny or 2.5, Ny_max_e = 2, AOA_take_off = 3 / 57.3, bank_angle_max = d.bank or 30,

		has_afteburner = false, has_speedbrake = false, has_differential_stabilizer = false,
		nose_gear_pos = d.nose_gear or {1.0, -0.3, 0}, main_gear_pos = d.main_gear or {-0.5, -0.3, 0.6},
		-- 0.27: real strut travel when d.gear_strokes is set (MQ-25: DCS crashed on its takeoff roll 12-16 with all strokes
		-- 0; ED's MQ-9 uses nose reversal -0.196 / normal-weight -0.075). Air-only drones keep 0.
		nose_gear_amortizer_direct_stroke = 0, nose_gear_amortizer_reversal_stroke = d.gear_strokes and -0.15 or 0,
		main_gear_amortizer_direct_stroke = 0, main_gear_amortizer_reversal_stroke = d.gear_strokes and -0.12 or 0,
		nose_gear_amortizer_normal_weight_stroke = d.gear_strokes and -0.06 or 0, tand_gear_max = 0.577,
		nose_gear_wheel_diameter = d.nose_wheel or 0.1, main_gear_wheel_diameter = d.main_wheel or 0.1,

		wing_area = d.wing_area, wing_span = d.span, wing_type = 0,
		thrust_sum_max = d.thrust_kg, thrust_sum_ab = d.thrust_kg,
		length = d.length, height = d.height, flaps_maneuver = 0, range = d.range,
		RCS = d.rcs, IR_emission_coeff = d.ir, IR_emission_coeff_ab = 0,
		wing_tip_pos = {-1.0, 0, d.span / 2}, brakeshute_name = 0, engines_count = 1,
		engines_nozzles = {[1] = { pos = d.nozzle, elevation = 0, diameter = 0,
			exhaust_length_ab = 0, exhaust_length_ab_K = 0, engine_number = 1 }},
		crew_members = {},
		fires_pos = { [1] = {0,0,0}, [2] = {0,0,0.6}, [3] = {0,0,-0.6}, [4] = {0.5,0,0}, [5] = {-1,0,0},
			[6] = {-1,0,0}, [7] = {-1,0,0}, [8] = {0,0,0}, [9] = {0,0,0}, [10] = {-1.5,0,0}, [11] = {-1.5,0,0} },

		detection_range_max = 0, radar_can_see_ground = false,
		CanopyGeometry = makeAirplaneCanopyGeometry(LOOK_BAD, LOOK_BAD, LOOK_BAD),
		Sensors = d.sensors or {},
		laserEquipment = d.laser,
		Pylons = d.pylons or {},  -- (false = none)
		Tasks = d.tasks or { aircraft_task(Reconnaissance) },
		DefaultTask = d.default_task or aircraft_task(Reconnaissance),

		SFM_Data = {
			aerodynamics = {
				Cy0 = d.cy0 or 0.2, Mzalfa = 6.6, Mzalfadt = 1, kjx = 2.85, kjz = 0.00125, Czbe = -0.012,
				cx_gear = 0, cx_flap = 0, cy_flap = 0, cx_brk = 0,
				table_data = d.drag_rise and (function()   -- MQ-25 0.22: clean jet, Cx0 flat to ~M0.7 (default doubles by M0.6)
					local t = {}
					for _, r in ipairs(d.drag_rise) do t[#t + 1] = {r[1], d.cx0 * r[2], 0.08, d.b, 0.0001, 1, 20, 1.2} end
					return t
				end)() or {
				--   M    Cx0           Cya   B     B4      Omxmax Aldop Cymax
					{0,   d.cx0,        0.08, d.b,  0.0001, 1,     20,   1.2},
					{0.3, d.cx0,        0.08, d.b,  0.0001, 1,     20,   1.2},
					{0.6, d.cx0 * 2,    0.08, d.b,  0.0001, 1,     20,   1.2},
					{1,   d.cx0 * 4,    0.08, d.b,  0.0001, 1,     20,   1.2},
				},
			},
			engine = {
				Nmg = 40, MinRUD = 0, MaxRUD = 1, MaksRUD = 1, ForsRUD = 1,
				type = "TurboJet", hMaxEng = d.h_max / 1000 + 1, dcx_eng = 0.005,
				cemax = 0.05, cefor = 0.05, dpdh_m = d.dpdh or 60, dpdh_f = d.dpdh or 60,
				table_data = thrust_table(d.thrust_n, d.m_zero, d.lapse),
			},
		},
		-- 0.8: five collision cells (model v07). The destruction trigger is the airframe: lose a wing or the
		-- engine and the SFM can't fly -> crash; CREW_1 is the autopilot ("pilot") -> AI unit dead.
		-- (0.5-0.7 had ONE cell, FUSELAGE_TOP: once destroyed it soaked every shell; 349 C-RAM hits, still flying.)
		Damage = verbose_to_dmg_properties(d.gear_strokes and {   -- 0.27: + gear boxes like ED's MQ-9 (runway ops) + model 0.33 shells of the same names (0.27-0.32 models lacked them: DCS "Corrupt damage model")
			["CREW_1"] = {critical_damage = 1}, ["ENGINE"] = {critical_damage = 2}, ["FUSELAGE_TOP"] = {critical_damage = d.crit + 1},
			["WING_L"] = {critical_damage = d.crit, args = {223}}, ["WING_R"] = {critical_damage = d.crit, args = {215}},
			["FRONT_GEAR_BOX"] = {critical_damage = 5}, ["LEFT_GEAR_BOX"] = {critical_damage = 5}, ["RIGHT_GEAR_BOX"] = {critical_damage = 5},
		} or {
			["CREW_1"]       = {critical_damage = 1},
			["ENGINE"]       = {critical_damage = 2},
			["FUSELAGE_TOP"] = {critical_damage = d.crit + 1},
			["WING_L"]       = {critical_damage = d.crit, args = {223}},
			["WING_R"]       = {critical_damage = d.crit, args = {215}},
		}),
		ViewSettings = ViewSettings,
		Countries = {"Iran", "Russia", "Syria", "Insurgents"},
	}
	for k, v in pairs(d.extra or {}) do t[k] = v end   -- type-specific fields (tanker block etc.)
	add_aircraft(t)
end

-- MQ-25 Stingray: carrier-based tanker drone (owner 2026-12-16: "Work on the stingray tanker").
-- Phase 1: air-start AI tanker, probe-and-drogue (tanker_type 0, like the KC-130), one drogue from the left-wing store.
-- REFUEL point position = the model's REFUEL_DROGUE connector, DCS axes {fwd, up, right}.
drone{ name = 'V224_MQ25', display = '[V224] MQ-25 Stingray (tanker)', shape = 'mq25', life = 20, crit = 6, rate = 30,
	m_empty = 9000, m_nominal = 14000, m_max = 20000, fuel = 6800, fuel_rate = 0.12, h_max = 12000,
	-- 0.22 (owner 12-16 "we need to give it a bigger engine 190 ias is way too slow"): AE 3007N = 10,000 lbf (44.5 kN,
	-- Rolls-Royce via Wikipedia); turbofan Mach lapse instead of the generic linear-to-zero table; drag flat to M0.7.
	-- No published MQ-25 top speed: v_max/mach_max are our estimate (~300 KIAS at 6 km is reachable on these numbers).
	v_opt = 175, v_max = 900 / 3.6, mach_max = 0.78, vy = 15, bank = 30, v_to = 70,
	wing_area = 45.0, span = 22.9, length = 15.5, height = 3.0, range = 1500, rcs = 3.0, ir = 0.4,
	cx0 = 0.022, b = 0.04, thrust_kg = 4536, thrust_n = 44500, m_zero = 0.9, dpdh = 2600,
	lapse = { {0, 1.0}, {0.3, 0.86}, {0.5, 0.80}, {0.7, 0.76}, {0.9, 0.62}, {1.1, 0.4} },
	drag_rise = { {0, 1.0}, {0.5, 1.0}, {0.7, 1.05}, {0.8, 1.3}, {0.9, 2.2}, {1.0, 4.0} },
	nozzle = {-7.62, 0.12, 0}, nose_gear = {4.65, -1.25, 0}, main_gear = {-0.94, -1.16, 1.48}, nose_wheel = 0.42, main_wheel = 0.60, gear_strokes = true,   -- 0.27: = model wheel axles (build_mq25.undercarriage) + struts
	tasks = { aircraft_task(Refueling) }, default_task = aircraft_task(Refueling),
	extra = {
		attribute = {wsType_Air, wsType_Airplane, wsType_Cruiser, WSTYPE_PLACEHOLDER, "Aux", "Refuelable", "Tankers", "UAVs"},
		country_of_origin = "USA", Countries = {"USA"},   -- 12-18 (owner: type shows red in the ME under USA): template default is Iran/Russia/Syria/Insurgents
		Categories = {"{8A302789-A55D-4897-B647-66493FA6826F}", "Tanker"},
		tanker_type = 2,      -- 0.11: S-3B Tanker / KA-6D values (both buddy-store drogue tankers); 0.10 had KC-130's 0/true
		is_tanker = 2,
		-- drogue ~15 m behind the left-wing store (store tail at {-1.8, -0.84, -3.5})
		refueling_points = { { clientType = 3, pos = {-16.0, -1.75, -3.5} } },   -- = basket center in the model (S-3B: {-16.04,-1.75,-3.86})
		singleInFlight = true,
		MaxFuelWeight = 6800,          -- 0.12: every stock tanker has it (KC-130 30000, S-3B 7813)
		TACAN = true,
		InheriteCommonCallnames = true,   -- tanker callsigns (A-6E)
		-- 0.23 (owner 12-16 "putting nav lights on the thing"): DCS's own MQ-9 lights_data pattern. Connectors from the
		-- model: BANO_1 left tip (red), BANO_2 right tip (green), BANO_3 tail tip (white), BANO_4 belly (strobe).
		lights_data = {
			typename = "collection",
			lights = {
				[WOLALIGHT_NAVLIGHTS] = { typename = "collection", lights = {
					{ typename = "omnilight", connector = "BANO_1", color = {0.99, 0.11, 0.3}, argument = 190 },
					{ typename = "omnilight", connector = "BANO_2", color = {0, 0.894, 0.6}, argument = 191 },
					-- 12-18 (owner: tail light "bleeds into the engine exhaust tube"): no dynamic light at the tail; the white
					-- tail fake-light sprite in the model stays (it does not light the airframe)
				} },
				[WOLALIGHT_STROBES] = { typename = "collection", lights = {   -- 12-18: owner "no lights at night"; MAM/ED natostrobelight style
					-- 12-18: no BANO_3 strobe light source - it sat just above the nozzle and lit the exhaust (owner nit); tail sprite stays
					{ typename = "natostrobelight", connector = "BANO_4", argument_1 = 194, period = 1.2, phase_shift = 0.5, color = {1, 0.1, 0.05} },
					{ typename = "natostrobelight", connector = "BANO_5", argument_1 = 198, period = 1.0, phase_shift = 0.25, color = {1, 0.05, 0.02} },   -- 0.29 top red beacon
				} },
				-- 0.27 formation 'slime' strips (owner 12-16: "maybe put some slimes on"), args 195 fuselage / 196 wingtips,
				-- exactly ED's MQ-9 pattern (Argument lights: DCS sets the arg = brightness; the model shows the lit strip).
				[WOLALIGHT_FORMATION_LIGHTS] = { typename = "collection", lights = {
					{ typename = "collection", lights = {
						{ typename = "argumentlight", argument = 195 },
						{ typename = "argumentlight", argument = 196 },
					} },
				} },
			},
		},
	} }



plugin_done()

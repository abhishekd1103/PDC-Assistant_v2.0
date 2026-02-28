"""
engine/ups_engine.py — UPS LSIG Protection Rules U-1 to U-6
engine/motor_engine.py — Motor LSIG Protection Rules M-1 to M-6
engine/cable_engine.py — Cable Rules C-1 to C-4
engine/load_engine.py  — Static Load Rules L-1 to L-4

IEC 62040, IEC 60034-1, IEC 60364-5-54
"""
import math
from core.models import LSIGSettings, ProtectiveDevice
from core.constants import (
    UPS_DEFAULTS, MOTOR_DEFAULTS, CABLE_DEFAULTS,
    DC_TIME_CASCADE, OEM_TOLERANCE_BANDS
)
from engine.base_calculator import (
    calc_InLV, calc_cable_impedance, calc_cable_max_clearance_time,
    calc_Isc_end_of_cable, snap_to_tap, snap_to_time_option, get_Icw_at_tsd
)


# ═══════════════════════════════════════════════════════════════════════════════
# UPS ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

def calculate_ups_settings(
    params: dict,
    device: ProtectiveDevice,
    hierarchy_level: int = 2,
    is_bypass: bool = False,
    upstream_Isc_A: float = 0.0,
) -> LSIGSettings:
    """
    Calculate LSIG settings for UPS incomer/output breaker.
    Rules U-1 through U-6 per IEC 62040.

    CRITICAL: UPS inverter limits fault current to ~1.25×In.
    All downstream devices MUST be able to trip within this current.
    """
    s = LSIGSettings()
    log = s.calculation_log
    flags = s.flags
    In = device.rated_current_In

    log.append("═══ RULE U-1: UPS Base Calculations ═══")

    Sn_kva     = params.get("rated_kva", 500)
    V_out_V    = params.get("V_output_V", 415)
    fault_mult = params.get("static_fault_multiplier", UPS_DEFAULTS["static_fault_multiplier"])
    bypass_avail = params.get("bypass_available", True)
    pf_out     = params.get("pf_out", UPS_DEFAULTS["pf_out"])

    In_UPS = calc_InLV(Sn_kva, V_out_V)
    I_static_fault = fault_mult * In_UPS

    log.append(f"  In_UPS = {Sn_kva}kVA / (√3×{V_out_V}V) = {In_UPS:.1f} A")
    log.append(f"  I_static_fault = {fault_mult}×{In_UPS:.0f} = {I_static_fault:.0f} A (inverter current limit)")

    s.Isc_at_bus = I_static_fault if not is_bypass else upstream_Isc_A
    s.In_device  = In

    # U-2: Fault current mode
    log.append("\n═══ RULE U-2: Fault Current Analysis ═══")
    if is_bypass:
        log.append(f"  BYPASS mode: Full bus fault current = {upstream_Isc_A:.0f} A")
        log.append(f"  Coordinate bypass path SEPARATELY with upstream transformer settings")
        flags.append("⚠️ CRITICAL: Bypass path coordination — verify settings for BOTH static and bypass modes")
    else:
        log.append(f"  STATIC mode: Inverter-limited to {I_static_fault:.0f} A ({fault_mult}×In)")
        log.append(f"  Downstream MCCBs must trip within {I_static_fault:.0f} A fault current")

    # U-3: Critical check — downstream MCCB must trip at UPS fault current
    log.append("\n═══ RULE U-3: Downstream Fault Clearance Check ═══")
    log.append(f"  Maximum downstream fault current (static mode): {I_static_fault:.0f} A")
    flags.append(f"⚠️ CRITICAL: Verify all downstream MCCBs/MCBs have magnetic pickup Ii ≤ {I_static_fault:.0f} A, else they WON'T trip on UPS static fault")
    log.append(f"  UPS OEM document for short-circuit contribution MUST be reviewed")

    # U-5: Ir and tr
    log.append("\n═══ RULE U-4/U-5: L Settings ═══")
    make = device.make
    trip_unit = device.trip_unit
    oem_profile = OEM_TOLERANCE_BANDS.get(make, {}).get(trip_unit, {})

    Ir_calc     = In_UPS * 1.0
    Ir_mult_calc = Ir_calc / In
    Ir_taps     = oem_profile.get("Ir", {}).get("tap_steps", [0.4,0.5,0.6,0.7,0.8,0.9,1.0])
    Ir_mult_snapped, _ = snap_to_tap(Ir_mult_calc, Ir_taps, snap_up=True)
    Ir_A = Ir_mult_snapped * In

    tr_options = oem_profile.get("tr", {}).get("options_sec", [8,12,16,24])
    tr_s = snap_to_time_option(8.0 if hierarchy_level <= 2 else 4.0, tr_options, snap_up=False)

    log.append(f"  Ir = In_UPS×1.0 = {Ir_calc:.0f} → {Ir_mult_snapped:.2f}×{In:.0f} = {Ir_A:.0f} A")
    log.append(f"  tr = {tr_s}s")
    s.Ir = Ir_A
    s.Ir_mult = Ir_mult_snapped
    s.tr = tr_s
    s.I2t_mode = "IN"

    # Isd and tsd
    if is_bypass:
        Isd_calc = 6.0 * Ir_A  # Full bus current in bypass mode
    else:
        Isd_calc = min(1.5 * In_UPS, 0.9 * I_static_fault)  # Stay within inverter limit

    Isd_mult_calc = Isd_calc / In
    Isd_taps = oem_profile.get("Isd", {}).get("tap_steps", [1.5,2,3,4,5,6,8,10])
    Isd_mult_snapped, _ = snap_to_tap(Isd_mult_calc, Isd_taps, snap_up=True)
    Isd_A = Isd_mult_snapped * In

    # Verify Isd < I_static_fault in static mode
    if not is_bypass and Isd_A > I_static_fault:
        flags.append(f"❌ CRITICAL: Isd ({Isd_A:.0f}A) > UPS static fault ({I_static_fault:.0f}A) — S function WILL NOT operate in static mode. Verify with UPS OEM or use bypass for fault clearing.")
        s.constraints_passed = False

    tsd_by_level = {2: 0.3, 3: 0.2, 4: 0.1}
    tsd_base_s = tsd_by_level.get(hierarchy_level, 0.3)
    tsd_options = oem_profile.get("tsd", {}).get("options_ms", [100,200,300,400])
    tsd_s = snap_to_time_option(tsd_base_s, tsd_options, snap_up=True)

    log.append(f"  Isd = {Isd_A:.0f}A ({Isd_mult_snapped:.1f}×In)  tsd = {tsd_s*1000:.0f}ms")
    s.Isd = Isd_A
    s.Isd_mult = Isd_mult_snapped
    s.tsd = tsd_s
    s.S_I2t = True

    # U-6: Ii = OFF for static mode
    log.append("\n═══ RULE U-6: Instantaneous ═══")
    if not is_bypass:
        s.Ii = "OFF"
        s.Ii_mult = "OFF"
        log.append(f"  Ii = OFF (static inverter mode — limited fault current)")
    else:
        # Bypass: enable instantaneous at high level
        Ii_mult_calc = 8.0
        Ii_taps = oem_profile.get("Ii", {}).get("tap_steps", [2,4,6,8,10,12,"OFF"])
        Ii_numeric = [t for t in Ii_taps if isinstance(t, (int,float))]
        Ii_mult_snapped, _ = snap_to_tap(Ii_mult_calc, Ii_numeric, snap_up=True)
        s.Ii = Ii_mult_snapped * In
        s.Ii_mult = Ii_mult_snapped
        log.append(f"  Ii = {Ii_mult_snapped:.0f}×{In:.0f} = {s.Ii:.0f}A (bypass mode, full fault current available)")

    # Ground fault
    if device.has_G_function and oem_profile.get("has_G", True):
        Ig_mult = 0.3
        Ig_taps = oem_profile.get("Ig", {}).get("tap_steps", [0.2,0.3,0.4,0.5,0.6])
        Ig_mult_snapped, _ = snap_to_tap(Ig_mult, Ig_taps, snap_up=False)
        tg_options = oem_profile.get("tg", {}).get("options_ms", [100,200,300])
        tg_s = snap_to_time_option(DC_TIME_CASCADE.get(f"level_{hierarchy_level}_tg_ms", 200) / 1000.0, tg_options, snap_up=True)
        s.Ig = Ig_mult_snapped * In
        s.Ig_mult = Ig_mult_snapped
        s.tg = tg_s
    else:
        s.Ig = s.Ig_mult = s.tg = 0.0

    return s


# ═══════════════════════════════════════════════════════════════════════════════
# MOTOR ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

def calculate_motor_settings(
    params: dict,
    device: ProtectiveDevice,
    hierarchy_level: int = 4,
) -> LSIGSettings:
    """
    Calculate LSIG settings for motor feeder breaker.
    Rules M-1 through M-6 per IEC 60034-1 / NEMA MG1.
    """
    s = LSIGSettings()
    log = s.calculation_log
    flags = s.flags
    In = device.rated_current_In

    log.append("═══ RULE M-1: Motor Base Calculations ═══")

    Pm_kw      = params.get("rated_kw", 100)
    V_V        = params.get("V_rated_V", 415)
    pf         = params.get("pf", MOTOR_DEFAULTS["pf"])
    eta        = params.get("efficiency", MOTOR_DEFAULTS["efficiency"]) / 100.0 if params.get("efficiency", 92) > 1 else params.get("efficiency", MOTOR_DEFAULTS["efficiency"])
    start_method = params.get("starting_method", "DOL")
    SF         = params.get("service_factor", MOTOR_DEFAULTS["SF"])
    t_start    = params.get("t_start_sec", MOTOR_DEFAULTS["t_start_sec"])

    # M-1: Motor rated current
    In_motor = (Pm_kw * 1000.0) / (math.sqrt(3) * V_V * pf * eta)
    log.append(f"  In_motor = {Pm_kw}kW×1000 / (√3×{V_V}×{pf}×{eta:.2f}) = {In_motor:.1f} A")

    # M-2: Starting current
    k_start_map = {
        "DOL": MOTOR_DEFAULTS["k_start_DOL"],
        "Soft Starter": MOTOR_DEFAULTS["k_start_SS"],
        "VFD": MOTOR_DEFAULTS["k_start_VFD"],
        "Star-Delta": MOTOR_DEFAULTS["k_start_SD"],
    }
    k_start     = k_start_map.get(start_method, MOTOR_DEFAULTS["k_start_DOL"])
    k_asym      = MOTOR_DEFAULTS["k_asym_DOL"] if start_method == "DOL" else 1.0
    I_start     = k_start * In_motor
    I_start_asym = I_start * k_asym

    log.append(f"\n═══ RULE M-2: Starting Current ═══")
    log.append(f"  Starting method: {start_method}")
    log.append(f"  k_start = {k_start}  →  I_start = {k_start}×{In_motor:.0f} = {I_start:.0f} A")
    log.append(f"  Asymmetrical (DOL): {k_asym}×{I_start:.0f} = {I_start_asym:.0f} A")

    s.Isc_at_bus = I_start_asym
    s.In_device  = In

    # M-3: Ir (Long-Time Pickup) = In_motor × SF
    log.append(f"\n═══ RULE M-3: Long-Time Pickup (Ir) ═══")
    make = device.make
    trip_unit = device.trip_unit
    oem_profile = OEM_TOLERANCE_BANDS.get(make, {}).get(trip_unit, {})

    Ir_calc     = In_motor * SF
    Ir_mult_calc = Ir_calc / In
    Ir_taps     = oem_profile.get("Ir", {}).get("tap_steps", [0.4,0.5,0.6,0.7,0.8,0.9,1.0])
    Ir_mult_snapped, _ = snap_to_tap(Ir_mult_calc, Ir_taps, snap_up=False)
    Ir_A = Ir_mult_snapped * In

    log.append(f"  Ir = In_motor×SF = {In_motor:.0f}×{SF} = {Ir_calc:.0f} A → {Ir_mult_snapped:.2f}×{In:.0f} = {Ir_A:.0f} A")

    if Ir_A < In_motor:
        flags.append(f"⚠️ ADVISORY: Ir ({Ir_A:.0f}A) < In_motor ({In_motor:.0f}A) — motor may not be protected against sustained overload")

    s.Ir      = Ir_A
    s.Ir_mult = Ir_mult_snapped
    s.I2t_mode = "IN"

    # M-4: tr — must be above start curve
    log.append(f"\n═══ RULE M-4: Long-Time Delay (tr) ═══")
    # tr must allow motor to start: verify TCC at I_start > t_start
    # For I²t curve: t_trip(I_start) = tr × (6×Ir/I_start)² — at 6×Ir, trip time = tr
    # We need t_trip(I_start) > t_start
    # Solve: tr × (6×Ir/I_start)² > t_start
    # tr > t_start × (I_start/6×Ir)²
    safe_tr_for_start = t_start * (I_start / (6.0 * Ir_A))**2
    tr_base_s = max(safe_tr_for_start * 1.2, 4.0)  # 20% safety margin above start

    tr_options = oem_profile.get("tr", {}).get("options_sec", [4,8,12,16,24])
    tr_s = snap_to_time_option(tr_base_s, tr_options, snap_up=True)

    log.append(f"  Required tr > t_start×(I_start/6Ir)² = {t_start}×({I_start:.0f}/{6*Ir_A:.0f})² = {safe_tr_for_start:.1f}s")
    log.append(f"  tr_base (with 20% margin) = {tr_base_s:.1f}s → snapped to {tr_s}s")

    # Verify stall protection: TCC at stall current < t_stall_hot
    t_stall_hot  = MOTOR_DEFAULTS["t_stall_hot_sec"]
    I_stall      = k_start * In_motor  # Stall ≈ starting current (no rotation)
    t_trip_stall = tr_s * (I_stall / (6.0 * Ir_A))**2 if 6.0 * Ir_A > 0 else 999
    log.append(f"  Stall check: t_trip at stall ({I_stall:.0f}A) = {t_trip_stall:.1f}s vs t_stall_hot = {t_stall_hot}s")
    if t_trip_stall > t_stall_hot:
        flags.append(f"❌ ERROR: Motor stall protection insufficient — breaker trips in {t_trip_stall:.1f}s but motor can only withstand {t_stall_hot}s hot. Add dedicated motor protection relay.")
        s.constraints_passed = False
    else:
        log.append(f"  ✅ Motor stall protection: trips in {t_trip_stall:.1f}s < {t_stall_hot}s")

    s.tr = tr_s

    # M-5: Isd = I_start × 1.1 (just above starting current)
    log.append(f"\n═══ RULE M-5: Short-Time Pickup (Isd) ═══")
    Isd_calc     = I_start_asym * 1.1
    Isd_mult_calc = Isd_calc / In
    Isd_taps     = oem_profile.get("Isd", {}).get("tap_steps", [1.5,2,3,4,5,6,8,10])
    Isd_mult_snapped, _ = snap_to_tap(Isd_mult_calc, Isd_taps, snap_up=True)
    Isd_A = Isd_mult_snapped * In

    tsd_options = oem_profile.get("tsd", {}).get("options_ms", [100,200,300,400])
    tsd_s = snap_to_time_option(0.1, tsd_options, snap_up=True)

    log.append(f"  Isd = 1.1×I_start_asym = 1.1×{I_start_asym:.0f} = {Isd_calc:.0f} → {Isd_mult_snapped:.1f}×{In:.0f} = {Isd_A:.0f} A")
    log.append(f"  tsd = {tsd_s*1000:.0f}ms (minimum — final feeder)")
    s.Isd = Isd_A
    s.Isd_mult = Isd_mult_snapped
    s.tsd = tsd_s
    s.S_I2t = False  # Definite time for motor feeders (fault, not generator decay)

    # M-6: Ii = 12-15 × In_motor
    log.append(f"\n═══ RULE M-6: Instantaneous (Ii) ═══")
    Ii_calc = 12.0 * In_motor  # Well above starting current
    Ii_mult_calc = Ii_calc / In
    Ii_taps = [t for t in oem_profile.get("Ii", {}).get("tap_steps", [2,4,6,8,10,12,"OFF"]) if isinstance(t, (int, float))]
    Ii_mult_snapped, _ = snap_to_tap(Ii_mult_calc, Ii_taps, snap_up=True)
    Ii_A = Ii_mult_snapped * In

    log.append(f"  Ii = 12×In_motor = 12×{In_motor:.0f} = {Ii_calc:.0f} → {Ii_mult_snapped:.0f}×{In:.0f} = {Ii_A:.0f} A")
    log.append(f"  Rationale: Above asymmetrical start ({I_start_asym:.0f}A), trips on motor terminal fault")

    # Check: Ii > k_inrush × In_motor (to avoid trip on start spike)
    inrush_check = k_start * k_asym * In_motor
    if Ii_A <= inrush_check:
        flags.append(f"⚠️ ADVISORY: Ii ({Ii_A:.0f}A) ≤ motor start spike ({inrush_check:.0f}A) — may nuisance trip on DOL start")

    s.Ii = Ii_A
    s.Ii_mult = Ii_mult_snapped

    # Ground fault
    if device.has_G_function and oem_profile.get("has_G", True):
        Ig_taps = oem_profile.get("Ig", {}).get("tap_steps", [0.2,0.3,0.4,0.5])
        Ig_mult_snapped, _ = snap_to_tap(0.3, Ig_taps, snap_up=False)
        tg_options = oem_profile.get("tg", {}).get("options_ms", [100])
        tg_s = snap_to_time_option(0.1, tg_options, snap_up=True)
        s.Ig = Ig_mult_snapped * In
        s.Ig_mult = Ig_mult_snapped
        s.tg = tg_s
    else:
        s.Ig = s.Ig_mult = s.tg = 0.0

    return s


# ═══════════════════════════════════════════════════════════════════════════════
# CABLE ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

def calculate_cable_params(
    params: dict,
    upstream_Isc_A: float,
    V_system_V: float = 433,
) -> dict:
    """
    Calculate cable impedance, downstream Isc, and thermal withstand.
    Rules C-1 through C-4 per IEC 60364-5-54.

    Returns:
        Dict with cable results including downstream_Isc_A, t_max_clearance_s,
        Z_cable, flags
    """
    log = []
    flags = []

    length_m       = params.get("length_m", 50)
    cross_mm2      = params.get("cross_section_mm2", 95)
    conductor      = params.get("conductor", "Copper")
    insulation     = params.get("insulation", "XLPE")
    num_parallel   = params.get("num_parallel", 1)

    log.append("═══ RULE C-1: Cable Impedance ═══")
    R, X, Z = calc_cable_impedance(length_m, cross_mm2, conductor, insulation, num_parallel)
    log.append(f"  Cable: {length_m}m × {cross_mm2}mm² {conductor}/{insulation} × {num_parallel} parallel runs")
    log.append(f"  R = {R*1000:.2f}mΩ  X = {X*1000:.2f}mΩ  Z = {Z*1000:.2f}mΩ")

    log.append("\n═══ RULE C-2: Downstream Fault Current ═══")
    VLN_V    = V_system_V / math.sqrt(3)
    Z_source = VLN_V / (upstream_Isc_A if upstream_Isc_A > 0 else 1.0)  # Back-calculate source impedance
    downstream_Isc = calc_Isc_end_of_cable(VLN_V, Z_source, Z)
    log.append(f"  VLN = {VLN_V:.1f}V  Z_source = {Z_source*1000:.2f}mΩ  Z_cable = {Z*1000:.2f}mΩ")
    log.append(f"  Isc_end = {VLN_V:.1f} / ({Z_source*1000:.2f}+{Z*1000:.2f})mΩ = {downstream_Isc:.0f} A")

    log.append("\n═══ RULE C-3: Cable Thermal Withstand ═══")
    # Use fault current at upstream end (worst case)
    t_max = calc_cable_max_clearance_time(cross_mm2, upstream_Isc_A, conductor, insulation)
    log.append(f"  t_max = (A×k/Isc)² = ({cross_mm2}×{CABLE_DEFAULTS[f'k_{conductor.lower()}_{insulation.upper()}']}/{upstream_Isc_A:.0f})² = {t_max:.3f}s")

    log.append("\n═══ RULE C-4: Protection Adequacy ═══")
    if upstream_Isc_A > 0:
        log.append(f"  Upstream breaker must clear {upstream_Isc_A:.0f}A within {t_max:.3f}s")
        if t_max < 0.05:
            flags.append(f"❌ ERROR: Cable thermal limit {t_max*1000:.0f}ms is critically low — cable may be undersized for fault level {upstream_Isc_A/1000:.1f}kA. Increase cross-section.")
        elif t_max < 0.1:
            flags.append(f"⚠️ WARNING: Cable thermal limit {t_max*1000:.0f}ms — verify upstream breaker clears within this time (use arc flash study)")
        else:
            log.append(f"  ✅ Cable thermal withstand: {t_max*1000:.0f}ms — adequate for standard breaker operation")

    return {
        "R_ohm": R,
        "X_ohm": X,
        "Z_ohm": Z,
        "downstream_Isc_A": downstream_Isc,
        "t_max_clearance_s": t_max,
        "calculation_log": log,
        "flags": flags,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# STATIC LOAD ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

def calculate_load_settings(
    params: dict,
    device: ProtectiveDevice,
    hierarchy_level: int = 4,
    upstream_Isc_A: float = 0.0,
) -> LSIGSettings:
    """
    Calculate LSIG settings for static/generic load feeder.
    Rules L-1 through L-4 per IEC 60364, IEC 60947-2.
    """
    s = LSIGSettings()
    log = s.calculation_log
    flags = s.flags
    In = device.rated_current_In

    log.append("═══ RULE L-1: Load Base Calculations ═══")

    load_kw  = params.get("load_kw", 100)
    pf       = params.get("pf", 0.9)
    V_V      = params.get("V_V", 415)
    load_type = params.get("load_type", "IT Load")

    I_load = (load_kw * 1000.0) / (math.sqrt(3) * V_V * pf)
    log.append(f"  I_load = {load_kw}kW / (√3×{V_V}×{pf}) = {I_load:.1f} A")

    s.In_device  = In
    s.Isc_at_bus = upstream_Isc_A

    # OEM profile
    make = device.make
    trip_unit = device.trip_unit
    oem_profile = OEM_TOLERANCE_BANDS.get(make, {}).get(trip_unit, {})

    # L-2: Ir
    log.append("\n═══ RULE L-2: Long-Time Pickup (Ir) ═══")
    Ir_calc = I_load * 1.05  # 5% margin
    Ir_mult_calc = Ir_calc / In
    Ir_taps = oem_profile.get("Ir", {}).get("tap_steps", [0.4,0.5,0.6,0.7,0.8,0.9,1.0])
    Ir_mult_snapped, _ = snap_to_tap(Ir_mult_calc, Ir_taps, snap_up=True)
    Ir_A = Ir_mult_snapped * In

    log.append(f"  Ir = 1.05×I_load = {Ir_calc:.0f} → {Ir_mult_snapped:.2f}×{In:.0f} = {Ir_A:.0f} A")
    s.Ir = Ir_A
    s.Ir_mult = Ir_mult_snapped
    s.I2t_mode = "IN"

    tr_options = oem_profile.get("tr", {}).get("options_sec", [4,8,12,16])
    s.tr = snap_to_time_option(4.0 if hierarchy_level >= 3 else 8.0, tr_options, snap_up=False)

    # L-3: Isd and tsd
    log.append("\n═══ RULE L-3: Short-Time Settings ═══")
    Isd_calc = 5.0 * Ir_A  # Standard 5×In for load feeders
    Isd_mult_calc = Isd_calc / In
    Isd_taps = oem_profile.get("Isd", {}).get("tap_steps", [1.5,2,3,4,5,6,8,10])
    Isd_mult_snapped, _ = snap_to_tap(Isd_mult_calc, Isd_taps, snap_up=True)
    Isd_A = Isd_mult_snapped * In

    tsd_options = oem_profile.get("tsd", {}).get("options_ms", [100,200,300])
    tsd_s = snap_to_time_option(0.1, tsd_options, snap_up=True)  # Minimum at load end

    log.append(f"  Isd = 5×Ir = 5×{Ir_A:.0f} = {Isd_calc:.0f} → {Isd_mult_snapped:.1f}×{In:.0f} = {Isd_A:.0f} A")
    log.append(f"  tsd = {tsd_s*1000:.0f}ms (minimum, final load feeder)")
    s.Isd = Isd_A
    s.Isd_mult = Isd_mult_snapped
    s.tsd = tsd_s

    # L-4: Instantaneous (ENABLED at final load feeder)
    log.append("\n═══ RULE L-4: Instantaneous (Ii) ═══")
    log.append("  Instantaneous ENABLED — final load feeder, no downstream protective devices")

    # Typical: 8-12×In for load feeders, must trip on minimum fault
    Ii_mult_calc = 8.0
    Ii_taps = [t for t in oem_profile.get("Ii", {}).get("tap_steps", [2,4,6,8,10,12,"OFF"]) if isinstance(t, (int, float))]
    if Ii_taps:
        Ii_mult_snapped, _ = snap_to_tap(Ii_mult_calc, Ii_taps, snap_up=False)
    else:
        Ii_mult_snapped = 8.0
    Ii_A = Ii_mult_snapped * In

    log.append(f"  Ii = {Ii_mult_snapped:.0f}×{In:.0f} = {Ii_A:.0f} A")

    # Verify Ii < minimum fault current (must trip)
    if upstream_Isc_A > 0 and Ii_A > upstream_Isc_A:
        flags.append(f"⚠️ WARNING: Ii ({Ii_A:.0f}A) > minimum fault current at bus ({upstream_Isc_A:.0f}A) — instantaneous may not operate on end-of-cable faults. Reduce cable length or lower Ii.")

    s.Ii = Ii_A
    s.Ii_mult = Ii_mult_snapped

    # Ground fault
    if device.has_G_function and oem_profile.get("has_G", True):
        Ig_taps = oem_profile.get("Ig", {}).get("tap_steps", [0.2,0.3,0.4,0.5])
        Ig_mult_snapped, _ = snap_to_tap(0.3, Ig_taps, snap_up=False)
        tg_options = oem_profile.get("tg", {}).get("options_ms", [100])
        tg_s = snap_to_time_option(0.1, tg_options, snap_up=True)
        s.Ig = Ig_mult_snapped * In
        s.Ig_mult = Ig_mult_snapped
        s.tg = tg_s
    else:
        s.Ig = s.Ig_mult = s.tg = 0.0

    # Load type specific advisory
    if load_type == "IT Load":
        flags.append("ℹ️ INFO: IT Load — ensure UPS output fault current is sufficient to trip this breaker's instantaneous in static mode (verify UPS short-circuit spec)")

    log.append(f"\n  Final: Ir={s.Ir:.0f}A  Isd={s.Isd:.0f}A  Ii={s.Ii:.0f}A  tsd={s.tsd*1000:.0f}ms")
    return s

"""engine/ups_engine.py — UPS LSIG Rules U-1 to U-6"""
import math
from core.models import LSIGSettings, ProtectiveDevice
from core.constants import UPS_DEFAULTS
from engine.base_calculator import calc_InLV, snap_to_tap, snap_to_time_option
from engine.oem_profiles import get_ir_taps, get_tr_options, get_isd_taps, get_tsd_options_s, get_ig_taps, get_tg_options_s


def calc_ups_settings(
    params: dict,
    device: ProtectiveDevice,
    hierarchy_level: int = 2,
    is_bypass: bool = False,
    bus_Isc_max_A: float = None,
) -> LSIGSettings:
    """UPS LSIG calculation — Rules U-1 to U-6."""
    s = LSIGSettings()
    log = s.calculation_log
    flags = s.flags

    kva          = params.get("kva", 800)
    V_out        = params.get("V_out", 415)
    fault_mult   = params.get("static_fault_multiplier", UPS_DEFAULTS["static_fault_multiplier"])

    In_cb = device.rated_current_In
    make  = device.make
    tu    = device.trip_unit

    # U-1: In_UPS
    In_UPS = calc_InLV(kva, V_out)
    log.append(f"U-1 | In_UPS = {kva}×1000 / (√3×{V_out}) = {In_UPS:.1f}A")

    # U-2: Static fault current (inverter limited)
    I_static_fault = fault_mult * In_UPS
    log.append(f"U-2 | I_static_fault = {fault_mult}×{In_UPS:.1f} = {I_static_fault:.1f}A (inverter limited)")
    log.append(f"U-2 | Mode: {'BYPASS (mains fault level)' if is_bypass else 'STATIC INVERTER (limited)'}")

    # U-3: Critical check — downstream device must trip within UPS fault current
    flags.append(f"🟡 U-3: Downstream MCB/MCCB Isd/Ii MUST be ≤ {I_static_fault:.0f}A (UPS static fault limit) — verify with UPS OEM")
    if not is_bypass:
        flags.append("🔵 U-3: Dual-mode coordination required — verify settings for BOTH inverter and bypass modes")

    # U-5: Ir
    ir_taps  = get_ir_taps(make, tu)
    Ir_mult  = snap_to_tap(In_UPS / In_cb, ir_taps)
    Ir       = Ir_mult * In_cb
    tr_req   = 12.0 if kva >= 500 else 8.0
    tr_opts  = get_tr_options(make, tu)
    tr       = snap_to_time_option(tr_req, tr_opts)

    log.append(f"U-5 | Ir = {Ir_mult}×{In_cb} = {Ir:.1f}A, tr = {tr}s")
    s.Ir = Ir
    s.Ir_mult = Ir_mult
    s.tr = tr
    s.I2t_mode = "IN"

    # Isd
    isd_taps = get_isd_taps(make, tu)
    if is_bypass and bus_Isc_max_A:
        Isd_calc = 3.0 * In_UPS
        log.append(f"U-4 | Bypass mode — Isd based on mains fault. Isd = 3×{In_UPS:.1f} = {Isd_calc:.1f}A")
    else:
        Isd_calc = min(1.5 * In_UPS, I_static_fault * 0.8)
        log.append(f"U-4 | Static mode — Isd capped at 80% of static fault: {Isd_calc:.1f}A")

    Isd_mult = snap_to_tap(Isd_calc / In_cb, isd_taps)
    Isd      = Isd_mult * In_cb

    tsd_opts = get_tsd_options_s(make, tu)
    tsd_map  = {0: 0.4, 1: 0.3, 2: 0.2, 3: 0.1}
    tsd      = snap_to_time_option(tsd_map.get(hierarchy_level, 0.3), tsd_opts)

    log.append(f"U | Isd = {Isd_mult}×{In_cb} = {Isd:.1f}A, tsd = {tsd*1000:.0f}ms")
    s.Isd = Isd
    s.Isd_mult = Isd_mult
    s.tsd = tsd

    # U-6: Ii = OFF for static inverter feeders
    if not is_bypass:
        s.Ii     = "OFF"
        s.Ii_mult = "OFF"
        log.append("U-6 | Ii = OFF — static inverter mode; instantaneous not reliable")
    else:
        flags.append("🟡 U-4: Bypass mode — instantaneous may be enabled; set above inrush, verify with bypass Isc")

    # Ig
    ig_taps = get_ig_taps(make, tu)
    Ig_mult = snap_to_tap(0.3, ig_taps)
    Ig      = Ig_mult * In_cb
    tg_opts = get_tg_options_s(make, tu)
    tg      = snap_to_time_option(0.2, tg_opts)
    s.Ig = Ig; s.Ig_mult = Ig_mult; s.tg = tg
    log.append(f"U | Ig = {Ig_mult}×{In_cb} = {Ig:.1f}A, tg = {tg*1000:.0f}ms")

    return s

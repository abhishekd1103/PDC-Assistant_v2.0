"""engine/load_engine.py — Static/Generic load rules L-1 to L-4"""
import math
from core.models import LSIGSettings, ProtectiveDevice
from engine.base_calculator import snap_to_tap, snap_to_time_option
from engine.oem_profiles import get_ir_taps, get_tr_options, get_isd_taps, get_tsd_options_s, get_ig_taps, get_tg_options_s


def calc_load_settings(
    params: dict,
    device: ProtectiveDevice,
    hierarchy_level: int = 4,
    Isc_at_terminals_A: float = None,
) -> LSIGSettings:
    """Static/generic load LSIG settings."""
    s = LSIGSettings()
    log = s.calculation_log
    flags = s.flags

    kW   = params.get("kW", 100)
    V    = params.get("VLV_V", 415)
    pf   = params.get("pf", 0.9)

    In_cb = device.rated_current_In
    make  = device.make
    tu    = device.trip_unit

    # L-1: In_load
    In_load = (kW * 1000) / (math.sqrt(3) * V * pf)
    log.append(f"L-1 | In_load = {kW}×1000/(√3×{V}×{pf}) = {In_load:.1f}A")

    # L-2: Ir
    ir_taps = get_ir_taps(make, tu)
    Ir_mult = snap_to_tap(In_load / In_cb, ir_taps)
    Ir      = Ir_mult * In_cb
    log.append(f"L-2 | Ir = {Ir_mult}×{In_cb} = {Ir:.1f}A")
    s.Ir = Ir; s.Ir_mult = Ir_mult

    # tr — final feeder, minimum
    tr_opts = get_tr_options(make, tu)
    tr      = snap_to_time_option(4.0, tr_opts)
    s.tr = tr
    s.I2t_mode = "IN"
    log.append(f"L-2 | tr = {tr}s (final feeder minimum)")

    # L-3: Isd
    isd_taps = get_isd_taps(make, tu)
    Isd_calc = 5.0 * In_load
    Isd_mult = snap_to_tap(Isd_calc / In_cb, isd_taps)
    Isd      = Isd_mult * In_cb

    tsd_opts = get_tsd_options_s(make, tu)
    tsd      = snap_to_time_option(0.1, tsd_opts)
    log.append(f"L-3 | Isd = {Isd_mult}×{In_cb} = {Isd:.1f}A, tsd = {tsd*1000:.0f}ms")
    s.Isd = Isd; s.Isd_mult = Isd_mult; s.tsd = tsd

    # L-4: Ii — enabled at final feeder if no downstream protection
    if hierarchy_level >= 3 and Isc_at_terminals_A:
        Ii_calc = 0.8 * Isc_at_terminals_A
        Ii_mult = snap_to_tap(Ii_calc / In_cb, isd_taps)
        Ii      = Ii_mult * In_cb
        log.append(f"L-4 | Ii = {Ii_mult}×{In_cb} = {Ii:.1f}A (80% Isc_terminal)")
        s.Ii = Ii; s.Ii_mult = Ii_mult
        flags.append("🟢 L-4: Instantaneous enabled — final feeder, no downstream protection")
    else:
        s.Ii = "OFF"; s.Ii_mult = "OFF"

    # Ig
    ig_taps = get_ig_taps(make, tu)
    Ig_mult = snap_to_tap(0.3, ig_taps)
    Ig      = Ig_mult * In_cb
    tg_opts = get_tg_options_s(make, tu)
    tg      = snap_to_time_option(0.1, tg_opts)
    s.Ig = Ig; s.Ig_mult = Ig_mult; s.tg = tg

    return s

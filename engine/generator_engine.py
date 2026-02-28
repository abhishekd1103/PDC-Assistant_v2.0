"""
engine/generator_engine.py — Generator LSIG Rules G-1 to G-6
Standards: IEC 60034, IEC 60947-2
"""
import math
from core.models import LSIGSettings, ProtectiveDevice
from core.constants import GENERATOR_DEFAULTS
from engine.base_calculator import calc_InLV, snap_to_tap, snap_to_time_option
from engine.oem_profiles import get_ir_taps, get_tr_options, get_isd_taps, get_tsd_options_s, get_tg_options_s, get_ig_taps


def calc_generator_settings(
    params: dict,
    device: ProtectiveDevice,
    hierarchy_level: int = 0,
) -> LSIGSettings:
    """Generator LSIG settings — G-1 to G-6."""
    s = LSIGSettings()
    log = s.calculation_log
    flags = s.flags

    kva      = params.get("kva", 1000)
    VLV_V    = params.get("VLV_V", 433)
    pf       = params.get("pf", GENERATOR_DEFAULTS["pf"])
    Xd_sub   = params.get("Xd_subtransient_pct", GENERATOR_DEFAULTS["Xd_subtransient_pct"])
    Xd_trans = params.get("Xd_transient_pct", GENERATOR_DEFAULTS["Xd_transient_pct"])
    T_sub    = params.get("T_subtransient_sec", GENERATOR_DEFAULTS["T_subtransient_sec"])

    In_cb = device.rated_current_In
    make  = device.make
    tu    = device.trip_unit

    # G-1: In_G
    In_G = calc_InLV(kva, VLV_V)
    log.append(f"G-1 | In_G = {kva}×1000 / (√3×{VLV_V}) = {In_G:.1f}A")

    # G-2: Fault currents
    I_subtrans = In_G / (Xd_sub / 100.0)
    I_trans    = In_G / (Xd_trans / 100.0)
    log.append(f"G-2 | I_subtransient = {In_G:.1f}/({Xd_sub}/100) = {I_subtrans:.1f}A = {I_subtrans/1000:.2f}kA")
    log.append(f"G-2 | I_transient    = {In_G:.1f}/({Xd_trans}/100) = {I_trans:.1f}A")
    log.append(f"G-2 | Sub-transient duration ≈ {T_sub*1000:.0f}ms — fault current decays rapidly")

    # G-3: FORCE I²t = IN (inverse) for S function
    s.I2t_mode = "IN"
    log.append("G-3 | I²t mode FORCED to IN (inverse) — generator fault current decays rapidly")
    flags.append("🟡 G-3: I²t=IN mandatory — definite-time S may fail if current decays below Isd")

    # G-4: Ir = In_G × 1.0 (no overloading generator)
    ir_taps   = get_ir_taps(make, tu)
    Ir_mult   = snap_to_tap(In_G / In_cb, ir_taps)
    Ir        = Ir_mult * In_cb
    log.append(f"G-4 | Ir = 1.0×{In_G:.1f}A → {Ir_mult}×{In_cb} = {Ir:.1f}A (snapped)")
    s.Ir = Ir
    s.Ir_mult = Ir_mult

    # G-5: tr = 12-16s, verify vs generator thermal curve
    tr_req     = 16.0 if kva >= 1000 else 12.0
    tr_options = get_tr_options(make, tu)
    tr         = snap_to_time_option(tr_req, tr_options)
    log.append(f"G-5 | tr = {tr}s (snapped from {tr_req}s)")
    s.tr = tr

    # G-6: Ii = OFF — generator cannot sustain high fault current
    s.Ii     = "OFF"
    s.Ii_mult = "OFF"
    log.append("G-6 | Ii = OFF — generator sub-transient fault decays; instantaneous unreliable")
    flags.append("🟡 G-6: Instantaneous DISABLED — sub-transient current collapses below pickup rapidly")

    # Isd — set below sub-transient, above rated
    isd_taps  = get_isd_taps(make, tu)
    Isd_calc  = I_subtrans * 0.85   # 85% of sub-transient as upper limit
    Isd_min   = 3.0 * In_G          # Must be ≥ 3×FLA
    Isd_final = max(Isd_min, min(Isd_calc, I_subtrans * 0.90))
    Isd_mult  = snap_to_tap(Isd_final / In_cb, isd_taps)
    Isd       = Isd_mult * In_cb

    if Isd > I_subtrans:
        flags.append(f"🔴 G-5: Isd {Isd:.0f}A > I_sub {I_subtrans:.0f}A — S function will not operate on generator fault!")
        s.constraints_passed = False

    tsd_options = get_tsd_options_s(make, tu)
    tsd_map     = {0: 0.4, 1: 0.3, 2: 0.2, 3: 0.1}
    tsd         = snap_to_time_option(tsd_map.get(hierarchy_level, 0.4), tsd_options)

    log.append(f"G-5 | Isd = {Isd_mult}×{In_cb} = {Isd:.1f}A, tsd = {tsd*1000:.0f}ms")
    s.Isd = Isd
    s.Isd_mult = Isd_mult
    s.tsd = tsd

    # Ig
    ig_taps = get_ig_taps(make, tu)
    Ig_mult = snap_to_tap(0.2, ig_taps)
    Ig      = Ig_mult * In_cb
    tg_opts = get_tg_options_s(make, tu)
    tg      = snap_to_time_option(0.2, tg_opts)
    log.append(f"G | Ig = {Ig_mult}×{In_cb} = {Ig:.1f}A, tg = {tg*1000:.0f}ms")
    s.Ig = Ig
    s.Ig_mult = Ig_mult
    s.tg = tg

    return s

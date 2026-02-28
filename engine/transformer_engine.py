"""
engine/transformer_engine.py — Transformer LSIG Rules T-1 to T-8
Standards: IEC 60076-5, IEEE C57.109, IEC 60947-2
"""
import math
from core.models import LSIGSettings, ProtectiveDevice
from core.constants import TRANSFORMER_DEFAULTS
from engine.base_calculator import (
    calc_InLV, calc_Isc_max, calc_TX_damage_curve_time,
    snap_to_tap, snap_to_time_option
)
from engine.oem_profiles import get_ir_taps, get_tr_options, get_isd_taps, get_tsd_options_s, get_ig_taps, get_tg_options_s


def calc_transformer_settings(
    params: dict,
    device: ProtectiveDevice,
    hierarchy_level: int = 0,
) -> LSIGSettings:
    """Full LSIG for transformer incomer (T-1 to T-8). IEEE C57.109 / IEC 60076-5."""
    s = LSIGSettings()
    log = s.calculation_log
    flags = s.flags

    In_cb = device.rated_current_In
    make  = device.make
    tu    = device.trip_unit

    # ── T-1: Base quantities ─────────────────────────────────────────────
    kva        = params.get("kva", 2500)
    VLV_V      = params.get("VLV_V", 433)
    Usc_pct    = params.get("Usc_pct", TRANSFORMER_DEFAULTS["Usc_pct_by_kva"].get(kva, 6.5))
    k_inrush   = params.get("k_inrush", TRANSFORMER_DEFAULTS["k_inrush"])
    t_inrush   = params.get("t_inrush_sec", TRANSFORMER_DEFAULTS["t_inrush_sec"])
    t_sc_rated = params.get("t_sc_rated_sec", TRANSFORMER_DEFAULTS["t_sc_rated_sec"])
    k_asym     = params.get("k_asym_factor", TRANSFORMER_DEFAULTS["k_asym_factor"])

    InLV    = calc_InLV(kva, VLV_V)
    Isc_max = calc_Isc_max(InLV, Usc_pct)
    I_inrush = k_inrush * InLV * k_asym

    log.append(f"T-1 | InLV = {kva}×1000/(√3×{VLV_V}) = {InLV:.0f}A")
    log.append(f"T-1 | Usc={Usc_pct}% → Isc_max = {Isc_max:.0f}A = {Isc_max/1000:.2f}kA")
    log.append(f"T-1 | Inrush = {k_inrush}×{InLV:.0f}×{k_asym} = {I_inrush:.0f}A  (dur={t_inrush}s)")

    # ── T-2: Ir ──────────────────────────────────────────────────────────
    Ir_taps = get_ir_taps(make, tu)
    Ir_mult = snap_to_tap(InLV * 1.02 / In_cb, Ir_taps)
    Ir = Ir_mult * In_cb
    log.append(f"T-2 | Ir = {Ir_mult:.2f}×{In_cb:.0f} = {Ir:.0f}A  (1.02×InLV={InLV*1.02:.0f}A snapped ↑)")
    s.Ir = Ir
    s.Ir_mult = Ir_mult

    # ── T-3: tr — verify BELOW TX damage curve at 3×InLV ────────────────
    # Per IEEE C57.109: t_damage = (Isc_max/I)² × t_sc_rated
    # At 3×InLV: this is in the overload→fault transition region
    if kva >= 2000:
        tr_base = 16.0
    elif kva >= 1000:
        tr_base = 12.0
    else:
        tr_base = 8.0

    tr_opts = get_tr_options(make, tu)
    tr = snap_to_time_option(tr_base, tr_opts)

    # Verify at 3×InLV
    I_check3 = 3.0 * InLV
    t_dmg3   = calc_TX_damage_curve_time(Isc_max, I_check3, t_sc_rated)
    log.append(f"T-3 | tr={tr}s (base {tr_base}s, taps {tr_opts})")
    log.append(f"T-3 | TX damage at 3×InLV ({I_check3:.0f}A) = {t_dmg3:.1f}s  (IEEE C57.109)")

    # The L-function at 3×InLV trips at: tr × (6/(3×InLV/Ir))²  (I²t=IN @6×Ir reference)
    # For I²t mode, trip time at I = tr × (I_ref/I)² where I_ref=6×Ir
    I_ref = 6.0 * Ir
    t_L_at_3xInLV = tr * (I_ref / I_check3) ** 2 if I_check3 < I_ref else tr * 0.1
    log.append(f"T-3 | L-function trip time at 3×InLV ≈ {t_L_at_3xInLV:.1f}s (I²t=IN, ref=6×Ir)")

    if t_L_at_3xInLV > t_dmg3:
        flags.append(f"🟡 T-3: L-trip at 3×InLV ({t_L_at_3xInLV:.0f}s) > TX damage ({t_dmg3:.0f}s) — S-function will protect at these currents")
    else:
        log.append(f"T-3 | ✅ L-function clears before TX damage at 3×InLV")
    s.tr = tr
    s.I2t_mode = "IN"

    # ── T-4: Isd ─────────────────────────────────────────────────────────
    Isd_6Ir      = 6.0 * Ir
    Isd_inrush   = 1.1 * I_inrush
    Isd_calc     = max(Isd_6Ir, Isd_inrush)
    Isd_cap      = 0.90 * Isc_max

    isd_taps  = get_isd_taps(make, tu)
    Isd_mult  = snap_to_tap(min(Isd_calc, Isd_cap) / In_cb, isd_taps)
    Isd = Isd_mult * In_cb

    log.append(f"T-4 | Isd_6Ir={Isd_6Ir:.0f}A | Isd_inrush={Isd_inrush:.0f}A → calc={Isd_calc:.0f}A")
    log.append(f"T-4 | 90%×Isc_max cap={Isd_cap:.0f}A → Isd={Isd_mult:.1f}×{In_cb:.0f}={Isd:.0f}A")

    if I_inrush > Isd:
        flags.append(f"🟡 T-4: Inrush ({I_inrush:.0f}A) > Isd ({Isd:.0f}A) — I²t=IN mode ESSENTIAL to ride through inrush")

    s.Isd = Isd
    s.Isd_mult = Isd_mult

    # ── T-5: tsd — hierarchy grading ─────────────────────────────────────
    tsd_req_map = {0: 0.4, 1: 0.3, 2: 0.2, 3: 0.1}
    tsd_req     = tsd_req_map.get(hierarchy_level, 0.4)
    tsd_opts    = get_tsd_options_s(make, tu)
    tsd = snap_to_time_option(tsd_req, tsd_opts)

    # Icw check: breaker must carry Isc for tsd duration
    Icw_A = device.Icw * 1000
    if Isc_max > Icw_A:
        flags.append(f"🔴 T-5: Isc_max {Isc_max/1000:.1f}kA > Icw {device.Icw}kA — BREAKER WITHSTAND EXCEEDED. Upgrade breaker.")
        s.constraints_passed = False
    else:
        log.append(f"T-5 | ✅ Icw {device.Icw}kA ≥ Isc {Isc_max/1000:.2f}kA for tsd={tsd*1000:.0f}ms")

    # TX damage at Isc_max must be ≥ tsd (can the TX survive tsd at full fault?)
    t_dmg_Isc = calc_TX_damage_curve_time(Isc_max, Isc_max, t_sc_rated)
    log.append(f"T-5 | TX damage at Isc_max = {t_dmg_Isc:.1f}s | tsd = {tsd*1000:.0f}ms → {'✅ OK' if tsd <= t_dmg_Isc else '⚠️'}")
    if tsd > t_dmg_Isc:
        flags.append(f"🟡 T-5: tsd {tsd*1000:.0f}ms > TX damage {t_dmg_Isc*1000:.0f}ms at Isc_max — minimize tsd or verify TX mechanical withstand")

    s.tsd = tsd

    # ── T-6: Ii = OFF (Rule P-1) ─────────────────────────────────────────
    s.Ii = "OFF"; s.Ii_mult = "OFF"
    log.append("T-6 | Ii = OFF — Rule P-1: Instantaneous disabled for transformer incomer")

    # ── T-7: Ig ───────────────────────────────────────────────────────────
    ig_taps  = get_ig_taps(make, tu)
    Ig_mult  = snap_to_tap(0.3, ig_taps)
    Ig       = Ig_mult * In_cb
    tg_opts  = get_tg_options_s(make, tu)
    tg_map   = {0: 0.3, 1: 0.2, 2: 0.1}
    tg       = snap_to_time_option(tg_map.get(hierarchy_level, 0.3), tg_opts)
    s.Ig = Ig; s.Ig_mult = Ig_mult; s.tg = tg
    log.append(f"T-7 | Ig={Ig_mult:.1f}×{In_cb:.0f}={Ig:.0f}A  tg={tg*1000:.0f}ms (TN-S, Rule P-5)")

    # ── T-8: ZSI advisory ────────────────────────────────────────────────
    if hierarchy_level <= 1:
        flags.append(f"🔵 T-8: ZSI recommended at Level {hierarchy_level} — faster fault clearing with maintained selectivity")

    log.append(f"T-8 | Complete. Constraints passed: {s.constraints_passed}")
    return s

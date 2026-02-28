"""
engine/coordination_checker.py — Full 4-method selectivity verification
IEC 60947-2, IEEE 242
"""
from core.models import LSIGSettings
from engine.oem_profiles import get_tolerance, get_cb_open_ms, is_time_asymmetric, has_zsi
from core.constants import IEC_GRADING


def check_selectivity(
    upstream_settings: LSIGSettings,
    downstream_settings: LSIGSettings,
    Isc_at_upstream: float,
    Isc_at_downstream: float,
    upstream_make: str,
    upstream_tu: str,
    downstream_make: str,
    downstream_tu: str,
    upstream_name: str = "Upstream",
    downstream_name: str = "Downstream",
) -> list:
    """
    Full selectivity check — 4 methods:
    1. Current selectivity
    2. Time selectivity (with OEM tolerance)
    3. Energy (I²t) selectivity
    4. ZSI advisory
    Returns list of result strings.
    """
    results = []
    grade_margin = IEC_GRADING["total_grade_margin_ms"] / 1000  # 0.15s

    # ── Method 1: CURRENT SELECTIVITY ──────────────────────────────────────
    results.append("━━━ Method 1: Current Selectivity ━━━")
    up_Isd  = upstream_settings.Isd
    up_tol  = get_tolerance(upstream_make, upstream_tu, "Isd")
    up_Isd_min = up_Isd * (1 - up_tol)

    if up_Isd_min > Isc_at_downstream:
        results.append(f"  ✅ CURRENT SELECTIVE: Upstream Isd_min ({up_Isd_min:.0f}A) > "
                       f"Isc_downstream ({Isc_at_downstream:.0f}A)")
    else:
        results.append(f"  ⚠️  NOT current selective: Upstream Isd_min ({up_Isd_min:.0f}A) ≤ "
                       f"Isc_downstream ({Isc_at_downstream:.0f}A) — relies on time selectivity")

    # ── Method 2: TIME SELECTIVITY ─────────────────────────────────────────
    results.append("━━━ Method 2: Time Selectivity ━━━")
    up_tsd     = upstream_settings.tsd
    dn_tsd     = downstream_settings.tsd
    up_tol_t   = get_tolerance(upstream_make, upstream_tu, "tsd")
    dn_tol_t   = get_tolerance(downstream_make, downstream_tu, "tsd")
    cb_open_s  = get_cb_open_ms(upstream_make, upstream_tu) / 1000
    asym       = is_time_asymmetric(upstream_make, upstream_tu)

    # Worst-case: upstream trips as fast as possible, downstream as slow as possible
    if asym:
        up_tsd_min = up_tsd * (1 - up_tol_t)  # Can only trip faster
    else:
        up_tsd_min = up_tsd * (1 - up_tol_t)

    dn_tsd_max   = dn_tsd * (1 + dn_tol_t)
    required_gap = dn_tsd_max + cb_open_s + grade_margin
    actual_gap   = up_tsd_min - dn_tsd_max

    results.append(f"  Up  tsd set={up_tsd*1000:.0f}ms, tol=±{up_tol_t*100:.0f}%, min={up_tsd_min*1000:.0f}ms {'(asymmetric)' if asym else ''}")
    results.append(f"  Dn  tsd set={dn_tsd*1000:.0f}ms, tol=±{dn_tol_t*100:.0f}%, max={dn_tsd_max*1000:.0f}ms")
    results.append(f"  CB open = {cb_open_s*1000:.0f}ms | Grade margin = {grade_margin*1000:.0f}ms")
    results.append(f"  Actual gap = {actual_gap*1000:.0f}ms | Required ≥ {grade_margin*1000:.0f}ms")

    if actual_gap >= grade_margin:
        results.append(f"  ✅ TIME SELECTIVE: Gap {actual_gap*1000:.0f}ms ≥ {grade_margin*1000:.0f}ms")
    elif actual_gap >= 0:
        results.append(f"  ⚠️  MARGINAL TIME SELECTIVITY: Gap {actual_gap*1000:.0f}ms — may fail under worst-case tolerance")
    else:
        results.append(f"  ❌ NOT TIME SELECTIVE: Up trips before Dn clears (gap={actual_gap*1000:.0f}ms) — COORDINATION FAILURE")

    # ── Method 3: ENERGY SELECTIVITY (I²t) ────────────────────────────────
    results.append("━━━ Method 3: I²t Energy Selectivity ━━━")
    if isinstance(upstream_settings.Ii, (int, float)) and upstream_settings.Ii != "OFF":
        Ii_up = float(upstream_settings.Ii)
        I2t_up_let = Ii_up**2 * (cb_open_s + grade_margin)
    else:
        I2t_up_let = Isc_at_upstream**2 * (up_tsd + grade_margin)

    if isinstance(downstream_settings.Ii, (int, float)) and downstream_settings.Ii != "OFF":
        Ii_dn = float(downstream_settings.Ii)
        I2t_dn_clear = Ii_dn**2 * get_cb_open_ms(downstream_make, downstream_tu) / 1000
    else:
        I2t_dn_clear = Isc_at_downstream**2 * (dn_tsd + get_cb_open_ms(downstream_make, downstream_tu)/1000)

    results.append(f"  Up let-through I²t ≈ {I2t_up_let/1e6:.2f} MA²s")
    results.append(f"  Dn clearing I²t   ≈ {I2t_dn_clear/1e6:.2f} MA²s")

    if I2t_up_let > I2t_dn_clear * 1.2:
        results.append("  ✅ ENERGY: Upstream let-through > Downstream clearing — I²t selective")
    else:
        results.append("  ⚠️  ENERGY: I²t margin marginal — verify with manufacturer TCC curves")

    # ── Method 4: ZSI ─────────────────────────────────────────────────────
    results.append("━━━ Method 4: ZSI (Zone Selective Interlocking) ━━━")
    up_zsi = has_zsi(upstream_make, upstream_tu)
    dn_zsi = has_zsi(downstream_make, downstream_tu)

    if up_zsi and dn_zsi:
        results.append(f"  🔵 ZSI AVAILABLE: Both {upstream_make}/{upstream_tu} and {downstream_make}/{downstream_tu} support ZSI")
        results.append("  🔵 ZSI RECOMMENDED: Enable for faster fault clearing with maintained selectivity")
        results.append("  🔵 ZSI benefit: Upstream clears in <100ms when downstream restraint drops")
    elif up_zsi or dn_zsi:
        results.append(f"  🟡 ZSI PARTIAL: Only one device supports ZSI — cannot implement")
    else:
        results.append("  ℹ️  ZSI not available for this OEM combination")

    return results


def check_transformer_damage_compliance(
    settings: LSIGSettings,
    InLV: float,
    Isc_max: float,
    t_sc_rated: float = 2.0,
) -> list:
    """Verify no settings exceed TX thermal damage curve."""
    from engine.base_calculator import calc_TX_damage_curve_time
    results = []
    results.append("━━━ Transformer Damage Curve Compliance ━━━")

    test_points = [2.0, 3.0, 5.0, 8.0, 10.0]
    for mult in test_points:
        I_test    = mult * InLV
        t_damage  = calc_TX_damage_curve_time(InLV, I_test, t_sc_rated)
        if I_test <= settings.Isd:
            t_cb = settings.tr
        else:
            t_cb = settings.tsd
        if t_cb <= t_damage:
            results.append(f"  ✅ At {mult}×InLV ({I_test:.0f}A): CB time {t_cb*1000:.0f}ms ≤ TX damage {t_damage*1000:.0f}ms")
        else:
            results.append(f"  ❌ At {mult}×InLV ({I_test:.0f}A): CB time {t_cb*1000:.0f}ms EXCEEDS TX damage {t_damage*1000:.0f}ms!")

    return results

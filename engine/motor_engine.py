"""engine/motor_engine.py — Motor LSIG Rules M-1 to M-6"""
import math
from core.models import LSIGSettings, ProtectiveDevice
from core.constants import MOTOR_DEFAULTS
from engine.base_calculator import snap_to_tap, snap_to_time_option
from engine.oem_profiles import get_ir_taps, get_tr_options, get_isd_taps, get_tsd_options_s, get_ig_taps, get_tg_options_s


def calc_motor_settings(
    params: dict,
    device: ProtectiveDevice,
    hierarchy_level: int = 3,
    Isc_at_terminals_A: float = None,
) -> LSIGSettings:
    """Motor LSIG — M-1 to M-6."""
    s = LSIGSettings()
    log = s.calculation_log
    flags = s.flags

    kW      = params.get("kW", 100)
    V       = params.get("VLV_V", 415)
    pf      = params.get("pf", MOTOR_DEFAULTS["pf"])
    eff     = params.get("efficiency", MOTOR_DEFAULTS["efficiency"])
    SF      = params.get("SF", MOTOR_DEFAULTS["SF"])
    method  = params.get("starting_method", "DOL")

    k_start_map = {
        "DOL": MOTOR_DEFAULTS["k_start_DOL"],
        "Soft Starter": MOTOR_DEFAULTS["k_start_SS"],
        "VFD": MOTOR_DEFAULTS["k_start_VFD"],
        "Star-Delta": MOTOR_DEFAULTS["k_start_StarDelta"],
    }
    k_start = k_start_map.get(method, 6.5)
    k_asym  = MOTOR_DEFAULTS["k_asym_DOL"] if method == "DOL" else 1.0
    t_start = params.get("t_start_sec", MOTOR_DEFAULTS["t_start_sec"])
    t_stall = params.get("t_stall_hot_sec", MOTOR_DEFAULTS["t_stall_hot_sec"])

    In_cb = device.rated_current_In
    make  = device.make
    tu    = device.trip_unit

    # M-1: In_motor
    In_motor = (kW * 1000) / (math.sqrt(3) * V * pf * eff)
    log.append(f"M-1 | In_motor = {kW}×1000/(√3×{V}×{pf}×{eff}) = {In_motor:.1f}A")

    # M-2: Starting current
    I_start      = k_start * In_motor
    I_start_asym = I_start * k_asym
    log.append(f"M-2 | I_start = {k_start}×{In_motor:.1f} = {I_start:.1f}A ({method})")
    log.append(f"M-2 | I_start_asym = {k_asym}×{I_start:.1f} = {I_start_asym:.1f}A")

    # M-3: Ir
    ir_taps = get_ir_taps(make, tu)
    Ir_calc = (In_motor * SF) / In_cb
    Ir_mult = snap_to_tap(Ir_calc, ir_taps)
    Ir      = Ir_mult * In_cb
    log.append(f"M-3 | Ir = {Ir_mult}×{In_cb} = {Ir:.1f}A (SF={SF})")
    s.Ir = Ir
    s.Ir_mult = Ir_mult

    # M-4: tr above starting curve
    tr_req   = 16.0  # conservative default for motors
    tr_opts  = get_tr_options(make, tu)
    tr       = snap_to_time_option(tr_req, tr_opts)
    # TCC at I_start must be > t_start; at I_stall must be < t_stall
    log.append(f"M-4 | tr = {tr}s | t_start={t_start}s | t_stall_hot={t_stall}s")
    log.append(f"M-4 | Verify: TCC at {I_start:.0f}A > {t_start}s (no start trip)")
    s.tr = tr
    s.I2t_mode = "IN"

    # M-5: Isd = I_start × 1.1 (just above starting current)
    isd_taps = get_isd_taps(make, tu)
    Isd_calc = 1.1 * I_start_asym
    Isd_mult = snap_to_tap(Isd_calc / In_cb, isd_taps)
    Isd      = Isd_mult * In_cb

    tsd_opts = get_tsd_options_s(make, tu)
    tsd      = snap_to_time_option(0.1, tsd_opts)

    if I_start > Isd:
        flags.append(f"🔴 M-4: I_start {I_start:.0f}A > Isd {Isd:.0f}A — motor will fail to start (S trips during DOL)")
        s.constraints_passed = False

    log.append(f"M-5 | Isd = {Isd_mult}×{In_cb} = {Isd:.1f}A, tsd = {tsd*1000:.0f}ms")
    s.Isd = Isd
    s.Isd_mult = Isd_mult
    s.tsd = tsd

    # M-6: Ii = 12–15×In_motor
    Ii_calc = 13.0 * In_motor
    if Isc_at_terminals_A and Ii_calc > Isc_at_terminals_A:
        flags.append(f"🟡 M-6: Ii {Ii_calc:.0f}A > Isc_terminal {Isc_at_terminals_A:.0f}A — instantaneous won't operate on end-of-line fault")
    Ii_mult = snap_to_tap(Ii_calc / In_cb, isd_taps)
    Ii      = Ii_mult * In_cb
    log.append(f"M-6 | Ii = {Ii_mult}×{In_cb} = {Ii:.1f}A (13×In_motor)")
    s.Ii = Ii
    s.Ii_mult = Ii_mult

    # Ig
    ig_taps = get_ig_taps(make, tu)
    Ig_mult = snap_to_tap(0.3, ig_taps)
    Ig      = Ig_mult * In_cb
    tg_opts = get_tg_options_s(make, tu)
    tg      = snap_to_time_option(0.1, tg_opts)
    s.Ig = Ig; s.Ig_mult = Ig_mult; s.tg = tg

    return s

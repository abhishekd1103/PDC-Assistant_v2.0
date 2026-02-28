"""
engine/base_calculator.py — Core electrical calculation functions
IEC 60909, IEC 60364, IEEE C57.109
"""
import math
from core.constants import CABLE_DEFAULTS


def calc_InLV(Sn_kva: float, VLV_V: float) -> float:
    """InLV = Sn*1000 / (√3 × VLV) — Full load LV current (A)"""
    return (Sn_kva * 1000) / (math.sqrt(3) * VLV_V)


def calc_Isc_max(InLV: float, Usc_pct: float) -> float:
    """Isc_max = InLV / (Usc_pct/100) — Max 3-phase LV fault current (A)"""
    return InLV / (Usc_pct / 100.0)


def calc_Isc_end_of_cable(VLN_V: float, Z_source_ohm: float, Z_cable_ohm: float) -> float:
    """Isc_end = VLN / (Z_source + Z_cable) — Min fault current at cable end (A)"""
    total_Z = Z_source_ohm + Z_cable_ohm
    return VLN_V / total_Z if total_Z > 0 else 0.0


def calc_cable_Zcable(
    length_m: float, cross_section_mm2: float,
    conductor: str = "Copper", insulation: str = "XLPE", parallel_runs: int = 1,
) -> tuple:
    """Returns (R_cable Ω, X_cable Ω, Z_cable Ω) one-way."""
    rho = CABLE_DEFAULTS["rho_copper"] if conductor == "Copper" else CABLE_DEFAULTS["rho_aluminium"]
    A_eff = cross_section_mm2 * parallel_runs
    R = (rho * length_m) / A_eff
    X = (CABLE_DEFAULTS["x_per_meter_mohm"] / 1000) * length_m / parallel_runs
    Z = math.sqrt(R**2 + X**2)
    return R, X, Z


def calc_cable_max_clearance_time(cross_section_mm2: float, Isc_A: float,
                                   conductor: str = "Copper", insulation: str = "XLPE") -> float:
    """t_max = (A × k / Isc)² — Adiabatic max fault clearance time (s), IEC 60364-5-54"""
    k = get_k_const(conductor, insulation)
    if Isc_A <= 0:
        return 999.0
    return (cross_section_mm2 * k / Isc_A) ** 2


def calc_TX_damage_curve_time(Isc_max_A: float, fault_current_A: float,
                               t_sc_rated: float = 2.0) -> float:
    """
    TX thermal damage limit per IEEE C57.109 / IEC 60076-5.
    t_damage = (Isc_max / I_fault)² × t_sc_rated

    At I_fault = Isc_max → t_damage = t_sc_rated (2s standard)
    At I_fault < Isc_max → longer withstand (higher margin)
    Returns max permissible fault duration (s) at given fault current.
    """
    if fault_current_A <= 0:
        return 9999.0
    return (Isc_max_A / fault_current_A) ** 2 * t_sc_rated


def snap_to_tap(value: float, tap_steps: list) -> float:
    """Snap value UP to nearest available OEM tap step (numeric only)."""
    numeric = sorted(t for t in tap_steps if isinstance(t, (int, float)))
    for tap in numeric:
        if tap >= value:
            return tap
    return max(numeric)


def snap_to_time_option(value_s: float, options_s: list) -> float:
    """Snap time value UP to nearest available step (in seconds)."""
    for opt in sorted(options_s):
        if opt >= value_s:
            return opt
    return max(options_s)


def get_k_const(conductor: str, insulation: str) -> int:
    k_map = {
        ("Copper","XLPE"): 143, ("Copper","PVC"): 115,
        ("Aluminium","XLPE"): 94, ("Aluminium","PVC"): 76,
    }
    return k_map.get((conductor, insulation), 143)

"""engine/cable_engine.py — Cable Adiabatic Rules C-1 to C-4"""
import math
from core.models import LSIGSettings
from engine.base_calculator import calc_cable_Zcable, calc_Isc_end_of_cable, calc_cable_max_clearance_time


def calc_cable_params(params: dict, upstream_Isc_A: float, VLN_V: float = 250.0) -> dict:
    """C-1 to C-4: Cable impedance, fault current at end, thermal limit."""
    log = []
    flags = []

    length_m      = params.get("length_m", 50)
    section_mm2   = params.get("cross_section_mm2", 95)
    conductor     = params.get("conductor", "Copper")
    insulation    = params.get("insulation", "XLPE")
    parallel_runs = params.get("parallel_runs", 1)

    # C-1: Impedance
    R, X, Z = calc_cable_Zcable(length_m, section_mm2, conductor, insulation, parallel_runs)
    log.append(f"C-1 | Z_cable = R({R*1000:.2f}mΩ) + jX({X*1000:.2f}mΩ) = {Z*1000:.2f}mΩ total")

    # C-2: Isc at end of cable
    if upstream_Isc_A > 0:
        Z_source = VLN_V / upstream_Isc_A
        Isc_end  = calc_Isc_end_of_cable(VLN_V, Z_source, Z)
    else:
        Isc_end = 0
    log.append(f"C-2 | Isc_end = {Isc_end:.1f}A = {Isc_end/1000:.2f}kA")

    # C-3: Max clearance time
    t_max = calc_cable_max_clearance_time(section_mm2, Isc_end if Isc_end > 0 else 1, conductor, insulation)
    k     = 143 if (conductor == "Copper" and insulation == "XLPE") else 115
    log.append(f"C-3 | t_max_cable = ({section_mm2}×{k}/{Isc_end:.0f})² = {t_max:.3f}s  ({t_max*1000:.0f}ms)")

    if t_max < 0.1:
        flags.append(f"🔴 C-4: Cable thermal limit {t_max*1000:.0f}ms < 100ms — cable undersized for fault level. Upsize cable or reduce breaker trip time")
    elif t_max < 0.5:
        flags.append(f"🟡 C-4: Cable thermal limit {t_max*1000:.0f}ms — verify upstream breaker trips within this time")

    return {
        "R_cable_ohm": R, "X_cable_ohm": X, "Z_cable_ohm": Z,
        "Isc_end_A": Isc_end,
        "t_max_cable_s": t_max,
        "log": log, "flags": flags,
    }

"""engine/oem_profiles.py — OEM tolerance helpers"""
from core.constants import OEM_TOLERANCE_BANDS


def get_profile(make: str, trip_unit: str) -> dict | None:
    oem = OEM_TOLERANCE_BANDS.get(make, {})
    return oem.get(trip_unit, None)


def get_ir_taps(make: str, trip_unit: str) -> list:
    p = get_profile(make, trip_unit)
    if p and "Ir" in p:
        return p["Ir"]["tap_steps"]
    return [0.4,0.5,0.6,0.7,0.8,0.9,1.0]


def get_tr_options(make: str, trip_unit: str) -> list:
    p = get_profile(make, trip_unit)
    if p and "tr" in p:
        return p["tr"]["options_sec"]
    return [8,12,16,24]


def get_isd_taps(make: str, trip_unit: str) -> list:
    p = get_profile(make, trip_unit)
    if p and "Isd" in p:
        return p["Isd"]["tap_steps"]
    return [1.5,2,3,4,5,6,8,10]


def get_tsd_options_s(make: str, trip_unit: str) -> list:
    p = get_profile(make, trip_unit)
    if p and "tsd" in p:
        return [ms/1000 for ms in p["tsd"]["options_ms"]]
    return [0.1,0.2,0.3,0.4]


def get_tg_options_s(make: str, trip_unit: str) -> list:
    p = get_profile(make, trip_unit)
    if p and "tg" in p and p["tg"]:
        return [ms/1000 for ms in p["tg"]["options_ms"]]
    return [0.1,0.2,0.3]


def get_ig_taps(make: str, trip_unit: str) -> list:
    p = get_profile(make, trip_unit)
    if p and "Ig" in p and p["Ig"]:
        return p["Ig"]["tap_steps"]
    return [0.2,0.3,0.4,0.5,0.6]


def has_zsi(make: str, trip_unit: str) -> bool:
    p = get_profile(make, trip_unit)
    return p.get("ZSI", False) if p else False


def get_cb_open_ms(make: str, trip_unit: str) -> int:
    p = get_profile(make, trip_unit)
    return p.get("CB_open_ms", 55) if p else 55


def get_tolerance(make: str, trip_unit: str, param: str) -> float:
    p = get_profile(make, trip_unit)
    if p and param in p and p[param] and isinstance(p[param], dict):
        return p[param].get("tolerance_pct", 20) / 100.0
    return 0.20


def is_time_asymmetric(make: str, trip_unit: str) -> bool:
    """Asymmetric = only trips faster, never slower (Schneider style)."""
    p = get_profile(make, trip_unit)
    if p and "tr" in p:
        return p["tr"].get("time_asymmetric", False)
    return False

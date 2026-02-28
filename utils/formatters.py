"""utils/formatters.py — Display formatting helpers"""
def fmt_A(val: float) -> str:
    if val >= 1000: return f"{val/1000:.2f} kA"
    return f"{val:.1f} A"

def fmt_kA(val: float) -> str:
    return f"{val:.2f} kA"

def fmt_ms(val_s: float) -> str:
    if val_s >= 1.0: return f"{val_s:.1f} s"
    return f"{val_s*1000:.0f} ms"

def fmt_mult(val: float) -> str:
    return f"×{val:.2f}"

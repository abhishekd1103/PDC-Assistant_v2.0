"""utils/validators.py — Input validation"""
def validate_transformer(params: dict) -> list:
    errs = []
    if params.get("kva",0) <= 0: errs.append("KVA must be > 0")
    if params.get("VLV_V",0) <= 0: errs.append("Secondary voltage must be > 0")
    if not (1 <= params.get("Usc_pct",6) <= 20): errs.append("Usc% must be 1–20%")
    return errs

def validate_device(device) -> list:
    errs = []
    if device.rated_current_In <= 0: errs.append("In must be > 0")
    if device.Icu <= 0: errs.append("Icu must be > 0")
    return errs

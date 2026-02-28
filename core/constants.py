"""
core/constants.py — OEM Tolerance Bands, Equipment Defaults, IEC Constants
"""

# ── OEM Tolerance Bands ────────────────────────────────────────────────────
OEM_TOLERANCE_BANDS = {
    "Schneider Electric": {
        "Micrologic 5.0 / 6.0": {
            "Ir":  {"tolerance_pct": 10,  "tap_steps": [0.4,0.5,0.6,0.7,0.8,0.85,0.9,0.95,1.0]},
            "tr":  {"tolerance_pct": 20,  "options_sec": [8,12,16,24], "time_asymmetric": True},
            "Isd": {"tolerance_pct": 20,  "tap_steps": [1.5,2,3,4,5,6,8,10]},
            "tsd": {"tolerance_pct": 20,  "options_ms": [100,200,300,400]},
            "Ii":  {"tolerance_pct": 20,  "tap_steps": [2,3,4,6,8,10,12,"OFF"]},
            "Ig":  {"tolerance_pct": 20,  "tap_steps": [0.2,0.3,0.4,0.5,0.6]},
            "tg":  {"tolerance_pct": 20,  "options_ms": [100,200,300]},
            "ZSI": True,
            "CB_open_ms": 50,
        },
        "Micrologic 7.0": {
            "Ir":  {"tolerance_pct": 10,  "tap_steps": [0.4,0.5,0.6,0.7,0.8,0.85,0.9,0.95,1.0]},
            "tr":  {"tolerance_pct": 20,  "options_sec": [8,12,16,24], "time_asymmetric": True},
            "Isd": {"tolerance_pct": 20,  "tap_steps": [1.5,2,3,4,5,6,8,10]},
            "tsd": {"tolerance_pct": 20,  "options_ms": [100,200,300,400]},
            "Ii":  {"tolerance_pct": 20,  "tap_steps": [2,3,4,6,8,10,12,"OFF"]},
            "Ig":  {"tolerance_pct": 20,  "tap_steps": [0.2,0.3,0.4,0.5,0.6]},
            "tg":  {"tolerance_pct": 20,  "options_ms": [100,200,300]},
            "ZSI": True,
            "arc_flash": True,
            "CB_open_ms": 50,
        },
    },
    "ABB": {
        "Ekip Dip": {
            "Ir":  {"tolerance_pct": 10,  "tap_steps": [0.4,0.5,0.6,0.7,0.8,0.9,1.0]},
            "tr":  {"tolerance_pct": 20,  "options_sec": [3,6,12,24,48,72,144], "time_asymmetric": False},
            "Isd": {"tolerance_pct": 10,  "tap_steps": [1.5,2,3,4,5,6,7,8,10]},
            "tsd": {"tolerance_pct": 10,  "options_ms": [50,100,200,300,400]},
            "Ii":  {"tolerance_pct": 10,  "tap_steps": [1.5,2,3,4,6,8,10,12,15,"OFF"]},
            "Ig":  {"tolerance_pct": 15,  "tap_steps": [0.2,0.3,0.4,0.5,0.6,0.8]},
            "tg":  {"tolerance_pct": 10,  "options_ms": [100,200,300,400]},
            "ZSI": False,
            "CB_open_ms": 55,
        },
        "Ekip Touch / Hi-Touch": {
            "Ir":  {"tolerance_pct": 10,  "tap_steps": [0.4,0.5,0.6,0.7,0.8,0.9,1.0]},
            "tr":  {"tolerance_pct": 20,  "options_sec": [3,6,12,24,48,72,144], "time_asymmetric": False},
            "Isd": {"tolerance_pct": 10,  "tap_steps": [1.5,2,3,4,5,6,7,8,10]},
            "tsd": {"tolerance_pct": 10,  "options_ms": [50,100,200,300,400]},
            "Ii":  {"tolerance_pct": 10,  "tap_steps": [1.5,2,3,4,6,8,10,12,15,"OFF"]},
            "Ig":  {"tolerance_pct": 15,  "tap_steps": [0.2,0.3,0.4,0.5,0.6,0.8]},
            "tg":  {"tolerance_pct": 10,  "options_ms": [100,200,300,400]},
            "ZSI": True,
            "CB_open_ms": 55,
        },
    },
    "Siemens": {
        "ETU 45M / 55M (3WL)": {
            "Ir":  {"tolerance_pct": 10,  "tap_steps": [0.4,0.5,0.63,0.8,0.9,1.0]},
            "tr":  {"tolerance_pct": 20,  "options_sec": [4,8,12,16,24], "time_asymmetric": False},
            "Isd": {"tolerance_pct": 20,  "tap_steps": [1.5,2,3,4,5,6,8,10]},
            "tsd": {"tolerance_pct": 20,  "options_ms": [100,200,300,400,500]},
            "Ii":  {"tolerance_pct": 20,  "tap_steps": [2,4,6,8,10,12,15,"OFF"]},
            "Ig":  {"tolerance_pct": 20,  "tap_steps": [0.2,0.3,0.4,0.5,0.6]},
            "tg":  {"tolerance_pct": 20,  "options_ms": [100,200,300]},
            "ZSI": True,
            "CB_open_ms": 55,
        },
    },
    "Eaton": {
        "IQ / Power Defense": {
            "Ir":  {"tolerance_pct": 10,  "tap_steps": [0.5,0.6,0.7,0.8,0.9,1.0]},
            "tr":  {"tolerance_pct": 15,  "options_sec": [6,12,18,24], "time_asymmetric": False},
            "Isd": {"tolerance_pct": 20,  "tap_steps": [2,3,4,5,6,8,10]},
            "tsd": {"tolerance_pct": 20,  "options_ms": [100,200,300,400]},
            "Ii":  {"tolerance_pct": 20,  "tap_steps": [2,4,6,8,10,12,"OFF"]},
            "Ig":  {"tolerance_pct": 20,  "tap_steps": [0.2,0.3,0.4,0.5]},
            "tg":  {"tolerance_pct": 20,  "options_ms": [100,200,300]},
            "ZSI": True,
            "CB_open_ms": 50,
        },
    },
    "L&T / Havells": {
        "ETU (Indus)": {
            "Ir":  {"tolerance_pct": 10,  "tap_steps": [0.5,0.63,0.8,0.9,1.0]},
            "tr":  {"tolerance_pct": 20,  "options_sec": [8,12,16,24], "time_asymmetric": False},
            "Isd": {"tolerance_pct": 20,  "tap_steps": [2,3,4,6,8,10]},
            "tsd": {"tolerance_pct": 20,  "options_ms": [100,200,300,400]},
            "Ii":  {"tolerance_pct": 20,  "tap_steps": [2,4,6,8,10,"OFF"]},
            "Ig":  None,
            "tg":  None,
            "ZSI": False,
            "CB_open_ms": 60,
        },
    },
}

# ── Equipment Defaults ─────────────────────────────────────────────────────
TRANSFORMER_DEFAULTS = {
    "Usc_pct_by_kva": {
        500: 6.0, 630: 6.0, 800: 6.0, 1000: 6.0,
        1250: 6.25, 1600: 6.5, 2000: 7.0, 2500: 7.25, 3150: 7.5
    },
    "k_inrush": 10,
    "t_inrush_sec": 0.2,
    "t_sc_rated_sec": 2.0,
    "k_asym_factor": 1.0,
    "cooling": "ONAN",
    "vector_group": "Dyn11",
    "kva_options": [500,630,800,1000,1250,1600,2000,2500,3150],
}

GENERATOR_DEFAULTS = {
    "Xd_subtransient_pct": 15.0,
    "Xd_transient_pct":    25.0,
    "Xd_synchronous_pct":  120.0,
    "T_subtransient_sec":  0.05,
    "T_transient_sec":     0.5,
    "pf": 0.8,
    "inrush_multiplier": 7.0,
}

UPS_DEFAULTS = {
    "static_fault_multiplier": 1.25,
    "bypass_fault": "FULL_BUS_ISC",
    "overload_110pct_sec": 60,
    "overload_125pct_sec": 10,
    "overload_150pct_sec": 1,
    "pf_out": 0.9,
}

MOTOR_DEFAULTS = {
    "k_start_DOL":      6.5,
    "k_start_SS":       3.5,
    "k_start_VFD":      1.5,
    "k_start_StarDelta": 2.5,
    "t_start_sec":      10,
    "t_stall_hot_sec":  10,
    "t_stall_cold_sec": 20,
    "pf": 0.85,
    "efficiency": 0.92,
    "SF": 1.0,
    "k_asym_DOL": 1.25,
}

CABLE_DEFAULTS = {
    "k_copper_XLPE":    143,
    "k_copper_PVC":     115,
    "k_aluminium_XLPE": 94,
    "k_aluminium_PVC":  76,
    "x_per_meter_mohm": 0.08,
    "rho_copper":    0.0172,
    "rho_aluminium": 0.0282,
}

IEC_GRADING = {
    "min_time_grade_ms":  100,
    "CB_opening_time_ms": 50,
    "relay_error_margin_ms": 30,
    "total_grade_margin_ms": 150,
    "arcing_time_ms": 20,
}

# ── ACB/MCCB Model Dropdowns ───────────────────────────────────────────────
OEM_MODELS = {
    "Schneider Electric": {
        "ACB": ["Masterpact MTZ1","Masterpact MTZ2","Masterpact MTZ3","Masterpact NW"],
        "MCCB": ["Compact NSX160","Compact NSX250","Compact NSX400","Compact NSX630",
                 "Compact NS800","Compact NS1000","Compact NS1250","Compact NS1600"],
        "MCB": ["iC60N","iC60H","iC60L","C60N"],
    },
    "ABB": {
        "ACB": ["Emax2 E1","Emax2 E2","Emax2 E3","Emax2 E4","Emax2 E6"],
        "MCCB": ["Tmax XT1","Tmax XT2","Tmax XT3","Tmax XT4","Tmax XT5","Tmax XT7","SACE Tmax T7"],
        "MCB": ["System pro M","S200","S800"],
    },
    "Siemens": {
        "ACB": ["3WL6","3WL8","3WL1"],
        "MCCB": ["3VA1","3VA2","3VA5","3VA6"],
        "MCB": ["5SL","5SY"],
    },
    "Eaton": {
        "ACB": ["IZM91","IZM01","IZM11","IZM21"],
        "MCCB": ["NZM1","NZM2","NZM3","NZM4","PKZ","FAZ"],
        "MCB": ["FAZ","PXL"],
    },
    "L&T / Havells": {
        "ACB": ["Power Defense ACB 800A","Power Defense ACB 1600A","Power Defense ACB 3200A"],
        "MCCB": ["Indus DX","Indus NX","Indus SX"],
        "MCB": ["MCB Type B","MCB Type C","MCB Type D"],
    },
}

OEM_TRIP_UNITS = {
    "Schneider Electric": {
        "Masterpact MTZ1": ["Micrologic 2.0","Micrologic 5.0 / 6.0","Micrologic 7.0"],
        "Masterpact MTZ2": ["Micrologic 2.0","Micrologic 5.0 / 6.0","Micrologic 7.0"],
        "Masterpact MTZ3": ["Micrologic 2.0","Micrologic 5.0 / 6.0","Micrologic 7.0"],
        "Masterpact NW":   ["Micrologic 5.0 / 6.0","Micrologic 7.0"],
        "Compact NSX160":  ["Micrologic 5.0 / 6.0"],
        "Compact NSX250":  ["Micrologic 5.0 / 6.0"],
        "Compact NSX400":  ["Micrologic 5.0 / 6.0"],
        "Compact NSX630":  ["Micrologic 5.0 / 6.0"],
        "Compact NS800":   ["Micrologic 5.0 / 6.0","Micrologic 7.0"],
        "Compact NS1000":  ["Micrologic 5.0 / 6.0","Micrologic 7.0"],
        "Compact NS1250":  ["Micrologic 5.0 / 6.0","Micrologic 7.0"],
        "Compact NS1600":  ["Micrologic 5.0 / 6.0","Micrologic 7.0"],
    },
    "ABB": {
        "Emax2 E1": ["Ekip Dip","Ekip Touch","Ekip Hi-Touch"],
        "Emax2 E2": ["Ekip Dip","Ekip Touch","Ekip Hi-Touch"],
        "Emax2 E3": ["Ekip Dip","Ekip Touch","Ekip Hi-Touch"],
        "Emax2 E4": ["Ekip Dip","Ekip Touch","Ekip Hi-Touch"],
        "Emax2 E6": ["Ekip Dip","Ekip Touch","Ekip Hi-Touch"],
        "Tmax XT1": ["Ekip Dip"],
        "Tmax XT2": ["Ekip Dip"],
        "Tmax XT3": ["Ekip Dip"],
        "Tmax XT4": ["Ekip Dip","Ekip Touch"],
        "Tmax XT5": ["Ekip Dip","Ekip Touch"],
        "Tmax XT7": ["Ekip Dip","Ekip Touch / Hi-Touch"],
        "SACE Tmax T7": ["Ekip Touch / Hi-Touch"],
    },
    "Siemens": {
        "3WL6": ["ETU 45M / 55M (3WL)"],
        "3WL8": ["ETU 45M / 55M (3WL)"],
        "3WL1": ["ETU 45M / 55M (3WL)"],
        "3VA1": ["ETU 45M / 55M (3WL)"],
        "3VA2": ["ETU 45M / 55M (3WL)"],
        "3VA5": ["ETU 45M / 55M (3WL)"],
        "3VA6": ["ETU 45M / 55M (3WL)"],
    },
    "Eaton": {
        "IZM91": ["IQ / Power Defense"],
        "IZM01": ["IQ / Power Defense"],
        "IZM11": ["IQ / Power Defense"],
        "IZM21": ["IQ / Power Defense"],
        "NZM1":  ["IQ / Power Defense"],
        "NZM2":  ["IQ / Power Defense"],
        "NZM3":  ["IQ / Power Defense"],
        "NZM4":  ["IQ / Power Defense"],
    },
    "L&T / Havells": {
        "Power Defense ACB 800A":  ["ETU (Indus)"],
        "Power Defense ACB 1600A": ["ETU (Indus)"],
        "Power Defense ACB 3200A": ["ETU (Indus)"],
        "Indus DX": ["ETU (Indus)"],
        "Indus NX": ["ETU (Indus)"],
        "Indus SX": ["ETU (Indus)"],
    },
}

ACB_CURRENT_RATINGS = [630,800,1000,1250,1600,2000,2500,3200,4000,5000,6300]
MCCB_CURRENT_RATINGS = [16,20,25,32,40,50,63,80,100,125,160,200,250,320,400,500,630,800,1000,1250,1600]
CABLE_SIZES_MM2 = [4,6,10,16,25,35,50,70,95,120,150,185,240,300,400,500,630]

EQUIPMENT_TYPE_COLORS = {
    "Transformer": "#1f77b4",
    "Generator":   "#2ca02c",
    "UPS":         "#17becf",
    "Motor":       "#ff7f0e",
    "Cable":       "#7f7f7f",
    "Static Load": "#9467bd",
    "Panel/Busbar":"#8c564b",
}

# ⚡ PDC Assistant v2.0 — LV Protection Coordination Engine

**Route-Based LSIG Settings Calculator for Data Center LV Systems**

## Standards
- IEC 60947-2 — LV Circuit Breakers
- IEEE 242 (Buff Book) — Protection Coordination
- IEC 60076-5 / IEEE C57.109 — Transformer Protection
- IEC 60364-5-54 — Cable Adiabatic
- IEC 60909 — Short-Circuit Currents

## Quick Start
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Features
| Feature | Detail |
|---|---|
| Equipment | Transformer, Generator, UPS, Motor, Cable, Static Load |
| Manufacturers | Schneider Micrologic, ABB Ekip, Siemens ETU, Eaton IQ, L&T |
| LSIG Engine | Full L/S/I/G calculation with OEM tap-step snapping |
| Selectivity | 4-method: Current / Time / I²t / ZSI |
| TX Protection | IEEE C57.109 damage curve compliance check |
| Cable | IEC 60364 adiabatic thermal limit verification |
| Hard Rules | IEC P-1 through P-7 mandatory constraints enforced |
| Export | CSV download of all settings |

## Demo
Click **📦 Load Demo Route** in the sidebar for the pre-built Critical Path A (2500kVA TX → MDB → UPS → PDU).

## Architecture
```
pdc_assistant/
├── app.py                    # Streamlit entry point
├── core/
│   ├── models.py             # Data classes
│   ├── constants.py          # OEM tables, defaults
│   ├── session.py            # State management
│   └── network.py            # Graph utilities
├── engine/
│   ├── base_calculator.py    # IEC/IEEE formulas
│   ├── transformer_engine.py # Rules T-1 to T-8
│   ├── generator_engine.py   # Rules G-1 to G-6
│   ├── ups_engine.py         # Rules U-1 to U-6
│   ├── motor_engine.py       # Rules M-1 to M-6
│   ├── cable_engine.py       # Rules C-1 to C-4
│   ├── load_engine.py        # Rules L-1 to L-4
│   ├── coordination_checker.py  # 4-method selectivity
│   ├── oem_profiles.py       # OEM tolerance helpers
│   └── recommendation_engine.py # Master orchestrator
├── ui/
│   ├── route_builder.py      # Node/route creation UI
│   ├── equipment_form.py     # Per-type input forms
│   ├── device_selector.py    # ACB/MCCB OEM selector
│   ├── results_panel.py      # LSIG results display
│   └── topology_view.py      # Graphviz network diagram
└── utils/
    ├── validators.py
    ├── formatters.py
    └── export.py             # CSV export
```

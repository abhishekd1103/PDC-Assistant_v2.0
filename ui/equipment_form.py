"""ui/equipment_form.py — Equipment input forms per type"""
import streamlit as st
from core.models import Equipment, EquipmentType
from core.constants import TRANSFORMER_DEFAULTS, GENERATOR_DEFAULTS, UPS_DEFAULTS, MOTOR_DEFAULTS, CABLE_SIZES_MM2


def render_equipment_form(node_id: str, existing: Equipment | None = None) -> Equipment | None:
    eq_type_str = st.selectbox(
        "Equipment Type",
        [e.value for e in EquipmentType],
        index=0 if not existing else [e.value for e in EquipmentType].index(existing.equipment_type.value),
        key=f"eq_type_{node_id}"
    )
    eq_type = EquipmentType(eq_type_str)
    eq_name = st.text_input("Equipment Name / Tag", value=existing.name if existing else eq_type_str, key=f"eq_name_{node_id}")

    params = {}

    if eq_type == EquipmentType.TRANSFORMER:
        col1, col2 = st.columns(2)
        with col1:
            kva = st.selectbox("Rated KVA", TRANSFORMER_DEFAULTS["kva_options"],
                               index=TRANSFORMER_DEFAULTS["kva_options"].index(2500), key=f"kva_{node_id}")
            VHV = st.number_input("Primary Voltage (kV)", value=11.0, step=0.5, key=f"vhv_{node_id}")
            VLV = st.number_input("Secondary Voltage (V)", value=433.0, step=1.0, key=f"vlv_{node_id}")
        with col2:
            default_usc = TRANSFORMER_DEFAULTS["Usc_pct_by_kva"].get(kva, 6.5)
            Usc = st.number_input("% Impedance (Usc%)", value=default_usc, step=0.25, key=f"usc_{node_id}")
            vector = st.selectbox("Vector Group", ["Dyn11","Dyn1","YNyn0"], key=f"vec_{node_id}")
            cooling = st.selectbox("Cooling", ["ONAN","ONAF","OFAF"], key=f"cool_{node_id}")

        with st.expander("Advanced Parameters"):
            k_inrush  = st.number_input("Inrush Multiplier (×In)", value=10.0, step=0.5, key=f"kinr_{node_id}")
            t_inrush  = st.number_input("Inrush Duration (s)", value=0.2, step=0.05, key=f"tinr_{node_id}")
            t_sc      = st.number_input("SC Thermal Withstand t_sc (s)", value=2.0, step=0.5, key=f"tsc_{node_id}")
            k_asym    = st.number_input("Asymmetry Factor", value=1.0, step=0.05, key=f"kasym_{node_id}")

        params = {"kva": kva, "VHV_kV": VHV, "VLV_V": VLV, "Usc_pct": Usc,
                  "vector_group": vector, "cooling": cooling,
                  "k_inrush": k_inrush, "t_inrush_sec": t_inrush,
                  "t_sc_rated_sec": t_sc, "k_asym_factor": k_asym}

    elif eq_type == EquipmentType.GENERATOR:
        col1, col2 = st.columns(2)
        with col1:
            kva    = st.number_input("Rated KVA", value=1000, step=100, key=f"kva_{node_id}")
            VLV    = st.number_input("Rated Voltage (V)", value=433.0, step=1.0, key=f"vlv_{node_id}")
            pf     = st.number_input("Power Factor", value=0.8, step=0.05, min_value=0.5, max_value=1.0, key=f"pf_{node_id}")
        with col2:
            Xd_sub = st.number_input("Sub-transient Xd%", value=15.0, step=0.5, key=f"xds_{node_id}")
            Xd_tr  = st.number_input("Transient Xd%",     value=25.0, step=0.5, key=f"xdt_{node_id}")
            start  = st.selectbox("Starting Method", ["Direct (AMF)","Soft Start"], key=f"gstart_{node_id}")
        params = {"kva": kva, "VLV_V": VLV, "pf": pf,
                  "Xd_subtransient_pct": Xd_sub, "Xd_transient_pct": Xd_tr,
                  "starting_method": start}

    elif eq_type == EquipmentType.UPS:
        col1, col2 = st.columns(2)
        with col1:
            kva      = st.number_input("Rated KVA", value=800, step=100, key=f"kva_{node_id}")
            V_out    = st.number_input("Output Voltage (V)", value=415.0, step=1.0, key=f"vout_{node_id}")
        with col2:
            ups_type = st.selectbox("UPS Type", ["Online Double Conversion","Line Interactive","Static Transfer"], key=f"upstype_{node_id}")
            fault_m  = st.number_input("Static Fault Multiplier", value=1.25, step=0.05, key=f"fm_{node_id}")
            bypass   = st.checkbox("Bypass Available", value=True, key=f"bypass_{node_id}")
        params = {"kva": kva, "V_out": V_out, "ups_type": ups_type,
                  "static_fault_multiplier": fault_m, "bypass_available": bypass, "VLV_V": V_out}

    elif eq_type == EquipmentType.MOTOR:
        col1, col2 = st.columns(2)
        with col1:
            kW      = st.number_input("Rated kW", value=100, step=5, key=f"kw_{node_id}")
            V       = st.number_input("Voltage (V)", value=415.0, step=1.0, key=f"v_{node_id}")
            pf      = st.number_input("Power Factor", value=0.85, step=0.05, key=f"pf_{node_id}")
        with col2:
            eff     = st.number_input("Efficiency (0-1)", value=0.92, step=0.01, key=f"eff_{node_id}")
            method  = st.selectbox("Starting Method", ["DOL","Soft Starter","VFD","Star-Delta"], key=f"sm_{node_id}")
            SF      = st.number_input("Service Factor", value=1.0, step=0.05, key=f"sf_{node_id}")
        params = {"kW": kW, "VLV_V": V, "pf": pf, "efficiency": eff,
                  "starting_method": method, "SF": SF}

    elif eq_type == EquipmentType.CABLE:
        col1, col2 = st.columns(2)
        with col1:
            length  = st.number_input("Length (m)", value=50.0, step=5.0, key=f"len_{node_id}")
            section = st.selectbox("Cross-section (mm²)", CABLE_SIZES_MM2,
                                   index=CABLE_SIZES_MM2.index(95), key=f"sec_{node_id}")
            cond    = st.selectbox("Conductor", ["Copper","Aluminium"], key=f"cond_{node_id}")
        with col2:
            insul   = st.selectbox("Insulation", ["XLPE","PVC"], key=f"insul_{node_id}")
            install = st.selectbox("Installation", ["Tray","Conduit","Direct Buried"], key=f"inst_{node_id}")
            parallel = st.number_input("Parallel Runs", value=1, step=1, min_value=1, key=f"par_{node_id}")
        params = {"length_m": length, "cross_section_mm2": section,
                  "conductor": cond, "insulation": insul,
                  "installation": install, "parallel_runs": int(parallel)}

    else:  # STATIC_LOAD / PANEL
        col1, col2 = st.columns(2)
        with col1:
            kW   = st.number_input("Load kW", value=100, step=10, key=f"kw_{node_id}")
            V    = st.number_input("Voltage (V)", value=415.0, key=f"v_{node_id}")
        with col2:
            pf   = st.number_input("Power Factor", value=0.9, step=0.05, key=f"pf_{node_id}")
            ltype = st.selectbox("Load Type", ["IT Load","Lighting","HVAC","Mixed"], key=f"lt_{node_id}")
        params = {"kW": kW, "VLV_V": V, "pf": pf, "load_type": ltype}

    if st.button("💾 Save Equipment", key=f"save_eq_{node_id}"):
        import uuid
        eq = Equipment(
            id=str(uuid.uuid4()), name=eq_name,
            equipment_type=eq_type, params=params, node_id=node_id
        )
        return eq
    return None

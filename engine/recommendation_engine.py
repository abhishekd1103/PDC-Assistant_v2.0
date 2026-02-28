"""
engine/recommendation_engine.py — Master orchestrator
Walks route source→load, calls sub-engines, runs selectivity checks.
"""
from core.models import Route, Project, Node, LSIGSettings, EquipmentType
from engine.transformer_engine import calc_transformer_settings
from engine.generator_engine   import calc_generator_settings
from engine.ups_engine         import calc_ups_settings
from engine.motor_engine       import calc_motor_settings
from engine.cable_engine       import calc_cable_params
from engine.load_engine        import calc_load_settings
from engine.coordination_checker import check_selectivity, check_transformer_damage_compliance
from engine.base_calculator    import calc_InLV, calc_Isc_max


def recommend_for_route(route: Route, project: Project) -> dict:
    """
    Master orchestrator — processes all nodes in route source→load.
    Returns: {node_id: {settings, cable_data, flags, calc_log, selectivity}}
    """
    results = {}
    Isc_propagated = {}  # node_id → Isc at that bus

    # ── Pass 1: Walk source → load, compute settings ──────────────────────
    for i, node in enumerate(route.nodes):
        eq   = node.equipment
        if eq is None:
            results[node.id] = {
                "settings": None, "cable_data": None,
                "flags": ["⚠️ No equipment assigned to this node"],
                "calc_log": [], "selectivity": [],
            }
            continue

        device = eq.protective_device
        params = eq.params
        level  = node.level

        # Propagate Isc from upstream
        upstream_Isc = 0
        if i > 0:
            prev_id = route.nodes[i - 1].id
            upstream_Isc = Isc_propagated.get(prev_id, 0)

        et = eq.equipment_type
        settings: LSIGSettings = None
        cable_data = None

        if et == EquipmentType.TRANSFORMER:
            if device:
                settings = calc_transformer_settings(params, device, level)
            kva     = params.get("kva", 2500)
            VLV     = params.get("VLV_V", 433)
            Usc     = params.get("Usc_pct", 7.25)
            InLV    = calc_InLV(kva, VLV)
            Isc_max = calc_Isc_max(InLV, Usc)
            Isc_propagated[node.id] = Isc_max
            node.Isc_max_kA = Isc_max / 1000

        elif et == EquipmentType.GENERATOR:
            if device:
                settings = calc_generator_settings(params, device, level)
            from core.constants import GENERATOR_DEFAULTS
            kva   = params.get("kva", 1000)
            VLV   = params.get("VLV_V", 433)
            Xd    = params.get("Xd_subtransient_pct", GENERATOR_DEFAULTS["Xd_subtransient_pct"])
            InG   = calc_InLV(kva, VLV)
            Isc_g = InG / (Xd / 100)
            Isc_propagated[node.id] = Isc_g
            node.Isc_max_kA = Isc_g / 1000

        elif et == EquipmentType.UPS:
            if device:
                settings = calc_ups_settings(params, device, level, bus_Isc_max_A=upstream_Isc)
            from core.constants import UPS_DEFAULTS
            kva        = params.get("kva", 800)
            V_out      = params.get("V_out", 415)
            fault_mult = params.get("static_fault_multiplier", UPS_DEFAULTS["static_fault_multiplier"])
            InUPS      = calc_InLV(kva, V_out)
            Isc_ups    = fault_mult * InUPS
            Isc_propagated[node.id] = Isc_ups
            node.Isc_max_kA = Isc_ups / 1000

        elif et == EquipmentType.MOTOR:
            if device:
                settings = calc_motor_settings(params, device, level, upstream_Isc)
            Isc_propagated[node.id] = upstream_Isc * 0.8
            node.Isc_max_kA = upstream_Isc * 0.8 / 1000

        elif et == EquipmentType.CABLE:
            VLN        = params.get("VLV_V", 433) / 1.732
            cable_data = calc_cable_params(params, upstream_Isc, VLN)
            Isc_end    = cable_data.get("Isc_end_A", 0)
            Isc_propagated[node.id] = Isc_end
            node.Isc_max_kA = Isc_end / 1000
            node.Isc_min_kA = Isc_end / 1000

        elif et in (EquipmentType.STATIC_LOAD, EquipmentType.PANEL):
            if device:
                settings = calc_load_settings(params, device, level, upstream_Isc)
            Isc_propagated[node.id] = upstream_Isc * 0.9
            node.Isc_max_kA = upstream_Isc * 0.9 / 1000

        # Cable rule P-6 flag
        if et != EquipmentType.CABLE and not any(
            route.nodes[j].equipment and route.nodes[j].equipment.equipment_type == EquipmentType.CABLE
            for j in range(max(0, i-1), i)
        ):
            cable_flag = "🟡 P-6: Cable data not entered — adiabatic check skipped for this segment"
        else:
            cable_flag = None

        final_flags = []
        if settings:
            final_flags = settings.flags[:]
        if cable_data:
            final_flags += cable_data.get("flags", [])
        if cable_flag:
            final_flags.append(cable_flag)

        results[node.id] = {
            "settings":   settings,
            "cable_data": cable_data,
            "flags":      final_flags,
            "calc_log":   settings.calculation_log if settings else (cable_data or {}).get("log", []),
            "selectivity": [],
        }

    # ── Pass 2: Selectivity check (adjacent pairs) ────────────────────────
    for i in range(len(route.nodes) - 1):
        up_node = route.nodes[i]
        dn_node = route.nodes[i + 1]

        up_res = results.get(up_node.id, {})
        dn_res = results.get(dn_node.id, {})

        up_s   = up_res.get("settings")
        dn_s   = dn_res.get("settings")

        if not (up_s and dn_s):
            continue
        if not (up_node.equipment and dn_node.equipment):
            continue
        if not (up_node.equipment.protective_device and dn_node.equipment.protective_device):
            continue

        up_dev = up_node.equipment.protective_device
        dn_dev = dn_node.equipment.protective_device

        sel_results = check_selectivity(
            up_s, dn_s,
            up_node.Isc_max_kA * 1000,
            dn_node.Isc_max_kA * 1000,
            up_dev.make, up_dev.trip_unit,
            dn_dev.make, dn_dev.trip_unit,
            up_node.name, dn_node.name,
        )
        results[up_node.id]["selectivity"] = sel_results

        # TX damage compliance for transformer nodes
        if up_node.equipment.equipment_type == EquipmentType.TRANSFORMER:
            kva   = up_node.equipment.params.get("kva", 2500)
            VLV   = up_node.equipment.params.get("VLV_V", 433)
            Usc   = up_node.equipment.params.get("Usc_pct", 7.25)
            InLV  = calc_InLV(kva, VLV)
            Isc_m = calc_Isc_max(InLV, Usc)
            tx_check = check_transformer_damage_compliance(up_s, InLV, Isc_m)
            results[up_node.id]["selectivity"] += [""] + tx_check

    return results

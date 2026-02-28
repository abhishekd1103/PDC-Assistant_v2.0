"""ui/topology_view.py — Network block diagram using graphviz"""
import streamlit as st
from core.models import Route, EquipmentType
from core.constants import EQUIPMENT_TYPE_COLORS


def render_topology(route: Route, results: dict | None = None):
    if not route.nodes:
        st.info("No nodes in route yet. Add nodes in the Route Builder tab.")
        return

    dot_lines = [
        'digraph PDC {',
        '  rankdir=TB;',
        '  node [fontname="Arial" fontsize=10 style=filled shape=box];',
        '  edge [fontname="Arial" fontsize=9 color="#555555"];',
    ]

    for node in route.nodes:
        eq = node.equipment
        eq_type = eq.equipment_type.value if eq else "Panel/Busbar"
        color   = EQUIPMENT_TYPE_COLORS.get(eq_type, "#cccccc")
        dev     = eq.protective_device if eq else None

        # Determine border color from results
        border = "black"
        if results and node.id in results:
            flags = results[node.id].get("flags", [])
            if any("🔴" in f for f in flags):
                border = "red"
            elif any("🟡" in f for f in flags):
                border = "orange"
            elif any("✅" in f for f in results[node.id].get("selectivity", [])):
                border = "green"

        params  = eq.params if eq else {}
        kva_kw  = params.get("kva") or params.get("kW") or ""
        unit    = "kVA" if "kva" in params else ("kW" if "kW" in params else "")
        dev_lbl = f"\\n[{dev.make[:6]} {dev.rated_current_In:.0f}A]" if dev else ""
        isc_lbl = f"\\nIsc={node.Isc_max_kA:.1f}kA" if node.Isc_max_kA > 0 else ""

        label = f"L{node.level}: {node.name}\\n{eq_type}{f' {kva_kw}{unit}' if kva_kw else ''}{dev_lbl}{isc_lbl}"
        node_id_safe = node.id.replace("-","_")

        dot_lines.append(
            f'  n_{node_id_safe} [label="{label}" fillcolor="{color}" color="{border}" penwidth=2];'
        )

    # Edges
    for i in range(len(route.nodes) - 1):
        up = route.nodes[i]
        dn = route.nodes[i + 1]
        up_id = up.id.replace("-","_")
        dn_id = dn.id.replace("-","_")

        # Check selectivity result for edge color
        edge_color = "#555555"
        if results and up.id in results:
            sel = results[up.id].get("selectivity", [])
            if any("❌" in l for l in sel):
                edge_color = "red"
            elif any("✅ TIME SELECTIVE" in l for l in sel):
                edge_color = "green"

        dot_lines.append(f'  n_{up_id} -> n_{dn_id} [color="{edge_color}"];')

    dot_lines.append("}")
    dot_str = "\n".join(dot_lines)

    st.graphviz_chart(dot_str, use_container_width=True)

    # Legend
    with st.expander("🎨 Legend"):
        lcols = st.columns(4)
        legend_items = [
            ("🔵 Transformer","#1f77b4"), ("🟢 Generator","#2ca02c"),
            ("🩵 UPS","#17becf"), ("🟠 Motor","#ff7f0e"),
            ("⚫ Cable","#7f7f7f"), ("🟣 Static Load","#9467bd"),
        ]
        for idx, (lbl, col) in enumerate(legend_items):
            lcols[idx % 4].markdown(f"<div style='background:{col};padding:4px;border-radius:4px;color:white;text-align:center'>{lbl}</div>", unsafe_allow_html=True)

        st.markdown("""
**Border colours:** 🔴 Red = Constraint Violation | 🟠 Orange = Warning | 🟢 Green = Selective | Black = Not yet analysed  
**Edge colours:** 🟢 Green = Time selective | 🔴 Red = Coordination failure | Grey = Not checked
        """)

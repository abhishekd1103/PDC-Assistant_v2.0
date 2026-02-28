"""ui/route_builder.py — Route/Path/Node creation UI"""
import uuid
import streamlit as st
from core.models import Node, Route, Equipment, EquipmentType
from core import session
from ui.equipment_form import render_equipment_form
from ui.device_selector import render_device_selector


LEVEL_LABELS = {0:"Source (Transformer/Generator)", 1:"Main Distribution (MDB/SWGR)", 2:"Sub-Distribution (SDB/UPS/ATS)", 3:"Final Distribution (PDU/MCC/MLDB)", 4:"Loads (Motor/Panel/Static)"}


def render_route_builder():
    route = session.get_active_route()
    if not route:
        st.info("No active route. Create or select a route in the sidebar.")
        return

    st.markdown(f"### 🗺️ Route: **{route.name}** — `{route.path_type}`")

    col1, col2 = st.columns([3,1])
    with col2:
        if st.button("➕ Add Source Node", use_container_width=True, type="primary"):
            _add_node(route, level=0)
        if st.button("🗑️ Clear All Nodes", use_container_width=True):
            route.nodes = []
            st.rerun()

    if not route.nodes:
        st.markdown("""
        <div style="border:2px dashed #ccc;padding:40px;text-align:center;border-radius:8px">
            <h3>No nodes yet</h3>
            <p>Click <b>Add Source Node</b> to start building the coordination route</p>
            <p>Typical structure: Transformer → Cable → MDB → SDB → PDU → Load</p>
        </div>
        """, unsafe_allow_html=True)
        return

    # Render each node
    for idx, node in enumerate(route.nodes):
        _render_node_card(route, node, idx)


def _add_node(route: Route, level: int, after_idx: int = -1):
    name = f"Node-L{level}-{len(route.nodes)+1}"
    new_node = Node(id=str(uuid.uuid4()), name=name, level=level)
    if after_idx >= 0:
        route.nodes.insert(after_idx + 1, new_node)
    else:
        route.nodes.append(new_node)
    proj = session.get_project()
    proj.nodes[new_node.id] = new_node
    st.rerun()


def _render_node_card(route: Route, node: Node, idx: int):
    eq   = node.equipment
    dev  = eq.protective_device if eq else None

    eq_label  = f"{eq.equipment_type.value} — {eq.name}" if eq else "No equipment"
    dev_label = f"{dev.make} {dev.model} {dev.rated_current_In:.0f}A" if dev else "No device"

    status_icon = "✅" if (eq and dev) else ("⚙️" if eq else "⚠️")

    with st.container(border=True):
        hdr_cols = st.columns([0.5, 3, 3, 2, 1.5])
        with hdr_cols[0]:
            st.markdown(f"**{status_icon}**")
        with hdr_cols[1]:
            new_name = st.text_input("", value=node.name, key=f"nname_{node.id}", label_visibility="collapsed")
            if new_name != node.name:
                node.name = new_name

        with hdr_cols[2]:
            level_opts = list(LEVEL_LABELS.keys())
            lvl_idx = level_opts.index(node.level) if node.level in level_opts else 0
            new_level = st.selectbox("", level_opts, index=lvl_idx, format_func=lambda x: LEVEL_LABELS[x], key=f"nlvl_{node.id}", label_visibility="collapsed")
            if new_level != node.level:
                node.level = new_level

        with hdr_cols[3]:
            st.caption(f"🔌 {eq_label}")
            st.caption(f"🔧 {dev_label}")

        with hdr_cols[4]:
            if st.button("🗑️", key=f"del_{node.id}", help="Delete node"):
                session.delete_node_from_route(route.id, node.id)
                st.rerun()

        # Expand to add/edit equipment and device
        exp_key = f"exp_{node.id}"
        with st.expander("⚙️ Configure Equipment & Protective Device"):
            tab_eq, tab_dev = st.tabs(["🏭 Equipment", "🔌 Protective Device"])

            with tab_eq:
                new_eq = render_equipment_form(node.id, existing=eq)
                if new_eq:
                    new_eq.node_id = node.id
                    session.update_node_equipment(node.id, new_eq)
                    st.success(f"✅ Equipment saved: {new_eq.equipment_type.value}")
                    st.rerun()

            with tab_dev:
                new_dev = render_device_selector(node.id, existing=dev)
                if new_dev:
                    session.update_node_device(node.id, new_dev)
                    st.success(f"✅ Device saved: {new_dev.make} {new_dev.model}")
                    st.rerun()

        # Add downstream node button
        add_cols = st.columns([1,1,4])
        with add_cols[0]:
            next_level = min(node.level + 1, 4)
            if st.button(f"➕ Add L{next_level} Node Below", key=f"add_dn_{node.id}"):
                _add_node(route, level=next_level, after_idx=idx)

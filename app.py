"""
app.py — PDC Assistant v2.0
⚡ Route-Based LV Protection Coordination Engine
IEC 60947-2 / IEEE 242 | Data Center Grade
"""
import uuid
import streamlit as st

st.set_page_config(
    page_title="PDC Assistant v2.0",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

from core import session
from core.models import Route, Node, Equipment, EquipmentType, ProtectiveDevice, DeviceType
from engine.recommendation_engine import recommend_for_route
from ui.route_builder import render_route_builder
from ui.results_panel import render_results
from ui.topology_view import render_topology
from utils.export import results_to_csv

session.init_session()

st.markdown("""
<style>
  .main > div { padding-top: 0.5rem; }
  .stMetric label { font-size: 0.72rem !important; color: #555; }
  div[data-testid="metric-container"] { background:#f8f9fa; padding:8px 10px; border-radius:6px; }
  div[data-testid="stExpander"] { border:1px solid #e4e4e4; border-radius:8px; margin-bottom:6px; }
  .stTabs [data-baseweb="tab"] { font-size:1rem; font-weight:600; }
</style>
""", unsafe_allow_html=True)


# ── Demo loader (must be defined before sidebar) ─────────────────────────────
def _load_demo():
    proj = session.get_project()
    proj.routes = [r for r in proj.routes if r.name != "Critical Path A — Data Center"]

    route = Route(id=str(uuid.uuid4()), name="Critical Path A — Data Center", path_type="NORMAL")

    def mk(name, level, et, params, make, model, tu, In, Icu, Icw=None):
        nid = str(uuid.uuid4())
        dt  = DeviceType.ACB if In >= 400 else DeviceType.MCCB
        dev = ProtectiveDevice(device_type=dt, make=make, model=model, trip_unit=tu,
                               rated_current_In=In, Icu=Icu, Icw=Icw or Icu)
        dev.has_ZSI = tu in ["Micrologic 5.0 / 6.0","Micrologic 7.0","Ekip Touch / Hi-Touch","IQ / Power Defense","ETU 45M / 55M (3WL)"]
        eq = Equipment(id=str(uuid.uuid4()), name=name, equipment_type=et, params=params, node_id=nid, protective_device=dev)
        return Node(id=nid, name=name, level=level, equipment=eq)

    nodes = [
        mk("TX Incomer (2500kVA)", 0, EquipmentType.TRANSFORMER,
           {"kva":2500,"VLV_V":433,"Usc_pct":7.25,"k_inrush":10,"t_inrush_sec":0.2,"t_sc_rated_sec":2.0,"k_asym_factor":1.0},
           "Schneider Electric","Masterpact MTZ2","Micrologic 5.0 / 6.0",4000,65,65),
        mk("MDB (Main Distribution)", 1, EquipmentType.PANEL,
           {"kW":2000,"VLV_V":433,"pf":0.9,"load_type":"Mixed"},
           "ABB","Emax2 E3","Ekip Touch / Hi-Touch",3200,65,65),
        mk("SDB — UPS 800kVA Feed", 2, EquipmentType.UPS,
           {"kva":800,"V_out":415,"ups_type":"Online Double Conversion","static_fault_multiplier":1.25,"bypass_available":True,"VLV_V":415},
           "Siemens","3WL6","ETU 45M / 55M (3WL)",1600,50,50),
        mk("PDU-A (IT Load 400kW)", 3, EquipmentType.STATIC_LOAD,
           {"kW":400,"VLV_V":415,"pf":0.9,"load_type":"IT Load"},
           "Schneider Electric","Compact NSX630","Micrologic 5.0 / 6.0",630,36),
    ]

    for n in nodes:
        route.nodes.append(n)
        proj.nodes[n.id] = n

    proj.routes.append(route)
    st.session_state.active_route_id = route.id

    res = recommend_for_route(route, proj)
    session.save_results(route.id, res)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("# ⚡ PDC Assistant")
    st.markdown("**LV Protection Coordination**")
    st.markdown("*IEC 60947-2 / IEEE 242*")
    st.divider()

    proj = session.get_project()
    proj.name        = st.text_input("📁 Project", value=proj.name)
    proj.description = st.text_area("Description", value=proj.description, height=50)
    st.divider()

    st.markdown("**Routes**")
    with st.expander("➕ New Route"):
        nr_name = st.text_input("Name", value=f"Route {len(proj.routes)+1}", key="nrname")
        nr_type = st.selectbox("Type", ["NORMAL","UPS","BYPASS","GENERATOR"], key="nrtype")
        if st.button("Create", type="primary", use_container_width=True):
            session.add_route(nr_name, nr_type)
            st.rerun()

    if proj.routes:
        r_names = [r.name for r in proj.routes]
        active  = session.get_active_route()
        ai      = proj.routes.index(active) if active in proj.routes else 0
        si = st.selectbox("Active Route", range(len(r_names)), format_func=lambda i: r_names[i], index=ai)
        st.session_state.active_route_id = proj.routes[si].id

        bcols = st.columns(2)
        with bcols[0]:
            if st.button("🗑️ Delete", use_container_width=True):
                session.delete_route(proj.routes[si].id)
                st.rerun()
        with bcols[1]:
            active = session.get_active_route()
            if active and st.button("▶️ Analyse", type="primary", use_container_width=True):
                with st.spinner("Computing..."):
                    res = recommend_for_route(active, proj)
                    session.save_results(active.id, res)
                st.rerun()

        active = session.get_active_route()
        res    = st.session_state.analysis_results.get(active.id if active else "", {})
        if res and active:
            csv_data = results_to_csv(active, res)
            st.download_button("📥 Export CSV", csv_data,
                               file_name=f"PDC_{active.name.replace(' ','_')}.csv",
                               mime="text/csv", use_container_width=True)

    st.divider()
    if st.button("📦 Load Demo Route", use_container_width=True):
        _load_demo()
        st.rerun()

    st.divider()
    # Summary stats
    if proj.routes:
        total_nodes = sum(len(r.nodes) for r in proj.routes)
        total_results = sum(len(v) for v in st.session_state.analysis_results.values())
        st.metric("Routes", len(proj.routes))
        st.metric("Total Nodes", total_nodes)
    st.caption("v2.0 | IEC 60947-2 Engine")


# ── Main Content ──────────────────────────────────────────────────────────────
st.markdown("# ⚡ PDC Assistant — LV Protection Coordination Engine v2.0")
st.caption("Data Center Grade | IEC 60947-2 | IEEE 242 | IEC 60076-5 | IEEE C57.109")

active_route = session.get_active_route()
results = st.session_state.analysis_results.get(active_route.id if active_route else "", {})

if not proj.routes:
    st.markdown("""
    <div style="text-align:center;padding:60px 20px;background:linear-gradient(135deg,#667eea22,#764ba222);border-radius:16px;border:1px solid #ddd">
        <h2>⚡ Welcome to PDC Assistant v2.0</h2>
        <p style="font-size:1.05em;color:#444">Complete LSIG Protection Coordination Engine for Data Center LV Systems</p>
        <br>
        <p>📦 Click <b>Load Demo Route</b> in the sidebar for an instant Data Center example</p>
        <p>➕ Or create a new route and start building your coordination study</p>
        <br>
        <table style="margin:auto;text-align:left;font-size:0.9em">
          <tr><td>✅ Transformer, Generator, UPS, Motor, Cable, Load</td></tr>
          <tr><td>✅ Schneider Micrologic, ABB Ekip, Siemens ETU, Eaton IQ, L&amp;T</td></tr>
          <tr><td>✅ LSIG full calculation with OEM tap-step snapping</td></tr>
          <tr><td>✅ 4-method selectivity check (Current/Time/I²t/ZSI)</td></tr>
          <tr><td>✅ Transformer thermal damage curve compliance</td></tr>
          <tr><td>✅ Cable adiabatic limit verification</td></tr>
          <tr><td>✅ IEC P-1 to P-7 hard rules enforced</td></tr>
        </table>
    </div>
    """, unsafe_allow_html=True)
else:
    tab1, tab2, tab3 = st.tabs(["🗺️  Route Builder", "⚡  Coordination Results", "📊  Network Topology"])

    with tab1:
        render_route_builder()

    with tab2:
        if active_route and results:
            render_results(active_route, results)
        elif active_route:
            col1, col2 = st.columns([1, 3])
            with col1:
                if st.button("▶️ Run Analysis Now", type="primary", use_container_width=True):
                    with st.spinner("Computing LSIG settings..."):
                        res = recommend_for_route(active_route, proj)
                        session.save_results(active_route.id, res)
                    st.rerun()
            with col2:
                st.info("Click **▶️ Analyse** (sidebar) or the button above to compute LSIG settings for this route.")

    with tab3:
        if active_route:
            render_topology(active_route, results if results else None)
        else:
            st.info("Select a route to view its topology.")

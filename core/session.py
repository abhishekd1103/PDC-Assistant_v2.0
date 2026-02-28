"""core/session.py — Streamlit session state manager"""
import uuid
import streamlit as st
from core.models import Project, Route, Node, Equipment, ProtectiveDevice, LSIGSettings


def init_session():
    if "project" not in st.session_state:
        st.session_state.project = Project(id=str(uuid.uuid4()), name="New PDC Project")
    if "active_route_id" not in st.session_state:
        st.session_state.active_route_id = None
    if "analysis_results" not in st.session_state:
        st.session_state.analysis_results = {}
    if "active_tab" not in st.session_state:
        st.session_state.active_tab = 0


def get_project() -> Project:
    return st.session_state.project


def get_active_route() -> Route | None:
    proj = get_project()
    rid = st.session_state.get("active_route_id")
    for r in proj.routes:
        if r.id == rid:
            return r
    return None


def add_route(name: str, path_type: str = "NORMAL") -> Route:
    proj = get_project()
    route = Route(id=str(uuid.uuid4()), name=name, path_type=path_type, nodes=[])
    proj.routes.append(route)
    st.session_state.active_route_id = route.id
    return route


def add_node_to_route(route_id: str, node: Node):
    proj = get_project()
    for r in proj.routes:
        if r.id == route_id:
            r.nodes.append(node)
            proj.nodes[node.id] = node
            break


def update_node_equipment(node_id: str, equipment: Equipment):
    proj = get_project()
    if node_id in proj.nodes:
        proj.nodes[node_id].equipment = equipment
        # Also update in routes
        for r in proj.routes:
            for n in r.nodes:
                if n.id == node_id:
                    n.equipment = equipment


def update_node_device(node_id: str, device: ProtectiveDevice):
    proj = get_project()
    if node_id in proj.nodes:
        if proj.nodes[node_id].equipment is None:
            proj.nodes[node_id].equipment = Equipment(id=node_id, node_id=node_id)
        proj.nodes[node_id].equipment.protective_device = device
        for r in proj.routes:
            for n in r.nodes:
                if n.id == node_id and n.equipment:
                    n.equipment.protective_device = device


def save_results(route_id: str, results: dict):
    st.session_state.analysis_results[route_id] = results


def delete_route(route_id: str):
    proj = get_project()
    proj.routes = [r for r in proj.routes if r.id != route_id]
    if st.session_state.active_route_id == route_id:
        st.session_state.active_route_id = proj.routes[0].id if proj.routes else None


def delete_node_from_route(route_id: str, node_id: str):
    proj = get_project()
    for r in proj.routes:
        if r.id == route_id:
            r.nodes = [n for n in r.nodes if n.id != node_id]
    if node_id in proj.nodes:
        del proj.nodes[node_id]

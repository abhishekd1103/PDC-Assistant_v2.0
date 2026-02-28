"""core/network.py — Route/Path/Node graph management"""
from core.models import Project, Route, Node


def get_upstream_node(project: Project, route: Route, node_id: str) -> Node | None:
    for i, n in enumerate(route.nodes):
        if n.id == node_id and i > 0:
            return route.nodes[i - 1]
    return None


def get_downstream_nodes(project: Project, route: Route, node_id: str) -> list:
    results = []
    for i, n in enumerate(route.nodes):
        if n.id == node_id and i < len(route.nodes) - 1:
            results.append(route.nodes[i + 1])
    return results


def get_hierarchy_level(route: Route, node_id: str) -> int:
    for n in route.nodes:
        if n.id == node_id:
            return n.level
    return -1


def get_nodes_at_level(route: Route, level: int) -> list:
    return [n for n in route.nodes if n.level == level]


def build_adjacency(project: Project) -> dict:
    adj = {}
    for node_id, node in project.nodes.items():
        adj[node_id] = node.downstream_node_ids[:]
    return adj

"""
topology.py – NetworkX graph management and topology generators.

Provides the NetworkTopology class that wraps a networkx.Graph and offers
methods to add/remove devices & links, generate standard topologies (Star,
Bus, Ring, Mesh), and serialize/deserialize state for Streamlit session_state.
"""

import networkx as nx
import json
from typing import Optional


class NetworkTopology:
    """
    Wraps a NetworkX graph and provides topology management utilities.
    
    Attributes
    ----------
    graph : nx.Graph
        The underlying NetworkX graph object.
    """

    def __init__(self):
        self.graph: nx.Graph = nx.Graph()

    # ------------------------------------------------------------------
    # Device (node) management
    # ------------------------------------------------------------------

    def add_device(self, device_id: str, **attrs) -> bool:
        """
        Add a network device node to the graph.

        Parameters
        ----------
        device_id : str
            Unique identifier for the device.
        **attrs : dict
            Node attributes (e.g. name, type, ip_address, status).

        Returns
        -------
        bool
            True if added successfully, False if device_id already exists.
        """
        if device_id in self.graph.nodes:
            return False
        self.graph.add_node(device_id, **attrs)
        return True

    def remove_device(self, device_id: str) -> bool:
        """Remove a device and all its connected links."""
        if device_id not in self.graph.nodes:
            return False
        self.graph.remove_node(device_id)
        return True

    def get_device_attrs(self, device_id: str) -> Optional[dict]:
        """Return attribute dictionary for a device, or None if not found."""
        if device_id not in self.graph.nodes:
            return None
        return dict(self.graph.nodes[device_id])

    def update_device_attr(self, device_id: str, **attrs) -> bool:
        """Update attributes on an existing device node."""
        if device_id not in self.graph.nodes:
            return False
        for k, v in attrs.items():
            self.graph.nodes[device_id][k] = v
        return True

    # ------------------------------------------------------------------
    # Link (edge) management
    # ------------------------------------------------------------------

    def add_link(self, u: str, v: str, weight: float = 1.0, **attrs) -> bool:
        """
        Add a weighted link between two devices.

        Parameters
        ----------
        u, v : str
            Node IDs for both endpoints.
        weight : float
            Link cost / weight used by routing algorithms.

        Returns
        -------
        bool
            True on success, False if either node is missing or link exists.
        """
        if u not in self.graph.nodes or v not in self.graph.nodes:
            return False
        if self.graph.has_edge(u, v):
            return False
        self.graph.add_edge(u, v, weight=weight, active=True, **attrs)
        return True

    def remove_link(self, u: str, v: str) -> bool:
        """Remove a link between two devices."""
        if not self.graph.has_edge(u, v):
            return False
        self.graph.remove_edge(u, v)
        return True

    def set_link_active(self, u: str, v: str, active: bool) -> bool:
        """Enable or disable a link without removing it."""
        if not self.graph.has_edge(u, v):
            return False
        self.graph[u][v]["active"] = active
        return True

    def get_active_graph(self) -> nx.Graph:
        """
        Return a subgraph containing only active links.
        
        Used by routing algorithms to respect link failures.
        """
        active_edges = [
            (u, v, d)
            for u, v, d in self.graph.edges(data=True)
            if d.get("active", True)
        ]
        # Also filter out nodes that are disabled
        active_nodes = [
            n for n, d in self.graph.nodes(data=True)
            if d.get("active", True)
        ]
        sub = self.graph.__class__()
        sub.add_nodes_from(
            [(n, self.graph.nodes[n]) for n in active_nodes]
        )
        sub.add_edges_from(active_edges)
        return sub

    # ------------------------------------------------------------------
    # Topology generators
    # ------------------------------------------------------------------

    def _next_id(self, prefix: str, existing: set) -> str:
        """Generate a new unique device ID with the given prefix."""
        i = 1
        while f"{prefix}{i}" in existing:
            i += 1
        return f"{prefix}{i}"

    def create_star(self, num_leaves: int = 4) -> None:
        """
        Generate a Star topology.

        One central hub connected to `num_leaves` computers.
        """
        self.graph.clear()
        hub = "SW1"
        self.graph.add_node(hub, name="Hub Switch", type="switch",
                            ip_address="192.168.1.1", active=True)
        for i in range(1, num_leaves + 1):
            leaf_id = f"PC{i}"
            self.graph.add_node(leaf_id, name=f"Computer {i}", type="computer",
                                ip_address=f"192.168.1.{i + 1}", active=True)
            self.graph.add_edge(hub, leaf_id, weight=1.0, active=True)

    def create_bus(self, num_nodes: int = 5) -> None:
        """
        Generate a Bus topology.

        Devices connected in a linear chain.
        """
        self.graph.clear()
        for i in range(1, num_nodes + 1):
            node_id = f"PC{i}"
            self.graph.add_node(node_id, name=f"Computer {i}", type="computer",
                                ip_address=f"192.168.2.{i}", active=True)
            if i > 1:
                self.graph.add_edge(f"PC{i - 1}", node_id,
                                    weight=1.0, active=True)

    def create_ring(self, num_nodes: int = 5) -> None:
        """
        Generate a Ring topology.

        Each node connects to exactly two neighbors forming a closed ring.
        """
        self.graph.clear()
        for i in range(1, num_nodes + 1):
            node_id = f"R{i}"
            self.graph.add_node(node_id, name=f"Router {i}", type="router",
                                ip_address=f"10.0.0.{i}", active=True)
        for i in range(1, num_nodes + 1):
            u = f"R{i}"
            v = f"R{(i % num_nodes) + 1}"
            self.graph.add_edge(u, v, weight=1.0, active=True)

    def create_mesh(self, num_nodes: int = 5) -> None:
        """
        Generate a full Mesh topology.

        Every device is directly connected to every other device.
        """
        self.graph.clear()
        for i in range(1, num_nodes + 1):
            node_id = f"R{i}"
            self.graph.add_node(node_id, name=f"Router {i}", type="router",
                                ip_address=f"172.16.0.{i}", active=True)
        nodes = list(self.graph.nodes)
        import random
        for idx, u in enumerate(nodes):
            for v in nodes[idx + 1:]:
                weight = round(random.uniform(1, 10), 1)
                self.graph.add_edge(u, v, weight=weight, active=True)

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        """Serialize the graph to a JSON-compatible dictionary."""
        # edges_key added for NetworkX >=3.4 compatibility
        try:
            return nx.node_link_data(self.graph, edges="links")
        except TypeError:
            return nx.node_link_data(self.graph)

    def from_dict(self, data: dict) -> None:
        """Restore graph state from a serialized dictionary."""
        try:
            self.graph = nx.node_link_graph(data, edges="links")
        except TypeError:
            self.graph = nx.node_link_graph(data)

    # ------------------------------------------------------------------
    # Statistics helpers
    # ------------------------------------------------------------------

    def node_count(self) -> int:
        return self.graph.number_of_nodes()

    def edge_count(self) -> int:
        return self.graph.number_of_edges()

    def active_edge_count(self) -> int:
        return sum(
            1 for _, _, d in self.graph.edges(data=True) if d.get("active", True)
        )

    def is_empty(self) -> bool:
        return self.graph.number_of_nodes() == 0

    def node_list(self) -> list:
        return list(self.graph.nodes)

    def edge_list(self) -> list:
        return [(u, v, d.get("weight", 1.0)) for u, v, d in self.graph.edges(data=True)]

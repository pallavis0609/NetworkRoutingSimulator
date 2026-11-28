"""
test_routing.py – Unit tests for routing algorithms and topology logic.

Run with:  python -m pytest tests/ -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
import networkx as nx
from modules.topology import NetworkTopology
from modules.devices import DeviceManager, validate_ip_address, validate_device_id
from modules.routing import RoutingEngine


# ===========================================================================
# Fixtures
# ===========================================================================

@pytest.fixture
def simple_weighted_graph():
    """
    Graph:  A --(4)-- B --(1)-- C
                      |
                     (2)
                      |
                      D --(1)-- C
    Dijkstra: A→C = A→B→D→C (cost=7)? Let's check manually:
        A→B = 4, B→C = 1  → total 5
        A→B = 4, B→D = 2, D→C = 1 → total 7
    So Dijkstra picks A→B→C (cost 5), BFS also picks A→B→C (2 hops).
    """
    G = nx.Graph()
    G.add_node("A", active=True)
    G.add_node("B", active=True)
    G.add_node("C", active=True)
    G.add_node("D", active=True)
    G.add_edge("A", "B", weight=4.0, active=True)
    G.add_edge("B", "C", weight=1.0, active=True)
    G.add_edge("B", "D", weight=2.0, active=True)
    G.add_edge("D", "C", weight=1.0, active=True)
    return G


@pytest.fixture
def diverging_graph():
    """
    Graph where BFS and Dijkstra give DIFFERENT results:
        S --(10)-- A --(1)-- T
        S --(1)--  B --(1)-- C --(1)-- T
    BFS: S→A→T (2 hops)
    Dijkstra: S→B→C→T (cost=3, cheaper than 11)
    """
    G = nx.Graph()
    for n in ["S", "A", "B", "C", "T"]:
        G.add_node(n, active=True)
    G.add_edge("S", "A", weight=10.0, active=True)
    G.add_edge("A", "T", weight=1.0, active=True)
    G.add_edge("S", "B", weight=1.0, active=True)
    G.add_edge("B", "C", weight=1.0, active=True)
    G.add_edge("C", "T", weight=1.0, active=True)
    return G


@pytest.fixture
def disconnected_graph():
    """Graph with two isolated components."""
    G = nx.Graph()
    G.add_node("X", active=True)
    G.add_node("Y", active=True)
    G.add_node("Z", active=True)
    G.add_edge("X", "Y", weight=1.0, active=True)
    # Z is isolated
    return G


# ===========================================================================
# Dijkstra tests
# ===========================================================================

class TestDijkstra:

    def test_simple_shortest_path(self, simple_weighted_graph):
        result = RoutingEngine.dijkstra(simple_weighted_graph, "A", "C")
        assert result.success
        assert result.path == ["A", "B", "C"]
        assert result.cost == pytest.approx(5.0)
        assert result.hops == 2

    def test_same_source_destination(self, simple_weighted_graph):
        result = RoutingEngine.dijkstra(simple_weighted_graph, "A", "A")
        assert result.success
        assert result.path == ["A"]
        assert result.cost == 0
        assert result.hops == 0

    def test_no_path_disconnected(self, disconnected_graph):
        result = RoutingEngine.dijkstra(disconnected_graph, "X", "Z")
        assert not result.success
        assert "No path" in result.error

    def test_missing_source(self, simple_weighted_graph):
        result = RoutingEngine.dijkstra(simple_weighted_graph, "MISSING", "C")
        assert not result.success

    def test_missing_target(self, simple_weighted_graph):
        result = RoutingEngine.dijkstra(simple_weighted_graph, "A", "MISSING")
        assert not result.success

    def test_diverging_prefers_low_cost(self, diverging_graph):
        result = RoutingEngine.dijkstra(diverging_graph, "S", "T")
        assert result.success
        assert result.cost == pytest.approx(3.0)
        assert result.path == ["S", "B", "C", "T"]

    def test_execution_time_recorded(self, simple_weighted_graph):
        result = RoutingEngine.dijkstra(simple_weighted_graph, "A", "C")
        assert result.execution_time_ms >= 0


# ===========================================================================
# BFS tests
# ===========================================================================

class TestBFS:

    def test_minimum_hops(self, diverging_graph):
        """BFS should take S→A→T (2 hops) not S→B→C→T (3 hops)."""
        result = RoutingEngine.bfs(diverging_graph, "S", "T")
        assert result.success
        assert result.hops == 2
        assert result.path == ["S", "A", "T"]

    def test_simple_graph(self, simple_weighted_graph):
        result = RoutingEngine.bfs(simple_weighted_graph, "A", "C")
        assert result.success
        assert result.hops == 2

    def test_same_source_destination(self, simple_weighted_graph):
        result = RoutingEngine.bfs(simple_weighted_graph, "B", "B")
        assert result.success
        assert result.hops == 0

    def test_no_path(self, disconnected_graph):
        result = RoutingEngine.bfs(disconnected_graph, "X", "Z")
        assert not result.success

    def test_missing_node(self, simple_weighted_graph):
        result = RoutingEngine.bfs(simple_weighted_graph, "GHOST", "C")
        assert not result.success

    def test_bfs_vs_dijkstra_differ(self, diverging_graph):
        dijk = RoutingEngine.dijkstra(diverging_graph, "S", "T")
        bfs  = RoutingEngine.bfs(diverging_graph, "S", "T")
        # They should choose DIFFERENT paths in this graph
        assert dijk.path != bfs.path
        assert dijk.cost < bfs.cost          # Dijkstra is cheaper
        assert bfs.hops < dijk.hops          # BFS has fewer hops


# ===========================================================================
# Algorithm comparison tests
# ===========================================================================

class TestComparison:

    def test_comparison_returns_both(self, simple_weighted_graph):
        comp = RoutingEngine.compare(simple_weighted_graph, "A", "C")
        assert "dijkstra" in comp
        assert "bfs" in comp
        assert "explanation" in comp
        assert isinstance(comp["explanation"], str)

    def test_comparison_same_path_message(self, simple_weighted_graph):
        """When both algorithms find the same path, explanation notes it."""
        comp = RoutingEngine.compare(simple_weighted_graph, "A", "C")
        # Both should find A→B→C
        assert comp["dijkstra"].path == comp["bfs"].path
        assert "same path" in comp["explanation"].lower()

    def test_comparison_diverging_message(self, diverging_graph):
        comp = RoutingEngine.compare(diverging_graph, "S", "T")
        assert comp["dijkstra"].path != comp["bfs"].path
        # Explanation should mention Dijkstra finding cheaper path
        assert "dijkstra" in comp["explanation"].lower()


# ===========================================================================
# Routing table tests
# ===========================================================================

class TestRoutingTable:

    def test_routing_table_shape(self, simple_weighted_graph):
        df = RoutingEngine.generate_routing_table(simple_weighted_graph, "A")
        # 3 other nodes → 3 rows
        assert len(df) == 3
        assert "Destination" in df.columns
        assert "Next Hop" in df.columns
        assert "Total Cost" in df.columns
        assert "Path" in df.columns

    def test_all_routing_tables(self, simple_weighted_graph):
        tables = RoutingEngine.compute_all_routing_tables(simple_weighted_graph)
        assert len(tables) == 4  # A, B, C, D
        for node, df in tables.items():
            assert isinstance(df.shape[0], int)

    def test_disconnected_routing_table(self, disconnected_graph):
        df = RoutingEngine.generate_routing_table(disconnected_graph, "X")
        z_row = df[df["Destination"] == "Z"]
        assert len(z_row) == 1
        assert z_row.iloc[0]["Total Cost"] == "∞"


# ===========================================================================
# Topology tests
# ===========================================================================

class TestTopology:

    def test_star_topology(self):
        t = NetworkTopology()
        t.create_star(4)
        assert t.node_count() == 5   # 1 hub + 4 leaves
        assert t.edge_count() == 4

    def test_bus_topology(self):
        t = NetworkTopology()
        t.create_bus(5)
        assert t.node_count() == 5
        assert t.edge_count() == 4   # linear chain

    def test_ring_topology(self):
        t = NetworkTopology()
        t.create_ring(5)
        assert t.node_count() == 5
        assert t.edge_count() == 5   # each node connects to next + wraps

    def test_mesh_topology(self):
        t = NetworkTopology()
        t.create_mesh(4)
        assert t.node_count() == 4
        assert t.edge_count() == 6   # 4C2 = 6

    def test_add_remove_device(self):
        t = NetworkTopology()
        assert t.add_device("R1", name="Router 1", type="router",
                            ip_address="10.0.0.1", active=True)
        assert t.node_count() == 1
        # Duplicate ID should fail
        assert not t.add_device("R1", name="Router Dupe", type="router",
                                 ip_address="10.0.0.2", active=True)
        assert t.remove_device("R1")
        assert t.node_count() == 0

    def test_add_link(self):
        t = NetworkTopology()
        t.add_device("A", active=True)
        t.add_device("B", active=True)
        assert t.add_link("A", "B", weight=5.0)
        assert not t.add_link("A", "B", weight=5.0)   # duplicate
        assert t.edge_count() == 1

    def test_link_active_toggle(self):
        t = NetworkTopology()
        t.add_device("A", active=True)
        t.add_device("B", active=True)
        t.add_link("A", "B", weight=1.0)
        t.set_link_active("A", "B", False)
        active_g = t.get_active_graph()
        assert active_g.number_of_edges() == 0

    def test_serialization_round_trip(self):
        t = NetworkTopology()
        t.create_ring(3)
        data = t.to_dict()
        t2 = NetworkTopology()
        t2.from_dict(data)
        assert t2.node_count() == t.node_count()
        assert t2.edge_count() == t.edge_count()


# ===========================================================================
# Device validation tests
# ===========================================================================

class TestValidation:

    def test_valid_ip(self):
        assert validate_ip_address("192.168.1.1") is None
        assert validate_ip_address("10.0.0.1") is None
        assert validate_ip_address("0.0.0.0") is None
        assert validate_ip_address("255.255.255.255") is None

    def test_invalid_ip(self):
        assert validate_ip_address("999.168.1.1") is not None
        assert validate_ip_address("192.168.1") is not None
        assert validate_ip_address("not_an_ip") is not None
        assert validate_ip_address("192.168.1.256") is not None

    def test_valid_device_id(self):
        assert validate_device_id("R1", []) is None
        assert validate_device_id("PC-1", []) is None
        assert validate_device_id("Switch_2", []) is None

    def test_duplicate_device_id(self):
        err = validate_device_id("R1", ["R1", "R2"])
        assert err is not None
        assert "already exists" in err

    def test_empty_device_id(self):
        err = validate_device_id("", [])
        assert err is not None

    def test_invalid_device_id_chars(self):
        err = validate_device_id("Router 1", [])  # space not allowed
        assert err is not None


# ===========================================================================
# Edge cases
# ===========================================================================

class TestEdgeCases:

    def test_single_node_network(self):
        G = nx.Graph()
        G.add_node("only", active=True)
        result = RoutingEngine.dijkstra(G, "only", "other")
        assert not result.success

    def test_empty_graph(self):
        G = nx.Graph()
        result = RoutingEngine.dijkstra(G, "A", "B")
        assert not result.success

    def test_routing_table_single_node(self):
        G = nx.Graph()
        G.add_node("A", active=True)
        df = RoutingEngine.generate_routing_table(G, "A")
        assert len(df) == 0  # No other nodes

    def test_star_connectivity(self):
        t = NetworkTopology()
        t.create_star(4)
        G = t.graph
        for n in t.node_list():
            if n != "SW1":
                result = RoutingEngine.dijkstra(G, "SW1", n)
                assert result.success

    def test_ring_all_pairs_reachable(self):
        t = NetworkTopology()
        t.create_ring(5)
        G = t.graph
        nodes = t.node_list()
        for i, s in enumerate(nodes):
            for d in nodes:
                if s != d:
                    r = RoutingEngine.dijkstra(G, s, d)
                    assert r.success, f"No path from {s} to {d} in ring"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

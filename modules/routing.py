"""
routing.py – Routing algorithms and routing table generation.

Implements Dijkstra's shortest path and BFS path algorithms using NetworkX,
provides algorithm comparison, and generates routing tables as DataFrames.
"""

import time
import networkx as nx
import pandas as pd
from typing import Optional


# ---------------------------------------------------------------------------
# Result data structures
# ---------------------------------------------------------------------------

class RouteResult:
    """Holds the result of a routing algorithm run."""

    def __init__(
        self,
        algorithm: str,
        source: str,
        target: str,
        path: list,
        cost: float,
        hops: int,
        execution_time_ms: float,
        success: bool,
        error: str = "",
    ):
        self.algorithm = algorithm
        self.source = source
        self.target = target
        self.path = path
        self.cost = cost
        self.hops = hops
        self.execution_time_ms = execution_time_ms
        self.success = success
        self.error = error

    def path_str(self) -> str:
        return " → ".join(self.path) if self.path else "No path"

    def to_dict(self) -> dict:
        return {
            "algorithm": self.algorithm,
            "source": self.source,
            "target": self.target,
            "path": self.path,
            "path_str": self.path_str(),
            "cost": self.cost,
            "hops": self.hops,
            "execution_time_ms": self.execution_time_ms,
            "success": self.success,
            "error": self.error,
        }


# ---------------------------------------------------------------------------
# Routing engine
# ---------------------------------------------------------------------------

class RoutingEngine:
    """
    Implements routing algorithms on a NetworkX graph.

    All methods accept the graph as a parameter so they always use the
    current active subgraph (respecting link/device failures).
    """

    # ------------------------------------------------------------------
    # Dijkstra's Shortest Path
    # ------------------------------------------------------------------

    @staticmethod
    def dijkstra(graph: nx.Graph, source: str, target: str) -> RouteResult:
        """
        Compute the minimum-cost path using Dijkstra's algorithm.

        Uses edge weights as link costs. Falls back gracefully if no path
        exists or nodes are missing.
        """
        if source not in graph.nodes:
            return RouteResult("Dijkstra", source, target, [], 0, 0, 0, False,
                               f"Source node '{source}' not found in graph.")
        if target not in graph.nodes:
            return RouteResult("Dijkstra", source, target, [], 0, 0, 0, False,
                               f"Target node '{target}' not found in graph.")
        if source == target:
            return RouteResult("Dijkstra", source, target, [source], 0, 0, 0, True)

        t0 = time.perf_counter()
        try:
            path = nx.dijkstra_path(graph, source, target, weight="weight")
            cost = nx.dijkstra_path_length(graph, source, target, weight="weight")
            hops = len(path) - 1
            elapsed = (time.perf_counter() - t0) * 1000
            return RouteResult("Dijkstra", source, target, path,
                               round(cost, 3), hops, round(elapsed, 4), True)
        except nx.NetworkXNoPath:
            elapsed = (time.perf_counter() - t0) * 1000
            return RouteResult("Dijkstra", source, target, [], 0, 0, round(elapsed, 4),
                               False, f"No path exists between '{source}' and '{target}'.")
        except nx.NodeNotFound as e:
            return RouteResult("Dijkstra", source, target, [], 0, 0, 0, False, str(e))

    # ------------------------------------------------------------------
    # Breadth-First Search
    # ------------------------------------------------------------------

    @staticmethod
    def bfs(graph: nx.Graph, source: str, target: str) -> RouteResult:
        """
        Find the minimum-hop path using Breadth-First Search.

        BFS ignores edge weights; it finds the path with the fewest links.
        """
        if source not in graph.nodes:
            return RouteResult("BFS", source, target, [], 0, 0, 0, False,
                               f"Source node '{source}' not found in graph.")
        if target not in graph.nodes:
            return RouteResult("BFS", source, target, [], 0, 0, 0, False,
                               f"Target node '{target}' not found in graph.")
        if source == target:
            return RouteResult("BFS", source, target, [source], 0, 0, 0, True)

        t0 = time.perf_counter()
        try:
            path = nx.shortest_path(graph, source, target)   # unweighted = BFS
            hops = len(path) - 1
            # Calculate the actual cost of the BFS path using edge weights
            cost = sum(
                graph[path[i]][path[i + 1]].get("weight", 1.0)
                for i in range(hops)
            )
            elapsed = (time.perf_counter() - t0) * 1000
            return RouteResult("BFS", source, target, path,
                               round(cost, 3), hops, round(elapsed, 4), True)
        except nx.NetworkXNoPath:
            elapsed = (time.perf_counter() - t0) * 1000
            return RouteResult("BFS", source, target, [], 0, 0, round(elapsed, 4),
                               False, f"No path exists between '{source}' and '{target}'.")
        except nx.NodeNotFound as e:
            return RouteResult("BFS", source, target, [], 0, 0, 0, False, str(e))

    # ------------------------------------------------------------------
    # Algorithm comparison
    # ------------------------------------------------------------------

    @staticmethod
    def compare(graph: nx.Graph, source: str, target: str) -> dict:
        """
        Run both Dijkstra and BFS and return a combined comparison dict.

        Returns
        -------
        dict with keys:
            "dijkstra"  : RouteResult
            "bfs"       : RouteResult
            "comparison": dict of side-by-side metric dicts
            "explanation": str
        """
        dijk = RoutingEngine.dijkstra(graph, source, target)
        bfs  = RoutingEngine.bfs(graph, source, target)

        comparison = {
            "Metric": ["Path", "Total Cost", "Hops", "Execution Time (ms)"],
            "Dijkstra": [
                dijk.path_str(),
                dijk.cost if dijk.success else "N/A",
                dijk.hops if dijk.success else "N/A",
                dijk.execution_time_ms,
            ],
            "BFS": [
                bfs.path_str(),
                bfs.cost if bfs.success else "N/A",
                bfs.hops if bfs.success else "N/A",
                bfs.execution_time_ms,
            ],
        }

        # Generate a plain-language explanation
        if dijk.success and bfs.success:
            if dijk.path == bfs.path:
                explanation = (
                    "✅ Both algorithms found the **same path**. This occurs when the "
                    "shortest-hop path also happens to be the cheapest path, or when "
                    "all link weights are equal."
                )
            elif dijk.cost < bfs.cost:
                explanation = (
                    f"🔀 **Dijkstra** found a cheaper path (cost {dijk.cost}) at the "
                    f"expense of more hops ({dijk.hops}), while **BFS** found a path "
                    f"with fewer hops ({bfs.hops}) but higher cost ({bfs.cost}). "
                    "In weighted networks, the minimum-hop path is not always the "
                    "minimum-cost path. Dijkstra considers link weights and finds the "
                    "globally optimal route."
                )
            else:
                explanation = (
                    f"🔀 **BFS** happened to find a path of lower or equal cost "
                    f"({bfs.cost} vs {dijk.cost}). Both paths are valid; the difference "
                    "arises from the specific topology and weight distribution."
                )
        else:
            explanation = "⚠️ One or both algorithms could not find a path."

        return {
            "dijkstra": dijk,
            "bfs": bfs,
            "comparison": comparison,
            "explanation": explanation,
        }

    # ------------------------------------------------------------------
    # Routing table generation
    # ------------------------------------------------------------------

    @staticmethod
    def generate_routing_table(graph: nx.Graph, router_id: str) -> pd.DataFrame:
        """
        Generate the routing table for a specific router.

        The routing table shows, for every other reachable node, the
        next-hop device, total cost, and full path using Dijkstra.

        Returns a pandas DataFrame.
        """
        rows = []
        for target in graph.nodes:
            if target == router_id:
                continue
            result = RoutingEngine.dijkstra(graph, router_id, target)
            if result.success and len(result.path) > 1:
                next_hop = result.path[1]
            elif result.success:
                next_hop = router_id
            else:
                next_hop = "—"
            rows.append({
                "Router": router_id,
                "Destination": target,
                "Next Hop": next_hop,
                "Total Cost": result.cost if result.success else "∞",
                "Hops": result.hops if result.success else "—",
                "Path": result.path_str() if result.success else "No route",
            })
        return pd.DataFrame(rows)

    @staticmethod
    def compute_all_routing_tables(graph: nx.Graph) -> dict:
        """
        Compute routing tables for all nodes in the graph.

        Returns
        -------
        dict mapping node_id → pd.DataFrame
        """
        tables = {}
        for node in graph.nodes:
            tables[node] = RoutingEngine.generate_routing_table(graph, node)
        return tables

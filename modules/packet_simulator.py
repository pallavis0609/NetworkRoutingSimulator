"""
packet_simulator.py – Packet creation and transmission simulation.

Provides the Packet dataclass and PacketSimulator class that simulate
step-by-step packet traversal through a network path, with transmission
logging and animation frame generation for Plotly.
"""

import time
import uuid
import random
from dataclasses import dataclass, field
from typing import List, Optional
import networkx as nx
import plotly.graph_objects as go


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class Packet:
    """Represents a network packet ready for transmission."""
    packet_id: str
    source: str
    destination: str
    payload: str
    size_bytes: int
    algorithm: str                    # "Dijkstra" or "BFS"
    timestamp: str = ""
    path: List[str] = field(default_factory=list)
    status: str = "pending"           # pending | in-transit | delivered | failed
    total_cost: float = 0.0
    hops: int = 0
    transmission_log: List[dict] = field(default_factory=list)


@dataclass
class TransmissionStep:
    """One step in the packet traversal (arrival at a node)."""
    step: int
    node: str
    action: str           # "sent" | "forwarding" | "received"
    timestamp_ms: float
    cumulative_cost: float


# ---------------------------------------------------------------------------
# Packet simulator
# ---------------------------------------------------------------------------

class PacketSimulator:
    """
    Simulates packet transmission across a network graph.

    Maintains a history of all transmissions that have been run.
    """

    def __init__(self):
        self.history: List[dict] = []

    # ------------------------------------------------------------------
    # Packet factory
    # ------------------------------------------------------------------

    def create_packet(
        self,
        source: str,
        destination: str,
        payload: str = "Hello, Network!",
        size_bytes: int = 512,
        algorithm: str = "Dijkstra",
    ) -> Packet:
        """Create a new Packet object with a unique ID."""
        from datetime import datetime
        return Packet(
            packet_id=str(uuid.uuid4())[:8].upper(),
            source=source,
            destination=destination,
            payload=payload,
            size_bytes=size_bytes,
            algorithm=algorithm,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

    # ------------------------------------------------------------------
    # Transmission simulation
    # ------------------------------------------------------------------

    def simulate_transmission(
        self,
        packet: Packet,
        graph: nx.Graph,
        route_result,          # RouteResult from routing.py
    ) -> Packet:
        """
        Simulate step-by-step packet delivery through the given route.

        Populates packet.transmission_log with one entry per hop.
        Updates packet.status, packet.path, packet.total_cost, packet.hops.

        Parameters
        ----------
        packet : Packet
            The packet to transmit.
        graph : nx.Graph
            The active network graph.
        route_result : RouteResult
            Pre-computed routing result.

        Returns
        -------
        Packet with updated status and log.
        """
        if not route_result.success or not route_result.path:
            packet.status = "failed"
            packet.transmission_log = [{
                "step": 1,
                "node": packet.source,
                "action": "❌ Transmission failed – no route to destination",
                "cumulative_cost": 0,
                "timestamp_ms": 0,
            }]
            self._record_history(packet)
            return packet

        path = route_result.path
        packet.path = path
        packet.total_cost = route_result.cost
        packet.hops = route_result.hops
        packet.status = "in-transit"

        log = []
        cumulative_cost = 0.0
        t = 0.0

        for i, node in enumerate(path):
            if i == 0:
                action = f"📤 Packet originated at {node}"
                cost_at_step = 0.0
            elif i == len(path) - 1:
                cost_at_step = graph[path[i - 1]][node].get("weight", 1.0)
                cumulative_cost += cost_at_step
                action = f"📥 Packet delivered to destination {node}"
            else:
                cost_at_step = graph[path[i - 1]][node].get("weight", 1.0)
                cumulative_cost += cost_at_step
                action = f"🔀 Forwarding through {node}  (link cost: {cost_at_step})"

            # Simulate a small delay per hop
            t += random.uniform(0.5, 2.0)
            log.append({
                "step": i + 1,
                "node": node,
                "action": action,
                "cumulative_cost": round(cumulative_cost, 3),
                "timestamp_ms": round(t, 2),
            })

        packet.transmission_log = log
        packet.status = "delivered"
        self._record_history(packet)
        return packet

    # ------------------------------------------------------------------
    # Plotly animation frames
    # ------------------------------------------------------------------

    @staticmethod
    def build_animation_frames(
        path: list,
        graph: nx.Graph,
        pos: dict,
        node_colors_base: dict,
    ) -> list:
        """
        Build Plotly animation frames that show the packet moving node-by-node.

        Parameters
        ----------
        path : list of str
            Ordered list of nodes the packet traverses.
        graph : nx.Graph
            The network graph.
        pos : dict
            Node positions {node_id: (x, y)}.
        node_colors_base : dict
            Default colors per node type.

        Returns
        -------
        list of go.Frame objects.
        """
        frames = []
        for step_i in range(len(path)):
            current_node = path[step_i]
            visited = path[:step_i + 1]

            # Color nodes
            node_colors = []
            node_sizes = []
            for n in graph.nodes:
                if n == current_node:
                    node_colors.append("#FF6B35")  # orange – current
                    node_sizes.append(28)
                elif n in visited:
                    node_colors.append("#00D4FF")  # cyan – visited
                    node_sizes.append(22)
                else:
                    node_colors.append(node_colors_base.get(n, "#4A90D9"))
                    node_sizes.append(18)

            # Edge traces
            edge_x, edge_y = [], []
            highlight_x, highlight_y = [], []
            for u, v in graph.edges():
                x0, y0 = pos[u]
                x1, y1 = pos[v]
                # Check if this edge is part of the traversed path so far
                on_path = False
                for k in range(len(visited) - 1):
                    if (visited[k] == u and visited[k + 1] == v) or \
                       (visited[k] == v and visited[k + 1] == u):
                        on_path = True
                        break
                if on_path:
                    highlight_x += [x0, x1, None]
                    highlight_y += [y0, y1, None]
                else:
                    edge_x += [x0, x1, None]
                    edge_y += [y0, y1, None]

            xs = [pos[n][0] for n in graph.nodes]
            ys = [pos[n][1] for n in graph.nodes]
            labels = list(graph.nodes)

            frame_data = [
                go.Scatter(x=edge_x, y=edge_y, mode="lines",
                           line=dict(color="#2A3A5C", width=2),
                           hoverinfo="none", showlegend=False),
                go.Scatter(x=highlight_x, y=highlight_y, mode="lines",
                           line=dict(color="#00D4FF", width=4),
                           hoverinfo="none", showlegend=False),
                go.Scatter(x=xs, y=ys, mode="markers+text",
                           marker=dict(size=node_sizes, color=node_colors,
                                       line=dict(color="#0A0E1A", width=2)),
                           text=labels, textposition="top center",
                           textfont=dict(color="#E8EAF0"),
                           hoverinfo="text", showlegend=False),
            ]
            frames.append(go.Frame(data=frame_data, name=str(step_i)))
        return frames

    # ------------------------------------------------------------------
    # History
    # ------------------------------------------------------------------

    def _record_history(self, packet: Packet) -> None:
        self.history.append({
            "packet_id": packet.packet_id,
            "source": packet.source,
            "destination": packet.destination,
            "algorithm": packet.algorithm,
            "status": packet.status,
            "hops": packet.hops,
            "total_cost": packet.total_cost,
            "timestamp": packet.timestamp,
            "path": " → ".join(packet.path),
        })

    def get_history_df(self):
        """Return transmission history as a pandas DataFrame."""
        import pandas as pd
        return pd.DataFrame(self.history) if self.history else pd.DataFrame(
            columns=["packet_id", "source", "destination", "algorithm",
                     "status", "hops", "total_cost", "timestamp", "path"]
        )

    def stats(self) -> dict:
        """Return aggregate transmission statistics."""
        total = len(self.history)
        success = sum(1 for h in self.history if h["status"] == "delivered")
        failed = total - success
        avg_cost = (
            sum(h["total_cost"] for h in self.history if h["status"] == "delivered") / success
            if success > 0 else 0
        )
        avg_hops = (
            sum(h["hops"] for h in self.history if h["status"] == "delivered") / success
            if success > 0 else 0
        )
        return {
            "total": total,
            "success": success,
            "failed": failed,
            "avg_cost": round(avg_cost, 2),
            "avg_hops": round(avg_hops, 2),
        }

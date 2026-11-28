"""
performance.py – Network performance analysis and chart generation.

Aggregates simulation statistics from PacketSimulator history and
generates Plotly figures for display in the Performance Analysis page.

NOTE: All latency and utilization metrics are SIMULATED estimates
      based on packet counts, hops, and costs — not physical measurements.
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
import networkx as nx
from typing import List


# ---------------------------------------------------------------------------
# Performance analyzer
# ---------------------------------------------------------------------------

class PerformanceAnalyzer:
    """
    Computes and visualises network performance metrics from simulation data.
    """

    def __init__(self, packet_simulator, topology):
        self.pkt_sim = packet_simulator
        self.topology = topology

    # ------------------------------------------------------------------
    # Aggregate KPIs
    # ------------------------------------------------------------------

    def get_kpis(self) -> dict:
        """
        Return a dictionary of key performance indicators.

        Returns
        -------
        dict with keys: total, success, failed, success_rate, avg_cost,
                        avg_hops, simulated_latency_ms, throughput_estimate
        """
        stats = self.pkt_sim.stats()
        total = stats["total"]
        success = stats["success"]
        failed = stats["failed"]
        avg_cost = stats["avg_cost"]
        avg_hops = stats["avg_hops"]

        # Simulated latency: 2 ms per hop + 0.5 ms per cost unit
        simulated_latency = round(avg_hops * 2.0 + avg_cost * 0.5, 2) if total > 0 else 0

        # Crude throughput estimate: packets per unit time (simulation only)
        throughput = round(success / max(total, 1) * 100, 1)

        return {
            "total": total,
            "success": success,
            "failed": failed,
            "success_rate": round(success / total * 100, 1) if total > 0 else 0,
            "avg_cost": avg_cost,
            "avg_hops": avg_hops,
            "simulated_latency_ms": simulated_latency,
            "throughput_estimate_pct": throughput,
        }

    # ------------------------------------------------------------------
    # Chart generators
    # ------------------------------------------------------------------

    def packet_status_pie(self) -> go.Figure:
        """Pie chart showing successful vs failed transmissions."""
        stats = self.pkt_sim.stats()
        labels = ["Delivered ✅", "Failed ❌"]
        values = [stats["success"], stats["failed"]]
        colors = ["#00D4FF", "#FF4B4B"]

        fig = go.Figure(data=[go.Pie(
            labels=labels, values=values,
            marker=dict(colors=colors,
                        line=dict(color="#0A0E1A", width=2)),
            hole=0.4,
            textinfo="percent+label",
            textfont=dict(color="#E8EAF0"),
        )])
        fig.update_layout(
            **_dark_layout("Packet Transmission Status")
        )
        return fig

    def transmission_history_bar(self) -> go.Figure:
        """Bar chart showing packet outcomes over simulation history."""
        df = self.pkt_sim.get_history_df()
        if df.empty:
            return _empty_figure("No transmission history yet.")

        df["index"] = range(1, len(df) + 1)
        colors = ["#00D4FF" if s == "delivered" else "#FF4B4B"
                  for s in df["status"]]

        fig = go.Figure(go.Bar(
            x=df["index"],
            y=df["total_cost"],
            marker_color=colors,
            text=[f"{r.packet_id}<br>{r.status}" for _, r in df.iterrows()],
            hovertemplate="Packet: %{text}<br>Cost: %{y}<extra></extra>",
        ))
        fig.update_layout(
            xaxis_title="Simulation #",
            yaxis_title="Route Cost",
            **_dark_layout("Route Cost per Transmission"),
        )
        return fig

    def hops_distribution(self) -> go.Figure:
        """Histogram of hop counts across all simulations."""
        df = self.pkt_sim.get_history_df()
        if df.empty:
            return _empty_figure("No data available.")

        delivered = df[df["status"] == "delivered"]
        fig = go.Figure(go.Histogram(
            x=delivered["hops"],
            marker_color="#4A90D9",
            xbins=dict(size=1),
        ))
        fig.update_layout(
            xaxis_title="Number of Hops",
            yaxis_title="Frequency",
            **_dark_layout("Hop Count Distribution"),
        )
        return fig

    def algorithm_comparison_bar(self) -> go.Figure:
        """Compare Dijkstra vs BFS usage frequency."""
        df = self.pkt_sim.get_history_df()
        if df.empty:
            return _empty_figure("No data available.")

        counts = df["algorithm"].value_counts().reset_index()
        counts.columns = ["Algorithm", "Count"]
        colors = ["#00D4FF", "#7B68EE"]

        fig = go.Figure(go.Bar(
            x=counts["Algorithm"],
            y=counts["Count"],
            marker_color=colors[:len(counts)],
            text=counts["Count"],
            textposition="outside",
        ))
        fig.update_layout(
            yaxis_title="Transmissions",
            **_dark_layout("Algorithm Usage Frequency"),
        )
        return fig

    def link_utilization_heatmap(self) -> go.Figure:
        """
        Approximate link utilization heatmap based on how often each
        link appeared in delivered packet paths.
        """
        df = self.pkt_sim.get_history_df()
        if df.empty:
            return _empty_figure("No data available.")

        graph = self.topology.graph
        nodes = sorted(graph.nodes)
        n = len(nodes)
        node_index = {nd: i for i, nd in enumerate(nodes)}

        matrix = np.zeros((n, n))
        delivered = df[df["status"] == "delivered"]

        for _, row in delivered.iterrows():
            path_str = row.get("path", "")
            path = [p.strip() for p in path_str.split("→") if p.strip()]
            for i in range(len(path) - 1):
                u, v = path[i], path[i + 1]
                if u in node_index and v in node_index:
                    ui, vi = node_index[u], node_index[v]
                    matrix[ui][vi] += 1
                    matrix[vi][ui] += 1  # undirected

        fig = go.Figure(go.Heatmap(
            z=matrix,
            x=nodes, y=nodes,
            colorscale="Blues",
            colorbar=dict(title="Usage Count",
                          tickfont=dict(color="#E8EAF0"),
                          titlefont=dict(color="#E8EAF0")),
        ))
        fig.update_layout(
            **_dark_layout("Link Utilization Heatmap (Simulated)"),
        )
        return fig

    def latency_trend(self) -> go.Figure:
        """Line chart of simulated per-packet latency over time."""
        df = self.pkt_sim.get_history_df()
        if df.empty:
            return _empty_figure("No data available.")

        delivered = df[df["status"] == "delivered"].copy()
        delivered["sim_latency_ms"] = (
            delivered["hops"] * 2.0 + delivered["total_cost"] * 0.5
        ).round(2)
        delivered["sim_index"] = range(1, len(delivered) + 1)

        fig = go.Figure(go.Scatter(
            x=delivered["sim_index"],
            y=delivered["sim_latency_ms"],
            mode="lines+markers",
            line=dict(color="#00D4FF", width=2),
            marker=dict(size=6, color="#00D4FF"),
            name="Simulated Latency",
        ))
        fig.update_layout(
            xaxis_title="Simulation #",
            yaxis_title="Simulated Latency (ms)",
            **_dark_layout("Simulated Latency Trend"),
        )
        return fig


# ---------------------------------------------------------------------------
# Shared layout helper
# ---------------------------------------------------------------------------

def _dark_layout(title: str) -> dict:
    return dict(
        title=dict(text=title, font=dict(color="#E8EAF0", size=14)),
        paper_bgcolor="#0F1729",
        plot_bgcolor="#0F1729",
        font=dict(color="#E8EAF0"),
        margin=dict(l=40, r=20, t=50, b=40),
        xaxis=dict(gridcolor="#1E2D4A", zerolinecolor="#1E2D4A"),
        yaxis=dict(gridcolor="#1E2D4A", zerolinecolor="#1E2D4A"),
    )


def _empty_figure(message: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        x=0.5, y=0.5,
        xref="paper", yref="paper",
        showarrow=False,
        font=dict(color="#6B7280", size=14),
    )
    fig.update_layout(**_dark_layout(""))
    return fig

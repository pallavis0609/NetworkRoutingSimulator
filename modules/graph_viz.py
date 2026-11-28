"""
graph_viz.py – Shared Plotly topology visualization utilities.

Provides build_topology_figure() used across multiple pages to render
the network graph consistently with the dark cyberpunk theme.
"""

import networkx as nx
import plotly.graph_objects as go
from typing import Optional, List


# ---------------------------------------------------------------------------
# Node style maps
# ---------------------------------------------------------------------------

NODE_TYPE_COLORS = {
    "computer": "#4A90D9",
    "router": "#00D4FF",
    "switch": "#7B68EE",
}

NODE_TYPE_SYMBOLS = {
    "computer": "square",
    "router": "diamond",
    "switch": "circle",
}


def _get_layout(graph: nx.Graph) -> dict:
    """
    Compute a sensible spring layout with fixed seed for reproducibility.
    Returns a dict mapping node_id -> (x, y).
    """
    if graph.number_of_nodes() == 0:
        return {}
    # Use kamada_kawai for small graphs (better spacing), spring for large
    if graph.number_of_nodes() <= 20:
        try:
            pos = nx.kamada_kawai_layout(graph)
        except Exception:
            pos = nx.spring_layout(graph, seed=42)
    else:
        pos = nx.spring_layout(graph, seed=42, k=1.5)
    return pos


def build_topology_figure(
    graph: nx.Graph,
    highlight_path: Optional[List[str]] = None,
    failed_links: Optional[list] = None,
    failed_devices: Optional[list] = None,
    title: str = "Network Topology",
    show_weights: bool = True,
    height: int = 500,
) -> go.Figure:
    """
    Build a fully themed Plotly figure for the given NetworkX graph.

    Parameters
    ----------
    graph : nx.Graph
        The network graph to render.
    highlight_path : list of str, optional
        List of node IDs forming a path to highlight in cyan.
    failed_links : list of (str, str), optional
        Links to render in red as "failed".
    failed_devices : list of str, optional
        Nodes to render in red as "failed".
    title : str
        Figure title.
    show_weights : bool
        Whether to show edge weight labels.
    height : int
        Figure height in pixels.

    Returns
    -------
    go.Figure
    """
    if graph.number_of_nodes() == 0:
        fig = go.Figure()
        fig.add_annotation(
            text="📡 Network is empty. Add devices to visualize the topology.",
            x=0.5, y=0.5, xref="paper", yref="paper",
            showarrow=False, font=dict(color="#6B7280", size=14),
        )
        fig.update_layout(**_fig_layout(title, height))
        return fig

    pos = _get_layout(graph)
    failed_links = failed_links or []
    failed_devices = failed_devices or []
    highlight_path = highlight_path or []

    fig = go.Figure()

    # ------------------------------------------------------------------
    # Draw edges
    # ------------------------------------------------------------------
    for u, v, data in graph.edges(data=True):
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        weight = data.get("weight", 1.0)
        is_active = data.get("active", True)
        is_failed = (u, v) in [(a, b) for a, b in failed_links] or \
                    (v, u) in [(a, b) for a, b in failed_links]
        # Is this edge on the highlighted path?
        on_path = False
        if len(highlight_path) > 1:
            for k in range(len(highlight_path) - 1):
                pu, pv = highlight_path[k], highlight_path[k + 1]
                if (u == pu and v == pv) or (u == pv and v == pu):
                    on_path = True
                    break

        if is_failed or not is_active:
            color = "#FF4B4B"
            width = 2
            dash = "dash"
        elif on_path:
            color = "#00D4FF"
            width = 4
            dash = "solid"
        else:
            color = "#2A3A5C"
            width = 1.5
            dash = "solid"

        fig.add_trace(go.Scatter(
            x=[x0, x1], y=[y0, y1],
            mode="lines",
            line=dict(color=color, width=width, dash=dash),
            hoverinfo="none",
            showlegend=False,
        ))

        # Edge weight label at midpoint
        if show_weights:
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            status_text = "⛔" if (is_failed or not is_active) else ""
            fig.add_annotation(
                x=mx, y=my,
                text=f"{status_text}{weight}",
                showarrow=False,
                font=dict(size=9, color="#8899BB"),
                bgcolor="rgba(10,14,26,0.6)",
                borderpad=1,
            )

    # ------------------------------------------------------------------
    # Draw nodes
    # ------------------------------------------------------------------
    node_x, node_y, node_text, node_colors, node_sizes, node_symbols = \
        [], [], [], [], [], []
    hover_texts = []

    for n, ndata in graph.nodes(data=True):
        x, y = pos[n]
        node_x.append(x)
        node_y.append(y)

        ntype = ndata.get("type", "computer")
        is_failed_node = n in failed_devices or not ndata.get("active", True)
        on_path_node = n in highlight_path

        if is_failed_node:
            color = "#FF4B4B"
        elif on_path_node:
            if n == highlight_path[0] or n == highlight_path[-1]:
                color = "#FFD700"  # gold for source/dest
            else:
                color = "#00D4FF"
        else:
            color = NODE_TYPE_COLORS.get(ntype, "#4A90D9")

        node_colors.append(color)
        node_sizes.append(22 if on_path_node or is_failed_node else 18)
        node_symbols.append(NODE_TYPE_SYMBOLS.get(ntype, "circle"))

        icon = {"computer": "💻", "router": "📡", "switch": "🔀"}.get(ntype, "🖥️")
        label = f"{icon} {n}"
        node_text.append(label)
        ip = ndata.get("ip_address", "N/A")
        status = "❌ FAILED" if is_failed_node else "✅ Active"
        hover_texts.append(
            f"<b>{n}</b><br>Type: {ntype.capitalize()}<br>IP: {ip}<br>{status}"
        )

    fig.add_trace(go.Scatter(
        x=node_x, y=node_y,
        mode="markers+text",
        marker=dict(
            size=node_sizes,
            color=node_colors,
            symbol=node_symbols,
            line=dict(color="#0A0E1A", width=2),
        ),
        text=node_text,
        textposition="top center",
        textfont=dict(color="#E8EAF0", size=11),
        hovertext=hover_texts,
        hoverinfo="text",
        showlegend=False,
    ))

    # ------------------------------------------------------------------
    # Legend
    # ------------------------------------------------------------------
    for label, color, symbol in [
        ("💻 Computer", "#4A90D9", "square"),
        ("📡 Router", "#00D4FF", "diamond"),
        ("🔀 Switch", "#7B68EE", "circle"),
    ]:
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode="markers",
            marker=dict(size=12, color=color, symbol=symbol),
            name=label,
            showlegend=True,
        ))

    fig.update_layout(**_fig_layout(title, height))
    return fig


def get_pos(graph: nx.Graph) -> dict:
    """Get node positions for a graph (cached-friendly helper)."""
    return _get_layout(graph)


def _fig_layout(title: str, height: int) -> dict:
    return dict(
        title=dict(text=title, font=dict(color="#E8EAF0", size=15)),
        paper_bgcolor="#0F1729",
        plot_bgcolor="#0A0E1A",
        font=dict(color="#E8EAF0"),
        height=height,
        margin=dict(l=20, r=20, t=50, b=20),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        legend=dict(
            bgcolor="rgba(15,23,41,0.8)",
            bordercolor="#2A3A5C",
            borderwidth=1,
            font=dict(color="#E8EAF0"),
            x=0.99, y=0.01,       # bottom-right: avoids overlapping nodes
            xanchor="right",
            yanchor="bottom",
            orientation="v",
        ),
        hovermode="closest",
    )

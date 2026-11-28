"""
p04_routing_algorithms.py – Routing Algorithms page.

Runs Dijkstra and BFS on the current topology, displays results,
compares them side-by-side, and highlights the path in the topology.
"""

import streamlit as st
import pandas as pd
from modules.routing import RoutingEngine
from modules.graph_viz import build_topology_figure


def render():
    st.markdown("""
    <div class="section-header">
        <h2>🔀 Routing Algorithms</h2>
    </div>
    """, unsafe_allow_html=True)

    topo = st.session_state.topology
    report_mgr = st.session_state.report_mgr
    active_graph = topo.get_active_graph()

    if topo.is_empty():
        st.warning("⚠️ Network is empty. Please build a topology first.")
        return

    nodes = topo.node_list()
    if len(nodes) < 2:
        st.warning("⚠️ You need at least 2 devices to run routing algorithms.")
        return

    # ------------------------------------------------------------------
    # Source / Destination selection
    # ------------------------------------------------------------------
    st.markdown("### 🎯 Select Source and Destination")
    c1, c2, c3 = st.columns([2, 2, 1])
    source = c1.selectbox("🟢 Source Node", nodes, key="ra_source")
    dest_opts = [n for n in nodes if n != source]
    destination = c2.selectbox("🔴 Destination Node", dest_opts, key="ra_dest")

    algorithm_choice = c3.selectbox(
        "Algorithm", ["Both", "Dijkstra only", "BFS only"], key="ra_algo"
    )

    run_btn = st.button("▶️ Run Algorithm(s)", type="primary", key="run_algos")

    # ------------------------------------------------------------------
    # Algorithm execution
    # ------------------------------------------------------------------
    if run_btn:
        if source == destination:
            st.error("❌ Source and destination cannot be the same device.")
            return

        st.markdown("---")

        if algorithm_choice in ("Both", "Dijkstra only"):
            dijk_result = RoutingEngine.dijkstra(active_graph, source, destination)
            st.session_state.last_route = dijk_result
        else:
            dijk_result = None

        if algorithm_choice in ("Both", "BFS only"):
            bfs_result = RoutingEngine.bfs(active_graph, source, destination)
        else:
            bfs_result = None

        # Store comparison for session
        if algorithm_choice == "Both" and dijk_result and bfs_result:
            comparison = RoutingEngine.compare(active_graph, source, destination)
            st.session_state.last_comparison = comparison
        else:
            st.session_state.last_comparison = None

        # ------------------------------------------------------------------
        # Display individual results
        # ------------------------------------------------------------------
        if dijk_result:
            _show_result(dijk_result, "Dijkstra's Shortest Path", "#00D4FF")
            if dijk_result.success:
                report_mgr.add_event(
                    "algorithm_comparison",
                    f"Dijkstra: {source} → {destination} | "
                    f"Cost={dijk_result.cost}, Hops={dijk_result.hops}, "
                    f"Path={dijk_result.path_str()}",
                )

        if bfs_result:
            _show_result(bfs_result, "Breadth-First Search (BFS)", "#7B68EE")
            if bfs_result.success:
                report_mgr.add_event(
                    "algorithm_comparison",
                    f"BFS: {source} → {destination} | "
                    f"Cost={bfs_result.cost}, Hops={bfs_result.hops}, "
                    f"Path={bfs_result.path_str()}",
                )

        # ------------------------------------------------------------------
        # Side-by-side comparison table
        # ------------------------------------------------------------------
        if algorithm_choice == "Both" and dijk_result and bfs_result:
            st.markdown("---")
            st.markdown("### 📊 Algorithm Comparison")

            comp = RoutingEngine.compare(active_graph, source, destination)

            comp_df = pd.DataFrame(comp["comparison"])
            st.dataframe(comp_df, use_container_width=True, hide_index=True)

            # Explanation panel
            with st.expander("📖 Why can BFS and Dijkstra give different paths?", expanded=True):
                st.markdown(comp["explanation"])
                st.markdown("""
                **Key concepts:**
                - **BFS** treats all edges equally (weight = 1). It finds the path with the
                  **fewest hops** — ideal for unweighted networks.
                - **Dijkstra** uses actual edge weights. It finds the path with the
                  **minimum total cost** — ideal for weighted networks.
                - In a network where all links have the same cost, both algorithms find
                  the same path.
                - In a weighted network, the path with fewer hops may have higher total
                  cost than a longer path that uses cheaper links.
                """)

        # ------------------------------------------------------------------
        # Topology with highlighted path
        # ------------------------------------------------------------------
        st.markdown("---")
        st.markdown("### 🗺️ Path Visualization")
        highlight = []
        if dijk_result and dijk_result.success:
            highlight = dijk_result.path
        elif bfs_result and bfs_result.success:
            highlight = bfs_result.path

        fig = build_topology_figure(
            active_graph,
            highlight_path=highlight,
            title=f"Path: {source} → {destination}",
            height=480,
        )
        st.plotly_chart(fig, use_container_width=True)

        # Path legend
        if highlight:
            st.markdown(
                f"🟡 **Source / Destination** | 🔵 **Path Nodes** | ⬛ **Other Nodes**  \n"
                f"Path: `{' → '.join(highlight)}`"
            )

    # ------------------------------------------------------------------
    # Show cached results if no new run
    # ------------------------------------------------------------------
    elif st.session_state.get("last_comparison"):
        with st.expander("📋 Last Comparison Result", expanded=False):
            comp = st.session_state.last_comparison
            comp_df = pd.DataFrame(comp["comparison"])
            st.dataframe(comp_df, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # Algorithm info panel
    # ------------------------------------------------------------------
    st.markdown("---")
    with st.expander("📚 About the Algorithms"):
        col_d, col_b = st.columns(2)
        with col_d:
            st.markdown("""
            **Dijkstra's Algorithm**
            - **Type:** Greedy / BFS-like with priority queue
            - **Time Complexity:** O((V + E) log V)
            - **Space Complexity:** O(V)
            - **Use case:** Minimum-cost path in a weighted graph
            - **Requirement:** Non-negative edge weights
            - **Result:** Globally optimal path by cost
            """)
        with col_b:
            st.markdown("""
            **Breadth-First Search (BFS)**
            - **Type:** Level-order graph traversal
            - **Time Complexity:** O(V + E)
            - **Space Complexity:** O(V)
            - **Use case:** Minimum-hop path in unweighted graphs
            - **Requirement:** None (works with any graph)
            - **Result:** Path with fewest intermediate nodes
            """)


# ---------------------------------------------------------------------------
# Helper: display a single route result card
# ---------------------------------------------------------------------------

def _show_result(result, title: str, color: str):
    icon = "✅" if result.success else "❌"
    st.markdown(f"#### {icon} {title}")

    if result.success:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📍 Hops", result.hops)
        c2.metric("💰 Total Cost", result.cost)
        c3.metric("⏱️ Time (ms)", result.execution_time_ms)
        c4.metric("🔗 Nodes in Path", len(result.path))

        st.markdown(
            f"**Route:** "
            f"<span class='mono'>{result.path_str()}</span>",
            unsafe_allow_html=True,
        )

        if len(result.path) > 2:
            mid = result.path[1:-1]
            st.caption(f"Intermediate nodes: {', '.join(mid)}")
    else:
        st.error(f"❌ {result.error}")

"""
p08_routing_tables.py – Routing Tables page.

Displays Dijkstra-based routing tables for every device in the network,
updating automatically whenever the topology changes.
"""

import streamlit as st
from modules.routing import RoutingEngine


def render():
    st.markdown("""
    <div class="section-header">
        <h2>📋 Routing Tables</h2>
    </div>
    """, unsafe_allow_html=True)
    st.caption(
        "Routing tables show the best path from each device to every other device, "
        "computed using **Dijkstra's algorithm** on the current active topology."
    )

    topo = st.session_state.topology
    fail_sim = st.session_state.failure_sim
    dm = st.session_state.device_manager
    report_mgr = st.session_state.report_mgr

    if topo.is_empty():
        st.warning("⚠️ Network is empty. Build a topology first.")
        return

    nodes = topo.node_list()
    if len(nodes) < 2:
        st.warning("⚠️ Need at least 2 devices to generate routing tables.")
        return

    active_graph = topo.get_active_graph()

    # ------------------------------------------------------------------
    # Mode selector
    # ------------------------------------------------------------------
    view_mode = st.radio(
        "View Mode",
        ["Single Router", "All Routers"],
        horizontal=True,
        key="rt_view_mode",
    )

    # ------------------------------------------------------------------
    # Single router routing table
    # ------------------------------------------------------------------
    if view_mode == "Single Router":
        col_sel, col_btn = st.columns([3, 1])
        selected_router = col_sel.selectbox("Select Router / Device", nodes, key="rt_router_sel")

        if col_btn.button("🔄 Refresh Table", key="rt_refresh"):
            st.rerun()

        # Show device info
        dev = dm.get_device(selected_router)
        if dev:
            status_badge = "✅ Active" if dev.status == "active" else "❌ Disabled"
            st.markdown(
                f"**Device:** {dev.icon} {selected_router} &nbsp;|&nbsp; "
                f"**Type:** {dev.type.capitalize()} &nbsp;|&nbsp; "
                f"**IP:** `{dev.ip_address}` &nbsp;|&nbsp; {status_badge}"
            )

        st.markdown("---")

        with st.spinner(f"Computing routing table for {selected_router}..."):
            rt_df = RoutingEngine.generate_routing_table(active_graph, selected_router)

        if rt_df.empty:
            st.info(f"No reachable destinations from **{selected_router}** (network may be disconnected).")
        else:
            # Colour-code rows with no route
            def _style_row(row):
                if row["Total Cost"] == "∞":
                    return ["color: #FF4B4B"] * len(row)
                return [""] * len(row)

            st.dataframe(rt_df, use_container_width=True, hide_index=True)
            reachable = sum(1 for _, r in rt_df.iterrows() if r["Total Cost"] != "∞")
            unreachable = len(rt_df) - reachable
            st.caption(
                f"Reachable destinations: **{reachable}** | "
                f"Unreachable: **{unreachable}** | "
                f"Total: **{len(rt_df)}**"
            )

        report_mgr.add_event(
            "routing_table",
            f"Viewed routing table for {selected_router} ({len(rt_df)} entries).",
        )

    # ------------------------------------------------------------------
    # All routers routing tables
    # ------------------------------------------------------------------
    else:
        with st.spinner("Computing routing tables for all devices..."):
            all_tables = RoutingEngine.compute_all_routing_tables(active_graph)

        st.success(f"✅ Generated routing tables for **{len(all_tables)}** devices.")

        # Allow collapse/expand per device
        for node_id, df in all_tables.items():
            dev = dm.get_device(node_id)
            icon = dev.icon if dev else "🖥️"
            with st.expander(f"{icon} Routing Table: {node_id}", expanded=False):
                if df.empty:
                    st.info(f"No reachable destinations from {node_id}.")
                else:
                    st.dataframe(df, use_container_width=True, hide_index=True)
                    reachable = sum(1 for _, r in df.iterrows() if r["Total Cost"] != "∞")
                    st.caption(f"Reachable: {reachable} / {len(df)}")

    # ------------------------------------------------------------------
    # Network connectivity summary
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 🌐 Network Connectivity Summary")

    import networkx as nx
    import pandas as pd

    is_connected = nx.is_connected(active_graph) if active_graph.number_of_nodes() > 0 else False
    n_components = nx.number_connected_components(active_graph) if active_graph.number_of_nodes() > 0 else 0

    if is_connected:
        st.success(f"✅ Network is **fully connected** — all {active_graph.number_of_nodes()} devices can communicate.")
    else:
        components = list(nx.connected_components(active_graph))
        st.error(
            f"❌ Network is **partitioned** into {n_components} disconnected component(s). "
            "Devices in different components cannot communicate."
        )
        for i, comp in enumerate(components, 1):
            st.markdown(f"**Component {i}:** {', '.join(sorted(comp))}")

    # Degree centrality
    if active_graph.number_of_nodes() > 0:
        st.markdown("#### 📊 Node Degree (Number of Connections)")
        degree_data = [
            {"Device": n, "Degree": d, "Centrality (%)": round(d / max(active_graph.number_of_nodes() - 1, 1) * 100, 1)}
            for n, d in sorted(active_graph.degree(), key=lambda x: x[1], reverse=True)
        ]
        st.dataframe(pd.DataFrame(degree_data), use_container_width=True, hide_index=True)

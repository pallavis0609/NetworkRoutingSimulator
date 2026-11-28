"""
p01_dashboard.py – Dashboard page.

Shows network KPIs, the live topology, and recent simulation activity.
"""

import streamlit as st
import plotly.graph_objects as go
from modules.graph_viz import build_topology_figure


def render():
    st.markdown("""
    <div class="section-header">
        <h2>🏠 Dashboard</h2>
    </div>
    """, unsafe_allow_html=True)
    st.caption("Real-time overview of your simulated network.")

    topo = st.session_state.topology
    pkt_sim = st.session_state.packet_sim
    failure_sim = st.session_state.failure_sim
    pkt_stats = pkt_sim.stats()
    failure_state = failure_sim.get_failed_components()

    # ------------------------------------------------------------------
    # KPI metric cards
    # ------------------------------------------------------------------
    st.markdown("### 📊 Network Statistics")
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("🖥️ Total Devices", topo.node_count())
    c2.metric("🔗 Total Links", topo.edge_count())
    c3.metric("✅ Active Links", topo.active_edge_count())
    c4.metric("📦 Packets Sent", pkt_stats["total"])
    c5.metric("✅ Delivered", pkt_stats["success"])
    c6.metric("❌ Failed", pkt_stats["failed"])

    st.markdown("---")

    # ------------------------------------------------------------------
    # Network topology preview + failure status
    # ------------------------------------------------------------------
    left_col, right_col = st.columns([3, 2])

    with left_col:
        st.markdown("### 🗺️ Current Network Topology")
        failed_links = failure_state.get("failed_links", [])
        failed_devices = failure_state.get("failed_devices", [])
        fig = build_topology_figure(
            topo.get_active_graph() if failure_sim.any_failures() else topo.graph,
            failed_links=failed_links,
            failed_devices=failed_devices,
            title="Live Network Topology",
            height=420,
        )
        st.plotly_chart(fig, use_container_width=True)

    with right_col:
        st.markdown("### ⚡ System Status")

        # Network health indicator
        if failure_sim.any_failures():
            st.error(
                f"⚠️ **Network Alert:** "
                f"{len(failed_links)} link(s) and "
                f"{len(failed_devices)} device(s) are currently FAILED.",
                icon="🚨",
            )
        elif topo.is_empty():
            st.warning("📡 Network is empty. Go to **Topology Builder** to create a network.", icon="ℹ️")
        else:
            st.success("✅ All network components are **operational**.", icon="✅")

        st.markdown("---")

        # Success rate gauge
        if pkt_stats["total"] > 0:
            rate = pkt_stats["success"] / pkt_stats["total"]
            gauge = go.Figure(go.Indicator(
                mode="gauge+number",
                value=round(rate * 100, 1),
                title={"text": "Delivery Rate (%)",
                       "font": {"color": "#E8EAF0", "size": 13}},
                gauge={
                    "axis": {"range": [0, 100],
                             "tickcolor": "#8899BB",
                             "tickfont": {"color": "#8899BB"}},
                    "bar": {"color": "#00D4FF"},
                    "bgcolor": "#0F1729",
                    "bordercolor": "#2A3A5C",
                    "steps": [
                        {"range": [0, 50], "color": "#1A0A0A"},
                        {"range": [50, 80], "color": "#1A1A0A"},
                        {"range": [80, 100], "color": "#0A1A0A"},
                    ],
                    "threshold": {
                        "line": {"color": "#FFD700", "width": 2},
                        "thickness": 0.75,
                        "value": 90,
                    },
                },
                number={"suffix": "%", "font": {"color": "#00D4FF", "size": 28}},
            ))
            gauge.update_layout(
                paper_bgcolor="#0F1729",
                font=dict(color="#E8EAF0"),
                height=220,
                margin=dict(l=20, r=20, t=40, b=10),
            )
            st.plotly_chart(gauge, use_container_width=True)
        else:
            st.markdown("""
            <div class="info-box" style="text-align:center; padding:30px;">
                <div style="font-size:32px;">📦</div>
                <div style="color:#8899BB; margin-top:8px;">No packets transmitted yet.</div>
                <div style="color:#4A6080; font-size:12px; margin-top:4px;">
                    Go to Packet Simulation to run a simulation.
                </div>
            </div>
            """, unsafe_allow_html=True)

        # Algorithm breakdown
        if pkt_stats["total"] > 0:
            df = pkt_sim.get_history_df()
            algo_counts = df["algorithm"].value_counts().to_dict()
            st.markdown("**Algorithm Usage**")
            for algo, count in algo_counts.items():
                st.progress(count / pkt_stats["total"], text=f"{algo}: {count}")

    # ------------------------------------------------------------------
    # Recent simulation activity feed
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 📋 Recent Simulation Activity")

    report_mgr = st.session_state.report_mgr
    history_df = report_mgr.get_history_df()

    if history_df.empty:
        st.info("No simulation activity yet. Build a network topology and run simulations to see activity here.")
    else:
        display_cols = ["timestamp", "type_label", "summary"]
        available = [c for c in display_cols if c in history_df.columns]
        recent = history_df[available].tail(10).iloc[::-1]
        recent.columns = ["Timestamp", "Type", "Summary"][:len(available)]
        st.dataframe(recent, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # Quick actions footer
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 🚀 Quick Actions")
    q1, q2, q3, q4 = st.columns(4)
    if q1.button("🗺️ Build Topology", use_container_width=True):
        st.info("👈 Select **Topology Builder** from the sidebar.")
    if q2.button("📦 Simulate Packet", use_container_width=True):
        st.info("👈 Select **Packet Simulation** from the sidebar.")
    if q3.button("⚠️ Test Failure", use_container_width=True):
        st.info("👈 Select **Failure Simulation** from the sidebar.")
    if q4.button("📊 View Analytics", use_container_width=True):
        st.info("👈 Select **Performance Analysis** from the sidebar.")

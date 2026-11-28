"""
p09_reports_history.py – Reports and History page.

Displays the unified simulation event log, allows filtering by event type,
and provides CSV and PDF export buttons.
"""

import streamlit as st


def render():
    st.markdown("""
    <div class="section-header">
        <h2>📄 Reports & History</h2>
    </div>
    """, unsafe_allow_html=True)

    report_mgr = st.session_state.report_mgr
    pkt_sim = st.session_state.packet_sim
    fail_sim = st.session_state.failure_sim
    topo = st.session_state.topology

    # ------------------------------------------------------------------
    # Event log with filter
    # ------------------------------------------------------------------
    st.markdown("### 📋 Simulation Event Log")

    type_options = ["All"] + list(report_mgr.EVENT_TYPES.values())
    col_filter, col_clear = st.columns([3, 1])
    filter_type = col_filter.selectbox(
        "Filter by Event Type", type_options, key="report_filter"
    )
    if col_clear.button("🗑️ Clear History", key="btn_clear_history"):
        report_mgr.events.clear()
        st.success("History cleared.")
        st.rerun()

    history_df = report_mgr.get_history_df(event_type_filter=filter_type)
    if history_df.empty:
        st.info("No events recorded yet. Run simulations to populate the history.")
    else:
        display_cols = [c for c in ["timestamp", "type_label", "summary"] if c in history_df.columns]
        display_df = history_df[display_cols].copy()
        display_df.columns = ["Timestamp", "Event Type", "Summary"][:len(display_cols)]
        st.dataframe(display_df, use_container_width=True, hide_index=True)
        st.caption(f"Showing **{len(display_df)}** event(s).")

    st.markdown("---")

    # ------------------------------------------------------------------
    # Packet transmission history
    # ------------------------------------------------------------------
    st.markdown("### 📦 Packet Transmission History")
    pkt_df = pkt_sim.get_history_df()
    if pkt_df.empty:
        st.info("No packets transmitted yet.")
    else:
        st.dataframe(pkt_df, use_container_width=True, hide_index=True)
        pkt_stats = pkt_sim.stats()
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total", pkt_stats["total"])
        col2.metric("Delivered", pkt_stats["success"])
        col3.metric("Failed", pkt_stats["failed"])
        col4.metric("Success Rate", f"{pkt_stats['success_rate']}%")

    st.markdown("---")

    # ------------------------------------------------------------------
    # Failure event history
    # ------------------------------------------------------------------
    st.markdown("### ⚠️ Network Failure Events")
    fail_df = fail_sim.event_history_df()
    if fail_df.empty:
        st.info("No failure events recorded.")
    else:
        st.dataframe(fail_df, use_container_width=True, hide_index=True)

    st.markdown("---")

    # ------------------------------------------------------------------
    # Export section
    # ------------------------------------------------------------------
    st.markdown("### 💾 Export Reports")
    col_csv, col_pdf, col_pkt_csv = st.columns(3)

    # CSV export (event log)
    with col_csv:
        st.markdown("**📊 Event Log (CSV)**")
        csv_bytes = report_mgr.export_csv()
        st.download_button(
            "⬇️ Download Event Log CSV",
            data=csv_bytes,
            file_name="simulation_event_log.csv",
            mime="text/csv",
            use_container_width=True,
        )

    # Packet history CSV
    with col_pkt_csv:
        st.markdown("**📦 Packet History (CSV)**")
        if not pkt_df.empty:
            pkt_csv = pkt_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇️ Download Packet History CSV",
                data=pkt_csv,
                file_name="packet_history.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.button("⬇️ No Data", disabled=True, use_container_width=True)

    # PDF export
    with col_pdf:
        st.markdown("**📄 Full Report (PDF)**")
        pkt_stats_for_pdf = pkt_sim.stats()
        pkt_stats_for_pdf["success_rate"] = (
            round(pkt_stats_for_pdf["success"] / pkt_stats_for_pdf["total"] * 100, 1)
            if pkt_stats_for_pdf["total"] > 0 else 0
        )
        from modules.performance import PerformanceAnalyzer
        analyzer = PerformanceAnalyzer(pkt_sim, topo)
        pkt_stats_for_pdf["simulated_latency_ms"] = analyzer.get_kpis()["simulated_latency_ms"]

        topo_summary = (
            f"Topology: {topo.node_count()} devices, {topo.edge_count()} links, "
            f"{topo.active_edge_count()} active links."
        )

        pdf_bytes = report_mgr.export_pdf(
            topology_summary=topo_summary,
            packet_stats=pkt_stats_for_pdf,
        )
        st.download_button(
            "⬇️ Download PDF Report",
            data=pdf_bytes,
            file_name="network_simulation_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

    # ------------------------------------------------------------------
    # Project info panel
    # ------------------------------------------------------------------
    st.markdown("---")
    with st.expander("📚 About This Project"):
        st.markdown("""
        ## Intelligent Network Topology and Routing Simulator

        **Course:** Computer Networks | Academic Project

        ### Objectives
        - Demonstrate key networking concepts interactively
        - Implement and compare routing algorithms (Dijkstra & BFS)
        - Simulate packet transmission and network failures

        ### Modules
        | Module | Description |
        |--------|-------------|
        | `topology.py` | NetworkX graph management, topology generators |
        | `devices.py` | Device CRUD with IP validation |
        | `routing.py` | Dijkstra, BFS, routing table generation |
        | `packet_simulator.py` | Packet creation, step-by-step simulation |
        | `failure_simulator.py` | Link/device failure injection and recovery |
        | `performance.py` | KPI aggregation, Plotly chart generation |
        | `reports.py` | Event logging, CSV/PDF export |
        | `graph_viz.py` | Shared Plotly topology visualization |

        ### Algorithms
        - **Dijkstra's Shortest Path:** O((V+E) log V), minimum-cost path
        - **BFS:** O(V+E), minimum-hop path in unweighted graphs

        ### Architecture
        ```
        app.py (Streamlit entry point)
        ├── pages/ (UI layer – one file per page)
        └── modules/ (Logic layer – pure Python, no Streamlit)
        ```

        ### Limitations
        - Simulated environment only (no real network traffic)
        - Latency and utilization are estimates, not measurements
        - Graph size limited by browser rendering performance
        - PDF export requires `reportlab` package

        ### Technology Stack
        Python · Streamlit · NetworkX · Plotly · Pandas · ReportLab
        """)

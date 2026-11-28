"""
p07_performance_analysis.py – Network Performance Analysis page.

Displays KPIs, charts (packet status, history, hops, latency, utilization),
and clearly labels all metrics as simulated.
"""

import streamlit as st
from modules.performance import PerformanceAnalyzer


def render():
    st.markdown("""
    <div class="section-header">
        <h2>📊 Performance Analysis</h2>
    </div>
    """, unsafe_allow_html=True)
    st.caption(
        "⚠️ **Note:** All latency and utilization metrics displayed here are "
        "**simulated estimates** based on packet counts, hops, and costs — "
        "not actual physical network measurements."
    )

    topo = st.session_state.topology
    pkt_sim = st.session_state.packet_sim
    analyzer = PerformanceAnalyzer(pkt_sim, topo)
    kpis = analyzer.get_kpis()

    if kpis["total"] == 0:
        st.info("📦 No simulation data yet. Run some packet simulations first.")
        _show_empty_charts()
        return

    # ------------------------------------------------------------------
    # KPI metric cards
    # ------------------------------------------------------------------
    st.markdown("### 📈 Key Performance Indicators")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📦 Total Packets", kpis["total"])
    c2.metric("✅ Delivered", kpis["success"])
    c3.metric("❌ Failed", kpis["failed"])
    c4.metric("📈 Success Rate", f"{kpis['success_rate']}%")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("💰 Avg Route Cost", kpis["avg_cost"])
    c6.metric("🔗 Avg Hops", kpis["avg_hops"])
    c7.metric("⏱️ Sim. Latency (ms)", kpis["simulated_latency_ms"],
              help="Simulated estimate: 2ms/hop + 0.5ms/cost unit")
    c8.metric("🚀 Throughput Est.", f"{kpis['throughput_estimate_pct']}%",
              help="Percentage of packets successfully delivered")

    st.markdown("---")

    # ------------------------------------------------------------------
    # Charts row 1
    # ------------------------------------------------------------------
    st.markdown("### 📊 Transmission Analytics")
    col_pie, col_bar = st.columns(2)

    with col_pie:
        fig_pie = analyzer.packet_status_pie()
        st.plotly_chart(fig_pie, use_container_width=True, key="pa_pie")

    with col_bar:
        fig_bar = analyzer.transmission_history_bar()
        st.plotly_chart(fig_bar, use_container_width=True, key="pa_bar")

    # ------------------------------------------------------------------
    # Charts row 2
    # ------------------------------------------------------------------
    col_hops, col_algo = st.columns(2)

    with col_hops:
        fig_hops = analyzer.hops_distribution()
        st.plotly_chart(fig_hops, use_container_width=True, key="pa_hops")

    with col_algo:
        fig_algo = analyzer.algorithm_comparison_bar()
        st.plotly_chart(fig_algo, use_container_width=True, key="pa_algo")

    # ------------------------------------------------------------------
    # Latency trend
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### ⏱️ Simulated Latency Trend")
    fig_latency = analyzer.latency_trend()
    st.plotly_chart(fig_latency, use_container_width=True, key="pa_latency")

    # ------------------------------------------------------------------
    # Link utilization heatmap
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 🔥 Link Utilization Heatmap *(Simulated)*")
    st.caption("Shows how often each link was used across all delivered packet paths.")
    fig_heat = analyzer.link_utilization_heatmap()
    st.plotly_chart(fig_heat, use_container_width=True, key="pa_heatmap")

    # ------------------------------------------------------------------
    # Routing statistics table
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 📋 Per-Packet Summary")
    df = pkt_sim.get_history_df()
    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)


def _show_empty_charts():
    """Show placeholder messages for all chart areas."""
    import plotly.graph_objects as go

    def empty_fig(title):
        fig = go.Figure()
        fig.add_annotation(
            text="No data available yet",
            x=0.5, y=0.5, xref="paper", yref="paper",
            showarrow=False, font=dict(color="#6B7280", size=14),
        )
        fig.update_layout(
            title=dict(text=title, font=dict(color="#E8EAF0")),
            paper_bgcolor="#0F1729", plot_bgcolor="#0F1729",
            font=dict(color="#E8EAF0"), height=280,
            margin=dict(l=20, r=20, t=50, b=20),
        )
        return fig

    col1, col2 = st.columns(2)
    col1.plotly_chart(empty_fig("Packet Status"), use_container_width=True, key="empty1")
    col2.plotly_chart(empty_fig("Transmission History"), use_container_width=True, key="empty2")
    col3, col4 = st.columns(2)
    col3.plotly_chart(empty_fig("Hop Distribution"), use_container_width=True, key="empty3")
    col4.plotly_chart(empty_fig("Algorithm Usage"), use_container_width=True, key="empty4")

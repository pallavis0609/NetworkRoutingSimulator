"""
p06_failure_simulation.py – Network Failure Simulation page.

Demonstrates link and device failures, before/after topology comparison,
alternative route finding, and restoration.
"""

import streamlit as st
from modules.graph_viz import build_topology_figure
from modules.routing import RoutingEngine


def render():
    st.markdown("""
    <div class="section-header">
        <h2>⚠️ Network Failure Simulation</h2>
    </div>
    """, unsafe_allow_html=True)
    st.caption("Simulate link or device failures and observe network resilience.")

    topo = st.session_state.topology
    fail_sim = st.session_state.failure_sim
    dm = st.session_state.device_manager
    report_mgr = st.session_state.report_mgr

    if topo.is_empty():
        st.warning("⚠️ Network is empty. Build a topology first.")
        return

    nodes = topo.node_list()
    edges = topo.edge_list()
    failure_state = fail_sim.get_failed_components()

    # ------------------------------------------------------------------
    # Current failure status banner
    # ------------------------------------------------------------------
    if fail_sim.any_failures():
        fl = failure_state["failed_links"]
        fd = failure_state["failed_devices"]
        parts = []
        if fl:
            parts.append(f"**{len(fl)} link(s) failed:** {', '.join(f'{u}↔{v}' for u,v in fl)}")
        if fd:
            parts.append(f"**{len(fd)} device(s) failed:** {', '.join(fd)}")
        st.error("🚨 Active Failures: " + " | ".join(parts))
    else:
        st.success("✅ All network components are currently operational.")

    st.markdown("---")

    # ------------------------------------------------------------------
    # Failure injection panel
    # ------------------------------------------------------------------
    tab_link, tab_device, tab_restore = st.tabs([
        "🔗 Link Failure", "🖥️ Device Failure", "🔧 Restore Components"
    ])

    with tab_link:
        st.markdown("#### Disable a Network Link")
        if not edges:
            st.info("No links available.")
        else:
            # Only show active (non-failed) edges
            failed_set = set(tuple(sorted(pair)) for pair in failure_state["failed_links"])
            active_edges = [
                (u, v, w) for u, v, w in edges
                if tuple(sorted([u, v])) not in failed_set
                and topo.graph[u][v].get("active", True)
            ]
            if not active_edges:
                st.warning("All links are already failed.")
            else:
                edge_labels = [f"{u} ↔ {v} (cost={w})" for u, v, w in active_edges]
                sel_link = st.selectbox("Select Link to Disable", edge_labels, key="fail_link_sel")
                if st.button("🔴 Disable This Link", key="btn_fail_link", type="primary"):
                    idx = edge_labels.index(sel_link)
                    u, v, _ = active_edges[idx]
                    err = fail_sim.disable_link(u, v)
                    if err:
                        st.error(f"❌ {err}")
                    else:
                        report_mgr.add_event(
                            "failure_event",
                            f"Link failure: {u} ↔ {v} disabled.",
                        )
                        st.warning(f"⚠️ Link **{u} ↔ {v}** has been disabled.")
                        st.rerun()

    with tab_device:
        st.markdown("#### Disable a Network Device")
        active_devs = [
            d for d in nodes
            if d not in failure_state["failed_devices"]
        ]
        if not active_devs:
            st.info("All devices are currently failed or no devices exist.")
        else:
            sel_dev = st.selectbox("Select Device to Disable", active_devs, key="fail_dev_sel")
            if st.button("🔴 Disable This Device", key="btn_fail_dev", type="primary"):
                err = fail_sim.disable_device(sel_dev)
                if err:
                    st.error(f"❌ {err}")
                else:
                    report_mgr.add_event(
                        "failure_event",
                        f"Device failure: {sel_dev} disabled.",
                    )
                    st.warning(f"⚠️ Device **{sel_dev}** has been disabled.")
                    st.rerun()

    with tab_restore:
        st.markdown("#### 🔧 Restore Failed Components")
        col_rl, col_rd, col_all = st.columns(3)

        with col_rl:
            st.markdown("**Restore a Link**")
            failed_links = failure_state["failed_links"]
            if not failed_links:
                st.info("No failed links.")
            else:
                lbl = [f"{u} ↔ {v}" for u, v in failed_links]
                sel_fl = st.selectbox("Failed Links", lbl, key="restore_link_sel")
                if st.button("🟢 Restore Link", key="btn_restore_link"):
                    idx = lbl.index(sel_fl)
                    u, v = failed_links[idx]
                    err = fail_sim.restore_link(u, v)
                    if err:
                        st.error(err)
                    else:
                        report_mgr.add_event("failure_event", f"Link restored: {u} ↔ {v}")
                        st.success(f"✅ Link **{u} ↔ {v}** restored.")
                        st.rerun()

        with col_rd:
            st.markdown("**Restore a Device**")
            failed_devs = failure_state["failed_devices"]
            if not failed_devs:
                st.info("No failed devices.")
            else:
                sel_fd = st.selectbox("Failed Devices", failed_devs, key="restore_dev_sel")
                if st.button("🟢 Restore Device", key="btn_restore_dev"):
                    err = fail_sim.restore_device(sel_fd)
                    if err:
                        st.error(err)
                    else:
                        report_mgr.add_event("failure_event", f"Device restored: {sel_fd}")
                        st.success(f"✅ Device **{sel_fd}** restored.")
                        st.rerun()

        with col_all:
            st.markdown("**Restore Everything**")
            if fail_sim.any_failures():
                if st.button("🔧 Restore All", key="btn_restore_all", type="primary"):
                    fail_sim.restore_all()
                    report_mgr.add_event("failure_event", "All components restored.")
                    st.success("✅ All components restored.")
                    st.rerun()
            else:
                st.info("Nothing to restore.")

    # ------------------------------------------------------------------
    # Before / After topology comparison
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 🗺️ Before vs. After Topology Comparison")

    col_before, col_after = st.columns(2)
    with col_before:
        st.markdown("**🟢 Full Network (before failures)**")
        fig_before = build_topology_figure(
            topo.graph,
            title="Full Network",
            height=400,
            show_weights=True,
        )
        st.plotly_chart(fig_before, use_container_width=True, key="fig_before")

    with col_after:
        st.markdown("**🔴 Active Network (after failures)**")
        fig_after = build_topology_figure(
            topo.get_active_graph(),
            failed_links=failure_state["failed_links"],
            failed_devices=failure_state["failed_devices"],
            title="Network After Failures",
            height=400,
            show_weights=True,
        )
        st.plotly_chart(fig_after, use_container_width=True, key="fig_after")

    # ------------------------------------------------------------------
    # Alternative route finder
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 🔍 Find Alternative Route After Failure")

    if len(nodes) < 2:
        st.info("Need at least 2 devices.")
    else:
        col_s, col_d, col_a = st.columns(3)
        alt_src = col_s.selectbox("Source", nodes, key="alt_src")
        alt_dst_opts = [n for n in nodes if n != alt_src]
        alt_dst = col_d.selectbox("Destination", alt_dst_opts, key="alt_dst")
        alt_algo = col_a.selectbox("Algorithm", ["Dijkstra", "BFS"], key="alt_algo")

        if st.button("🔍 Find Route in Current State", key="btn_alt_route", type="primary"):
            result = fail_sim.find_alternative_route(alt_src, alt_dst, alt_algo)

            if result.success:
                st.success(
                    f"✅ **Route found!** Path: `{result.path_str()}`  \n"
                    f"Cost: **{result.cost}** | Hops: **{result.hops}**"
                )
                fig_route = build_topology_figure(
                    topo.get_active_graph(),
                    highlight_path=result.path,
                    failed_links=failure_state["failed_links"],
                    failed_devices=failure_state["failed_devices"],
                    title=f"Alternative Route: {alt_src} → {alt_dst}",
                    height=420,
                )
                st.plotly_chart(fig_route, use_container_width=True, key="fig_alt_route")
                report_mgr.add_event(
                    "failure_event",
                    f"Alternative route found: {alt_src}→{alt_dst} via {result.path_str()} "
                    f"(cost={result.cost})",
                )
            else:
                st.error(
                    f"❌ **No route available** between **{alt_src}** and **{alt_dst}** "
                    "with the current failure state. No automatic recovery is possible."
                )
                report_mgr.add_event(
                    "failure_event",
                    f"No alternative route: {alt_src}→{alt_dst} — network is partitioned.",
                )

    # ------------------------------------------------------------------
    # Failure event history
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 📋 Failure Event Log")
    fail_history = fail_sim.event_history_df()
    if fail_history.empty:
        st.info("No failure events recorded yet.")
    else:
        st.dataframe(fail_history, use_container_width=True, hide_index=True)

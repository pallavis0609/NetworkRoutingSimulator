"""
p05_packet_simulation.py – Packet Simulation page.

Allows users to configure a packet, choose a routing algorithm, simulate
transmission step-by-step, and view an animated path traversal.
"""

import streamlit as st
import time
import plotly.graph_objects as go
from modules.routing import RoutingEngine
from modules.packet_simulator import PacketSimulator
from modules.graph_viz import build_topology_figure, get_pos, NODE_TYPE_COLORS


def render():
    st.markdown("""
    <div class="section-header">
        <h2>📦 Packet Simulation</h2>
    </div>
    """, unsafe_allow_html=True)

    topo = st.session_state.topology
    pkt_sim = st.session_state.packet_sim
    report_mgr = st.session_state.report_mgr
    active_graph = topo.get_active_graph()

    if topo.is_empty():
        st.warning("⚠️ Network is empty. Build a topology first.")
        return

    nodes = topo.node_list()
    if len(nodes) < 2:
        st.warning("⚠️ Need at least 2 devices.")
        return

    # ------------------------------------------------------------------
    # Packet configuration form
    # ------------------------------------------------------------------
    st.markdown("### ⚙️ Packet Configuration")

    with st.form("packet_config_form"):
        col1, col2 = st.columns(2)
        source = col1.selectbox("📤 Source Device", nodes, key="ps_source")
        dest_opts = [n for n in nodes if n != source]
        destination = col2.selectbox("📥 Destination Device", dest_opts, key="ps_dest")

        col3, col4, col5 = st.columns(3)
        algorithm = col3.selectbox("🔀 Routing Algorithm", ["Dijkstra", "BFS"], key="ps_algo")
        payload = col4.text_input("📝 Packet Payload", value="Hello, Network!", key="ps_payload")
        size_bytes = col5.number_input("📏 Packet Size (bytes)", min_value=64,
                                       max_value=65535, value=512, step=64, key="ps_size")

        transmit_btn = st.form_submit_button("🚀 Transmit Packet", type="primary")

    # ------------------------------------------------------------------
    # Simulation execution
    # ------------------------------------------------------------------
    if transmit_btn:
        if source == destination:
            st.error("❌ Source and destination must be different.")
            return

        # Compute route
        with st.spinner("🔀 Computing optimal route..."):
            if algorithm == "Dijkstra":
                route = RoutingEngine.dijkstra(active_graph, source, destination)
            else:
                route = RoutingEngine.bfs(active_graph, source, destination)

        # Create and simulate packet
        packet = pkt_sim.create_packet(source, destination, payload, size_bytes, algorithm)
        packet = pkt_sim.simulate_transmission(packet, active_graph, route)

        # Log to report
        report_mgr.add_event(
            "packet_transmission",
            f"Packet {packet.packet_id}: {source} → {destination} | "
            f"{algorithm} | Status={packet.status} | "
            f"Cost={packet.total_cost}, Hops={packet.hops}",
        )

        st.markdown("---")
        st.markdown("### 📊 Transmission Results")

        # Status banner
        if packet.status == "delivered":
            st.success(f"✅ **Packet {packet.packet_id} delivered successfully!**  "
                       f"Route: `{packet.path_str() if hasattr(packet, 'path_str') else ' → '.join(packet.path)}`")
        else:
            st.error(f"❌ **Packet {packet.packet_id} failed!** No available route.")

        # Metric cards
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("📦 Packet ID", packet.packet_id)
        c2.metric("📍 Hops", packet.hops if packet.status == "delivered" else "—")
        c3.metric("💰 Total Cost", packet.total_cost if packet.status == "delivered" else "—")
        c4.metric("📏 Size", f"{size_bytes} B")
        c5.metric("🔀 Algorithm", algorithm)

        # ------------------------------------------------------------------
        # Step-by-step traversal log
        # ------------------------------------------------------------------
        st.markdown("---")
        st.markdown("### 🔁 Step-by-Step Traversal Log")

        if packet.transmission_log:
            log_placeholder = st.empty()
            displayed_log = []
            for step in packet.transmission_log:
                displayed_log.append(step)
                with log_placeholder.container():
                    for s in displayed_log:
                        status_color = (
                            "#00D4FF" if "Forwarding" in s["action"] or "forwarding" in s["action"]
                            else "#FFD700" if "originated" in s["action"]
                            else "#00FF88" if "delivered" in s["action"]
                            else "#FF4B4B"
                        )
                        st.markdown(
                            f"<div class='info-box' style='border-left:3px solid {status_color};'>"
                            f"<b>Step {s['step']}</b> · <span style='color:{status_color}'>"
                            f"{s['node']}</span> · {s['action']}  "
                            f"<span style='color:#8899BB; font-size:11px;'>"
                            f"cumulative cost: {s['cumulative_cost']} | "
                            f"t={s['timestamp_ms']} ms</span>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                time.sleep(0.3)  # Animate log appearance

        # ------------------------------------------------------------------
        # Animated path visualization
        # ------------------------------------------------------------------
        if packet.status == "delivered" and len(packet.path) > 1:
            st.markdown("---")
            st.markdown("### 🎬 Packet Route Animation")
            st.caption("The packet moves step-by-step through each network device.")

            path = packet.path
            pos = get_pos(active_graph)

            # Build base figure
            node_colors_base = {
                n: NODE_TYPE_COLORS.get(active_graph.nodes[n].get("type", "computer"), "#4A90D9")
                for n in active_graph.nodes
            }

            # Build animation frames
            frames = PacketSimulator.build_animation_frames(
                path, active_graph, pos, node_colors_base
            )

            if frames and pos:
                # Initial state = first frame
                init_data = frames[0].data

                anim_fig = go.Figure(
                    data=init_data,
                    frames=frames,
                    layout=go.Layout(
                        title=dict(
                            text=f"Packet {packet.packet_id}: {source} → {destination}",
                            font=dict(color="#E8EAF0"),
                        ),
                        paper_bgcolor="#0F1729",
                        plot_bgcolor="#0A0E1A",
                        font=dict(color="#E8EAF0"),
                        height=460,
                        margin=dict(l=20, r=20, t=60, b=20),
                        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                        updatemenus=[dict(
                            type="buttons",
                            showactive=False,
                            y=1.1, x=0.5, xanchor="center",
                            buttons=[
                                dict(
                                    label="▶ Play",
                                    method="animate",
                                    args=[None, {
                                        "frame": {"duration": 800, "redraw": True},
                                        "fromcurrent": True,
                                        "transition": {"duration": 400},
                                    }],
                                ),
                                dict(
                                    label="⏸ Pause",
                                    method="animate",
                                    args=[[None], {
                                        "frame": {"duration": 0, "redraw": False},
                                        "mode": "immediate",
                                        "transition": {"duration": 0},
                                    }],
                                ),
                            ],
                        )],
                        sliders=[dict(
                            steps=[
                                dict(method="animate",
                                     args=[[f.name], {"mode": "immediate",
                                                       "frame": {"duration": 400},
                                                       "transition": {"duration": 200}}],
                                     label=f"Step {int(f.name)+1}: {path[int(f.name)]}")
                                for f in frames
                            ],
                            active=0,
                            currentvalue=dict(
                                prefix="Current Node: ",
                                font=dict(color="#00D4FF"),
                            ),
                            pad={"t": 50},
                            bgcolor="#0F1729",
                            bordercolor="#2A3A5C",
                            font=dict(color="#E8EAF0"),
                        )],
                    ),
                )
                st.plotly_chart(anim_fig, use_container_width=True)

        # ------------------------------------------------------------------
        # Packet summary table
        # ------------------------------------------------------------------
        st.markdown("---")
        st.markdown("### 📋 Packet Details")
        import pandas as pd
        summary_df = pd.DataFrame([{
            "Packet ID": packet.packet_id,
            "Source": packet.source,
            "Destination": packet.destination,
            "Algorithm": packet.algorithm,
            "Status": packet.status.capitalize(),
            "Hops": packet.hops,
            "Total Cost": packet.total_cost,
            "Payload": packet.payload[:40] + "..." if len(packet.payload) > 40 else packet.payload,
            "Size (bytes)": packet.size_bytes,
            "Timestamp": packet.timestamp,
            "Path": " → ".join(packet.path) if packet.path else "N/A",
        }])
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # Transmission history table
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 📜 Transmission History")
    history_df = pkt_sim.get_history_df()
    if history_df.empty:
        st.info("No transmissions yet.")
    else:
        st.dataframe(history_df, use_container_width=True, hide_index=True)
        pkt_stats = pkt_sim.stats()
        st.caption(
            f"Total: {pkt_stats['total']} | "
            f"Delivered: {pkt_stats['success']} | "
            f"Failed: {pkt_stats['failed']} | "
            f"Avg Cost: {pkt_stats['avg_cost']} | "
            f"Avg Hops: {pkt_stats['avg_hops']}"
        )

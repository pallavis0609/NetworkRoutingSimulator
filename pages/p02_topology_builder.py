"""
p02_topology_builder.py – Topology Builder page.

Allows users to create topologies (presets or custom), add/remove
devices and links, and select source/destination nodes.
"""

import streamlit as st
import json
import os
from modules.graph_viz import build_topology_figure
from modules.devices import DEVICE_TYPES, validate_device_id, validate_ip_address, validate_link_weight


def render():
    st.markdown("""
    <div class="section-header">
        <h2>🗺️ Topology Builder</h2>
    </div>
    """, unsafe_allow_html=True)

    topo = st.session_state.topology
    dm = st.session_state.device_manager
    report_mgr = st.session_state.report_mgr

    # ------------------------------------------------------------------
    # Tabs
    # ------------------------------------------------------------------
    tab1, tab2, tab3, tab4 = st.tabs([
        "📐 Topology Presets", "➕ Add Device / Link",
        "🗑️ Remove Components", "📂 Import/Export"
    ])

    # ==================================================================
    # TAB 1 – Topology Presets
    # ==================================================================
    with tab1:
        st.markdown("#### Select a Topology Preset")
        st.caption("Generating a preset will **replace** the current topology.")

        col_sel, col_opts = st.columns([2, 2])
        with col_sel:
            topology_type = st.selectbox(
                "Topology Type",
                ["Star", "Bus", "Ring", "Mesh", "Sample Demo Network"],
                key="topology_preset_sel",
            )

        with col_opts:
            if topology_type in ("Star",):
                num_nodes = st.slider("Number of leaf nodes", 2, 10, 4, key="star_n")
            elif topology_type == "Bus":
                num_nodes = st.slider("Number of computers", 2, 10, 5, key="bus_n")
            elif topology_type == "Ring":
                num_nodes = st.slider("Number of routers", 3, 12, 5, key="ring_n")
            elif topology_type == "Mesh":
                num_nodes = st.slider("Number of routers", 3, 8, 5, key="mesh_n")
            else:
                num_nodes = None

        if st.button("🚀 Generate Topology", type="primary", key="gen_topo"):
            # Reset failure simulator
            st.session_state.failure_sim.restore_all()

            if topology_type == "Star":
                topo.create_star(num_nodes)
            elif topology_type == "Bus":
                topo.create_bus(num_nodes)
            elif topology_type == "Ring":
                topo.create_ring(num_nodes)
            elif topology_type == "Mesh":
                topo.create_mesh(num_nodes)
            elif topology_type == "Sample Demo Network":
                _load_sample_topology(topo)

            # Sync device manager
            dm.sync_from_topology()
            report_mgr.add_event(
                "topology_change",
                f"Generated {topology_type} topology ({topo.node_count()} nodes, {topo.edge_count()} links)",
            )
            st.success(f"✅ {topology_type} topology created with **{topo.node_count()} devices** and **{topo.edge_count()} links**.")
            st.rerun()

    # ==================================================================
    # TAB 2 – Add Device / Link
    # ==================================================================
    with tab2:
        col_dev, col_link = st.columns(2)

        with col_dev:
            st.markdown("#### ➕ Add Device")
            with st.form("add_device_form", clear_on_submit=True):
                dev_id = st.text_input("Device ID *", placeholder="e.g. R4, PC5, SW3")
                dev_name = st.text_input("Display Name", placeholder="e.g. Router 4")
                dev_type = st.selectbox("Type", DEVICE_TYPES)
                dev_ip = st.text_input("IP Address *", placeholder="e.g. 10.0.0.4")
                submitted = st.form_submit_button("Add Device", type="primary")

            if submitted:
                err = dm.add_device(dev_id.strip(), dev_name.strip(), dev_type, dev_ip.strip())
                if err:
                    st.error(f"❌ {err}")
                else:
                    report_mgr.add_event(
                        "topology_change",
                        f"Added {dev_type} device: {dev_id} ({dev_ip})",
                    )
                    st.success(f"✅ Device **{dev_id}** added successfully.")
                    st.rerun()

        with col_link:
            st.markdown("#### 🔗 Add Link")
            nodes = topo.node_list()
            if len(nodes) < 2:
                st.warning("⚠️ You need at least 2 devices to add a link.")
            else:
                with st.form("add_link_form", clear_on_submit=True):
                    link_u = st.selectbox("From Device", nodes, key="link_u")
                    link_v = st.selectbox("To Device", nodes, key="link_v",
                                         index=min(1, len(nodes) - 1))
                    link_w = st.number_input("Link Weight / Cost", min_value=0.1,
                                             max_value=100.0, value=1.0, step=0.1)
                    link_submitted = st.form_submit_button("Add Link", type="primary")

                if link_submitted:
                    if link_u == link_v:
                        st.error("❌ Cannot create a self-loop. Choose two different devices.")
                    else:
                        ok = topo.add_link(link_u, link_v, weight=link_w)
                        if ok:
                            report_mgr.add_event(
                                "topology_change",
                                f"Added link: {link_u} ↔ {link_v} (weight={link_w})",
                            )
                            st.success(f"✅ Link **{link_u} ↔ {link_v}** (cost={link_w}) added.")
                            st.rerun()
                        else:
                            st.error(f"❌ Link between **{link_u}** and **{link_v}** already exists, or a node is missing.")

    # ==================================================================
    # TAB 3 – Remove Components
    # ==================================================================
    with tab3:
        col_rm_dev, col_rm_link = st.columns(2)
        nodes = topo.node_list()
        edges = topo.edge_list()

        with col_rm_dev:
            st.markdown("#### 🗑️ Remove Device")
            if not nodes:
                st.info("No devices to remove.")
            else:
                rm_dev = st.selectbox("Select Device to Remove", nodes, key="rm_dev_sel")
                if st.button("Remove Device", key="btn_rm_dev"):
                    err = dm.remove_device(rm_dev)
                    if err:
                        st.error(f"❌ {err}")
                    else:
                        report_mgr.add_event("topology_change", f"Removed device: {rm_dev}")
                        st.success(f"✅ Device **{rm_dev}** removed.")
                        st.rerun()

        with col_rm_link:
            st.markdown("#### 🗑️ Remove Link")
            if not edges:
                st.info("No links to remove.")
            else:
                edge_labels = [f"{u} ↔ {v} (cost={w})" for u, v, w in edges]
                rm_link_sel = st.selectbox("Select Link to Remove", edge_labels, key="rm_link_sel")
                if st.button("Remove Link", key="btn_rm_link"):
                    idx = edge_labels.index(rm_link_sel)
                    u, v, _ = edges[idx]
                    ok = topo.remove_link(u, v)
                    if ok:
                        report_mgr.add_event("topology_change", f"Removed link: {u} ↔ {v}")
                        st.success(f"✅ Link **{u} ↔ {v}** removed.")
                        st.rerun()
                    else:
                        st.error("❌ Could not remove link.")

        st.markdown("---")
        if st.button("🗑️ Clear Entire Network", key="btn_clear_all"):
            topo.graph.clear()
            dm.sync_from_topology()
            st.session_state.failure_sim.restore_all()
            report_mgr.add_event("topology_change", "Network cleared.")
            st.success("✅ Network cleared.")
            st.rerun()

    # ==================================================================
    # TAB 4 – Import/Export
    # ==================================================================
    with tab4:
        col_exp, col_imp = st.columns(2)
        with col_exp:
            st.markdown("#### 💾 Export Topology")
            if topo.is_empty():
                st.info("No topology to export.")
            else:
                topo_json = json.dumps(topo.to_dict(), indent=2)
                st.download_button(
                    "⬇️ Download topology.json",
                    data=topo_json,
                    file_name="topology.json",
                    mime="application/json",
                )

        with col_imp:
            st.markdown("#### 📂 Import Topology")
            uploaded = st.file_uploader("Upload topology.json", type=["json"])
            if uploaded and st.button("Import", key="btn_import"):
                try:
                    data = json.load(uploaded)
                    topo.from_dict(data)
                    dm.sync_from_topology()
                    report_mgr.add_event("topology_change", f"Imported topology ({topo.node_count()} nodes)")
                    st.success(f"✅ Imported topology with **{topo.node_count()}** devices.")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Import failed: {e}")

    # ------------------------------------------------------------------
    # Live topology visualization (always visible below tabs)
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 📡 Live Network Visualization")

    failure_state = st.session_state.failure_sim.get_failed_components()
    fig = build_topology_figure(
        topo.graph,
        failed_links=failure_state["failed_links"],
        failed_devices=failure_state["failed_devices"],
        title="Current Topology",
        show_weights=True,
        height=520,
    )
    st.plotly_chart(fig, use_container_width=True)

    # Node / edge summary below chart
    if not topo.is_empty():
        st.markdown(f"**{topo.node_count()} devices** · **{topo.edge_count()} links** · "
                    f"**{topo.active_edge_count()} active links**")


# ---------------------------------------------------------------------------
# Helper: load sample topology
# ---------------------------------------------------------------------------

def _load_sample_topology(topo):
    sample_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data", "sample_topology.json",
    )
    with open(sample_path) as f:
        data = json.load(f)
    topo.from_dict(data)

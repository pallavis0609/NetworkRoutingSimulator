"""
p03_device_management.py – Device Management page.

Lists all devices, allows adding/editing/removing devices,
and shows IP validation and status badges.
"""

import streamlit as st
from modules.devices import DEVICE_TYPES, DEVICE_TYPE_ICONS


def render():
    st.markdown("""
    <div class="section-header">
        <h2>🖥️ Device Management</h2>
    </div>
    """, unsafe_allow_html=True)

    dm = st.session_state.device_manager
    topo = st.session_state.topology
    report_mgr = st.session_state.report_mgr

    # ------------------------------------------------------------------
    # Device table
    # ------------------------------------------------------------------
    st.markdown("### 📋 Device Registry")
    df = dm.to_dataframe()
    if df.empty:
        st.info("📡 No devices registered. Use **Topology Builder** or add devices below.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)

    st.markdown(f"**Total devices:** {dm.__class__.__name__ and len(dm.all_devices())} "
                f"| **Active:** {sum(1 for d in dm.all_devices() if d.status == 'active')} "
                f"| **Disabled:** {sum(1 for d in dm.all_devices() if d.status == 'disabled')}")

    st.markdown("---")

    # ------------------------------------------------------------------
    # Add new device
    # ------------------------------------------------------------------
    col_add, col_actions = st.columns([2, 1])

    with col_add:
        st.markdown("### ➕ Add New Device")
        with st.form("dm_add_device_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            new_id = c1.text_input("Device ID *", placeholder="e.g. R5")
            new_name = c2.text_input("Display Name", placeholder="e.g. Border Router")
            c3, c4 = st.columns(2)
            new_type = c3.selectbox("Device Type *", DEVICE_TYPES)
            new_ip = c4.text_input("IP Address *", placeholder="e.g. 10.0.0.5")
            add_btn = st.form_submit_button("Add Device", type="primary")

        if add_btn:
            err = dm.add_device(
                new_id.strip(), new_name.strip(), new_type, new_ip.strip()
            )
            if err:
                st.error(f"❌ {err}")
            else:
                report_mgr.add_event(
                    "topology_change",
                    f"Added device: {new_id} ({new_type}, {new_ip})",
                )
                st.success(f"✅ Device **{new_id}** ({new_type}) added with IP `{new_ip}`.")
                st.rerun()

    with col_actions:
        st.markdown("### ⚙️ Device Actions")
        devices = dm.device_ids()
        if not devices:
            st.info("No devices available.")
        else:
            selected_dev = st.selectbox("Select Device", devices, key="dm_sel_dev")
            dev = dm.get_device(selected_dev) if selected_dev else None

            if dev:
                st.markdown(
                    f"**Type:** {dev.icon} {dev.type.capitalize()}  \n"
                    f"**IP:** `{dev.ip_address}`  \n"
                    f"**Status:** {'✅ Active' if dev.status == 'active' else '❌ Disabled'}"
                )

                col_a, col_b = st.columns(2)
                if dev.status == "active":
                    if col_a.button("🔴 Disable", key="dm_disable", use_container_width=True):
                        err = dm.disable_device(selected_dev)
                        if err:
                            st.error(err)
                        else:
                            report_mgr.add_event("failure_event", f"Device {selected_dev} disabled.")
                            st.success(f"Device **{selected_dev}** disabled.")
                            st.rerun()
                else:
                    if col_a.button("🟢 Enable", key="dm_enable", use_container_width=True):
                        err = dm.enable_device(selected_dev)
                        if err:
                            st.error(err)
                        else:
                            report_mgr.add_event("failure_event", f"Device {selected_dev} restored.")
                            st.success(f"Device **{selected_dev}** enabled.")
                            st.rerun()

                if col_b.button("🗑️ Remove", key="dm_remove", use_container_width=True):
                    err = dm.remove_device(selected_dev)
                    if err:
                        st.error(err)
                    else:
                        report_mgr.add_event("topology_change", f"Removed device: {selected_dev}")
                        st.success(f"Device **{selected_dev}** removed.")
                        st.rerun()

    # ------------------------------------------------------------------
    # Device type distribution chart
    # ------------------------------------------------------------------
    st.markdown("---")
    all_devs = dm.all_devices()
    if all_devs:
        st.markdown("### 📊 Device Type Distribution")
        import plotly.graph_objects as go
        type_counts = {}
        for d in all_devs:
            type_counts[d.type] = type_counts.get(d.type, 0) + 1

        type_colors = {
            "computer": "#4A90D9",
            "router": "#00D4FF",
            "switch": "#7B68EE",
        }

        fig = go.Figure(go.Bar(
            x=[f"{DEVICE_TYPE_ICONS.get(t, '')} {t.capitalize()}" for t in type_counts],
            y=list(type_counts.values()),
            marker_color=[type_colors.get(t, "#4A90D9") for t in type_counts],
            text=list(type_counts.values()),
            textposition="outside",
        ))
        fig.update_layout(
            paper_bgcolor="#0F1729",
            plot_bgcolor="#0F1729",
            font=dict(color="#E8EAF0"),
            height=280,
            margin=dict(l=20, r=20, t=30, b=20),
            yaxis=dict(gridcolor="#1E2D4A"),
        )
        st.plotly_chart(fig, use_container_width=True)

    # ------------------------------------------------------------------
    # Device detail table with connections
    # ------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 🔗 Device Connections")
    if topo.is_empty():
        st.info("No network topology available.")
    else:
        rows = []
        for n in topo.node_list():
            neighbors = list(topo.graph.neighbors(n))
            dev = dm.get_device(n)
            rows.append({
                "Device ID": n,
                "Type": dev.type.capitalize() if dev else "Unknown",
                "IP Address": dev.ip_address if dev else "N/A",
                "Connected To": ", ".join(neighbors) if neighbors else "—",
                "Degree": len(neighbors),
                "Status": "✅ Active" if (dev and dev.status == "active") else "❌ Disabled",
            })
        import pandas as pd
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

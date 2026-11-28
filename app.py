"""
app.py – Main entry point for the Intelligent Network Topology and Routing Simulator.

Run with:
    streamlit run app.py

The app uses Streamlit's session_state to maintain shared state (topology,
devices, packet history, failures) across pages.
"""

import streamlit as st
import sys
import os

# ---------------------------------------------------------------------------
# Path setup – ensure modules/ is importable
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.dirname(__file__))

# ---------------------------------------------------------------------------
# Page configuration (must be first Streamlit call)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Network Routing Simulator",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS – dark navy/blue cybersecurity theme
# ---------------------------------------------------------------------------
st.markdown("""
<style>
/* ── Global ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: #0A0E1A;
    color: #E8EAF0;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0D1528 0%, #0A1120 100%);
    border-right: 1px solid #1E2D4A;
}
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span {
    color: #B0BAD0 !important;
}

/* ── Metric cards ── */
[data-testid="metric-container"] {
    background: linear-gradient(135deg, #0F1729 0%, #111D33 100%);
    border: 1px solid #1E2D4A;
    border-radius: 12px;
    padding: 16px;
    transition: transform 0.2s, box-shadow 0.2s;
}
[data-testid="metric-container"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 24px rgba(0, 212, 255, 0.15);
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #00D4FF !important;
    font-weight: 700;
}
[data-testid="metric-container"] [data-testid="stMetricLabel"] {
    color: #8899BB !important;
}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, #0066CC 0%, #004499 100%);
    color: white;
    border: 1px solid #0088FF;
    border-radius: 8px;
    font-weight: 600;
    padding: 8px 20px;
    transition: all 0.2s;
    font-family: 'Inter', sans-serif;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #0088FF 0%, #0066CC 100%);
    box-shadow: 0 4px 16px rgba(0, 136, 255, 0.4);
    transform: translateY(-1px);
}
.stButton > button:active {
    transform: translateY(0px);
}

/* ── Inputs ── */
.stTextInput input, .stNumberInput input, .stSelectbox select {
    background-color: #0F1729 !important;
    color: #E8EAF0 !important;
    border: 1px solid #2A3A5C !important;
    border-radius: 8px;
}
.stTextInput input:focus, .stNumberInput input:focus {
    border-color: #00D4FF !important;
    box-shadow: 0 0 0 2px rgba(0, 212, 255, 0.2) !important;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background-color: #0F1729;
    border-radius: 10px;
    gap: 4px;
}
.stTabs [data-baseweb="tab"] {
    background-color: transparent;
    color: #8899BB;
    border-radius: 8px;
    font-weight: 500;
}
.stTabs [aria-selected="true"] {
    background-color: #1E3A5F !important;
    color: #00D4FF !important;
}

/* ── DataFrames ── */
.stDataFrame {
    border: 1px solid #1E2D4A;
    border-radius: 8px;
}

/* ── Expanders ── */
.streamlit-expanderHeader {
    background-color: #0F1729 !important;
    border: 1px solid #1E2D4A !important;
    border-radius: 8px !important;
    color: #E8EAF0 !important;
}

/* ── Success / Warning / Error alerts ── */
.stAlert {
    border-radius: 8px;
}

/* ── Section headers ── */
.section-header {
    background: linear-gradient(90deg, #001a3a 0%, transparent 100%);
    border-left: 4px solid #00D4FF;
    padding: 10px 16px;
    border-radius: 0 8px 8px 0;
    margin-bottom: 16px;
}
.section-header h2, .section-header h3 {
    margin: 0;
    color: #E8EAF0;
}

/* ── Status badge ── */
.badge-active {
    background-color: rgba(0, 212, 255, 0.15);
    color: #00D4FF;
    border: 1px solid #00D4FF;
    border-radius: 20px;
    padding: 2px 10px;
    font-size: 12px;
    font-weight: 600;
}
.badge-failed {
    background-color: rgba(255, 75, 75, 0.15);
    color: #FF4B4B;
    border: 1px solid #FF4B4B;
    border-radius: 20px;
    padding: 2px 10px;
    font-size: 12px;
    font-weight: 600;
}

/* ── Info boxes ── */
.info-box {
    background: linear-gradient(135deg, #0F1729, #111D33);
    border: 1px solid #1E2D4A;
    border-radius: 10px;
    padding: 16px;
    margin: 8px 0;
}

/* ── Monospace for paths/IPs ── */
.mono {
    font-family: 'JetBrains Mono', monospace;
    color: #00D4FF;
    font-size: 13px;
}

/* ── Divider ── */
hr {
    border-color: #1E2D4A;
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------

def init_session_state():
    """Initialize all shared session state objects on first run."""
    if "initialized" not in st.session_state:
        from modules.topology import NetworkTopology
        from modules.devices import DeviceManager
        from modules.packet_simulator import PacketSimulator
        from modules.failure_simulator import FailureSimulator
        from modules.reports import ReportManager

        st.session_state.topology = NetworkTopology()
        st.session_state.device_manager = DeviceManager(st.session_state.topology)
        st.session_state.packet_sim = PacketSimulator()
        st.session_state.failure_sim = FailureSimulator(
            st.session_state.topology,
            st.session_state.device_manager,
        )
        st.session_state.report_mgr = ReportManager()
        st.session_state.last_route = None       # Last RouteResult
        st.session_state.last_comparison = None  # Last comparison dict
        st.session_state.initialized = True


init_session_state()

# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------

PAGES = {
    "🏠 Dashboard": "dashboard",
    "🗺️ Topology Builder": "topology_builder",
    "🖥️ Device Management": "device_management",
    "🔀 Routing Algorithms": "routing_algorithms",
    "📦 Packet Simulation": "packet_simulation",
    "⚠️ Failure Simulation": "failure_simulation",
    "📊 Performance Analysis": "performance_analysis",
    "📋 Routing Tables": "routing_tables",
    "📄 Reports & History": "reports_history",
}

with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 10px 0 20px 0;">
        <div style="font-size:36px;">📡</div>
        <div style="font-size:14px; font-weight:700; color:#00D4FF; letter-spacing:1px;">
            NETWORK SIMULATOR
        </div>
        <div style="font-size:11px; color:#4A6080; margin-top:4px;">
            Routing & Topology
        </div>
    </div>
    <hr style="border-color:#1E2D4A; margin:0 0 16px 0;">
    """, unsafe_allow_html=True)

    selected_page = st.selectbox(
        "Navigate to",
        list(PAGES.keys()),
        label_visibility="collapsed",
    )

    # Quick network stats
    topo = st.session_state.topology
    st.markdown("<hr style='border-color:#1E2D4A; margin:16px 0;'>", unsafe_allow_html=True)
    st.markdown("**📈 Network Status**")
    col1, col2 = st.columns(2)
    col1.metric("Devices", topo.node_count())
    col2.metric("Links", topo.edge_count())

    pkt_stats = st.session_state.packet_sim.stats()
    col3, col4 = st.columns(2)
    col3.metric("✅ Sent", pkt_stats["success"])
    col4.metric("❌ Failed", pkt_stats["failed"])

    failure_state = st.session_state.failure_sim.get_failed_components()
    if failure_state["failed_links"] or failure_state["failed_devices"]:
        st.markdown(
            f"<div class='badge-failed' style='margin-top:8px;'>⚠️ "
            f"{len(failure_state['failed_links'])} link(s) + "
            f"{len(failure_state['failed_devices'])} device(s) failed</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            "<div class='badge-active' style='margin-top:8px;'>✅ All Systems OK</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<hr style='border-color:#1E2D4A; margin:16px 0;'>", unsafe_allow_html=True)
    st.caption("Intelligent Network Topology and Routing Simulator v1.0")

# ---------------------------------------------------------------------------
# Page routing
# ---------------------------------------------------------------------------

page_key = PAGES[selected_page]

if page_key == "dashboard":
    from pages.p01_dashboard import render
elif page_key == "topology_builder":
    from pages.p02_topology_builder import render
elif page_key == "device_management":
    from pages.p03_device_management import render
elif page_key == "routing_algorithms":
    from pages.p04_routing_algorithms import render
elif page_key == "packet_simulation":
    from pages.p05_packet_simulation import render
elif page_key == "failure_simulation":
    from pages.p06_failure_simulation import render
elif page_key == "performance_analysis":
    from pages.p07_performance_analysis import render
elif page_key == "routing_tables":
    from pages.p08_routing_tables import render
elif page_key == "reports_history":
    from pages.p09_reports_history import render
else:
    render = None

if render:
    render()

# Intelligent Network Topology and Routing Simulator

> **A fully interactive, Python-based network simulation application for academic Computer Networks projects.**

---

## 📋 Table of Contents
- [Overview](#overview)
- [Features](#features)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Running the Application](#running-the-application)
- [Running Tests](#running-tests)
- [Module Architecture](#module-architecture)
- [Algorithms Explained](#algorithms-explained)
- [Usage Guide](#usage-guide)
- [Limitations](#limitations)

---

## Overview

The **Intelligent Network Topology and Routing Simulator** is a web-based simulation tool built with Python and Streamlit. It allows users to create network topologies, run real routing algorithms (Dijkstra & BFS), simulate packet transmissions step-by-step, inject network failures, analyse performance, and export reports.

It is designed as an academic demonstration tool for a Computer Networks course.

---

## Features

| Page | Features |
|------|----------|
| 🏠 **Dashboard** | Live KPI metrics, topology preview, delivery rate gauge, activity feed |
| 🗺️ **Topology Builder** | Star, Bus, Ring, Mesh presets; custom device & link management; import/export |
| 🖥️ **Device Management** | CRUD with IP validation; enable/disable devices; connection view |
| 🔀 **Routing Algorithms** | Dijkstra & BFS; side-by-side comparison; path highlighting; algorithm explanation |
| 📦 **Packet Simulation** | Step-by-step transmission log; animated Plotly path traversal |
| ⚠️ **Failure Simulation** | Link/device failure injection; before/after topology; alternative route finding |
| 📊 **Performance Analysis** | KPIs; packet status pie; latency trend; hop histogram; link utilization heatmap |
| 📋 **Routing Tables** | Per-device or all-device Dijkstra routing tables; connectivity summary |
| 📄 **Reports & History** | Unified event log; CSV export; PDF report generation |

---

## Technology Stack

| Library | Version | Purpose |
|---------|---------|---------|
| Python | ≥3.9 | Core language |
| Streamlit | ≥1.28 | Web UI framework |
| NetworkX | ≥3.1 | Graph data structures & algorithms |
| Plotly | ≥5.17 | Interactive visualizations & animations |
| Pandas | ≥2.0 | Routing tables & data display |
| Matplotlib | ≥3.7 | Additional chart support |
| ReportLab | ≥4.0 | PDF report generation |
| NumPy | ≥1.24 | Numerical computations |

---

## Project Structure

```
NetworkRoutingSimulator/
│
├── app.py                    # Main Streamlit entry point, CSS theme, navigation
├── requirements.txt          # Python dependencies
├── README.md                 # This file
│
├── .streamlit/
│   └── config.toml           # Dark theme configuration
│
├── modules/                  # Logic layer (no Streamlit dependencies)
│   ├── __init__.py
│   ├── topology.py           # NetworkTopology class & topology generators
│   ├── devices.py            # Device dataclass, DeviceManager, validation
│   ├── routing.py            # RoutingEngine: Dijkstra, BFS, tables
│   ├── packet_simulator.py   # PacketSimulator, Packet, animation frames
│   ├── failure_simulator.py  # FailureSimulator, event logging
│   ├── performance.py        # PerformanceAnalyzer, Plotly chart generators
│   ├── reports.py            # ReportManager, CSV/PDF export
│   └── graph_viz.py          # Shared Plotly topology visualization
│
├── pages/                    # UI layer (one file per Streamlit page)
│   ├── __init__.py
│   ├── p01_dashboard.py
│   ├── p02_topology_builder.py
│   ├── p03_device_management.py
│   ├── p04_routing_algorithms.py
│   ├── p05_packet_simulation.py
│   ├── p06_failure_simulation.py
│   ├── p07_performance_analysis.py
│   ├── p08_routing_tables.py
│   └── p09_reports_history.py
│
├── data/
│   └── sample_topology.json  # Pre-built demo topology (8 nodes)
│
├── assets/                   # Static assets (images, etc.)
│
└── tests/
    ├── __init__.py
    └── test_routing.py       # 30+ unit tests for all core modules
```

---

## Installation

### Prerequisites
- **Python 3.9 or later** must be installed on your Windows PC.
- Check: `python --version`

### Step 1: Navigate to the project directory
```powershell
cd C:\Users\palla\.gemini\antigravity\scratch\NetworkRoutingSimulator
```

### Step 2: (Optional) Create and activate a virtual environment
```powershell
python -m venv venv
venv\Scripts\activate
```

### Step 3: Install all dependencies
```powershell
pip install -r requirements.txt
```

This installs: `streamlit`, `networkx`, `plotly`, `pandas`, `matplotlib`, `reportlab`, `numpy`, and `kaleido`.

---

## Running the Application

```powershell
streamlit run app.py
```

The application will open automatically at **http://localhost:8501** in your default browser.

> **Tip:** Keep the terminal open while using the app. Press `Ctrl+C` to stop the server.

---

## Running Tests

```powershell
# From the project root directory:
python -m pytest tests/ -v
```

Expected output: **30+ tests passing** covering:
- Dijkstra algorithm correctness
- BFS minimum-hop behaviour
- BFS vs Dijkstra divergence on weighted graphs
- Routing table generation
- All topology types (Star, Bus, Ring, Mesh)
- IP address validation
- Device ID validation
- Edge cases (empty graph, single node, disconnected graph)

---

## Module Architecture

```
app.py (Streamlit entry)
│
├── Shared State via st.session_state:
│   ├── topology        → NetworkTopology (graph)
│   ├── device_manager  → DeviceManager
│   ├── packet_sim      → PacketSimulator
│   ├── failure_sim     → FailureSimulator
│   └── report_mgr      → ReportManager
│
└── pages/p0X_*.py  →  modules/*.py
     (UI layer)          (Logic layer)
```

The UI layer and logic layer are **completely separate**:
- `modules/` contains pure Python — no Streamlit imports.
- `pages/` renders results but delegates all computation to modules.
- State flows through `st.session_state` to persist across page navigations.

---

## Algorithms Explained

### Dijkstra's Shortest Path Algorithm
- **Goal:** Find the minimum-cost path between two nodes in a weighted graph.
- **How it works:** Uses a priority queue to greedily expand the lowest-cost frontier.
- **Complexity:** O((V + E) log V)
- **Requirement:** Non-negative edge weights.
- **Implementation:** `networkx.dijkstra_path()` / `networkx.dijkstra_path_length()`

### Breadth-First Search (BFS)
- **Goal:** Find the minimum-hop path (fewest edges) between two nodes.
- **How it works:** Explores nodes level by level, guaranteeing the shortest path in hop count.
- **Complexity:** O(V + E)
- **Requirement:** None (works with any graph, ignores weights).
- **Implementation:** `networkx.shortest_path()` with no weight parameter.

### Why They Can Give Different Results
In a weighted network, the minimum-hop path is not always the minimum-cost path. For example:
```
A --(1)-- B --(1)-- C --(1)-- D    ← BFS: A→B→C→D (3 hops, cost=3)
A -----(100)----- D               ← Dijkstra: A→B→C→D (cost=3, same here)

But if A→D costs 2:
A --(1)-- B --(1)-- C --(1)-- D    ← BFS: A→B→C→D (3 hops, cost=3)
A --------(2)------- D            ← Dijkstra: A→D (1 hop, cost=2 — cheaper!)
```

---

## Usage Guide

### Quick Start: Demo Network
1. Open the app → click **🗺️ Topology Builder** in the sidebar.
2. Select **Sample Demo Network** → click **🚀 Generate Topology**.
3. Go to **📦 Packet Simulation** → select source `PC1`, destination `PC3`.
4. Click **🚀 Transmit Packet** → watch the step-by-step log and animation.
5. Go to **⚠️ Failure Simulation** → disable a link → re-run the route finder.
6. Visit **📊 Performance Analysis** to see charts after multiple simulations.
7. Go to **📄 Reports & History** → download a CSV or PDF report.

### Custom Topology
1. Go to **🗺️ Topology Builder** → **➕ Add Device / Link** tab.
2. Add devices with unique IDs, types, and IP addresses.
3. Add links between devices with custom weights.
4. Use **🔀 Routing Algorithms** to run Dijkstra or BFS.

---

## Limitations

- **Simulated environment only** — no real network traffic is generated.
- **Latency and utilization are estimates**, not actual physical measurements.
- Graphs with many nodes (>50) may render slowly in the browser.
- PDF export requires the `reportlab` package (included in requirements.txt).
- All data is stored in Streamlit session state — it resets when the browser is refreshed.

---

## Academic Information

| Field | Value |
|-------|-------|
| Course | Computer Networks |
| Project | Intelligent Network Topology and Routing Simulator |
| Tools | Python, Streamlit, NetworkX, Plotly |
| Concepts Covered | Graph theory, Dijkstra's algorithm, BFS, routing tables, packet switching, network failures |

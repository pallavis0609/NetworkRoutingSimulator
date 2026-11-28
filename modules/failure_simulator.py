"""
failure_simulator.py – Network failure injection and recovery.

Provides the FailureSimulator class that can disable/restore links and
devices on a NetworkTopology, detect alternative routes, and report on
the current failure state.
"""

from typing import List, Tuple, Optional
import networkx as nx
from modules.routing import RoutingEngine


# ---------------------------------------------------------------------------
# Failure event record
# ---------------------------------------------------------------------------

class FailureEvent:
    """Records a single failure injection or restoration event."""

    def __init__(self, event_type: str, component: str, description: str):
        from datetime import datetime
        self.event_type = event_type        # "link_failure" | "device_failure" | "restore"
        self.component = component          # e.g. "R1–R2" or "R3"
        self.description = description
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> dict:
        return {
            "event_type": self.event_type,
            "component": self.component,
            "description": self.description,
            "timestamp": self.timestamp,
        }


# ---------------------------------------------------------------------------
# Failure simulator
# ---------------------------------------------------------------------------

class FailureSimulator:
    """
    Injects and restores failures in a NetworkTopology.

    Tracks all currently failed links and devices so they can be shown in
    the UI and restored on demand.
    """

    def __init__(self, topology, device_manager):
        self.topology = topology
        self.device_manager = device_manager
        self.failed_links: List[Tuple[str, str]] = []
        self.failed_devices: List[str] = []
        self.event_history: List[FailureEvent] = []

    # ------------------------------------------------------------------
    # Link failures
    # ------------------------------------------------------------------

    def disable_link(self, u: str, v: str) -> Optional[str]:
        """
        Mark a link as failed (inactive) without removing it from the graph.

        Returns an error string if the link does not exist, else None.
        """
        g = self.topology.graph
        if not g.has_edge(u, v):
            return f"Link between '{u}' and '{v}' does not exist."
        if (u, v) in self.failed_links or (v, u) in self.failed_links:
            return f"Link '{u}–{v}' is already disabled."
        self.topology.set_link_active(u, v, False)
        self.failed_links.append((u, v))
        self.event_history.append(
            FailureEvent("link_failure", f"{u}–{v}",
                         f"Link between {u} and {v} has been disabled.")
        )
        return None

    def restore_link(self, u: str, v: str) -> Optional[str]:
        """Restore a previously disabled link."""
        g = self.topology.graph
        if not g.has_edge(u, v):
            return f"Link between '{u}' and '{v}' does not exist."
        self.topology.set_link_active(u, v, True)
        # Remove from failed list (handle both orderings)
        self.failed_links = [
            lnk for lnk in self.failed_links
            if lnk not in [(u, v), (v, u)]
        ]
        self.event_history.append(
            FailureEvent("restore", f"{u}–{v}",
                         f"Link between {u} and {v} has been restored.")
        )
        return None

    # ------------------------------------------------------------------
    # Device failures
    # ------------------------------------------------------------------

    def disable_device(self, device_id: str) -> Optional[str]:
        """Mark a device as failed (disabled)."""
        if device_id in self.failed_devices:
            return f"Device '{device_id}' is already disabled."
        err = self.device_manager.disable_device(device_id)
        if err:
            return err
        self.failed_devices.append(device_id)
        self.event_history.append(
            FailureEvent("device_failure", device_id,
                         f"Device {device_id} has been disabled.")
        )
        return None

    def restore_device(self, device_id: str) -> Optional[str]:
        """Restore a previously disabled device."""
        err = self.device_manager.enable_device(device_id)
        if err:
            return err
        self.failed_devices = [d for d in self.failed_devices if d != device_id]
        self.event_history.append(
            FailureEvent("restore", device_id,
                         f"Device {device_id} has been restored.")
        )
        return None

    # ------------------------------------------------------------------
    # Route availability
    # ------------------------------------------------------------------

    def find_alternative_route(
        self, source: str, target: str, algorithm: str = "Dijkstra"
    ):
        """
        Check whether a route still exists in the active subgraph after
        failures have been applied.

        Parameters
        ----------
        source, target : str
            Source and destination nodes.
        algorithm : str
            "Dijkstra" or "BFS".

        Returns
        -------
        RouteResult from routing.py
        """
        active_graph = self.topology.get_active_graph()
        if algorithm == "BFS":
            return RoutingEngine.bfs(active_graph, source, target)
        return RoutingEngine.dijkstra(active_graph, source, target)

    # ------------------------------------------------------------------
    # Status helpers
    # ------------------------------------------------------------------

    def get_failed_components(self) -> dict:
        return {
            "failed_links": list(self.failed_links),
            "failed_devices": list(self.failed_devices),
        }

    def any_failures(self) -> bool:
        return bool(self.failed_links or self.failed_devices)

    def event_history_df(self):
        """Return failure event history as a pandas DataFrame."""
        import pandas as pd
        rows = [e.to_dict() for e in self.event_history]
        return pd.DataFrame(rows) if rows else pd.DataFrame(
            columns=["event_type", "component", "description", "timestamp"]
        )

    def restore_all(self) -> None:
        """Restore all failed links and devices in one operation."""
        for u, v in list(self.failed_links):
            self.restore_link(u, v)
        for d in list(self.failed_devices):
            self.restore_device(d)

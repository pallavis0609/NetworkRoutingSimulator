"""
devices.py – Device data model and device manager.

Provides the Device dataclass representing a network node and the
DeviceManager class for CRUD operations on devices with input validation.
"""

import re
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

DEVICE_TYPES = ["computer", "router", "switch"]

DEVICE_TYPE_ICONS = {
    "computer": "💻",
    "router": "📡",
    "switch": "🔀",
}


@dataclass
class Device:
    """Represents a single network device."""
    id: str
    name: str
    type: str               # computer | router | switch
    ip_address: str
    status: str = "active"  # active | disabled

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Device":
        return cls(**data)

    @property
    def icon(self) -> str:
        return DEVICE_TYPE_ICONS.get(self.type, "🖥️")

    @property
    def label(self) -> str:
        """Short label for graph display."""
        return f"{self.icon} {self.id}"


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def validate_device_id(device_id: str, existing_ids: list) -> Optional[str]:
    """
    Validate that the device_id is non-empty, alphanumeric (with hyphens/
    underscores allowed), and unique.

    Returns an error message string on failure, or None on success.
    """
    if not device_id or not device_id.strip():
        return "Device ID cannot be empty."
    if not re.match(r"^[A-Za-z0-9_\-]+$", device_id):
        return "Device ID may only contain letters, digits, hyphens, or underscores."
    if device_id in existing_ids:
        return f"Device ID '{device_id}' already exists. Choose a unique ID."
    return None


def validate_ip_address(ip: str) -> Optional[str]:
    """
    Validate a standard IPv4 address (e.g. 192.168.1.10).

    Returns an error message string on failure, or None on success.
    """
    pattern = r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$"
    match = re.match(pattern, ip.strip())
    if not match:
        return "Invalid IP address format. Expected format: X.X.X.X"
    for octet in match.groups():
        if int(octet) > 255:
            return f"Each octet must be 0–255. Got '{octet}'."
    return None


def validate_link_weight(weight_str: str) -> Optional[str]:
    """Validate that the weight string represents a positive number."""
    try:
        w = float(weight_str)
        if w <= 0:
            return "Link weight must be a positive number."
    except ValueError:
        return "Link weight must be a valid number."
    return None


# ---------------------------------------------------------------------------
# Device manager
# ---------------------------------------------------------------------------

class DeviceManager:
    """
    Manages the registry of devices and keeps them in sync with a
    NetworkTopology instance.

    Parameters
    ----------
    topology : NetworkTopology
        The topology whose graph will be updated when devices change.
    """

    def __init__(self, topology):
        self.topology = topology
        self._devices: Dict[str, Device] = {}

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def add_device(
        self,
        device_id: str,
        name: str,
        device_type: str,
        ip_address: str,
    ) -> Optional[str]:
        """
        Create and register a new device.

        Returns an error string if validation fails, otherwise None.
        """
        err = validate_device_id(device_id, list(self._devices.keys()))
        if err:
            return err
        err = validate_ip_address(ip_address)
        if err:
            return err
        if device_type not in DEVICE_TYPES:
            return f"Device type must be one of {DEVICE_TYPES}."

        device = Device(
            id=device_id,
            name=name or device_id,
            type=device_type,
            ip_address=ip_address,
            status="active",
        )
        self._devices[device_id] = device
        # Sync with topology graph
        self.topology.add_device(
            device_id,
            name=device.name,
            type=device.type,
            ip_address=device.ip_address,
            active=True,
        )
        return None

    def remove_device(self, device_id: str) -> Optional[str]:
        """
        Remove a device and all its associated links.

        Returns an error string if not found, otherwise None.
        """
        if device_id not in self._devices:
            return f"Device '{device_id}' not found."
        del self._devices[device_id]
        self.topology.remove_device(device_id)
        return None

    def disable_device(self, device_id: str) -> Optional[str]:
        """Mark a device as disabled (simulated failure)."""
        if device_id not in self._devices:
            return f"Device '{device_id}' not found."
        self._devices[device_id].status = "disabled"
        self.topology.update_device_attr(device_id, active=False)
        return None

    def enable_device(self, device_id: str) -> Optional[str]:
        """Restore a previously disabled device."""
        if device_id not in self._devices:
            return f"Device '{device_id}' not found."
        self._devices[device_id].status = "active"
        self.topology.update_device_attr(device_id, active=True)
        return None

    def get_device(self, device_id: str) -> Optional[Device]:
        """Return a Device object by ID."""
        return self._devices.get(device_id)

    def all_devices(self) -> List[Device]:
        """Return all registered devices sorted by ID."""
        return sorted(self._devices.values(), key=lambda d: d.id)

    def device_ids(self) -> List[str]:
        return sorted(self._devices.keys())

    def sync_from_topology(self) -> None:
        """
        Re-sync the device registry from the topology graph.
        
        Useful after loading a topology preset or importing a saved state.
        """
        self._devices.clear()
        for node_id, attrs in self.topology.graph.nodes(data=True):
            self._devices[node_id] = Device(
                id=node_id,
                name=attrs.get("name", node_id),
                type=attrs.get("type", "computer"),
                ip_address=attrs.get("ip_address", "0.0.0.0"),
                status="active" if attrs.get("active", True) else "disabled",
            )

    def to_dataframe(self):
        """Return device list as a pandas DataFrame for display."""
        import pandas as pd
        rows = []
        for d in self.all_devices():
            rows.append({
                "ID": d.id,
                "Name": d.name,
                "Type": f"{d.icon} {d.type.capitalize()}",
                "IP Address": d.ip_address,
                "Status": "✅ Active" if d.status == "active" else "❌ Disabled",
            })
        return pd.DataFrame(rows) if rows else pd.DataFrame(
            columns=["ID", "Name", "Type", "IP Address", "Status"]
        )

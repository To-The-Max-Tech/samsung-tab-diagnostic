"""ADB (Android Debug Bridge) diagnostics module."""

import subprocess
import re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


@dataclass
class ADBDevice:
    """Represents an ADB-connected device."""
    serial: str
    state: str = "unknown"
    model: Optional[str] = None
    product: Optional[str] = None
    device: Optional[str] = None
    transport_device: Optional[str] = None
    is_authorized: Optional[bool] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "serial": self.serial,
            "state": self.state,
            "model": self.model,
            "product": self.product,
            "device": self.device,
            "transport_device": self.transport_device,
            "is_authorized": self.is_authorized,
        }


@dataclass
class ABDDiagnosticResult:
    """Result of ADB diagnostics run."""
    adb_available: bool = False
    adb_version: Optional[str] = None
    devices: List[ADBDevice] = field(default_factory=list)
    error: Optional[str] = None

    @property
    def device_count(self) -> int:
        """Count connected devices."""
        return len(self.devices)

    @property
    def authorized_devices(self) -> List[ADBDevice]:
        """Get list of authorized devices."""
        return [d for d in self.devices if d.is_authorized is True]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "adb_available": self.adb_available,
            "adb_version": self.adb_version,
            "devices": [d.to_dict() for d in self.devices],
            "device_count": self.device_count,
            "authorized_device_count": len(self.authorized_devices),
            "error": self.error,
        }


class ABDDiagnostics:
    """ADB diagnostics handler for Android device detection."""

    def __init__(self, timeout: int = 10):
        """Initialize ADB diagnostics.

        Args:
            timeout: Command timeout in seconds.
        """
        self.timeout = timeout

    def run(self) -> ABDDiagnosticResult:
        """Run ADB diagnostics.

        Returns:
            ABDDiagnosticResult with device information.
        """
        result = ABDDiagnosticResult()

        try:
            # Check if ADB is available
            version_output = self._run_adb("version")
            result.adb_available = True
            result.adb_version = self._parse_adb_version(version_output)

            # Get connected devices
            devices_output = self._run_adb("devices -l")
            result.devices = self._parse_devices(devices_output)

        except subprocess.TimeoutExpired:
            result.error = "ADB command timed out"
        except FileNotFoundError:
            result.error = "ADB not found - install android-tools-adb"
        except Exception as e:
            result.error = str(e)

        return result

    def _run_adb(self, command: str) -> str:
        """Run ADB command.

        Args:
            command: ADB command arguments.

        Returns:
            Command output as string.
        """
        cmd = ["adb"] + command.split()
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=self.timeout
        )
        return result.stdout

    def _parse_adb_version(self, output: str) -> str:
        """Parse ADB version from output.

        Args:
            output: Raw ADB version output.

        Returns:
            Version string.
        """
        # Example output: "Android Debug Bridge version 1.0.41"
        match = re.search(r"version\s+([\d.]+)", output)
        return match.group(1) if match else "unknown"

    def _parse_devices(self, output: str) -> List[ADBDevice]:
        """Parse 'adb devices -l' output to extract device information.

        Format:
            List of devices attached
            R58N35Z1R5KJ    device:12345/product:sm_x900/model: GalaxyTabS8/device:gts08lite

        Args:
            output: Raw adb devices -l output.

        Returns:
            List of ABDevice objects.
        """
        devices = []

        # Skip header line
        lines = output.strip().split("\n")

        for line in lines:
            line = line.strip()
            if not line or line.startswith("List of devices attached"):
                continue

            # Parse device line
            # Format: serial\tdevice state:xxx product:yyy model:zzz transport:www ...
            # or: serial\tdevice (offline)
            match = re.match(r"^(\S+)\s+(.+)$", line)
            if match:
                serial = match.group(1)
                rest = match.group(2)

                # Determine state
                if "offline" in rest:
                    state = "offline"
                elif "unauthorized" in rest:
                    state = "unauthorized"
                else:
                    state = "device"

                device = ADBDevice(
                    serial=serial,
                    state=state,
                    product=self._extract_field(rest, "product"),
                    model=self._extract_field(rest, "model"),
                    device=self._extract_field(rest, "device"),
                    transport_device=self._extract_field(rest, "transport"),
                    is_authorized=state == "device",
                )
                devices.append(device)

        return devices

    def _extract_field(self, text: str, field_name: str) -> Optional[str]:
        """Extract a field value from adb devices -l output.

        Args:
            text: The text to search in.
            field_name: The field name (e.g., "model", "product").

        Returns:
            Field value or None.
        """
        pattern = rf"{field_name}:(\S+)"
        match = re.search(pattern, text)
        return match.group(1) if match else None

    def check_samsung_adb_mode(self) -> Optional[ADBDevice]:
        """Check for a device in Samsung ADB mode (product/sm_x900).

        Returns:
            ADBDevice if found in correct mode, None otherwise.
        """
        result = self.run()
        for device in result.devices:
            if device.product and "sm_x900" in device.product.lower():
                return device
        return None

    def is_adb_authorized(self) -> bool:
        """Check if any ADB device is authorized.

        Returns:
            True if at least one device is authorized.
        """
        result = self.run()
        return len(result.authorized_devices) > 0
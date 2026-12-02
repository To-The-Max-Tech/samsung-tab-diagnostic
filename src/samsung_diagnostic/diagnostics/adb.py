"""ADB diagnostics module for Android Debug Bridge."""

import subprocess
import re
import shutil
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class ADBAuthorizationState(Enum):
    """ADB device authorization states."""
    UNAUTHORIZED = "unauthorized"
    AUTHORIZED = "authorized"
    DETACHED = "detached"
    UNKNOWN = "unknown"


@dataclass
class ADBDevice:
    """Represents an Android device visible to ADB."""
    serial: str
    model: Optional[str] = None
    device: Optional[str] = None
    product: Optional[str] = None
    transport: Optional[str] = None
    description: Optional[str] = None
    authorized: bool = False
    authorization_state: ADBAuthorizationState = ADBAuthorizationState.UNKNOWN

    @property
    def is_samsung(self) -> bool:
        """Check if this is a Samsung device by model or product name."""
        if not self.model and not self.product:
            return False
        name = (self.model or "").lower() + " " + (self.product or "").lower()
        return "samsung" in name or "sm-" in name

    @property
    def is_tab(self) -> bool:
        """Check if this appears to be a Samsung Galaxy Tab."""
        model = self.model or ""
        return "tab" in model.lower() or "sm-x" in model.lower()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "serial": self.serial,
            "model": self.model,
            "device": self.device,
            "product": self.product,
            "transport": self.transport,
            "description": self.description,
            "authorized": self.authorized,
            "authorization_state": self.authorization_state.value,
            "is_samsung": self.is_samsung,
            "is_tab": self.is_tab,
        }


@dataclass
class ADBDiagnosticResult:
    """Result of ADB diagnostics run."""
    devices: List[ADBDevice] = field(default_factory=list)
    adb_installed: bool = False
    adb_version: Optional[str] = None
    adb_path: Optional[str] = None
    authorization_state: str = "unknown"
    error: Optional[str] = None
    raw_devices_output: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "devices": [d.to_dict() for d in self.devices],
            "adb_installed": self.adb_installed,
            "adb_version": self.adb_version,
            "adb_path": self.adb_path,
            "authorization_state": self.authorization_state,
            "error": self.error,
            "total_devices": len(self.devices),
            "authorized_devices": len([d for d in self.devices if d.authorized]),
            "samsung_devices": len([d for d in self.devices if d.is_samsung]),
        }


class ABDDiagnostics:
    """ADB diagnostics handler for Android device detection."""

    def __init__(self, timeout: int = 10):
        """Initialize ADB diagnostics.

        Args:
            timeout: Command timeout in seconds.
        """
        self.timeout = timeout

    def check_adb_installed(self) -> tuple[bool, Optional[str], Optional[str]]:
        """Check if ADB is installed.

        Returns:
            Tuple of (installed, version, path).
        """
        adb_path = shutil.which("adb")
        if not adb_path:
            return False, None, None

        try:
            result = subprocess.run(
                ["adb", "version"],
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
            # Output format: "Android Debug Bridge version 1.0.41"
            # or "Android Debug Bridge version 34.0.4-10262798"
            version_info = result.stdout.strip() or result.stderr.strip()
            version = self._parse_adb_version(version_info)
            return True, version, adb_path
        except (subprocess.TimeoutExpired, OSError):
            return True, None, adb_path

    def _parse_adb_version(self, version_output: str) -> Optional[str]:
        """Parse ADB version from output.

        Args:
            version_output: Version command output.

        Returns:
            Version string or None.
        """
        # Look for version pattern
        match = re.search(r"version\s+(\d+\.\d+\.\d+(?:-\d+)?)", version_output, re.IGNORECASE)
        if match:
            return match.group(1)
        return None

    def run(self) -> ADBDiagnosticResult:
        """Run ADB diagnostics.

        Returns:
            ADBDiagnosticResult with device information.
        """
        result = ADBDiagnosticResult()

        try:
            # Check ADB installation
            installed, version, path = self.check_adb_installed()
            result.adb_installed = installed
            result.adb_version = version
            result.adb_path = path

            if not installed:
                result.error = "ADB not found. Please install android-tools-adb."
                result.authorization_state = "unavailable"
                return result

            # Get device list
            result.raw_devices_output = self._run_adb_devices()
            result.devices = self._parse_adb_devices(result.raw_devices_output)

            # Determine authorization state
            if result.devices:
                unauthorized = [d for d in result.devices if not d.authorized]
                if unauthorized:
                    result.authorization_state = "partial_unauthorized"
                else:
                    result.authorization_state = "all_authorized"
            else:
                result.authorization_state = "no_devices"

        except Exception as e:
            result.error = str(e)

        return result

    def _run_adb_devices(self) -> str:
        """Run adb devices -l command.

        Returns:
            Command output as string.
        """
        try:
            result = subprocess.run(
                ["adb", "devices", "-l"],
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
            return result.stdout
        except subprocess.TimeoutExpired:
            return ""
        except OSError:
            return ""

    def _parse_adb_devices(self, output: str) -> List[ADBDevice]:
        """Parse adb devices -l output.

        Format:
            List of devices attached
            R58N45Y8P1N1    device fastboot:oems:0x10000:0x0 product:r1q_tablet model:SM-X900 device:r1q_tablet

        Args:
            output: Raw adb devices -l output.

        Returns:
            List of ADBDevice objects.
        """
        devices = []

        # Skip header line
        lines = output.strip().split("\n")

        for line in lines:
            line = line.strip()
            if not line or line.startswith("List of devices attached"):
                continue

            # Parse device line
            # Format: serial\tstate [key:value ...]
            parts = line.split()
            if len(parts) < 2:
                continue

            serial = parts[0]
            state = parts[1] if len(parts) > 1 else ""
            authorized = "authorized" in state.lower() or "device" == state.lower()

            # Parse key:value pairs
            device_info = {}
            for part in parts[2:]:
                if ":" in part:
                    key, value = part.split(":", 1)
                    device_info[key] = value

            device = ADBDevice(
                serial=serial,
                model=device_info.get("model"),
                device=device_info.get("device"),
                product=device_info.get("product"),
                transport=device_info.get("transport"),
                description=device_info.get("description"),
                authorized=authorized,
                authorization_state=(
                    ADBAuthorizationState.AUTHORIZED
                    if authorized
                    else ADBAuthorizationState.UNAUTHORIZED
                ),
            )
            devices.append(device)

        return devices

    def list_devices(self) -> List[ADBDevice]:
        """Get list of connected devices.

        Returns:
            List of ADBDevice objects.
        """
        result = self.run()
        return result.devices

    def get_device_by_serial(self, serial: str) -> Optional[ADBDevice]:
        """Find a device by serial number.

        Args:
            serial: Device serial number.

        Returns:
            ADBDevice if found, None otherwise.
        """
        result = self.run()
        for device in result.devices:
            if device.serial == serial:
                return device
        return None

    def get_samsung_devices(self) -> List[ADBDevice]:
        """Get list of Samsung devices only.

        Returns:
            List of Samsung ADBDevice objects.
        """
        result = self.run()
        return [d for d in result.devices if d.is_samsung]

    def check_samsung_tab(self) -> Optional[ADBDevice]:
        """Check for a Samsung Galaxy Tab device.

        Returns:
            ADBDevice if found, None otherwise.
        """
        devices = self.get_samsung_devices()
        for device in devices:
            if device.is_tab:
                return device
        return None

    def is_adb_available(self) -> bool:
        """Check if ADB is available for diagnostic use.

        Returns:
            True if ADB is installed.
        """
        result = self.check_adb_installed()
        return result[0]


def main():
    """Run ADB diagnostics as CLI."""
    diagnostics = ABDDiagnostics()
    result = diagnostics.run()

    print("Samsung Galaxy Tab Diagnostic Assistant - ADB Analysis")
    print("=" * 55)

    if not result.adb_installed:
        print(f"ADB Status: Not installed")
        print(f"Error: {result.error}")
        return 1

    print(f"ADB Version: {result.adb_version or 'Unknown'}")
    print(f"ADB Path: {result.adb_path or 'Unknown'}")
    print(f"Authorization State: {result.authorization_state}")

    if not result.devices:
        print("\nNo devices connected.")
        print("\nTroubleshooting tips:")
        print("  - Ensure USB debugging is enabled in Developer Options")
        print("  - Check USB cable connection")
        print("  - Accept authorization prompt on device")
        print("  - Try different USB port or cable")
        return 0

    print(f"\nConnected devices: {len(result.devices)}")
    print(f"Authorized devices: {len([d for d in result.devices if d.authorized])}")
    print(f"Samsung devices: {len([d for d in result.devices if d.is_samsung])}")

    if result.devices:
        print("\nDevices:")
        print("-" * 40)
        for device in result.devices:
            status = "authorized" if device.authorized else "unauthorized"
            print(f"  {device.serial} ({status})")
            if device.model:
                print(f"    Model: {device.model}")
            if device.product:
                print(f"    Product: {device.product}")

    return 0


if __name__ == "__main__":
    exit(main())
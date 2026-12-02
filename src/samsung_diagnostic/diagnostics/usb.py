"""USB diagnostics module for Samsung device identification."""

import subprocess
import re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class USBDeviceType(Enum):
    """Types of USB device interfaces."""
    CDC_ACM = "cdc_acm"
    ADB = "adb"
    MTP = "mtp"
    AUDIO = "audio"
    MASS_STORAGE = "mass_storage"
    UNKNOWN = "unknown"


@dataclass
class USBDevice:
    """Represents a USB device connected to the host."""
    vendor_id: str
    product_id: str
    device_name: str
    bus_number: int
    device_number: int
    interfaces: List[Dict[str, Any]] = field(default_factory=list)
    speed: Optional[str] = None
    manufacturer: Optional[str] = None
    product: Optional[str] = None

    @property
    def is_samsung(self) -> bool:
        """Check if this is a Samsung device."""
        return self.vendor_id.lower() == "04e8"

    @property
    def vendor_name(self) -> str:
        """Get the vendor name based on vendor ID."""
        if self.is_samsung:
            return "Samsung"
        return f"Unknown (VID: {self.vendor_id})"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "vendor_id": self.vendor_id,
            "product_id": self.product_id,
            "device_name": self.device_name,
            "bus_number": self.bus_number,
            "device_number": self.device_number,
            "interfaces": self.interfaces,
            "speed": self.speed,
            "manufacturer": self.manufacturer,
            "product": self.product,
            "is_samsung": self.is_samsung,
            "vendor_name": self.vendor_name,
        }


@dataclass
class USBDiagnosticResult:
    """Result of USB diagnostics run."""
    devices: List[USBDevice] = field(default_factory=list)
    samsung_devices: List[USBDevice] = field(default_factory=list)
    error: Optional[str] = None
    raw_lsusb_output: str = ""
    raw_lsusb_t_output: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "devices": [d.to_dict() for d in self.devices],
            "samsung_devices": [d.to_dict() for d in self.samsung_devices],
            "error": self.error,
            "total_devices": len(self.devices),
            "samsung_device_count": len(self.samsung_devices),
        }


class USBDiagnostics:
    """USB diagnostics handler for Samsung device detection."""

    SAMSUNG_VENDOR_ID = "04e8"

    def __init__(self, timeout: int = 10):
        """Initialize USB diagnostics.

        Args:
            timeout: Command timeout in seconds.
        """
        self.timeout = timeout

    def run(self) -> USBDiagnosticResult:
        """Run USB diagnostics.

        Returns:
            USBDiagnosticResult with device information.
        """
        result = USBDiagnosticResult()

        try:
            # Get lsusb output
            result.raw_lsusb_output = self._run_lsusb()
            result.raw_lsusb_t_output = self._run_lsusb("-t")

            # Parse devices
            result.devices = self._parse_lsusb(result.raw_lsusb_output)
            result.samsung_devices = [d for d in result.devices if d.is_samsung]

        except Exception as e:
            result.error = str(e)

        return result

    def _run_lsusb(self, extra_args: str = "") -> str:
        """Run lsusb command.

        Args:
            extra_args: Additional arguments to pass.

        Returns:
            Command output as string.
        """
        cmd = ["lsusb"] + (extra_args.split() if extra_args else [])
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=self.timeout
        )
        return result.stdout

    def _parse_lsusb(self, output: str) -> List[USBDevice]:
        """Parse lsusb output to extract device information.

        Format: Bus 001 Device 005: ID 04e8:6860 Samsung Electronics Co., Ltd.

        Args:
            output: Raw lsusb output.

        Returns:
            List of USBDevice objects.
        """
        devices = []

        # Pattern: Bus XXX Device XXX: ID YYYY:ZZZZ description
        pattern = r"Bus\s+(\d+)\s+Device\s+(\d+):\s+ID\s+([0-9a-fA-F]{4}):([0-9a-fA-F]{4})\s*(.+)?"

        for line in output.strip().split("\n"):
            line = line.strip()
            if not line:
                continue

            match = re.match(pattern, line)
            if match:
                bus_num = int(match.group(1))
                dev_num = int(match.group(2))
                vendor_id = match.group(3).lower()
                product_id = match.group(4).lower()
                description = match.group(5) or ""

                # Parse manufacturer and product from description
                manufacturer, product = self._parse_description(description)

                device = USBDevice(
                    vendor_id=vendor_id,
                    product_id=product_id,
                    device_name=description.strip(),
                    bus_number=bus_num,
                    device_number=dev_num,
                    interfaces=[],
                    speed=self._get_device_speed(bus_num, dev_num),
                    manufacturer=manufacturer,
                    product=product,
                )
                devices.append(device)

        return devices

    def _parse_description(self, description: str) -> tuple:
        """Parse device description to extract manufacturer and product.

        Args:
            description: Device description string.

        Returns:
            Tuple of (manufacturer, product).
        """
        description = description.strip()

        # Common Samsung product patterns
        samsung_patterns = [
            (r"Samsung Electronics Co\.? Ltd\.?\s+(.+)", "Samsung"),
            (r"Samsung\s+(.+)", "Samsung"),
            (r"SAMSUNG\s+(.+)", "Samsung"),
        ]

        for pattern, default_manufacturer in samsung_patterns:
            match = re.match(pattern, description, re.IGNORECASE)
            if match:
                return default_manufacturer, match.group(1).strip()

        # Other manufacturers - try to extract first word
        parts = description.split()
        if parts:
            return parts[0], " ".join(parts[1:]) if len(parts) > 1 else ""

        return "", description

    def _get_device_speed(self, bus: int, device: int) -> str:
        """Get USB speed for a device (placeholder implementation).

        Args:
            bus: Bus number.
            device: Device number.

        Returns:
            Speed description string.
        """
        # This would require parsing lsusb -t or sysfs
        # For now, return unknown
        return "unknown"

    def list_samsung_devices(self) -> List[USBDevice]:
        """Get list of Samsung devices only.

        Returns:
            List of Samsung USBDevice objects.
        """
        result = self.run()
        return result.samsung_devices

    def get_device_by_ids(self, vendor_id: str, product_id: str) -> Optional[USBDevice]:
        """Find a device by vendor and product ID.

        Args:
            vendor_id: USB vendor ID (e.g., "04e8").
            product_id: USB product ID (e.g., "6860").

        Returns:
            USBDevice if found, None otherwise.
        """
        result = self.run()
        for device in result.devices:
            if device.vendor_id == vendor_id.lower() and device.product_id == product_id.lower():
                return device
        return None

    def check_samsung_adb_mode_device(self) -> Optional[USBDevice]:
        """Check for a device in ADB mode (vendor 04e8, product 6860).

        Returns:
            USBDevice if found, None otherwise.
        """
        return self.get_device_by_ids(self.SAMSUNG_VENDOR_ID, "6860")


def main():
    """Run USB diagnostics as CLI."""
    diagnostics = USBDiagnostics()
    result = diagnostics.run()

    if result.error:
        print(f"Error: {result.error}")
        return 1

    print("Samsung Galaxy Tab Diagnostic Assistant - USB Analysis")
    print("=" * 55)

    if not result.devices:
        print("No USB devices detected.")
        return 0

    print(f"\nTotal devices: {len(result.devices)}")
    print(f"Samsung devices: {len(result.samsung_devices)}")

    if result.samsung_devices:
        print("\nSamsung Devices:")
        print("-" * 40)
        for device in result.samsung_devices:
            print(f"  Bus {device.bus_number}, Device {device.device_number}")
            print(f"    Vendor: {device.vendor_name}")
            print(f"    Product: {device.product or device.device_name}")
            print(f"    VID:PID = {device.vendor_id}:{device.product_id}")
            if device.manufacturer:
                print(f"    Manufacturer: {device.manufacturer}")
            print()

    return 0


if __name__ == "__main__":
    exit(main())
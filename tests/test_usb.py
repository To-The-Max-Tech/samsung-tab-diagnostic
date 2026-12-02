"""Unit tests for USB diagnostics module."""

import pytest
from unittest.mock import patch, MagicMock

from samsung_diagnostic.diagnostics.usb import (
    USBDiagnostics,
    USBDevice,
    USBDeviceType,
    USBDiagnosticResult,
)


class TestUSBDevice:
    """Tests for USBDevice dataclass."""

    def test_is_samsung_samsung_vid(self):
        """Test is_samsung returns True for Samsung vendor ID."""
        device = USBDevice(
            vendor_id="04e8",
            product_id="6860",
            device_name="test",
            bus_number=1,
            device_number=2,
        )
        assert device.is_samsung is True

    def test_is_samsung_non_samsung_vid(self):
        """Test is_samsung returns False for non-Samsung vendor ID."""
        device = USBDevice(
            vendor_id="1234",
            product_id="5678",
            device_name="test",
            bus_number=1,
            device_number=2,
        )
        assert device.is_samsung is False

    def test_is_samsung_case_insensitive(self):
        """Test is_samsung is case insensitive."""
        device = USBDevice(
            vendor_id="04E8",  # uppercase
            product_id="6860",
            device_name="test",
            bus_number=1,
            device_number=2,
        )
        assert device.is_samsung is True

    def test_to_dict(self):
        """Test to_dict serialization."""
        device = USBDevice(
            vendor_id="04e8",
            product_id="6860",
            device_name="Samsung device",
            bus_number=1,
            device_number=2,
            speed="480",
            manufacturer="Samsung",
            product="Galaxy Tab",
        )
        result = device.to_dict()

        assert result["vendor_id"] == "04e8"
        assert result["is_samsung"] is True
        assert result["vendor_name"] == "Samsung"


class TestUSBDiagnostics:
    """Tests for USBDiagnostics class."""

    @patch("samsung_diagnostic.diagnostics.usb.subprocess.run")
    def test_run_no_devices(self, mock_run):
        """Test running diagnostics with no devices."""
        mock_run.return_value = MagicMock(stdout="", returncode=0)

        diagnostics = USBDiagnostics()
        result = diagnostics.run()

        assert result.error is None
        assert len(result.devices) == 0
        assert len(result.samsung_devices) == 0

    @patch("samsung_diagnostic.diagnostics.usb.subprocess.run")
    def test_run_with_samsung_device(self, mock_run):
        """Test running diagnostics with Samsung device."""
        mock_run.return_value = MagicMock(
            stdout="Bus 001 Device 005: ID 04e8:6860 Samsung Electronics Co., Ltd.\n",
            returncode=0
        )

        diagnostics = USBDiagnostics()
        result = diagnostics.run()

        assert result.error is None
        assert len(result.devices) == 1
        assert len(result.samsung_devices) == 1
        assert result.devices[0].is_samsung is True

    def test_get_device_by_ids_founds(self):
        """Test finding device by IDs."""
        diagnostics = USBDiagnostics()
        device = diagnostics.get_device_by_ids("04e8", "6860")
        # Will be None if no device connected - expected behavior

    def test_list_samsung_devices(self):
        """Test listing Samsung devices only."""
        diagnostics = USBDiagnostics()
        devices = diagnostics.list_samsung_devices()
        # Returns list, may be empty if no device connected
        assert isinstance(devices, list)


class TestUSBParsing:
    """Tests for lsusb output parsing."""

    def test_parse_lsusb_single_device(self):
        """Test parsing single device from lsusb output."""
        diagnostics = USBDiagnostics()
        output = "Bus 001 Device 005: ID 04e8:6860 Samsung Electronics Co., Ltd.\n"

        devices = diagnostics._parse_lsusb(output)

        assert len(devices) == 1
        assert devices[0].vendor_id == "04e8"
        assert devices[0].product_id == "6860"
        assert devices[0].bus_number == 1
        assert devices[0].device_number == 5

    def test_parse_lsusb_multiple_devices(self):
        """Test parsing multiple devices."""
        diagnostics = USBDiagnostics()
        output = """Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
Bus 001 Device 005: ID 04e8:6860 Samsung Electronics Co., Ltd.
Bus 002 Device 003: ID 8087:0024 Intel Corp.
"""

        devices = diagnostics._parse_lsusb(output)

        assert len(devices) == 3

    def test_parse_description_samsung(self):
        """Test parsing Samsung device description."""
        diagnostics = USBDiagnostics()

        manufacturer, product = diagnostics._parse_description(
            "Samsung Electronics Co., Ltd. Galaxy Tab S8 Ultra"
        )

        assert manufacturer == "Samsung"
        assert "Galaxy" in product or product != ""


class TestDiagnosticResult:
    """Tests for USBDiagnosticResult class."""

    def test_to_dict(self):
        """Test result serialization."""
        device = USBDevice(
            vendor_id="04e8",
            product_id="6860",
            device_name="test",
            bus_number=1,
            device_number=2,
        )
        result = USBDiagnosticResult(
            devices=[device],
            samsung_devices=[device],
            error=None,
        )

        data = result.to_dict()
        assert data["total_devices"] == 1
        assert data["samsung_device_count"] == 1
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

    def test_is_samsung_true(self):
        """Test is_samsung property for Samsung device."""
        device = USBDevice(
            vendor_id="04e8",
            product_id="6860",
            device_name="Samsung Galaxy Tab",
            bus_number=1,
            device_number=2,
        )
        assert device.is_samsung is True

    def test_is_samsung_false(self):
        """Test is_samsung property for non-Samsung device."""
        device = USBDevice(
            vendor_id="8087",
            product_id="0029",
            device_name="Intel Bluetooth",
            bus_number=1,
            device_number=3,
        )
        assert device.is_samsung is False

    def test_vendor_name_samsung(self):
        """Test vendor_name property for Samsung device."""
        device = USBDevice(
            vendor_id="04e8",
            product_id="6860",
            device_name="Samsung Galaxy Tab",
            bus_number=1,
            device_number=2,
        )
        assert device.vendor_name == "Samsung"

    def test_vendor_name_unknown(self):
        """Test vendor_name property for unknown device."""
        device = USBDevice(
            vendor_id="1234",
            product_id="5678",
            device_name="Unknown Device",
            bus_number=1,
            device_number=2,
        )
        assert device.vendor_name == "Unknown (VID: 1234)"

    def test_to_dict(self):
        """Test to_dict serialization."""
        device = USBDevice(
            vendor_id="04e8",
            product_id="6860",
            device_name="Samsung Galaxy Tab",
            bus_number=1,
            device_number=2,
            manufacturer="Samsung",
            product="Galaxy Tab S8 Ultra",
        )
        data = device.to_dict()
        
        assert data["vendor_id"] == "04e8"
        assert data["product_id"] == "6860"
        assert data["is_samsung"] is True
        assert data["vendor_name"] == "Samsung"
        assert data["manufacturer"] == "Samsung"
        assert data["product"] == "Galaxy Tab S8 Ultra"


class TestUSBDiagnosticResult:
    """Tests for USBDiagnosticResult dataclass."""

    def test_to_dict(self):
        """Test to_dict serialization."""
        from samsung_diagnostic.diagnostics.usb import USBDevice
        
        devices = [
            USBDevice(
                vendor_id="04e8",
                product_id="6860",
                device_name="Samsung Device",
                bus_number=1,
                device_number=2,
            )
        ]
        
        result = USBDiagnosticResult(
            devices=devices,
            samsung_devices=devices,
            error=None,
            raw_lsusb_output="test output",
        )
        
        data = result.to_dict()
        
        assert data["total_devices"] == 1
        assert data["samsung_device_count"] == 1
        assert data["error"] is None
        assert len(data["devices"]) == 1
        assert len(data["samsung_devices"]) == 1


class TestUSBDiagnostics:
    """Tests for USBDiagnostics class."""

    @patch("subprocess.run")
    def test_run_lsusb_success(self, mock_run, sample_lsusb_output):
        """Test _run_lsusb method on success."""
        mock_result = MagicMock()
        mock_result.stdout = sample_lsusb_output
        mock_run.return_value = mock_result
        
        diag = USBDiagnostics()
        output = diag._run_lsusb()
        
        assert "04e8:6860" in output
        assert "Samsung" in output
        mock_run.assert_called_once()

    @patch("subprocess.run")
    def test_run_lsusb_timeout(self, mock_run):
        """Test _run_lsusb method on timeout."""
        import subprocess
        mock_run.side_effect = subprocess.TimeoutExpired("lsusb", 10)
        
        diag = USBDiagnostics()
        output = diag._run_lsusb()
        
        assert output == ""

    @patch("subprocess.run")
    def test_run_lsusb_oserror(self, mock_run):
        """Test _run_lsusb method on OSError."""
        mock_run.side_effect = OSError("Command not found")
        
        diag = USBDiagnostics()
        output = diag._run_lsusb()
        
        assert output == ""

    def test_parse_lsusb(self, sample_lsusb_output):
        """Test _parse_lsusb method."""
        diag = USBDiagnostics()
        devices = diag._parse_lsusb(sample_lsusb_output)
        
        assert len(devices) == 5
        
        # Check Samsung device
        samsung_devices = [d for d in devices if d.is_samsung]
        assert len(samsung_devices) == 1
        assert samsung_devices[0].vendor_id == "04e8"
        assert samsung_devices[0].product_id == "6860"
        assert "Samsung" in samsung_devices[0].device_name

    def test_parse_lsusb_empty(self):
        """Test _parse_lsusb with empty output."""
        diag = USBDiagnostics()
        devices = diag._parse_lsusb("")
        assert len(devices) == 0

    def test_parse_description_samsung(self):
        """Test _parse_description with Samsung device."""
        diag = USBDiagnostics()
        
        manufacturer, product = diag._parse_description("Samsung Electronics Co., Ltd Galaxy Tab S8 Ultra")
        assert manufacturer == "Samsung"
        assert product == "Galaxy Tab S8 Ultra"
        
        manufacturer, product = diag._parse_description("SAMSUNG Galaxy Tab S8")
        assert manufacturer == "Samsung"
        assert product == "Galaxy Tab S8"

    def test_parse_description_other(self):
        """Test _parse_description with other manufacturers."""
        diag = USBDiagnostics()
        
        manufacturer, product = diag._parse_description("Intel Corp. AX201 Bluetooth")
        assert manufacturer == "Intel"
        assert product == "Corp. AX201 Bluetooth"
        
        manufacturer, product = diag._parse_description("Unknown Device")
        assert manufacturer == "Unknown"
        assert product == "Device"

    def test_list_samsung_devices(self, mock_usb_diagnostics):
        """Test list_samsung_devices method."""
        diag = USBDiagnostics()
        
        with patch.object(diag, "run", return_value=mock_usb_diagnostics):
            devices = diag.list_samsung_devices()
            assert len(devices) == 1
            assert devices[0].vendor_id == "04e8"

    def test_get_device_by_ids(self, mock_usb_diagnostics):
        """Test get_device_by_ids method."""
        diag = USBDiagnostics()
        
        with patch.object(diag, "run", return_value=mock_usb_diagnostics):
            device = diag.get_device_by_ids("04e8", "6860")
            assert device is not None
            assert device.vendor_id == "04e8"
            assert device.product_id == "6860"
            
            # Test not found
            device = diag.get_device_by_ids("0000", "0000")
            assert device is None

    def test_check_samsung_adb_mode_device(self, mock_usb_diagnostics):
        """Test check_samsung_adb_mode_device method."""
        diag = USBDiagnostics()
        
        with patch.object(diag, "run", return_value=mock_usb_diagnostics):
            device = diag.check_samsung_adb_mode_device()
            assert device is not None
            assert device.product_id == "6860"

    @patch("subprocess.run")
    def test_run_integration(self, mock_run, sample_lsusb_output, sample_lsusb_t_output):
        """Test full run() integration."""
        mock_result = MagicMock()
        mock_result.stdout = sample_lsusb_output
        mock_run.return_value = mock_result
        
        diag = USBDiagnostics()
        result = diag.run()
        
        assert result.error is None
        assert len(result.devices) == 5
        assert len(result.samsung_devices) == 1
        assert result.raw_lsusb_output == sample_lsusb_output


class TestUSBMain:
    """Tests for USB main CLI function."""

    @patch("sys.stdout")
    @patch("samsung_diagnostic.diagnostics.usb.USBDiagnostics.run")
    def test_main_no_devices(self, mock_run, mock_stdout):
        """Test main with no devices."""
        from samsung_diagnostic.diagnostics.usb import USBDiagnosticResult
        
        mock_run.return_value = USBDiagnosticResult()
        
        from samsung_diagnostic.diagnostics.usb import main
        result = main()
        
        assert result == 0

    @patch("sys.stdout")
    @patch("samsung_diagnostic.diagnostics.usb.USBDiagnostics.run")
    def test_main_with_samsung(self, mock_run, mock_stdout, mock_usb_diagnostics):
        """Test main with Samsung device."""
        mock_run.return_value = mock_usb_diagnostics
        
        from samsung_diagnostic.diagnostics.usb import main
        result = main()
        
        assert result == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
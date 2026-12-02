"""Unit tests for ADB diagnostics module."""

import pytest
from unittest.mock import patch, MagicMock

from samsung_diagnostic.diagnostics.adb import (
    ABDDiagnostics,
    ADBDevice,
    ADBAuthorizationState,
    ADBDiagnosticResult,
)


class TestADBDevice:
    """Tests for ADBDevice dataclass."""

    def test_is_samsung_true_model(self):
        """Test is_samsung property with Samsung model."""
        device = ADBDevice(
            serial="R58N45Y8P1N1",
            model="SM-X900",
            product="r1q_tablet",
        )
        assert device.is_samsung is True

    def test_is_samsung_true_product(self):
        """Test is_samsung property with Samsung product."""
        device = ADBDevice(
            serial="R58N45Y8P1N1",
            model="Unknown",
            product="samsung_tablet",
        )
        assert device.is_samsung is True

    def test_is_samsung_false(self):
        """Test is_samsung property for non-Samsung."""
        device = ADBDevice(
            serial="R58N45Y8P1N1",
            model="Pixel 7",
            product="pixel",
        )
        assert device.is_samsung is False

    def test_is_tab_true(self):
        """Test is_tab property for Samsung Tab."""
        device = ADBDevice(
            serial="R58N45Y8P1N1",
            model="SM-X900",
        )
        assert device.is_tab is True

        device = ADBDevice(
            serial="R58N45Y8P1N1",
            model="SM-T970",
        )
        assert device.is_tab is True

    def test_is_tab_false(self):
        """Test is_tab property for non-Tab."""
        device = ADBDevice(
            serial="R58N45Y8P1N1",
            model="SM-S918B",
        )
        assert device.is_tab is False

    def test_to_dict(self):
        """Test to_dict serialization."""
        device = ADBDevice(
            serial="R58N45Y8P1N1",
            model="SM-X900",
            product="r1q_tablet",
            device="r1q_tablet",
            authorized=True,
        )
        data = device.to_dict()
        
        assert data["serial"] == "R58N45Y8P1N1"
        assert data["model"] == "SM-X900"
        assert data["is_samsung"] is True
        assert data["is_tab"] is True
        assert data["authorized"] is True
        assert data["authorization_state"] == "authorized"


class TestADBDiagnosticResult:
    """Tests for ADBDiagnosticResult dataclass."""

    def test_to_dict(self):
        """Test to_dict serialization."""
        from samsung_diagnostic.diagnostics.adb import ADBDevice
        
        devices = [
            ADBDevice(
                serial="R58N45Y8P1N1",
                model="SM-X900",
                authorized=True,
            ),
            ADBDevice(
                serial="R58N45Y8P1N2",
                model="SM-X900",
                authorized=False,
            ),
        ]
        
        result = ADBDiagnosticResult(
            devices=devices,
            adb_installed=True,
            adb_version="34.0.4",
            adb_path="/usr/bin/adb",
            authorization_state="partial_unauthorized",
        )
        
        data = result.to_dict()
        
        assert data["adb_installed"] is True
        assert data["adb_version"] == "34.0.4"
        assert data["total_devices"] == 2
        assert data["authorized_devices"] == 1
        assert data["samsung_devices"] == 2
        assert data["authorization_state"] == "partial_unauthorized"


class TestABDDiagnostics:
    """Tests for ABDDiagnostics class."""

    @patch("shutil.which")
    @patch("subprocess.run")
    def test_check_adb_installed_found(self, mock_run, mock_which):
        """Test check_adb_installed when ADB is found."""
        mock_which.return_value = "/usr/bin/adb"
        mock_result = MagicMock()
        mock_result.stdout = "Android Debug Bridge version 1.0.41"
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        diag = ABDDiagnostics()
        installed, version, path = diag.check_adb_installed()
        
        assert installed is True
        assert version == "1.0.41"
        assert path == "/usr/bin/adb"

    @patch("shutil.which")
    def test_check_adb_installed_not_found(self, mock_which):
        """Test check_adb_installed when ADB is not found."""
        mock_which.return_value = None
        
        diag = ABDDiagnostics()
        installed, version, path = diag.check_adb_installed()
        
        assert installed is False
        assert version is None
        assert path is None

    @patch("shutil.which")
    @patch("subprocess.run")
    def test_check_adb_installed_timeout(self, mock_run, mock_which):
        """Test check_adb_installed on timeout."""
        import subprocess
        mock_which.return_value = "/usr/bin/adb"
        mock_run.side_effect = subprocess.TimeoutExpired("adb", 10)
        
        diag = ABDDiagnostics()
        installed, version, path = diag.check_adb_installed()
        
        assert installed is True
        assert version is None
        assert path == "/usr/bin/adb"

    def test_parse_adb_version(self):
        """Test _parse_adb_version method."""
        diag = ABDDiagnostics()
        
        version = diag._parse_adb_version("Android Debug Bridge version 1.0.41")
        assert version == "1.0.41"
        
        version = diag._parse_adb_version("Android Debug Bridge version 34.0.4-10262798")
        assert version == "34.0.4-10262798"
        
        version = diag._parse_adb_version("Some other output")
        assert version is None

    @patch("subprocess.run")
    def test_run_adb_devices_success(self, mock_run, sample_adb_devices_output):
        """Test _run_adb_devices method."""
        mock_result = MagicMock()
        mock_result.stdout = sample_adb_devices_output
        mock_run.return_value = mock_result
        
        diag = ABDDiagnostics()
        output = diag._run_adb_devices()
        
        assert "R58N45Y8P1N1" in output
        assert "device" in output

    @patch("subprocess.run")
    def test_run_adb_devices_timeout(self, mock_run):
        """Test _run_adb_devices on timeout."""
        import subprocess
        mock_run.side_effect = subprocess.TimeoutExpired("adb", 10)
        
        diag = ABDDiagnostics()
        output = diag._run_adb_devices()
        
        assert output == ""

    def test_parse_adb_devices(self, sample_adb_devices_output):
        """Test _parse_adb_devices method."""
        diag = ABDDiagnostics()
        devices = diag._parse_adb_devices(sample_adb_devices_output)
        
        assert len(devices) == 2
        
        # First device - authorized
        assert devices[0].serial == "R58N45Y8P1N1"
        assert devices[0].model == "SM-X900"
        assert devices[0].authorized is True
        
        # Second device - unauthorized
        assert devices[1].serial == "R58N45Y8P1N2"
        assert devices[1].authorized is False

    def test_parse_adb_devices_empty(self):
        """Test _parse_adb_devices with empty output."""
        diag = ABDDiagnostics()
        devices = diag._parse_adb_devices("")
        assert len(devices) == 0

    def test_parse_adb_devices_header_only(self):
        """Test _parse_adb_devices with header only."""
        diag = ABDDiagnostics()
        devices = diag._parse_adb_devices("List of devices attached\n")
        assert len(devices) == 0

    @patch("samsung_diagnostic.diagnostics.adb.ABDDiagnostics.check_adb_installed")
    @patch("samsung_diagnostic.diagnostics.adb.ABDDiagnostics._run_adb_devices")
    def test_run_not_installed(self, mock_run_devices, mock_check_installed):
        """Test run() when ADB not installed."""
        mock_check_installed.return_value = (False, None, None)
        
        diag = ABDDiagnostics()
        result = diag.run()
        
        assert result.adb_installed is False
        assert result.error is not None
        assert "ADB not found" in result.error
        assert result.authorization_state == "unavailable"

    @patch("samsung_diagnostic.diagnostics.adb.ABDDiagnostics.check_adb_installed")
    @patch("samsung_diagnostic.diagnostics.adb.ABDDiagnostics._run_adb_devices")
    def test_run_with_devices(self, mock_run_devices, mock_check_installed, sample_adb_devices_output):
        """Test run() with devices."""
        mock_check_installed.return_value = (True, "34.0.4", "/usr/bin/adb")
        mock_run_devices.return_value = sample_adb_devices_output
        
        diag = ABDDiagnostics()
        result = diag.run()
        
        assert result.adb_installed is True
        assert result.adb_version == "34.0.4"
        assert len(result.devices) == 2
        assert result.authorization_state == "partial_unauthorized"

    @patch("samsung_diagnostic.diagnostics.adb.ABDDiagnostics.check_adb_installed")
    @patch("samsung_diagnostic.diagnostics.adb.ABDDiagnostics._run_adb_devices")
    def test_run_no_devices(self, mock_run_devices, mock_check_installed):
        """Test run() with no devices."""
        mock_check_installed.return_value = (True, "34.0.4", "/usr/bin/adb")
        mock_run_devices.return_value = "List of devices attached\n"
        
        diag = ABDDiagnostics()
        result = diag.run()
        
        assert result.adb_installed is True
        assert len(result.devices) == 0
        assert result.authorization_state == "no_devices"

    def test_list_devices(self, sample_adb_devices_output):
        """Test list_devices method."""
        diag = ABDDiagnostics()
        
        with patch.object(diag, "run") as mock_run:
            from samsung_diagnostic.diagnostics.adb import ADBDiagnosticResult, ADBDevice
            
            mock_run.return_value = ADBDiagnosticResult(
                devices=[
                    ADBDevice(serial="R58N45Y8P1N1", model="SM-X900", authorized=True),
                ],
                adb_installed=True,
            )
            devices = diag.list_devices()
            assert len(devices) == 1

    def test_get_device_by_serial(self):
        """Test get_device_by_serial method."""
        diag = ABDDiagnostics()
        
        with patch.object(diag, "run") as mock_run:
            from samsung_diagnostic.diagnostics.adb import ADBDiagnosticResult, ADBDevice
            
            mock_run.return_value = ADBDiagnosticResult(
                devices=[
                    ADBDevice(serial="R58N45Y8P1N1", model="SM-X900"),
                    ADBDevice(serial="R58N45Y8P1N2", model="SM-X900"),
                ],
                adb_installed=True,
            )
            device = diag.get_device_by_serial("R58N45Y8P1N1")
            assert device is not None
            assert device.serial == "R58N45Y8P1N1"
            
            device = diag.get_device_by_serial("NONEXISTENT")
            assert device is None

    def test_get_samsung_devices(self):
        """Test get_samsung_devices method."""
        diag = ABDDiagnostics()
        
        with patch.object(diag, "run") as mock_run:
            from samsung_diagnostic.diagnostics.adb import ADBDiagnosticResult, ADBDevice
            
            mock_run.return_value = ADBDiagnosticResult(
                devices=[
                    ADBDevice(serial="R58N45Y8P1N1", model="SM-X900"),
                    ADBDevice(serial="R58N45Y8P1N2", model="Pixel 7"),
                ],
                adb_installed=True,
            )
            devices = diag.get_samsung_devices()
            assert len(devices) == 1
            assert devices[0].model == "SM-X900"

    def test_check_samsung_tab(self):
        """Test check_samsung_tab method."""
        diag = ABDDiagnostics()
        
        with patch.object(diag, "run") as mock_run:
            from samsung_diagnostic.diagnostics.adb import ADBDiagnosticResult, ADBDevice
            
            mock_run.return_value = ADBDiagnosticResult(
                devices=[
                    ADBDevice(serial="R58N45Y8P1N1", model="SM-X900"),
                    ADBDevice(serial="R58N45Y8P1N2", model="SM-S918B"),
                ],
                adb_installed=True,
            )
            device = diag.check_samsung_tab()
            assert device is not None
            assert device.model == "SM-X900"

    def test_is_adb_available(self):
        """Test is_adb_available method."""
        diag = ABDDiagnostics()
        
        with patch.object(diag, "check_adb_installed") as mock_check:
            mock_check.return_value = (True, "34.0.4", "/usr/bin/adb")
            assert diag.is_adb_available() is True
            
            mock_check.return_value = (False, None, None)
            assert diag.is_adb_available() is False


class TestADBMain:
    """Tests for ADB main CLI function."""

    @patch("samsung_diagnostic.diagnostics.adb.ABDDiagnostics.run")
    def test_main_not_installed(self, mock_run):
        """Test main when ADB not installed."""
        from samsung_diagnostic.diagnostics.adb import ADBDiagnosticResult
        
        mock_run.return_value = ADBDiagnosticResult(
            adb_installed=False,
            error="ADB not found",
        )
        
        from samsung_diagnostic.diagnostics.adb import main
        result = main()
        
        assert result == 1

    @patch("samsung_diagnostic.diagnostics.adb.ABDDiagnostics.run")
    def test_main_with_devices(self, mock_run):
        """Test main with devices."""
        from samsung_diagnostic.diagnostics.adb import ADBDiagnosticResult, ADBDevice
        
        mock_run.return_value = ADBDiagnosticResult(
            adb_installed=True,
            adb_version="34.0.4",
            adb_path="/usr/bin/adb",
            devices=[ADBDevice(serial="R58N45Y8P1N1", model="SM-X900", authorized=True)],
            authorization_state="all_authorized",
        )
        
        from samsung_diagnostic.diagnostics.adb import main
        result = main()
        
        assert result == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
"""Unit tests for ADB diagnostics module."""

import pytest
from unittest.mock import patch, MagicMock

from samsung_diagnostic.diagnostics.adb import (
    ABDDiagnostics,
    ADBDevice,
    ABDDiagnosticResult,
)


class TestADBDevice:
    """Tests for ADBDevice dataclass."""

    def test_to_dict(self):
        """Test device serialization."""
        device = ADBDevice(
            serial="R58N35Z1R5KJ",
            state="device",
            model="GalaxyTabS8",
            is_authorized=True,
        )
        
        data = device.to_dict()
        assert data["serial"] == "R58N35Z1R5KJ"
        assert data["state"] == "device"

    def test_device_dataclass_creation(self):
        """Test ADBDevice dataclass creation."""
        device = ADBDevice(
            serial="R58N35Z1R5KJ",
            state="device",
            model="GalaxyTabS8",
            is_authorized=True,
        )
        
        assert device.serial == "R58N35Z1R5KJ"
        assert device.state == "device"
        assert device.is_authorized is True
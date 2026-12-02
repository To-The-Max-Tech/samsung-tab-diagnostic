"""Unit tests for network diagnostics module."""

import pytest
from unittest.mock import patch, MagicMock

from samsung_diagnostic.diagnostics.network import (
    NetworkDiagnostics,
    NetworkDiagnosticResult,
    DNSResult,
    HTTPSResult,
)


class TestDNSResult:
    """Tests for DNSResult dataclass."""

    def test_success_result(self):
        """Test successful DNS resolution result."""
        result = DNSResult(
            hostname="google.com",
            success=True,
            resolved_ip="8.8.8.8",
            duration_ms=10.5,
        )
        
        data = result.to_dict()
        assert data["success"] is True
        assert data["resolved_ip"] == "8.8.8.8"

    def test_failure_result(self):
        """Test failed DNS resolution result."""
        result = DNSResult(
            hostname="nonexistent.invalid",
            success=False,
            error="Name or service not known",
        )
        
        data = result.to_dict()
        assert data["success"] is False
        assert "error" in data


class TestHTTPSResult:
    """Tests for HTTPSResult dataclass."""

    def test_success_result(self):
        """Test successful HTTPS request result."""
        result = HTTPSResult(
            url="https://google.com",
            success=True,
            status_code=200,
            response_time_ms=150.0,
        )
        
        data = result.to_dict()
        assert data["success"] is True
        assert data["status_code"] == 200


class TestNetworkDiagnosticResult:
    """Tests for NetworkDiagnosticResult."""

    def test_empty_result(self):
        """Test empty diagnostic result."""
        result = NetworkDiagnosticResult()
        
        assert result.all_dns_passed is False
        assert result.all_https_passed is False

    def test_all_passed(self):
        """Test when all tests pass."""
        result = NetworkDiagnosticResult(
            dns_tests=[
                DNSResult(hostname="google.com", success=True),
            ],
            https_tests=[
                HTTPSResult(url="https://google.com", success=True),
            ],
        )
        
        assert result.is_connected is True


class TestNetworkDiagnostics:
    """Tests for NetworkDiagnostics class."""

    def test_init(self):
        """Test initialization."""
        diagnostics = NetworkDiagnostics()
        assert diagnostics.timeout == 10

    def test_init_custom_timeout(self):
        """Test initialization with custom timeout."""
        diagnostics = NetworkDiagnostics(timeout=5)
        assert diagnostics.timeout == 5

    @patch("samsung_diagnostic.diagnostics.network.subprocess.run")
    def test_run_no_internet(self, mock_run):
        """Test when no internet is available."""
        mock_run.side_effect = Exception("Network unreachable")

        diagnostics = NetworkDiagnostics()
        result = diagnostics.run()

        # Still runs but may have errors
        assert isinstance(result, NetworkDiagnosticResult)

    def test_test_dns_unreachable(self):
        """Test DNS when unreachable."""
        from unittest.mock import patch
        
        diagnostics = NetworkDiagnostics()
        
        with patch("socket.gethostbyname", side_effect=ConnectionRefusedError()):
            result = diagnostics.test_dns("google.com")
            assert result.success is False

    def test_test_https_error(self):
        """Test HTTPS with error."""
        from unittest.mock import patch
        
        diagnostics = NetworkDiagnostics()
        
        with patch("urllib.request.urlopen", side_effect=ConnectionError()):
            result = diagnostics.test_https("https://google.com")
            assert result.success is False

    def test_check_google_connectivity(self):
        """Test Google connectivity check."""
        diagnostics = NetworkDiagnostics()
        # Will return False in isolated test environment
        result = diagnostics.check_google_connectivity()
        assert isinstance(result, bool)
"""Unit tests for Network diagnostics module."""

import pytest
from unittest.mock import patch, MagicMock

from samsung_diagnostic.diagnostics.network import (
    NetworkDiagnostics,
    NetworkTestResult,
    NetworkTestType,
    NetworkDiagnosticResult,
)


class TestNetworkTestResult:
    """Tests for NetworkTestResult dataclass."""

    def test_to_dict(self):
        """Test to_dict serialization."""
        result = NetworkTestResult(
            test_name="Test DNS",
            test_type=NetworkTestType.DNS,
            success=True,
            response_time_ms=15.5,
            status_code=200,
            host="google.com",
        )
        data = result.to_dict()
        
        assert data["test_name"] == "Test DNS"
        assert data["test_type"] == "dns"
        assert data["success"] is True
        assert data["response_time_ms"] == 15.5
        assert data["status_code"] == 200
        assert data["host"] == "google.com"


class TestNetworkDiagnosticResult:
    """Tests for NetworkDiagnosticResult dataclass."""

    def test_to_dict(self):
        """Test to_dict serialization."""
        from samsung_diagnostic.diagnostics.network import NetworkTestResult, NetworkTestType
        
        tests = [
            NetworkTestResult(
                test_name="Test DNS",
                test_type=NetworkTestType.DNS,
                success=True,
                response_time_ms=15.5,
                host="google.com",
            ),
            NetworkTestResult(
                test_name="Test HTTPS",
                test_type=NetworkTestType.HTTPS,
                success=False,
                error_message="Connection refused",
            ),
        ]
        
        result = NetworkDiagnosticResult(
            tests=tests,
            internet_accessible=True,
            dns_resolving=True,
            https_accessible=False,
            default_gateway="192.168.1.1",
            dns_servers=["192.168.1.1", "8.8.8.8"],
        )
        
        data = result.to_dict()
        
        assert data["internet_accessible"] is True
        assert data["dns_resolving"] is True
        assert data["https_accessible"] is False
        assert data["default_gateway"] == "192.168.1.1"
        assert data["dns_servers"] == ["192.168.1.1", "8.8.8.8"]
        assert data["all_tests_passed"] is False
        assert len(data["tests"]) == 2


class TestNetworkDiagnostics:
    """Tests for NetworkDiagnostics class."""

    @patch("socket.gethostbyname")
    def test_test_dns_resolution_success(self, mock_gethostbyname):
        """Test test_dns_resolution on success."""
        mock_gethostbyname.return_value = "142.250.190.46"
        
        diag = NetworkDiagnostics()
        result = diag.test_dns_resolution("google.com")
        
        assert result.success is True
        assert result.test_name == "DNS Resolution"
        assert result.test_type == NetworkTestType.DNS
        assert result.host == "google.com"
        assert result.response_time_ms is not None
        assert result.response_time_ms > 0

    @patch("socket.gethostbyname")
    def test_test_dns_resolution_failure(self, mock_gethostbyname):
        """Test test_dns_resolution on failure."""
        import socket
        mock_gethostbyname.side_effect = socket.gaierror("Name or service not known")
        
        diag = NetworkDiagnostics()
        result = diag.test_dns_resolution("invalid.hostname.test")
        
        assert result.success is False
        assert result.error_message is not None
        assert "DNS resolution failed" in result.error_message

    @patch("urllib.request.urlopen")
    def test_test_https_connectivity_success(self, mock_urlopen):
        """Test test_https_connectivity on success."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_urlopen.return_value.__enter__.return_value = mock_response
        
        diag = NetworkDiagnostics()
        result = diag.test_https_connectivity("https://www.google.com")
        
        assert result.success is True
        assert result.test_name == "HTTPS Connectivity"
        assert result.test_type == NetworkTestType.HTTPS
        assert result.status_code == 200
        assert result.response_time_ms is not None

    @patch("urllib.request.urlopen")
    def test_test_https_connectivity_http_error(self, mock_urlopen):
        """Test test_https_connectivity on HTTP error."""
        import urllib.error
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="https://www.google.com",
            code=404,
            msg="Not Found",
            hdrs={},
            fp=None,
        )
        
        diag = NetworkDiagnostics()
        result = diag.test_https_connectivity("https://www.google.com")
        
        assert result.success is False
        assert result.status_code == 404
        assert result.error_message is not None
        assert "HTTP error" in result.error_message

    @patch("urllib.request.urlopen")
    def test_test_https_connectivity_url_error(self, mock_urlopen):
        """Test test_https_connectivity on URL error."""
        import urllib.error
        mock_urlopen.side_effect = urllib.error.URLError("Connection refused")
        
        diag = NetworkDiagnostics()
        result = diag.test_https_connectivity("https://www.google.com")
        
        assert result.success is False
        assert result.error_message is not None
        assert "URL error" in result.error_message

    @patch("subprocess.run")
    def test_get_default_gateway(self, mock_run):
        """Test _get_default_gateway method."""
        mock_result = MagicMock()
        mock_result.stdout = "8.8.8.8 via 192.168.1.1 dev eth0 proto static src 192.168.1.100"
        mock_run.return_value = mock_result
        
        diag = NetworkDiagnostics()
        gateway = diag._get_default_gateway()
        
        assert gateway == "192.168.1.1"

    @patch("subprocess.run")
    def test_get_default_gateway_failure(self, mock_run):
        """Test _get_default_gateway on failure."""
        mock_run.side_effect = Exception("Command failed")
        
        diag = NetworkDiagnostics()
        gateway = diag._get_default_gateway()
        
        assert gateway is None

    @patch("builtins.open")
    def test_get_dns_servers(self, mock_open):
        """Test _get_dns_servers method."""
        mock_file = MagicMock()
        mock_file.__iter__.return_value = iter([
            "# Comment line\n",
            "nameserver 192.168.1.1\n",
            "nameserver 8.8.8.8\n",
            "search example.com\n",
        ])
        mock_open.return_value.__enter__.return_value = mock_file
        
        diag = NetworkDiagnostics()
        servers = diag._get_dns_servers()
        
        assert servers == ["192.168.1.1", "8.8.8.8"]

    @patch("builtins.open")
    def test_get_dns_servers_file_not_found(self, mock_open):
        """Test _get_dns_servers when file not found."""
        mock_open.side_effect = OSError("File not found")
        
        diag = NetworkDiagnostics()
        servers = diag._get_dns_servers()
        
        assert servers == []

    @patch("socket.gethostbyname")
    @patch("urllib.request.urlopen")
    @patch("subprocess.run")
    @patch("builtins.open")
    def test_run_full_integration(
        self, mock_open, mock_run, mock_urlopen, mock_gethostbyname
    ):
        """Test full run() integration."""
        # Setup mocks
        mock_gethostbyname.return_value = "142.250.190.46"
        
        mock_response = MagicMock()
        mock_response.status = 200
        mock_urlopen.return_value.__enter__.return_value = mock_response
        
        mock_run.return_value = MagicMock(
            stdout="8.8.8.8 via 192.168.1.1 dev eth0"
        )
        
        mock_file = MagicMock()
        mock_file.__iter__.return_value = iter([
            "nameserver 192.168.1.1\n",
            "nameserver 8.8.8.8\n",
        ])
        mock_open.return_value.__enter__.return_value = mock_file
        
        # Run diagnostics
        diag = NetworkDiagnostics()
        result = diag.run()
        
        # Verify results
        assert result.error is None
        assert result.dns_resolving is True
        assert result.https_accessible is True
        assert result.internet_accessible is True
        assert result.default_gateway == "192.168.1.1"
        assert result.dns_servers == ["192.168.1.1", "8.8.8.8"]
        assert len(result.tests) >= 2

    @patch("subprocess.run")
    def test_ping_host_success(self, mock_run):
        """Test ping_host method on success."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "64 bytes from 192.168.1.1: icmp_seq=1 ttl=64 time=0.5 ms"
        mock_run.return_value = mock_result
        
        diag = NetworkDiagnostics()
        result = diag.ping_host("192.168.1.1")
        
        assert result.success is True
        assert result.test_name == "Ping 192.168.1.1"
        assert result.response_time_ms is not None

    @patch("subprocess.run")
    def test_ping_host_failure(self, mock_run):
        """Test ping_host method on failure."""
        import subprocess
        mock_run.side_effect = subprocess.TimeoutExpired("ping", 10)
        
        diag = NetworkDiagnostics()
        result = diag.ping_host("192.168.1.1")
        
        assert result.success is False
        assert "timed out" in result.error_message.lower()


class TestNetworkMain:
    """Tests for Network main CLI function."""

    @patch("samsung_diagnostic.diagnostics.network.NetworkDiagnostics.run")
    def test_main_no_internet(self, mock_run):
        """Test main when internet not accessible."""
        from samsung_diagnostic.diagnostics.network import NetworkDiagnosticResult, NetworkTestResult, NetworkTestType
        
        mock_run.return_value = NetworkDiagnosticResult(
            internet_accessible=False,
            dns_resolving=True,
            https_accessible=True,
            tests=[
                NetworkTestResult(
                    test_name="DNS Resolution",
                    test_type=NetworkTestType.DNS,
                    success=True,
                ),
            ],
        )
        
        from samsung_diagnostic.diagnostics.network import main
        result = main()
        
        assert result == 1

    @patch("samsung_diagnostic.diagnostics.network.NetworkDiagnostics.run")
    def test_main_with_internet(self, mock_run):
        """Test main with internet accessible."""
        from samsung_diagnostic.diagnostics.network import NetworkDiagnosticResult, NetworkTestResult, NetworkTestType
        
        mock_run.return_value = NetworkDiagnosticResult(
            internet_accessible=True,
            dns_resolving=True,
            https_accessible=True,
            tests=[],
        )
        
        from samsung_diagnostic.diagnostics.network import main
        result = main()
        
        assert result == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
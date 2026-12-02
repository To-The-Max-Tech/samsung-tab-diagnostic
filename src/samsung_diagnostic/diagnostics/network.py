"""Network diagnostics module for host connectivity checks."""

import subprocess
import socket
import time
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum
import urllib.request
import urllib.error


class NetworkTestType(Enum):
    """Types of network tests."""
    DNS = "dns"
    HTTPS = "https"
    GOOGLE_DRIVE = "google_drive"
    GOOGLE_PLAY = "google_play"
    GOOGLE_SERVICES = "google_services"
    GENERIC = "generic"


@dataclass
class NetworkTestResult:
    """Result of a single network test."""
    test_name: str
    test_type: NetworkTestType
    success: bool
    error_message: Optional[str] = None
    response_time_ms: Optional[float] = None
    status_code: Optional[int] = None
    host: Optional[str] = None
    port: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "test_name": self.test_name,
            "test_type": self.test_type.value,
            "success": self.success,
            "error_message": self.error_message,
            "response_time_ms": self.response_time_ms,
            "status_code": self.status_code,
            "host": self.host,
            "port": self.port,
        }


@dataclass
class NetworkDiagnosticResult:
    """Result of network diagnostics run."""
    tests: List[NetworkTestResult] = field(default_factory=list)
    internet_accessible: bool = False
    dns_resolving: bool = False
    https_accessible: bool = False
    default_gateway: Optional[str] = None
    dns_servers: List[str] = field(default_factory=list)
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "tests": [t.to_dict() for t in self.tests],
            "internet_accessible": self.internet_accessible,
            "dns_resolving": self.dns_resolving,
            "https_accessible": self.https_accessible,
            "default_gateway": self.default_gateway,
            "dns_servers": self.dns_servers,
            "error": self.error,
            "all_tests_passed": all(t.success for t in self.tests),
        }


class NetworkDiagnostics:
    """Network diagnostics handler for host connectivity checks."""

    # Google service endpoints to test
    GOOGLE_ENDPOINTS = [
        "https://clients3.google.com/generate_204",
        "https://www.google.com/generate_204",
    ]

    GOOGLE_DRIVE_ENDPOINT = "https://drive.google.com"
    GOOGLE_PLAY_ENDPOINT = "https://play.google.com"
    GOOGLE_PLAY_STORE_ENDPOINT = "https://play.googleapis.com"

    DEFAULT_TIMEOUT = 10  # seconds

    def __init__(self, timeout: int = 10):
        """Initialize network diagnostics.

        Args:
            timeout: Default timeout for network operations.
        """
        self.timeout = timeout

    def run(self) -> NetworkDiagnosticResult:
        """Run comprehensive network diagnostics.

        Returns:
            NetworkDiagnosticResult with all test results.
        """
        result = NetworkDiagnosticResult()

        try:
            # Get basic network info
            result.default_gateway = self._get_default_gateway()
            result.dns_servers = self._get_dns_servers()

            # Run connectivity tests
            result.tests = []

            # DNS resolution test
            dns_result = self.test_dns_resolution()
            result.tests.append(dns_result)
            result.dns_resolving = dns_result.success

            # HTTPS connectivity test
            https_result = self.test_https_connectivity()
            result.tests.append(https_result)
            result.https_accessible = https_result.success

            # Google service tests
            google_result = self.test_google_services()
            result.tests.append(google_result)
            result.internet_accessible = google_result.success

        except Exception as e:
            result.error = str(e)

        return result

    def test_dns_resolution(self, hostname: str = "google.com") -> NetworkTestResult:
        """Test DNS resolution.

        Args:
            hostname: Hostname to resolve.

        Returns:
            NetworkTestResult with test outcome.
        """
        start_time = time.time()
        try:
            socket.setdefaulttimeout(self.timeout)
            ip = socket.gethostbyname(hostname)
            elapsed_ms = (time.time() - start_time) * 1000

            return NetworkTestResult(
                test_name="DNS Resolution",
                test_type=NetworkTestType.DNS,
                success=True,
                response_time_ms=elapsed_ms,
                host=hostname,
            )
        except socket.gaierror as e:
            return NetworkTestResult(
                test_name="DNS Resolution",
                test_type=NetworkTestType.DNS,
                success=False,
                error_message=f"DNS resolution failed: {e}",
                host=hostname,
            )
        except Exception as e:
            return NetworkTestResult(
                test_name="DNS Resolution",
                test_type=NetworkTestType.DNS,
                success=False,
                error_message=str(e),
                host=hostname,
            )

    def test_https_connectivity(
        self, url: str = "https://www.google.com"
    ) -> NetworkTestResult:
        """Test HTTPS connectivity.

        Args:
            url: URL to test.

        Returns:
            NetworkTestResult with test outcome.
        """
        start_time = time.time()
        try:
            req = urllib.request.Request(url, method="HEAD")
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                elapsed_ms = (time.time() - start_time) * 1000
                status_code = response.status

                return NetworkTestResult(
                    test_name="HTTPS Connectivity",
                    test_type=NetworkTestType.HTTPS,
                    success=200 <= status_code < 400,
                    response_time_ms=elapsed_ms,
                    status_code=status_code,
                    host=url,
                )
        except urllib.error.HTTPError as e:
            elapsed_ms = (time.time() - start_time) * 1000
            return NetworkTestResult(
                test_name="HTTPS Connectivity",
                test_type=NetworkTestType.HTTPS,
                success=False,
                error_message=f"HTTP error: {e.code} {e.reason}",
                response_time_ms=elapsed_ms,
                status_code=e.code,
                host=url,
            )
        except urllib.error.URLError as e:
            return NetworkTestResult(
                test_name="HTTPS Connectivity",
                test_type=NetworkTestType.HTTPS,
                success=False,
                error_message=f"URL error: {e.reason}",
                host=url,
            )
        except Exception as e:
            return NetworkTestResult(
                test_name="HTTPS Connectivity",
                test_type=NetworkTestType.HTTPS,
                success=False,
                error_message=str(e),
                host=url,
            )

    def test_google_services(self) -> NetworkTestResult:
        """Test connectivity to Google services.

        Returns:
            NetworkTestResult with test outcome.
        """
        results = []
        for url in self.GOOGLE_ENDPOINTS:
            result = self.test_https_connectivity(url)
            results.append(result)

        # All must succeed for overall success
        all_success = all(r.success for r in results)
        error_messages = [r.error_message for r in results if r.error_message]

        return NetworkTestResult(
            test_name="Google Services",
            test_type=NetworkTestType.GOOGLE_SERVICES,
            success=all_success,
            error_message="; ".join(error_messages) if error_messages else None,
        )

    def _get_default_gateway(self) -> Optional[str]:
        """Get default gateway from routing table.

        Returns:
            Gateway IP address or None.
        """
        try:
            result = subprocess.run(
                ["ip", "route", "get", "8.8.8.8"],
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
            # Output: "8.8.8.8 via 192.168.1.1 dev wlan0 proto static src 192.168.1.100"
            output = result.stdout
            match = re.search(r"via\s+(\d+\.\d+\.\d+\.\d+)", output)
            if match:
                return match.group(1)
        except (subprocess.TimeoutExpired, OSError):
            pass
        return None

    def _get_dns_servers(self) -> List[str]:
        """Get DNS server addresses.

        Returns:
            List of DNS server IP addresses.
        """
        servers = []
        try:
            with open("/etc/resolv.conf", "r") as f:
                for line in f:
                    if line.strip().startswith("nameserver"):
                        parts = line.strip().split()
                        if len(parts) >= 2:
                            servers.append(parts[1])
        except OSError:
            pass
        return servers

    def ping_host(self, host: str, count: int = 1) -> NetworkTestResult:
        """Ping a host.

        Args:
            host: Hostname or IP to ping.
            count: Number of ping packets.

        Returns:
            NetworkTestResult with ping results.
        """
        try:
            result = subprocess.run(
                ["ping", "-c", str(count), "-W", str(self.timeout), host],
                capture_output=True,
                text=True,
                timeout=self.timeout + 5,
            )
            # Parse ping output for statistics
            output = result.stdout
            success = result.returncode == 0
            error_message = None if success else "Ping failed"

            # Try to extract time
            time_match = re.search(r"time=(\d+\.?\d*)\s*ms", output)
            response_time = float(time_match.group(1)) if time_match else None

            return NetworkTestResult(
                test_name=f"Ping {host}",
                test_type=NetworkTestType.GENERIC,
                success=success,
                error_message=error_message,
                response_time_ms=response_time,
                host=host,
            )
        except subprocess.TimeoutExpired:
            return NetworkTestResult(
                test_name=f"Ping {host}",
                test_type=NetworkTestType.GENERIC,
                success=False,
                error_message="Ping timed out",
                host=host,
            )
        except Exception as e:
            return NetworkTestResult(
                test_name=f"Ping {host}",
                test_type=NetworkTestType.GENERIC,
                success=False,
                error_message=str(e),
                host=host,
            )


import re  # Add this at the top if not already imported


def main():
    """Run network diagnostics as CLI."""
    diagnostics = NetworkDiagnostics()
    result = diagnostics.run()

    print("Samsung Galaxy Tab Diagnostic Assistant - Network Analysis")
    print("=" * 55)

    print(f"\nConnectivity Status:")
    print(f"  DNS Resolving: {'Yes' if result.dns_resolving else 'No'}")
    print(f"  HTTPS Accessible: {'Yes' if result.https_accessible else 'No'}")
    print(f"  Internet Accessible: {'Yes' if result.internet_accessible else 'No'}")

    if result.default_gateway:
        print(f"  Default Gateway: {result.default_gateway}")

    if result.dns_servers:
        print(f"  DNS Servers: {', '.join(result.dns_servers)}")

    if result.error:
        print(f"\nError: {result.error}")

    print(f"\nTest Results:")
    print("-" * 40)
    for test in result.tests:
        status = "PASS" if test.success else "FAIL"
        print(f"  [{status}] {test.test_name}")
        if test.response_time_ms:
            print(f"         Response time: {test.response_time_ms:.2f}ms")
        if test.status_code:
            print(f"         Status code: {test.status_code}")
        if test.error_message:
            print(f"         Error: {test.error_message}")

    return 0 if result.internet_accessible else 1


if __name__ == "__main__":
    exit(main())
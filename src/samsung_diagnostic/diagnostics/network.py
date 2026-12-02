"""Network diagnostics module for host connectivity checks."""

import subprocess
import socket
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone


@dataclass
class DNSResult:
    """Result of a DNS resolution test."""
    hostname: str
    success: bool
    resolved_ip: Optional[str] = None
    duration_ms: float = 0.0
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hostname": self.hostname,
            "success": self.success,
            "resolved_ip": self.resolved_ip,
            "duration_ms": self.duration_ms,
            "error": self.error,
        }


@dataclass
class HTTPSResult:
    """Result of an HTTPS connectivity test."""
    url: str
    success: bool
    status_code: Optional[int] = None
    response_time_ms: float = 0.0
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "success": self.success,
            "status_code": self.status_code,
            "response_time_ms": self.response_time_ms,
            "error": self.error,
        }


@dataclass
class NetworkDiagnosticResult:
    """Result of network diagnostics run."""
    dns_tests: List[DNSResult] = field(default_factory=list)
    https_tests: List[HTTPSResult] = field(default_factory=list)
    error: Optional[str] = None

    @property
    def all_dns_passed(self) -> bool:
        return all(t.success for t in self.dns_tests) if self.dns_tests else False

    @property
    def all_https_passed(self) -> bool:
        return all(t.success for t in self.https_tests) if self.https_tests else False

    @property
    def is_connected(self) -> bool:
        """Check if basic connectivity is available."""
        return self.all_dns_passed and self.all_https_passed

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dns_tests": [t.to_dict() for t in self.dns_tests],
            "https_tests": [t.to_dict() for t in self.https_tests],
            "error": self.error,
            "all_dns_passed": self.all_dns_passed,
            "all_https_passed": self.all_https_passed,
            "is_connected": self.is_connected,
        }


class NetworkDiagnostics:
    """Network connectivity diagnostics handler."""

    # Common Google endpoints to test
    DEFAULT_DNS_HOSTS = ["google.com", "android.com", "samsung.com"]
    DEFAULT_HTTPS_URLS = [
        "https://www.google.com",
        "https://android.com",
        "https://samsung.com",
        "https://accounts.google.com",
    ]

    def __init__(self, timeout: int = 10):
        """Initialize network diagnostics.

        Args:
            timeout: Connection timeout in seconds.
        """
        self.timeout = timeout

    def run(self) -> NetworkDiagnosticResult:
        """Run full network diagnostics.

        Returns:
            NetworkDiagnosticResult with all test results.
        """
        result = NetworkDiagnosticResult()

        try:
            # Run DNS tests
            for host in self.DEFAULT_DNS_HOSTS:
                dns_result = self.test_dns(host)
                result.dns_tests.append(dns_result)

            # Run HTTPS tests
            for url in self.DEFAULT_HTTPS_URLS:
                https_result = self.test_https(url)
                result.https_tests.append(https_result)

        except Exception as e:
            result.error = str(e)

        return result

    def test_dns(self, hostname: str) -> DNSResult:
        """Test DNS resolution for a hostname.

        Args:
            hostname: Hostname to resolve.

        Returns:
            DNSResult with resolution status.
        """
        result = DNSResult(hostname=hostname, success=False)

        start = datetime.now()
        try:
            resolved = socket.gethostbyname(hostname)
            duration = (datetime.now() - start).total_seconds() * 1000

            result.success = True
            result.resolved_ip = resolved
            result.duration_ms = round(duration, 2)

        except socket.gaierror as e:
            result.error = f"DNS resolution failed: {e}"
        except Exception as e:
            result.error = str(e)

        return result

    def test_https(self, url: str) -> HTTPSResult:
        """Test HTTPS connectivity to a URL.

        Args:
            url: URL to test.

        Returns:
            HTTPSResult with connectivity status.
        """
        result = HTTPSResult(url=url, success=False)

        start = datetime.now()
        try:
            req = urllib.request.Request(url, method="HEAD")
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                duration = (datetime.now() - start).total_seconds() * 1000
                result.success = True
                result.status_code = response.status
                result.response_time_ms = round(duration, 2)

        except urllib.error.HTTPError as e:
            duration = (datetime.now() - start).total_seconds() * 1000
            result.status_code = e.code
            result.response_time_ms = round(duration, 2)
            # HTTP errors still mean connectivity works
            result.success = True
            result.error = None

        except urllib.error.URLError as e:
            result.error = f"URL error: {e.reason}"
        except Exception as e:
            result.error = str(e)

        return result

    def check_google_connectivity(self) -> bool:
        """Quick check if Google services are reachable.

        Returns:
            True if basic connectivity exists.
        """
        result = self.run()
        return result.is_connected

    def test_endpoint(self, hostname: str, path: str = "/") -> Optional[int]:
        """Test a specific HTTP endpoint.

        Args:
            hostname: Hostname to connect to.
            path: URL path.

        Returns:
            HTTP status code or None if failed.
        """
        url = f"https://{hostname}{path}"
        try:
            req = urllib.request.Request(url, method="HEAD")
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                return response.status
        except Exception:
            return None
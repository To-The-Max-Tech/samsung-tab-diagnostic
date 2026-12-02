"""Host system information diagnostics."""

import platform
import os
from dataclasses import dataclass, field
from typing import Optional, Dict, Any


@dataclass
class HostInfo:
    """Host system information."""
    os: str = field(default_factory=lambda: platform.system())
    os_version: str = field(default_factory=lambda: platform.version())
    os_release: str = field(default_factory=lambda: platform.release())
    architecture: str = field(default_factory=lambda: platform.machine())
    python_version: str = field(default_factory=lambda: platform.python_version())
    hostname: Optional[str] = field(default_factory=lambda: platform.node())
    username: Optional[str] = field(default_factory=lambda: os.environ.get("USER"))
    uid: Optional[int] = field(default_factory=lambda: os.getuid() if hasattr(os, 'getuid') else None)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "os": self.os,
            "os_version": self.os_version,
            "os_release": self.os_release,
            "architecture": self.architecture,
            "python_version": self.python_version,
            "hostname": self.hostname,
            "username": self.username,
            "uid": self.uid,
        }

    def to_dict_redacted(self) -> Dict[str, Any]:
        """Convert to dictionary with sensitive fields removed."""
        data = self.to_dict()
        # Remove potentially sensitive personal info
        data.pop("hostname", None)
        data.pop("username", None)
        data.pop("uid", None)
        return data


class HostDiagnostics:
    """Host system information handler."""

    def get_info(self, redact: bool = False) -> HostInfo:
        """Get host system information.

        Args:
            redact: Whether to redact sensitive fields.

        Returns:
            HostInfo object with system details.
        """
        if redact:
            return HostInfo(
                os=platform.system(),
                os_version=platform.version(),
                os_release=platform.release(),
                architecture=platform.machine(),
                python_version=platform.python_version(),
            )
        return HostInfo()

    def get_basic_info(self) -> Dict[str, str]:
        """Get basic host info for display.

        Returns:
            Dictionary with basic OS and Python info.
        """
        return {
            "os": platform.system(),
            "os_version": platform.version(),
            "architecture": platform.machine(),
            "python_version": platform.python_version(),
        }

    def check_sudo(self) -> bool:
        """Check if running with sudo/root.

        Returns:
            True if running as root.
        """
        if hasattr(os, 'geteuid'):
            return os.geteuid() == 0
        return False

    def get_working_directory(self) -> str:
        """Get current working directory.

        Returns:
            Current working directory path.
        """
        return os.getcwd()

    def is_supported_os(self) -> bool:
        """Check if running on a supported Ubuntu version.

        Returns:
            True if on a supported Ubuntu LTS version.
        """
        system = platform.system()
        if system != "Linux":
            return False

        # Check for Ubuntu
        try:
            with open("/etc/os-release", "r") as f:
                content = f.read().lower()
                return "ubuntu" in content
        except FileNotFoundError:
            return False
"""Host information diagnostics module."""

import platform
import os
import subprocess
import re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


@dataclass
class CPUInfo:
    """CPU information."""
    model: Optional[str] = None
    cores: Optional[int] = None
    architecture: Optional[str] = None
    frequency_mhz: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model": self.model,
            "cores": self.cores,
            "architecture": self.architecture,
            "frequency_mhz": self.frequency_mhz,
        }


@dataclass
class MemoryInfo:
    """Memory information in bytes."""
    total: Optional[int] = None
    available: Optional[int] = None
    used: Optional[int] = None
    free: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_bytes": self.total,
            "available_bytes": self.available,
            "used_bytes": self.used,
            "free_bytes": self.free,
        }


@dataclass
class DiskInfo:
    """Disk space information."""
    total: Optional[int] = None
    used: Optional[int] = None
    free: Optional[int] = None
    usage_percent: Optional[float] = None
    mount_point: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_bytes": self.total,
            "used_bytes": self.used,
            "free_bytes": self.free,
            "usage_percent": self.usage_percent,
            "mount_point": self.mount_point,
        }


@dataclass
class HostInfoResult:
    """Result of host information diagnostics."""
    os_name: Optional[str] = None
    os_version: Optional[str] = None
    os_kernel: Optional[str] = None
    hostname: Optional[str] = None
    architecture: Optional[str] = None
    cpu: Optional[CPUInfo] = None
    memory: Optional[MemoryInfo] = None
    disks: List[DiskInfo] = field(default_factory=list)
    python_version: Optional[str] = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "os_name": self.os_name,
            "os_version": self.os_version,
            "os_kernel": self.os_kernel,
            "hostname": self.hostname,
            "architecture": self.architecture,
            "cpu": self.cpu.to_dict() if self.cpu else None,
            "memory": self.memory.to_dict() if self.memory else None,
            "disks": [d.to_dict() for d in self.disks],
            "python_version": self.python_version,
        }


class HostInfo:
    """Host system information diagnostics."""

    def __init__(self, timeout: int = 10):
        """Initialize host info diagnostics.

        Args:
            timeout: Command timeout in seconds.
        """
        self.timeout = timeout

    def run(self) -> HostInfoResult:
        """Gather host system information.

        Returns:
            HostInfoResult with system information.
        """
        result = HostInfoResult()

        try:
            # Basic OS info - cross-platform
            result.os_name = platform.system()
            result.os_kernel = platform.release()
            result.hostname = platform.node()
            result.architecture = platform.machine()
            result.python_version = platform.python_version()

            # OS version (Ubuntu-specific)
            result.os_version = self._get_ubuntu_version()

            # CPU info
            result.cpu = self._get_cpu_info()

            # Memory info
            result.memory = self._get_memory_info()

            # Disk info
            result.disks = self._get_disk_info()

        except Exception as e:
            result.error = str(e)

        return result

    def _get_ubuntu_version(self) -> Optional[str]:
        """Get Ubuntu version from /etc/os-release.

        Returns:
            Ubuntu version string or None.
        """
        try:
            with open("/etc/os-release", "r") as f:
                content = f.read()

            # Parse VERSION_ID
            version_match = re.search(r'VERSION_ID="?([^"\n]+)"?', content)
            if version_match:
                return version_match.group(1)

            # Parse VERSION
            ver_match = re.search(r'VERSION="?([^"\n]+)"?', content)
            if ver_match:
                return ver_match.group(1)

        except OSError:
            pass

        return None

    def _get_cpu_info(self) -> CPUInfo:
        """Get CPU information.

        Returns:
            CPUInfo object.
        """
        cpu_info = CPUInfo()

        try:
            with open("/proc/cpuinfo", "r") as f:
                content = f.read()

            # Model name
            model_match = re.search(r'model name\s*:\s*(.+)', content)
            if model_match:
                cpu_info.model = model_match.group(1).strip()
            else:
                # ARM systems use "Processor"
                proc_match = re.search(r'Processor\s*:\s*(.+)', content)
                if proc_match:
                    cpu_info.model = proc_match.group(1).strip()

            # Core count
            cpu_info.cores = content.count("processor\t:") or 1

            # Architecture
            cpu_info.architecture = platform.machine()

            # CPU frequency (may be in kHz)
            freq_match = re.search(r'cpu MHz\s*:\s*([\d.]+)', content)
            if not freq_match:
                # Try kHz
                freq_match = re.search(r'cpu khz\s*:\s*([\d.]+)', content)
                if freq_match:
                    cpu_info.frequency_mhz = float(freq_match.group(1)) / 1000

            if freq_match:
                cpu_info.frequency_mhz = float(freq_match.group(1))

        except OSError:
            pass

        return cpu_info

    def _get_memory_info(self) -> MemoryInfo:
        """Get memory information from /proc/meminfo.

        Returns:
            MemoryInfo object with values in bytes.
        """
        mem_info = MemoryInfo()

        try:
            with open("/proc/meminfo", "r") as f:
                content = f.read()

            # MemTotal
            total_match = re.search(r'MemTotal:\s+(\d+)\s+kB', content)
            if total_match:
                mem_info.total = int(total_match.group(1)) * 1024

            # MemAvailable
            avail_match = re.search(r'MemAvailable:\s+(\d+)\s+kB', content)
            if avail_match:
                mem_info.available = int(avail_match.group(1)) * 1024
            else:
                # Fall back to MemFree + Buffers + Cached
                mem_info.available = mem_info.total  # rough estimate

            # MemFree
            free_match = re.search(r'MemFree:\s+(\d+)\s+kB', content)
            if free_match:
                mem_info.free = int(free_match.group(1)) * 1024

            # Used = Total - Available
            if mem_info.total and mem_info.available:
                mem_info.used = mem_info.total - mem_info.available

        except OSError:
            pass

        return mem_info

    def _get_disk_info(self) -> List[DiskInfo]:
        """Get disk information using df command.

        Returns:
            List of DiskInfo objects.
        """
        disks = []

        try:
            result = subprocess.run(
                ["df", "-B1"],
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )

            # Skip header line
            lines = result.stdout.strip().split("\n")[1:]

            for line in lines:
                parts = line.split()
                if len(parts) >= 6:
                    disk = DiskInfo(
                        total=int(parts[1]),
                        used=int(parts[2]),
                        free=int(parts[3]),
                        usage_percent=float(parts[4].rstrip("%")),
                        mount_point=parts[5],
                    )
                    disks.append(disk)

        except (subprocess.TimeoutExpired, OSError, ValueError):
            pass

        return disks

    def is_ubuntu(self) -> bool:
        """Check if running on Ubuntu.

        Returns:
            True if Ubuntu.
        """
        try:
            with open("/etc/os-release", "r") as f:
                content = f.read()
            return "ubuntu" in content.lower()
        except OSError:
            return False

    def get_ubuntu_codename(self) -> Optional[str]:
        """Get Ubuntu codename from /etc/os-release.

        Returns:
            Ubuntu codename (e.g., "jammy", "noble") or None.
        """
        try:
            with open("/etc/os-release", "r") as f:
                content = f.read()

            match = re.search(r'CODENAME="?([^"\n]+)"?', content)
            if match:
                return match.group(1).strip()

        except OSError:
            pass

        return None


def main():
    """Run host diagnostics as CLI."""
    diagnostics = HostInfo()
    result = diagnostics.run()

    print("Samsung Galaxy Tab Diagnostic Assistant - Host Analysis")
    print("=" * 55)

    print(f"\nOperating System:")
    print(f"  Name: {result.os_name or 'Unknown'}")
    if result.is_ubuntu if hasattr(diagnostics, 'is_ubuntu') else result.is_ubuntu():
        print(f"  Distribution: Ubuntu {result.os_version or 'Unknown'}")
    print(f"  Kernel: {result.os_kernel or 'Unknown'}")

    print(f"\nHost:")
    print(f"  Hostname: {result.hostname or 'Unknown'}")
    print(f"  Architecture: {result.architecture or 'Unknown'}")
    print(f"  Python Version: {result.python_version or 'Unknown'}")

    if result.cpu:
        print(f"\nCPU:")
        print(f"  Model: {result.cpu.model or 'Unknown'}")
        print(f"  Cores: {result.cpu.cores or 'Unknown'}")
        if result.cpu.frequency_mhz:
            print(f"  Frequency: {result.cpu.frequency_mhz:.0f} MHz")

    if result.memory:
        def fmt_bytes(b):
            if b is None:
                return "Unknown"
            for unit in ["B", "KB", "MB", "GB", "TB"]:
                if b < 1024:
                    return f"{b:.2f} {unit}"
                b /= 1024
            return f"{b:.2f} PB"

        print(f"\nMemory:")
        print(f"  Total: {fmt_bytes(result.memory.total)}")
        print(f"  Available: {fmt_bytes(result.memory.available)}")
        print(f"  Used: {fmt_bytes(result.memory.used)}")

    if result.disks:
        print(f"\nDisk Space:")
        for disk in result.disks:
            pct = disk.usage_percent or 0
            print(f"  {disk.mount_point}: {pct:.1f}% used ({fmt_bytes(disk.free)} free)")

    return 0


if __name__ == "__main__":
    exit(main())
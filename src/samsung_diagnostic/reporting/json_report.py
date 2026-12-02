"""JSON report generation module."""

import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from dataclasses import asdict

from samsung_diagnostic.diagnostics.usb import USBDiagnostics, USBDiagnosticResult
from samsung_diagnostic.diagnostics.adb import ABDDiagnostics, ADBDiagnosticResult
from samsung_diagnostic.diagnostics.network import NetworkDiagnostics, NetworkDiagnosticResult
from samsung_diagnostic.diagnostics.host import HostInfo, HostInfoResult


class JSONReport:
    """JSON report generator for diagnostic results."""

    def __init__(self, include_redacted: bool = False):
        """Initialize JSON report generator.

        Args:
            include_redacted: Whether to include potentially sensitive data.
        """
        self.include_redacted = include_redacted

    def generate(
        self,
        usb_result: Optional[USBDiagnosticResult] = None,
        adb_result: Optional[ADBDiagnosticResult] = None,
        network_result: Optional[NetworkDiagnosticResult] = None,
        host_result: Optional[HostInfoResult] = None,
    ) -> Dict[str, Any]:
        """Generate a comprehensive JSON diagnostic report.

        Args:
            usb_result: USB diagnostic results.
            adb_result: ADB diagnostic results.
            network_result: Network diagnostic results.
            host_result: Host information results.

        Returns:
            Dictionary containing the full report.
        """
        report = {
            "metadata": self._generate_metadata(),
            "host": self._generate_host_section(host_result),
            "usb_diagnostics": self._generate_usb_section(usb_result),
            "adb_diagnostics": self._generate_adb_section(adb_result),
            "network_diagnostics": self._generate_network_section(network_result),
            "summary": self._generate_summary(usb_result, adb_result, network_result),
        }

        return report

    def to_json(
        self,
        usb_result: Optional[USBDiagnosticResult] = None,
        adb_result: Optional[ADBDiagnosticResult] = None,
        network_result: Optional[NetworkDiagnosticResult] = None,
        host_result: Optional[HostInfoResult] = None,
        indent: int = 2,
    ) -> str:
        """Generate a JSON string report.

        Args:
            usb_result: USB diagnostic results.
            adb_result: ADB diagnostic results.
            network_result: Network diagnostic results.
            host_result: Host information results.
            indent: JSON indentation level.

        Returns:
            JSON string of the report.
        """
        report = self.generate(usb_result, adb_result, network_result, host_result)
        return json.dumps(report, indent=indent, default=str)

    def save(
        self,
        filepath: str,
        usb_result: Optional[USBDiagnosticResult] = None,
        adb_result: Optional[ADBDiagnosticResult] = None,
        network_result: Optional[NetworkDiagnosticResult] = None,
        host_result: Optional[HostInfoResult] = None,
        indent: int = 2,
    ) -> None:
        """Save report to a JSON file.

        Args:
            filepath: Path to save the report.
            usb_result: USB diagnostic results.
            adb_result: ADB diagnostic results.
            network_result: Network diagnostic results.
            host_result: Host information results.
            indent: JSON indentation level.
        """
        json_str = self.to_json(
            usb_result, adb_result, network_result, host_result, indent
        )
        with open(filepath, "w") as f:
            f.write(json_str)

    def _generate_metadata(self) -> Dict[str, Any]:
        """Generate report metadata section.

        Returns:
            Metadata dictionary.
        """
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "tool_name": "Samsung Galaxy Tab Diagnostic Assistant",
            "tool_version": "0.1.0",
            "severity_levels": ["info", "warning", "error", "critical"],
        }

    def _generate_host_section(
        self, result: Optional[HostInfoResult]
    ) -> Dict[str, Any]:
        """Generate host information section.

        Args:
            result: Host info diagnostics result.

        Returns:
            Host section dictionary.
        """
        if not result:
            return {"status": "not_run"}

        host_dict = result.to_dict()
        host_dict["os_id"] = self._identify_os(result)

        # Redact hostname if not included
        if not self.include_redacted:
            host_dict["hostname"] = "[redacted]"

        return host_dict

    def _identify_os(self, result: HostInfoResult) -> str:
        """Identify the OS type.

        Args:
            result: Host info result.

        Returns:
            OS identifier string.
        """
        if result.os_kernel:
            return "Ubuntu Linux"
        return result.os_name or "Unknown"

    def _generate_usb_section(
        self, result: Optional[USBDiagnosticResult]
    ) -> Dict[str, Any]:
        """Generate USB diagnostics section.

        Args:
            result: USB diagnostic result.

        Returns:
            USB section dictionary.
        """
        if not result:
            return {"status": "not_run"}

        data = result.to_dict()
        data["status"] = "completed"

        # Redact specific device details if not included
        if not self.include_redacted:
            for device in data.get("devices", []):
                if "device_name" in device:
                    # Keep device name but not full description
                    pass

        return data

    def _generate_adb_section(
        self, result: Optional[ADBDiagnosticResult]
    ) -> Dict[str, Any]:
        """Generate ADB diagnostics section.

        Args:
            result: ADB diagnostic result.

        Returns:
            ADB section dictionary.
        """
        if not result:
            return {"status": "not_run"}

        data = result.to_dict()
        data["status"] = "completed"

        # Redact device serials if not included
        if not self.include_redacted:
            for device in data.get("devices", []):
                if "serial" in device:
                    # Keep serial format but mask part of it
                    serial = device["serial"]
                    if len(serial) > 8:
                        device["serial"] = serial[:4] + "..." + serial[-4:]

        return data

    def _generate_network_section(
        self, result: Optional[NetworkDiagnosticResult]
    ) -> Dict[str, Any]:
        """Generate network diagnostics section.

        Args:
            result: Network diagnostic result.

        Returns:
            Network section dictionary.
        """
        if not result:
            return {"status": "not_run"}

        data = result.to_dict()
        data["status"] = "completed"

        return data

    def _generate_summary(
        self,
        usb_result: Optional[USBDiagnosticResult],
        adb_result: Optional[ADBDiagnosticResult],
        network_result: Optional[NetworkDiagnosticResult],
    ) -> Dict[str, Any]:
        """Generate a summary section with overall findings.

        Args:
            usb_result: USB diagnostic result.
            adb_result: ADB diagnostic result.
            network_result: Network diagnostic result.

        Returns:
            Summary dictionary.
        """
        summary = {
            "findings": [],
            "recommendations": [],
            "overall_status": "unknown",
        }

        # USB findings
        if usb_result:
            if usb_result.samsung_devices:
                summary["findings"].append({
                    "severity": "info",
                    "category": "usb",
                    "message": f"Found {len(usb_result.samsung_devices)} Samsung device(s)",
                })
            else:
                summary["findings"].append({
                    "severity": "info",
                    "category": "usb",
                    "message": "No Samsung devices detected",
                })

        # ADB findings
        if adb_result:
            if not adb_result.adb_installed:
                summary["findings"].append({
                    "severity": "warning",
                    "category": "adb",
                    "message": "ADB not installed",
                })
                summary["recommendations"].append(
                    "Install android-tools-adb package for ADB diagnostics"
                )
            elif not adb_result.devices:
                summary["findings"].append({
                    "severity": "info",
                    "category": "adb",
                    "message": "No devices connected via ADB",
                })
            else:
                authorized = [d for d in adb_result.devices if d.authorized]
                if not authorized:
                    summary["findings"].append({
                        "severity": "warning",
                        "category": "adb",
                        "message": "Devices detected but not authorized",
                    })
                else:
                    summary["findings"].append({
                        "severity": "info",
                        "category": "adb",
                        "message": f"{len(authorized)} authorized device(s) via ADB",
                    })

        # Network findings
        if network_result:
            if not network_result.internet_accessible:
                summary["findings"].append({
                    "severity": "warning",
                    "category": "network",
                    "message": "Limited internet connectivity",
                })
                summary["recommendations"].append(
                    "Check network connection and firewall settings"
                )
            else:
                summary["findings"].append({
                    "severity": "info",
                    "category": "network",
                    "message": "Internet connectivity available",
                })

        # Determine overall status
        has_errors = any(f["severity"] == "error" for f in summary["findings"])
        has_warnings = any(f["severity"] == "warning" for f in summary["findings"])

        if has_errors:
            summary["overall_status"] = "error"
        elif has_warnings:
            summary["overall_status"] = "warning"
        elif summary["findings"]:
            summary["overall_status"] = "ok"
        else:
            summary["overall_status"] = "unknown"

        return summary


def main():
    """Run a full diagnostic and generate a JSON report."""
    from samsung_diagnostic.diagnostics.usb import USBDiagnostics
    from samsung_diagnostic.diagnostics.adb import ABDDiagnostics
    from samsung_diagnostic.diagnostics.network import NetworkDiagnostics
    from samsung_diagnostic.diagnostics.host import HostInfo

    print("Samsung Galaxy Tab Diagnostic Assistant - JSON Report")
    print("=" * 55)

    # Run all diagnostics
    usb_diag = USBDiagnostics()
    usb_result = usb_diag.run()

    adb_diag = ABDDiagnostics()
    adb_result = adb_diag.run()

    network_diag = NetworkDiagnostics()
    network_result = network_diag.run()

    host_diag = HostInfo()
    host_result = host_diag.run()

    # Generate report
    reporter = JSONReport()
    report = reporter.generate(usb_result, adb_result, network_result, host_result)

    # Print summary
    print(json.dumps(report, indent=2))

    return 0


if __name__ == "__main__":
    exit(main())
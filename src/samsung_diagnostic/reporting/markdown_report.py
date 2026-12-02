"""Markdown report generation module."""

from datetime import datetime, timezone
from typing import Optional, List
from dataclasses import asdict

from samsung_diagnostic.diagnostics.usb import USBDiagnostics, USBDiagnosticResult
from samsung_diagnostic.diagnostics.adb import ABDDiagnostics, ADBDiagnosticResult
from samsung_diagnostic.diagnostics.network import NetworkDiagnostics, NetworkDiagnosticResult
from samsung_diagnostic.diagnostics.host import HostInfo, HostInfoResult


class MarkdownReport:
    """Markdown report generator for diagnostic results."""

    def __init__(self, include_redacted: bool = False):
        """Initialize Markdown report generator.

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
    ) -> str:
        """Generate a comprehensive Markdown diagnostic report.

        Args:
            usb_result: USB diagnostic results.
            adb_result: ADB diagnostic results.
            network_result: Network diagnostic results.
            host_result: Host information results.

        Returns:
            Markdown formatted report string.
        """
        sections = []

        # Header
        sections.append(self._generate_header())

        # Host Information
        sections.append(self._generate_host_section(host_result))

        # USB Diagnostics
        sections.append(self._generate_usb_section(usb_result))

        # ADB Diagnostics
        sections.append(self._generate_adb_section(adb_result))

        # Network Diagnostics
        sections.append(self._generate_network_section(network_result))

        # Summary
        sections.append(self._generate_summary_section(usb_result, adb_result, network_result))

        return "\n".join(sections)

    def save(
        self,
        filepath: str,
        usb_result: Optional[USBDiagnosticResult] = None,
        adb_result: Optional[ADBDiagnosticResult] = None,
        network_result: Optional[NetworkDiagnosticResult] = None,
        host_result: Optional[HostInfoResult] = None,
    ) -> None:
        """Save report to a Markdown file.

        Args:
            filepath: Path to save the report.
            usb_result: USB diagnostic results.
            adb_result: ADB diagnostic results.
            network_result: Network diagnostic results.
            host_result: Host information results.
        """
        report = self.generate(usb_result, adb_result, network_result, host_result)
        with open(filepath, "w") as f:
            f.write(report)

    def _generate_header(self) -> str:
        """Generate report header.

        Returns:
            Markdown header string.
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        return f"""# Samsung Galaxy Tab Diagnostic Report

**Generated:** {timestamp}

**Tool:** Samsung Galaxy Tab Diagnostic Assistant v0.1.0

This report contains read-only diagnostic information for troubleshooting Samsung Galaxy tablet connectivity and setup issues.

---

"""

    def _generate_host_section(self, result: Optional[HostInfoResult]) -> str:
        """Generate host information section.

        Args:
            result: Host info diagnostics result.

        Returns:
            Markdown section string.
        """
        if not result:
            return "## Host Information\n\nReport not run.\n\n---\n\n"

        hostname = result.hostname if self.include_redacted else "[redacted]"

        return f"""## Host Information

| Property | Value |
|----------|-------|
| Operating System | {result.os_name or 'Unknown'} |
| OS Version | {result.os_version or 'Unknown'} |
| Kernel | {result.os_kernel or 'Unknown'} |
| Hostname | {hostname} |
| Architecture | {result.architecture or 'Unknown'} |
| Python Version | {result.python_version or 'Unknown'} |

"""

    def _generate_usb_section(self, result: Optional[USBDiagnosticResult]) -> str:
        """Generate USB diagnostics section.

        Args:
            result: USB diagnostic result.

        Returns:
            Markdown section string.
        """
        if not result:
            return "## USB Diagnostics\n\nReport not run.\n\n---\n\n"

        lines = ["## USB Diagnostics", ""]

        if result.devices:
            lines.append(f"**Total USB Devices:** {len(result.devices)}")
            lines.append(f"**Samsung Devices:** {len(result.samsung_devices)}")
            lines.append("")

            if result.samsung_devices:
                lines.append("| Bus | Device | Vendor ID | Product ID | Description |")
                lines.append("|-----|--------|-----------|------------|-------------|")

                for device in result.samsung_devices:
                    lines.append(
                        f"| {device.bus_number} | {device.device_number} | "
                        f"{device.vendor_id}:{device.product_id} | "
                        f"{device.product or 'Unknown'} | {device.device_name[:50]} |"
                    )
            else:
                lines.append("No Samsung devices detected on USB.")
        else:
            lines.append("No USB devices detected.")

        lines.append("")
        lines.append("---")
        lines.append("")

        return "\n".join(lines)

    def _generate_adb_section(self, result: Optional[ADBDiagnosticResult]) -> str:
        """Generate ADB diagnostics section.

        Args:
            result: ADB diagnostic result.

        Returns:
            Markdown section string.
        """
        if not result:
            return "## ADB Diagnostics\n\nReport not run.\n\n---\n\n"

        lines = ["## ADB Diagnostics", ""]

        lines.append(f"| Property | Value |")
        lines.append(f"|----------|-------|")
        lines.append(f"| Installed | {'Yes' if result.adb_installed else 'No'} |")
        lines.append(f"| Version | {result.adb_version or 'Unknown'} |")
        lines.append(f"| Path | {result.adb_path or 'Unknown'} |")
        lines.append(f"| Authorization State | {result.authorization_state} |")
        lines.append("")

        if result.devices:
            lines.append(f"**Connected Devices:** {len(result.devices)}")
            lines.append("")
            lines.append("| Serial | Model | Product | Authorized |")
            lines.append("|--------|-------|---------|------------|")

            for device in result.devices:
                serial = self._mask_serial(device.serial)
                lines.append(
                    f"| {serial} | {device.model or 'Unknown'} | "
                    f"{device.product or 'Unknown'} | {'Yes' if device.authorized else 'No'} |"
                )
        else:
            lines.append("**No devices connected via ADB.**")

        lines.append("")
        lines.append("---")
        lines.append("")

        return "\n".join(lines)

    def _generate_network_section(self, result: Optional[NetworkDiagnosticResult]) -> str:
        """Generate network diagnostics section.

        Args:
            result: Network diagnostic result.

        Returns:
            Markdown section string.
        """
        if not result:
            return "## Network Diagnostics\n\nReport not run.\n\n---\n\n"

        lines = ["## Network Diagnostics", ""]

        lines.append(f"| Property | Value |")
        lines.append(f"|----------|-------|")
        lines.append(f"| Internet Accessible | {'Yes' if result.internet_accessible else 'No'} |")
        lines.append(f"| DNS Resolving | {'Yes' if result.dns_resolving else 'No'} |")
        lines.append(f"| HTTPS Accessible | {'Yes' if result.https_accessible else 'No'} |")
        if result.default_gateway:
            lines.append(f"| Default Gateway | {result.default_gateway} |")
        lines.append("")

        if result.dns_servers:
            lines.append(f"**DNS Servers:** {', '.join(result.dns_servers)}")
            lines.append("")

        if result.tests:
            lines.append("### Test Results")
            lines.append("")
            lines.append("| Test | Status | Response Time | Details |")
            lines.append("|------|--------|---------------|---------|")

            for test in result.tests:
                status = "✅ PASS" if test.success else "❌ FAIL"
                response = f"{test.response_time_ms:.2f}ms" if test.response_time_ms else "N/A"
                details = test.error_message or (str(test.status_code) if test.status_code else "")
                lines.append(f"| {test.test_name} | {status} | {response} | {details} |")

        lines.append("")
        lines.append("---")
        lines.append("")

        return "\n".join(lines)

    def _generate_summary_section(
        self,
        usb_result: Optional[USBDiagnosticResult],
        adb_result: Optional[ADBDiagnosticResult],
        network_result: Optional[NetworkDiagnosticResult],
    ) -> str:
        """Generate summary section.

        Args:
            usb_result: USB diagnostic result.
            adb_result: ADB diagnostic result.
            network_result: Network diagnostic result.

        Returns:
            Markdown section string.
        """
        lines = ["## Summary", ""]

        # Count findings
        findings = []

        if usb_result and usb_result.samsung_devices:
            findings.append(f"- ✅ Found {len(usb_result.samsung_devices)} Samsung USB device(s)")
        elif usb_result:
            findings.append("- ℹ️ No Samsung USB devices detected")

        if adb_result:
            if not adb_result.adb_installed:
                findings.append("- ⚠️ ADB not installed")
            elif not adb_result.devices:
                findings.append("- ℹ️ No devices connected via ADB")
            else:
                authorized = [d for d in adb_result.devices if d.authorized]
                if not authorized:
                    findings.append("- ⚠️ ADB devices detected but not authorized")
                else:
                    findings.append(f"- ✅ {len(authorized)} authorized ADB device(s)")

        if network_result:
            if network_result.internet_accessible:
                findings.append("- ✅ Internet connectivity available")
            else:
                findings.append("- ⚠️ Limited internet connectivity")

        lines.extend(findings if findings else ["- No diagnostics run"])

        # Recommendations
        lines.append("")
        lines.append("### Recommendations")
        lines.append("")

        recommendations = self._generate_recommendations(usb_result, adb_result, network_result)
        if recommendations:
            lines.extend(recommendations)
        else:
            lines.append("- No specific recommendations at this time.")

        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("*This report was generated by Samsung Galaxy Tab Diagnostic Assistant.*")
        lines.append("*For support, please refer to Samsung's official documentation.*")

        return "\n".join(lines)

    def _generate_recommendations(
        self,
        usb_result: Optional[USBDiagnosticResult],
        adb_result: Optional[ADBDiagnosticResult],
        network_result: Optional[NetworkDiagnosticResult],
    ) -> List[str]:
        """Generate recommendations based on diagnostic results.

        Args:
            usb_result: USB diagnostic result.
            adb_result: ADB diagnostic result.
            network_result: Network diagnostic result.

        Returns:
            List of recommendation strings.
        """
        recommendations = []

        if adb_result and not adb_result.adb_installed:
            recommendations.append(
                "- Install `android-tools-adb` package: `sudo apt install android-tools-adb`"
            )

        if adb_result and adb_result.authorization_state == "no_devices":
            recommendations.append(
                "- Connect your Samsung tablet via USB and ensure USB debugging is enabled"
            )
            recommendations.append(
                "- Accept the USB debugging authorization prompt on your device"
            )

        if network_result and not network_result.internet_accessible:
            recommendations.append(
                "- Check your network connection (Wi-Fi/Ethernet)"
            )
            recommendations.append(
                "- Verify firewall settings are not blocking connections"
            )

        if usb_result and not usb_result.devices:
            recommendations.append(
                "- Try a different USB cable (some cables are charge-only)"
            )
            recommendations.append(
                "- Try a different USB port on your computer"
            )

        return recommendations

    def _mask_serial(self, serial: str) -> str:
        """Mask device serial for privacy.

        Args:
            serial: Device serial number.

        Returns:
            Masked serial or full serial if redaction disabled.
        """
        if self.include_redacted:
            return serial
        if len(serial) > 8:
            return serial[:4] + "..." + serial[-4:]
        return serial


def main():
    """Run a full diagnostic and generate a Markdown report."""
    from samsung_diagnostic.diagnostics.usb import USBDiagnostics
    from samsung_diagnostic.diagnostics.adb import ABDDiagnostics
    from samsung_diagnostic.diagnostics.network import NetworkDiagnostics
    from samsung_diagnostic.diagnostics.host import HostInfo

    print("Samsung Galaxy Tab Diagnostic Assistant - Markdown Report Generation")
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
    reporter = MarkdownReport()
    report = reporter.generate(usb_result, adb_result, network_result, host_result)

    print(report)

    return 0


if __name__ == "__main__":
    exit(main())
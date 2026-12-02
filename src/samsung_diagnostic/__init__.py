"""Samsung Galaxy Tab Diagnostic Assistant.

A read-only diagnostic tool for Samsung Galaxy tablets running Ubuntu.
"""

__version__ = "0.1.0"
__author__ = "Samsung Diagnostic Team"

from samsung_diagnostic.diagnostics.usb import USBDiagnostics, USBDevice
from samsung_diagnostic.diagnostics.adb import ABDDiagnostics, ADBDevice
from samsung_diagnostic.diagnostics.network import NetworkDiagnostics, NetworkTestResult
from samsung_diagnostic.diagnostics.host import HostInfo, HostInfoResult
from samsung_diagnostic.reporting.json_report import JSONReport
from samsung_diagnostic.reporting.markdown_report import MarkdownReport

__all__ = [
    "USBDiagnostics",
    "USBDevice",
    "ABDDiagnostics",
    "ADBDevice",
    "NetworkDiagnostics",
    "NetworkTestResult",
    "HostInfo",
    "HostInfoResult",
    "JSONReport",
    "MarkdownReport",
]
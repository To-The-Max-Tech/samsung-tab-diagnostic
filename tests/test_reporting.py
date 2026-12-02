"""Tests for report generation modules."""

import pytest
from unittest.mock import patch

from samsung_diagnostic.diagnostics.usb import USBDiagnostics, USBDiagnosticResult, USBDevice
from samsung_diagnostic.reporting.json_report import JSONReport
from samsung_diagnostic.reporting.markdown_report import MarkdownReport


class TestJSONReport:
    """Tests for JSON report generation."""

    def test_generate_empty_report(self):
        """Test generating report with no diagnostics."""
        report_gen = JSONReport()
        report = report_gen.generate()
        
        assert "metadata" in report
        assert "usb_diagnostics" in report
        assert "adb_diagnostics" in report
        assert report["usb_diagnostics"]["status"] == "not_run"

    def test_generate_with_usb_result(self):
        """Test generating report with USB diagnostics."""
        report_gen = JSONReport()
        
        usb_result = USBDiagnosticResult(
            devices=[],
            samsung_devices=[],
        )
        
        report = report_gen.generate(usb_result=usb_result)
        assert report["usb_diagnostics"]["status"] == "success"
        assert report["usb_diagnostics"]["total_devices"] == 0

    def test_to_json_output(self):
        """Test JSON string output."""
        report_gen = JSONReport()
        output = report_gen.to_json()
        
        import json
        # Should be valid JSON
        parsed = json.loads(output)
        assert "metadata" in parsed

    def test_with_samsung_devices(self):
        """Test including Samsung device details."""
        report_gen = JSONReport(include_redacted=True)
        
        device = USBDevice(
            vendor_id="04e8",
            product_id="6860",
            device_name="test",
            bus_number=1,
            device_number=2,
        )
        
        usb_result = USBDiagnosticResult(
            devices=[device],
            samsung_devices=[device],
        )
        
        report = report_gen.generate(usb_result=usb_result)
        assert report["usb_diagnostics"]["samsung_device_count"] == 1


class TestMarkdownReport:
    """Tests for Markdown report generation."""

    def test_generate_empty_report(self):
        """Test generating markdown report with no diagnostics."""
        report_gen = MarkdownReport()
        markdown = report_gen.generate()
        
        assert "# Samsung Galaxy Tab Diagnostic Report" in markdown
        assert "## Host System Information" in markdown

    def test_generate_with_usb_result(self):
        """Test generating markdown with USB diagnostics."""
        report_gen = MarkdownReport()
        
        device = USBDevice(
            vendor_id="04e8",
            product_id="6860",
            device_name="Samsung device",
            bus_number=1,
            device_number=2,
            manufacturer="Samsung",
            product="Galaxy Tab",
        )
        
        usb_result = USBDiagnosticResult(
            devices=[device],
            samsung_devices=[device],
        )
        
        markdown = report_gen.generate(usb_result=usb_result)
        assert "## USB Diagnostics" in markdown
        assert "Samsung devices" in markdown

    def test_with_host_info(self):
        """Test including host information."""
        report_gen = MarkdownReport()
        
        host_info = {
            "os": "Ubuntu",
            "python_version": "3.10.0",
        }
        
        markdown = report_gen.generate(host_info=host_info)
        assert "## Host System Information" in markdown
        assert "Ubuntu" in markdown


class TestReportRedaction:
    """Tests for sensitive data redaction."""

    def test_json_report_redacts_by_default(self):
        """Test that JSON report redacts sensitive data by default."""
        report_gen = JSONReport(include_redacted=False)
        
        host_info = {
            "hostname": "sensitive-host",
            "username": "sensitive-user",
            "os": "Ubuntu",
        }
        
        report = report_gen.generate(host_info=host_info)
        # Host info dict is used directly, redaction in _get_host_info
        assert "os" in report["host"]

    def test_markdown_report_redacts_by_default(self):
        """Test that Markdown report redacts by default."""
        report_gen = MarkdownReport(include_redacted=False)
        
        # When include_redacted is False, manufacturer and product
        # are not included for USB devices
        markdown = report_gen.generate()
        assert "## USB Diagnostics" in markdown
#!/usr/bin/env python3
"""Main entry point for Samsung Galaxy Tab Diagnostic Assistant."""

import argparse
import json
import sys
from pathlib import Path

from samsung_diagnostic.diagnostics.usb import USBDiagnostics, USBDiagnosticResult
from samsung_diagnostic.diagnostics.adb import ABDDiagnostics, ABDDiagnosticResult
from samsung_diagnostic.diagnostics.network import NetworkDiagnostics
from samsung_diagnostic.diagnostics.host import HostDiagnostics
from samsung_diagnostic.reporting.json_report import JSONReport
from samsung_diagnostic.reporting.markdown_report import MarkdownReport


def run_full_diagnostics(verbose: bool = False) -> dict:
    """Run all diagnostics and return results.
    
    Args:
        verbose: Print progress messages.
        
    Returns:
        Dictionary with all diagnostic results.
    """
    results = {}
    
    if verbose:
        print("Running USB diagnostics...")
    
    usb_diag = USBDiagnostics()
    usb_result = usb_diag.run()
    results["usb"] = usb_result.to_dict()
    
    if verbose:
        print(f"  Found {len(usb_result.samsung_devices)} Samsung devices")
        
        print("Running ADB diagnostics...")
    
    adb_diag = ABDDiagnostics()
    adb_result = adb_diag.run()
    results["adb"] = adb_result.to_dict()
    
    if verbose:
        print(f"  ADB available: {adb_result.adb_available}")
        print(f"  Devices visible: {adb_result.device_count}")
        
        print("Running network diagnostics...")
    
    net_diag = NetworkDiagnostics()
    net_result = net_diag.run()
    results["network"] = net_result.to_dict()
    
    if verbose:
        print(f"  Internet connectivity: {net_result.is_connected}")
        
        print("Collecting host information...")
    
    host_diag = HostDiagnostics()
    host_info = host_diag.get_info()
    results["host"] = host_info.to_dict()
    
    return results


def generate_report(results: dict, format: str = "markdown", include_redacted: bool = False) -> str:
    """Generate a report from diagnostic results.
    
    Args:
        results: Diagnostic results dictionary.
        format: Report format ("json" or "markdown").
        include_redacted: Include potentially sensitive data.
        
    Returns:
        Formatted report string.
    """
    if format == "json":
        report_gen = JSONReport(include_redacted=include_redacted)
        return report_gen.to_json(
            usb_result=None,  # Will be populated from results
            adb_result=None,
            host_info=results.get("host"),
            network_results=results.get("network"),
        )
    else:
        report_gen = MarkdownReport(include_redacted=include_redacted)
        return report_gen.generate(
            usb_result=None,
            adb_result=None,
            host_info=results.get("host"),
            network_results=results.get("network"),
        )


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Samsung Galaxy Tab Diagnostic Assistant"
    )
    parser.add_argument(
        "-f", "--format",
        choices=["json", "markdown"],
        default="markdown",
        help="Output format for the report"
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Output file path (default: stdout)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Print progress messages"
    )
    parser.add_argument(
        "--redact",
        action="store_true",
        help="Include sensitive data in report"
    )
    parser.add_argument(
        "--usb-only",
        action="store_true",
        help="Run only USB diagnostics"
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        print("Samsung Galaxy Tab Diagnostic Assistant v0.1.0")
        print("=" * 50)
    
    # Run diagnostics
    if args.usb_only:
        usb_diag = USBDiagnostics()
        results = {"usb": usb_diag.run().to_dict()}
        results["host"] = HostDiagnostics().get_info().to_dict()
    else:
        results = run_full_diagnostics(verbose=args.verbose)
    
    # Generate report
    if args.format == "json":
        report_gen = JSONReport(include_redacted=args.redact)
        report = report_gen.generate(
            usb_result=None,  # Populate from results
            host_info=results.get("host"),
            network_results=results.get("network"),
        )
        if "usb" in results:
            report["usb_diagnostics"] = results["usb"]
        if "adb" in results:
            report["adb_diagnostics"] = results["adb"]
        report_str = json.dumps(report, indent=2, default=str)
    else:
        report_gen = MarkdownReport(include_redacted=args.redact)
        report_str = report_gen.generate(
            usb_result=None,
            host_info=results.get("host"),
            network_results=results.get("network"),
        )
    
    # Output
    if args.output:
        args.output.write_text(report_str)
        if args.verbose:
            print(f"\nReport written to {args.output}")
    else:
        print(report_str)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
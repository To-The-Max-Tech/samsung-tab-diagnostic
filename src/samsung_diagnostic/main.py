"""Main CLI entry point for Samsung Galaxy Tab Diagnostic Assistant."""

import argparse
import sys
from typing import Optional

from samsung_diagnostic.diagnostics.usb import USBDiagnostics
from samsung_diagnostic.diagnostics.adb import ABDDiagnostics
from samsung_diagnostic.diagnostics.network import NetworkDiagnostics
from samsung_diagnostic.diagnostics.host import HostInfo
from samsung_diagnostic.reporting.json_report import JSONReport
from samsung_diagnostic.reporting.markdown_report import MarkdownReport


def create_parser() -> argparse.ArgumentParser:
    """Create command line argument parser."""
    parser = argparse.ArgumentParser(
        prog="samsung-diagnostic",
        description="Samsung Galaxy Tab Diagnostic Assistant - "
        "Read-only diagnostic tool for Samsung Galaxy tablets on Ubuntu",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  samsung-diagnostic                    # Run all diagnostics and show summary
  samsung-diagnostic --json report.json # Save full JSON report
  samsung-diagnostic --md report.md     # Save full Markdown report
  samsung-diagnostic --usb-only         # Run only USB diagnostics
  samsung-diagnostic --adb-only         # Run only ADB diagnostics
  samsung-diagnostic --network-only     # Run only network diagnostics
  samsung-diagnostic --host-only        # Run only host information
  samsung-diagnostic --verbose          # Show detailed output
        """,
    )

    # Output options
    parser.add_argument(
        "--json",
        type=str,
        metavar="FILE",
        help="Save JSON report to file",
    )
    parser.add_argument(
        "--md",
        type=str,
        metavar="FILE",
        help="Save Markdown report to file",
    )
    parser.add_argument(
        "--output",
        type=str,
        metavar="FILE",
        help="Alias for --json or --md based on extension",
    )

    # Module selection
    parser.add_argument(
        "--usb-only",
        action="store_true",
        help="Run only USB diagnostics",
    )
    parser.add_argument(
        "--adb-only",
        action="store_true",
        help="Run only ADB diagnostics",
    )
    parser.add_argument(
        "--network-only",
        action="store_true",
        help="Run only network diagnostics",
    )
    parser.add_argument(
        "--host-only",
        action="store_true",
        help="Run only host information",
    )

    # Verbosity
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Show verbose output",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Suppress summary output",
    )

    # Options
    parser.add_argument(
        "--timeout",
        type=int,
        default=10,
        help="Command timeout in seconds (default: 10)",
    )
    parser.add_argument(
        "--include-redacted",
        action="store_true",
        help="Include potentially sensitive data (serial numbers, hostnames)",
    )
    parser.add_argument(
        "--no-ai",
        action="store_true",
        help="Disable AI analysis (placeholder for future)",
    )

    return parser


def run_diagnostics(
    args: argparse.Namespace,
) -> tuple:
    """Run selected diagnostics based on arguments.

    Returns:
        Tuple of (usb_result, adb_result, network_result, host_result)
    """
    timeout = args.timeout
    usb_result = None
    adb_result = None
    network_result = None
    host_result = None

    run_all = not any(
        [args.usb_only, args.adb_only, args.network_only, args.host_only]
    )

    if run_all or args.usb_only:
        usb_diag = USBDiagnostics(timeout=timeout)
        usb_result = usb_diag.run()

    if run_all or args.adb_only:
        adb_diag = ABDDiagnostics(timeout=timeout)
        adb_result = adb_diag.run()

    if run_all or args.network_only:
        network_diag = NetworkDiagnostics(timeout=timeout)
        network_result = network_diag.run()

    if run_all or args.host_only:
        host_diag = HostInfo(timeout=timeout)
        host_result = host_diag.run()

    return usb_result, adb_result, network_result, host_result


def print_summary(
    usb_result, adb_result, network_result, host_result, verbose: bool = False
) -> None:
    """Print a summary of diagnostic results."""
    print("Samsung Galaxy Tab Diagnostic Assistant")
    print("=" * 45)

    # Host info
    if host_result:
        print(f"\nHost: {host_result.os_name or 'Unknown'}")
        if host_result.os_version:
            print(f"  OS Version: {host_result.os_version}")
        print(f"  Kernel: {host_result.os_kernel or 'Unknown'}")
        print(f"  Architecture: {host_result.architecture or 'Unknown'}")

    # USB
    if usb_result:
        print(f"\nUSB: {len(usb_result.devices)} device(s) total, "
              f"{len(usb_result.samsung_devices)} Samsung")
        if usb_result.samsung_devices and verbose:
            for d in usb_result.samsung_devices:
                print(f"  - Bus {d.bus_number}, Device {d.device_number}: "
                      f"{d.vendor_id}:{d.product_id} ({d.product or 'Unknown'})")

    # ADB
    if adb_result:
        if not adb_result.adb_installed:
            print(f"\nADB: Not installed")
        else:
            authorized = len([d for d in adb_result.devices if d.authorized])
            print(f"\nADB: {len(adb_result.devices)} device(s) connected, "
                  f"{authorized} authorized")
            if adb_result.devices and verbose:
                for d in adb_result.devices:
                    status = "✓" if d.authorized else "✗"
                    print(f"  {status} {d.serial} ({d.model or 'Unknown'})")

    # Network
    if network_result:
        print(f"\nNetwork: "
              f"Internet={'✓' if network_result.internet_accessible else '✗'}, "
              f"DNS={'✓' if network_result.dns_resolving else '✗'}, "
              f"HTTPS={'✓' if network_result.https_accessible else '✗'}")

    # Errors
    for name, result in [
        ("USB", usb_result),
        ("ADB", adb_result),
        ("Network", network_result),
        ("Host", host_result),
    ]:
        if result and result.error:
            print(f"\n⚠ {name} Error: {result.error}")


def save_reports(
    args: argparse.Namespace,
    usb_result,
    adb_result,
    network_result,
    host_result,
) -> None:
    """Save reports to files based on arguments."""
    json_reporter = JSONReport(include_redacted=args.include_redacted)
    md_reporter = MarkdownReport(include_redacted=args.include_redacted)

    # Handle --output based on extension
    if args.output:
        if args.output.endswith(".json") or args.output.endswith(".jsonl"):
            args.json = args.output
        elif args.output.endswith(".md") or args.output.endswith(".markdown"):
            args.md = args.output

    if args.json:
        json_reporter.save(
            args.json,
            usb_result,
            adb_result,
            network_result,
            host_result,
        )
        print(f"\nJSON report saved to: {args.json}")

    if args.md:
        md_reporter.save(
            args.md,
            usb_result,
            adb_result,
            network_result,
            host_result,
        )
        print(f"\nMarkdown report saved to: {args.md}")


def determine_exit_code(
    usb_result, adb_result, network_result
) -> int:
    """Determine exit code based on diagnostic results.

    Returns:
        0 = OK, 1 = Warning, 2 = Error
    """
    has_error = False
    has_warning = False

    # Check for errors
    for result in [usb_result, adb_result, network_result]:
        if result and result.error:
            has_error = True

    # Check for warnings
    if usb_result and not usb_result.samsung_devices:
        has_warning = True

    if adb_result:
        if not adb_result.adb_installed:
            has_warning = True
        elif not adb_result.devices:
            has_warning = True
        elif not any(d.authorized for d in adb_result.devices):
            has_warning = True

    if network_result and not network_result.internet_accessible:
        has_warning = True

    if has_error:
        return 2
    elif has_warning:
        return 1
    return 0


def main() -> int:
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()

    # Run diagnostics
    usb_result, adb_result, network_result, host_result = run_diagnostics(args)

    # Print summary unless quiet
    if not args.quiet:
        print_summary(
            usb_result, adb_result, network_result, host_result, args.verbose
        )

    # Save reports if requested
    if args.json or args.md or args.output:
        save_reports(args, usb_result, adb_result, network_result, host_result)

    # Determine exit code
    return determine_exit_code(usb_result, adb_result, network_result)


if __name__ == "__main__":
    sys.exit(main())
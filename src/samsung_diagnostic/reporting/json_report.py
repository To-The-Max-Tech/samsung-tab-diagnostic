"""JSON diagnostic report generation."""

import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict

from samsung_diagnostic.diagnostics.usb import USBDevice, USBDiagnosticResult
from samsung_diagnostic.diagnostics.adb import ABDDiagnosticResult


@dataclass
class JSONReport:
    """JSON format diagnostic report generator."""
    
    report_type: str = "diagnostic"
    version: str = "0.1.0"
    
    def __init__(self, include_redacted: bool = False):
        """Initialize JSON report generator.
        
        Args:
            include_redacted: Whether to include potentially sensitive data.
        """
        self.include_redacted = include_redacted
    
    def generate(
        self,
        usb_result: Optional[USBDiagnosticResult] = None,
        adb_result: Optional[ABDDiagnosticResult] = None,
        host_info: Optional[Dict[str, Any]] = None,
        network_results: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate a comprehensive diagnostic report.
        
        Args:
            usb_result: USB diagnostic results.
            adb_result: ADB diagnostic results.
            host_info: Host system information.
            network_results: Network test results.
            
        Returns:
            Dictionary containing the full report.
        """
        report = {
            "metadata": self._generate_metadata(),
            "host": self._get_host_info(host_info),
            "usb_diagnostics": self._process_usb_result(usb_result),
            "adb_diagnostics": self._process_adb_result(adb_result),
            "network_diagnostics": self._process_network_result(network_results),
        }
        
        return report
    
    def to_json(
        self,
        usb_result: Optional[USBDiagnosticResult] = None,
        adb_result: Optional[ABDDiagnosticResult] = None,
        host_info: Optional[Dict[str, Any]] = None,
        network_results: Optional[Dict[str, Any]] = None,
        indent: int = 2,
    ) -> str:
        """Generate JSON string report.
        
        Args:
            usb_result: USB diagnostic results.
            adb_result: ADB diagnostic results.
            host_info: Host system information.
            network_results: Network test results.
            indent: JSON indentation level.
            
        Returns:
            JSON string of the report.
        """
        report = self.generate(
            usb_result=usb_result,
            adb_result=adb_result,
            host_info=host_info,
            network_results=network_results,
        )
        
        return json.dumps(report, indent=indent, default=str)
    
    def _generate_metadata(self) -> Dict[str, Any]:
        """Generate report metadata."""
        return {
            "report_type": self.report_type,
            "version": self.version,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generated_at_unix": datetime.now(timezone.utc).timestamp(),
        }
    
    def _get_host_info(self, host_info: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Get host system information."""
        if host_info:
            if not self.include_redacted:
                # Redact sensitive hostnames if not explicitly included
                host_info = {k: v for k, v in host_info.items() 
                            if k not in ("hostname", "username", "ip_address")}
            return host_info
        
        # Try to get basic host info
        import platform
        import socket
        
        info = {
            "os": platform.system(),
            "os_version": platform.version(),
            "architecture": platform.machine(),
            "python_version": platform.python_version(),
        }
        
        return info
    
    def _process_usb_result(self, usb_result: Optional[USBDiagnosticResult]) -> Dict[str, Any]:
        """Process USB diagnostic results."""
        if not usb_result:
            return {"status": "not_run", "total_devices": 0, "samsung_devices": 0}
        
        if usb_result.error:
            return {
                "status": "error",
                "error": usb_result.error,
            }
        
        result = {
            "status": "success",
            "total_devices": len(usb_result.devices),
            "samsung_device_count": len(usb_result.samsung_devices),
            "devices": [],
        }
        
        for device in usb_result.samsung_devices:
            device_data = {
                "vendor_id": device.vendor_id,
                "product_id": device.product_id,
                "bus_number": device.bus_number,
                "device_number": device.device_number,
            }
            
            if self.include_redacted:
                device_data["manufacturer"] = device.manufacturer
                device_data["product"] = device.product
            
            result["devices"].append(device_data)
        
        return result
    
    def _process_adb_result(self, adb_result: Optional[ABDDiagnosticResult]) -> Dict[str, Any]:
        """Process ADB diagnostic results."""
        if not adb_result:
            return {"status": "not_run"}
        
        return adb_result.to_dict() if adb_result else {"status": "not_run"}
    
    def _process_network_result(self, net_result: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Process network diagnostic results."""
        if not net_result:
            return {"status": "not_run"}
        
        return net_result
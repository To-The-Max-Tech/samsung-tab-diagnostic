"""Test fixtures and configuration."""

import pytest
from unittest.mock import Mock, patch

# Sample USB lsusb output
SAMPLE_LSUSB_OUTPUT = """Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
Bus 001 Device 002: ID 04e8:6860 Samsung Electronics Co., Ltd Galaxy Tab S8 Ultra
Bus 001 Device 003: ID 8087:0029 Intel Corp. AX201 Bluetooth
Bus 002 Device 001: ID 1d6b:0003 Linux Foundation 3.0 root hub
Bus 002 Device 002: ID 05e3:0610 Genesys Logic, Inc. 4-port hub
"""

SAMPLE_LSUSB_T_OUTPUT = """/:  Bus 02.Port 1: Dev 1, Class=root_hub, Driver=xhci_hcd/4p, 10000M
/:  Bus 01.Port 1: Dev 1, Class=root_hub, Driver=xhci_hcd/16p, 480M
    |__ Port 2: Dev 2, If 0, Class=Mass Storage, Driver=usb-storage, 480M
    |__ Port 2: Dev 2, If 1, Class=CDC Data, Driver=cdc_acm, 480M
    |__ Port 3: Dev 3, If 0, Class=Wireless, Driver=btusb, 12M
"""

# Sample ADB devices output
SAMPLE_ADB_DEVICES_OUTPUT = """List of devices attached
R58N45Y8P1N1    device product:r1q_tablet model:SM-X900 device:r1q_tablet transport_id:1
R58N45Y8P1N2    unauthorized product:r1q_tablet model:SM-X900 device:r1q_tablet transport_id:2
"""

# Sample network test results
SAMPLE_NETWORK_TESTS = [
    {
        "test_name": "DNS Resolution",
        "test_type": "dns",
        "success": True,
        "response_time_ms": 15.5,
        "host": "google.com",
    },
    {
        "test_name": "HTTPS Connectivity",
        "test_type": "https",
        "success": True,
        "response_time_ms": 45.2,
        "status_code": 200,
        "host": "https://www.google.com",
    },
]

# Sample host info
SAMPLE_HOST_INFO = {
    "os_name": "Linux",
    "os_version": "24.04",
    "os_kernel": "6.8.0-31-generic",
    "hostname": "test-machine",
    "architecture": "x86_64",
    "cpu": {
        "model": "Intel Core i7-12700H",
        "cores": 14,
        "architecture": "x86_64",
        "frequency_mhz": 2400,
    },
    "memory": {
        "total_bytes": 33554432000,
        "available_bytes": 24567891000,
        "used_bytes": 8986541000,
        "free_bytes": 12345678000,
    },
    "disks": [
        {
            "total_bytes": 1000204886016,
            "used_bytes": 456789123000,
            "free_bytes": 543415763016,
            "usage_percent": 45.6,
            "mount_point": "/",
        }
    ],
    "python_version": "3.12.3",
}


@pytest.fixture
def sample_lsusb_output():
    """Sample lsusb output for testing."""
    return SAMPLE_LSUSB_OUTPUT


@pytest.fixture
def sample_lsusb_t_output():
    """Sample lsusb -t output for testing."""
    return SAMPLE_LSUSB_T_OUTPUT


@pytest.fixture
def sample_adb_devices_output():
    """Sample adb devices output for testing."""
    return SAMPLE_ADB_DEVICES_OUTPUT


@pytest.fixture
def sample_network_tests():
    """Sample network test results for testing."""
    return SAMPLE_NETWORK_TESTS


@pytest.fixture
def sample_host_info():
    """Sample host info for testing."""
    return SAMPLE_HOST_INFO


@pytest.fixture
def mock_usb_diagnostics():
    """Mock USB diagnostics with sample data."""
    from samsung_diagnostic.diagnostics.usb import USBDiagnostics, USBDiagnosticResult, USBDevice
    
    devices = [
        USBDevice(
            vendor_id="1d6b",
            product_id="0002",
            device_name="Linux Foundation 2.0 root hub",
            bus_number=1,
            device_number=1,
        ),
        USBDevice(
            vendor_id="04e8",
            product_id="6860",
            device_name="Samsung Electronics Co., Ltd Galaxy Tab S8 Ultra",
            bus_number=1,
            device_number=2,
        ),
    ]
    
    result = USBDiagnosticResult(
        devices=devices,
        samsung_devices=[devices[1]],
    )
    return result


@pytest.fixture
def mock_adb_diagnostics():
    """Mock ADB diagnostics with sample data."""
    from samsung_diagnostic.diagnostics.adb import ABDDiagnostics, ADBDiagnosticResult, ADBDevice
    
    devices = [
        ADBDevice(
            serial="R58N45Y8P1N1",
            model="SM-X900",
            product="r1q_tablet",
            device="r1q_tablet",
            authorized=True,
        ),
        ADBDevice(
            serial="R58N45Y8P1N2",
            model="SM-X900",
            product="r1q_tablet",
            device="r1q_tablet",
            authorized=False,
        ),
    ]
    
    result = ADBDiagnosticResult(
        devices=devices,
        adb_installed=True,
        adb_version="34.0.4",
        adb_path="/usr/bin/adb",
        authorization_state="partial_unauthorized",
    )
    return result


@pytest.fixture
def mock_network_diagnostics():
    """Mock network diagnostics with sample data."""
    from samsung_diagnostic.diagnostics.network import NetworkDiagnostics, NetworkDiagnosticResult, NetworkTestResult, NetworkTestType
    
    tests = [
        NetworkTestResult(
            test_name="DNS Resolution",
            test_type=NetworkTestType.DNS,
            success=True,
            response_time_ms=15.5,
            host="google.com",
        ),
        NetworkTestResult(
            test_name="HTTPS Connectivity",
            test_type=NetworkTestType.HTTPS,
            success=True,
            response_time_ms=45.2,
            status_code=200,
            host="https://www.google.com",
        ),
    ]
    
    result = NetworkDiagnosticResult(
        tests=tests,
        internet_accessible=True,
        dns_resolving=True,
        https_accessible=True,
        default_gateway="192.168.1.1",
        dns_servers=["192.168.1.1", "8.8.8.8"],
    )
    return result


@pytest.fixture
def mock_host_info():
    """Mock host info with sample data."""
    from samsung_diagnostic.diagnostics.host import HostInfo, HostInfoResult, CPUInfo, MemoryInfo, DiskInfo
    
    result = HostInfoResult(
        os_name="Linux",
        os_version="24.04",
        os_kernel="6.8.0-31-generic",
        hostname="test-machine",
        architecture="x86_64",
        cpu=CPUInfo(
            model="Intel Core i7-12700H",
            cores=14,
            architecture="x86_64",
            frequency_mhz=2400,
        ),
        memory=MemoryInfo(
            total_bytes=33554432000,
            available_bytes=24567891000,
            used_bytes=8986541000,
            free_bytes=12345678000,
        ),
        disks=[
            DiskInfo(
                total_bytes=1000204886016,
                used_bytes=456789123000,
                free_bytes=543415763016,
                usage_percent=45.6,
                mount_point="/",
            )
        ],
        python_version="3.12.3",
    )
    return result
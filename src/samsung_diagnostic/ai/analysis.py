"""Diagnostic analysis using AI providers."""

import json
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from samsung_diagnostic.ai.ollama import OllamaProvider
from samsung_diagnostic.ai.openrouter import OpenRouterProvider


@dataclass
class AnalysisResult:
    """Result of AI analysis."""
    summary: str
    findings: List[Dict[str, Any]]
    recommendations: List[str]
    confidence: float
    provider: str
    model: str


class DiagnosticAnalyzer:
    """AI-powered diagnostic analyzer."""

    DEFAULT_SYSTEM_PROMPT = """You are an expert Android device diagnostic assistant.
Analyze diagnostic data from a Samsung Galaxy tablet connected to Ubuntu via USB.
Provide clear, actionable troubleshooting recommendations based on the evidence.
Do not speculate beyond what the data shows.
Flag any security or privacy concerns."""

    def __init__(
        self,
        ollama_provider: Optional[OllamaProvider] = None,
        openrouter_provider: Optional[OpenRouterProvider] = None,
        preferred_provider: str = "ollama",
        ollama_model: str = "llama3.1:8b",
        openrouter_model: str = "anthropic/claude-3-haiku",
    ):
        """Initialize analyzer.

        Args:
            ollama_provider: OllamaProvider instance.
            openrouter_provider: OpenRouterProvider instance.
            preferred_provider: Preferred provider ("ollama" or "openrouter").
            ollama_model: Ollama model to use.
            openrouter_model: OpenRouter model to use.
        """
        self.ollama = ollama_provider
        self.openrouter = openrouter_provider
        self.preferred_provider = preferred_provider
        self.ollama_model = ollama_model
        self.openrouter_model = openrouter_model

    def is_available(self) -> bool:
        """Check if any AI provider is available."""
        if self.preferred_provider == "ollama" and self.ollama:
            return self.ollama.is_available()
        elif self.preferred_provider == "openrouter" and self.openrouter:
            return self.openrouter.is_available()

        # Fallback to any available
        if self.ollama and self.ollama.is_available():
            return True
        if self.openrouter and self.openrouter.is_available():
            return True
        return False

    def get_available_providers(self) -> Dict[str, bool]:
        """Get status of all providers."""
        return {
            "ollama": self.ollama.is_available() if self.ollama else False,
            "openrouter": self.openrouter.is_available() if self.openrouter else False,
        }

    def analyze(
        self,
        usb_result: Optional[Dict[str, Any]] = None,
        adb_result: Optional[Dict[str, Any]] = None,
        network_result: Optional[Dict[str, Any]] = None,
        host_result: Optional[Dict[str, Any]] = None,
    ) -> Optional[AnalysisResult]:
        """Analyze diagnostic results using AI.

        Args:
            usb_result: USB diagnostic results.
            adb_result: ADB diagnostic results.
            network_result: Network diagnostic results.
            host_result: Host information results.

        Returns:
            AnalysisResult or None if no provider available.
        """
        if not self.is_available():
            return None

        # Build diagnostic context
        context = self._build_context(usb_result, adb_result, network_result, host_result)

        # Try preferred provider first
        if self.preferred_provider == "ollama" and self.ollama and self.ollama.is_available():
            return self._analyze_with_ollama(context)
        elif self.preferred_provider == "openrouter" and self.openrouter and self.openrouter.is_available():
            return self._analyze_with_openrouter(context)

        # Fallback
        if self.ollama and self.ollama.is_available():
            return self._analyze_with_ollama(context)
        if self.openrouter and self.openrouter.is_available():
            return self._analyze_with_openrouter(context)

        return None

    def _build_context(
        self,
        usb_result: Optional[Dict[str, Any]],
        adb_result: Optional[Dict[str, Any]],
        network_result: Optional[Dict[str, Any]],
        host_result: Optional[Dict[str, Any]],
    ) -> str:
        """Build diagnostic context for AI analysis."""
        parts = []

        parts.append("=== DIAGNOSTIC CONTEXT ===\n")

        if host_result:
            parts.append("HOST:")
            parts.append(f"  OS: {host_result.get('os_name', 'Unknown')}")
            parts.append(f"  Version: {host_result.get('os_version', 'Unknown')}")
            parts.append(f"  Kernel: {host_result.get('os_kernel', 'Unknown')}")
            parts.append("")

        if usb_result:
            parts.append("USB:")
            parts.append(f"  Total devices: {usb_result.get('total_devices', 0)}")
            parts.append(f"  Samsung devices: {usb_result.get('samsung_device_count', 0)}")
            for device in usb_result.get("samsung_devices", []):
                parts.append(f"    - {device.get('vendor_id')}:{device.get('product_id')}")
                parts.append(f"      Name: {device.get('product', 'Unknown')}")
            parts.append("")

        if adb_result:
            parts.append("ADB:")
            parts.append(f"  Installed: {adb_result.get('adb_installed', False)}")
            parts.append(f"  Version: {adb_result.get('adb_version', 'Unknown')}")
            parts.append(f"  Authorization: {adb_result.get('authorization_state', 'Unknown')}")
            parts.append(f"  Devices: {adb_result.get('total_devices', 0)}")
            parts.append(f"  Authorized: {adb_result.get('authorized_devices', 0)}")
            for device in adb_result.get("devices", []):
                parts.append(f"    - {device.get('serial', 'Unknown')} ({'Authorized' if device.get('authorized') else 'Unauthorized'})")
                parts.append(f"      Model: {device.get('model', 'Unknown')}")
            parts.append("")

        if network_result:
            parts.append("NETWORK:")
            parts.append(f"  Internet: {network_result.get('internet_accessible', False)}")
            parts.append(f"  DNS: {network_result.get('dns_resolving', False)}")
            parts.append(f"  HTTPS: {network_result.get('https_accessible', False)}")
            parts.append(f"  Gateway: {network_result.get('default_gateway', 'Unknown')}")
            parts.append("")

        return "\n".join(parts)

    def _analyze_with_ollama(self, context: str) -> Optional[AnalysisResult]:
        """Analyze using Ollama."""
        prompt = f"""{context}

Analyze the diagnostic data above and provide:
1. A brief summary of the device state
2. Key findings (list)
3. Specific troubleshooting recommendations
4. Confidence level (0.0-1.0)

Format as JSON with keys: summary, findings, recommendations, confidence"""

        response = self.ollama.generate(
            model=self.ollama_model,
            prompt=prompt,
            system=self.DEFAULT_SYSTEM_PROMPT,
            temperature=0.3,
        )

        if not response:
            return None

        try:
            # Try to extract JSON from response
            data = self._parse_ai_response(response)
            return AnalysisResult(
                summary=data.get("summary", ""),
                findings=data.get("findings", []),
                recommendations=data.get("recommendations", []),
                confidence=data.get("confidence", 0.5),
                provider="ollama",
                model=self.ollama_model,
            )
        except Exception:
            return None

    def _analyze_with_openrouter(self, context: str) -> Optional[AnalysisResult]:
        """Analyze using OpenRouter."""
        messages = [
            {"role": "system", "content": self.DEFAULT_SYSTEM_PROMPT},
            {"role": "user", "content": f"""{context}

Analyze the diagnostic data above and provide:
1. A brief summary of the device state
2. Key findings (list)
3. Specific troubleshooting recommendations
4. Confidence level (0.0-1.0)

Format as JSON with keys: summary, findings, recommendations, confidence"""},
        ]

        response = self.openrouter.chat_completion(
            model=self.openrouter_model,
            messages=messages,
            temperature=0.3,
        )

        if not response:
            return None

        try:
            data = self._parse_ai_response(response)
            return AnalysisResult(
                summary=data.get("summary", ""),
                findings=data.get("findings", []),
                recommendations=data.get("recommendations", []),
                confidence=data.get("confidence", 0.5),
                provider="openrouter",
                model=self.openrouter_model,
            )
        except Exception:
            return None

    def _parse_ai_response(self, response: str) -> Dict[str, Any]:
        """Parse AI response, handling potential JSON extraction."""
        # Try direct JSON parse
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # Try to find JSON in response
        import re
        json_match = re.search(r"\{.*\}", response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass

        # Fallback: create structured response from text
        return {
            "summary": response[:200],
            "findings": [],
            "recommendations": [],
            "confidence": 0.3,
        }


def main():
    """Test diagnostic analyzer."""
    from samsung_diagnostic.diagnostics.usb import USBDiagnostics
    from samsung_diagnostic.diagnostics.adb import ABDDiagnostics
    from samsung_diagnostic.diagnostics.network import NetworkDiagnostics
    from samsung_diagnostic.diagnostics.host import HostInfo

    # Run diagnostics
    usb_diag = USBDiagnostics()
    usb_result = usb_diag.run()

    adb_diag = ABDDiagnostics()
    adb_result = adb_diag.run()

    network_diag = NetworkDiagnostics()
    network_result = network_diag.run()

    host_diag = HostInfo()
    host_result = host_diag.run()

    # Convert to dicts for analysis
    analyzer = DiagnosticAnalyzer()

    if analyzer.is_available():
        result = analyzer.analyze(
            usb_result.to_dict() if usb_result else None,
            adb_result.to_dict() if adb_result else None,
            network_result.to_dict() if network_result else None,
            host_result.to_dict() if host_result else None,
        )

        if result:
            print(f"Summary: {result.summary}")
            print(f"Provider: {result.provider} ({result.model})")
            print(f"Confidence: {result.confidence}")
            print("\nFindings:")
            for finding in result.findings:
                print(f"  - {finding}")
            print("\nRecommendations:")
            for rec in result.recommendations:
                print(f"  - {rec}")
        else:
            print("Analysis failed")
    else:
        print("No AI provider available")

    return 0


if __name__ == "__main__":
    exit(main())
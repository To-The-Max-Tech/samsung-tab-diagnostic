"""OpenRouter AI provider for hosted LLM access."""

import json
import os
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from samsung_diagnostic.ai.base import AIProvider


@dataclass
class OpenRouterConfig:
    """Configuration for OpenRouter provider."""
    api_key: str
    model: str = "openai/gpt-4o-mini"
    base_url: str = "https://openrouter.ai/api/v1"
    timeout: int = 30


class OpenRouterProvider(AIProvider):
    """OpenRouter AI provider for hosted LLM access."""
    
    DEFAULT_MODEL = "openai/gpt-4o-mini"
    
    def __init__(self, config: Optional[OpenRouterConfig] = None, api_key: Optional[str] = None):
        """Initialize OpenRouter provider.
        
        Args:
            config: OpenRouterConfig object. If None, uses environment variables.
            api_key: API key (alternative to config).
        """
        if config:
            self._config = config
        else:
            self._config = OpenRouterConfig(
                api_key=api_key or os.environ.get("OPENROUTER_API_KEY", ""),
                model=os.environ.get("OPENROUTER_MODEL", self.DEFAULT_MODEL),
            )
    
    @property
    def name(self) -> str:
        return "OpenRouter"
    
    @property
    def is_available(self) -> bool:
        """Check if OpenRouter is configured with an API key.
        
        Returns:
            True if API key is set.
        """
        return bool(self._config.api_key)
    
    @property
    def model(self) -> str:
        return self._config.model
    
    def analyze(self, diagnostic_data: Dict[str, Any], max_tokens: int = 1000) -> Optional[str]:
        """Analyze diagnostic data using OpenRouter.
        
        Args:
            diagnostic_data: The diagnostic data to analyze.
            max_tokens: Maximum tokens for response.
            
        Returns:
            Analysis text or None if unavailable.
        """
        if not self.is_available:
            return None
        
        try:
            import urllib.request
            import urllib.error
            
            url = f"{self._config.base_url}/chat/completions"
            prompt = self._build_analysis_prompt(diagnostic_data)
            
            data = {
                "model": self._config.model,
                "messages": [
                    {"role": "system", "content": "You are a Samsung Galaxy Tab diagnostic assistant."},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": max_tokens,
                "temperature": 0.2,
            }
            
            req = urllib.request.Request(
                url,
                data=json.dumps(data).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {self._config.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://github.com/samdial",
                    "X-Title": "Samsung Diagnostic Assistant",
                },
                method="POST"
            )
            
            with urllib.request.urlopen(req, timeout=self._config.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
                
                if "choices" in result and result["choices"]:
                    return result["choices"][0]["message"]["content"]
            
        except Exception as e:
            self._last_error = str(e)
        
        return None
    
    def generate_troubleshooting(self, diagnosis: str, context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Generate troubleshooting recommendations via OpenRouter.
        
        Args:
            diagnosis: The diagnosis summary.
            context: Additional context.
            
        Returns:
            Troubleshooting steps or None.
        """
        return self.analyze({"diagnosis": diagnosis, "context": context or {}})
    
    def _build_analysis_prompt(self, diagnostic_data: Dict[str, Any]) -> str:
        """Build prompt for analysis.
        
        Args:
            diagnostic_data: Diagnostic information.
            
        Returns:
            Formatted prompt string.
        """
        return f"""
You are a Samsung Galaxy Tab diagnostic assistant. Analyze the following diagnostic data and provide helpful troubleshooting recommendations.

Diagnostic Data:
{json.dumps(diagnostic_data, indent=2)}

Please provide:
1. Key findings from the diagnostics
2. Likely causes for any issues detected
3. Recommended next steps for the user
4. Any warnings about what the tool cannot do

Keep your response clear, actionable, and focused on legitimate recovery options.
"""

    def check_health(self) -> Dict[str, Any]:
        """Check the health of the OpenRouter connection.
        
        Returns:
            Dictionary with health status.
        """
        status = {
            "provider": self.name,
            "available": self.is_available,
        }
        
        if not self.is_available:
            status["error"] = "API key not configured"
            return status
        
        try:
            import urllib.request
            req = urllib.request.Request(
                f"{self._config.base_url}/models",
                headers={"Authorization": f"Bearer {self._config.api_key}"},
                method="GET"
            )
            with urllib.request.urlopen(req, timeout=5) as response:
                status["models_endpoint"] = "ok"
        except Exception as e:
            status["models_endpoint"] = f"error: {e}"
        
        return status
    
    def close(self) -> None:
        """Clean up - nothing to clean for HTTP client."""
        pass
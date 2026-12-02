"""Ollama AI provider for local model inference."""

import json
import subprocess
from typing import Optional, Dict, Any, List

from samsung_diagnostic.ai.base import AIProvider


class OllamaProvider(AIProvider):
    """Ollama AI provider for local LLM inference."""
    
    DEFAULT_MODEL = "llama2"
    
    def __init__(self, model: str = DEFAULT_MODEL, base_url: str = "http://localhost:11434"):
        """Initialize Ollama provider.
        
        Args:
            model: The Ollama model to use.
            base_url: The Ollama server URL.
        """
        self._model = model
        self._base_url = base_url
        self._timeout = 30
    
    @property
    def name(self) -> str:
        return "Ollama"
    
    @property
    def is_available(self) -> bool:
        """Check if Ollama server is running and model is available.
        
        Returns:
            True if Ollama is available.
        """
        try:
            result = subprocess.run(
                ["ollama", "list"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return self._model in result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        return False
    
    @property
    def model(self) -> str:
        return self._model
    
    def analyze(self, diagnostic_data: Dict[str, Any], max_tokens: int = 1000) -> Optional[str]:
        """Analyze diagnostic data using Ollama.
        
        Args:
            diagnostic_data: The diagnostic data to analyze.
            max_tokens: Maximum tokens for response.
            
        Returns:
            Analysis text or None if unavailable.
        """
        if not self.is_available:
            return None
        
        prompt = self._build_analysis_prompt(diagnostic_data)
        
        try:
            result = subprocess.run(
                [
                    "ollama", "run", self._model,
                    "--keep_alive", "0",
                ],
                input=prompt,
                capture_output=True,
                text=True,
                timeout=self._timeout * 3
            )
            
            if result.returncode == 0:
                return result.stdout.strip()
            
        except subprocess.TimeoutExpired:
            return None
        except Exception:
            return None
        
        return None
    
    def generate_troubleshooting(self, diagnosis: str, context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Generate troubleshooting recommendations via Ollama.
        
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

    def pull_model(self) -> bool:
        """Pull the model if not available.
        
        Returns:
            True if model is now available.
        """
        try:
            subprocess.run(
                ["ollama", "pull", self._model],
                capture_output=True,
                text=True,
                timeout=300  # 5 minutes for downloading
            )
            return self.is_available
        except Exception:
            return False
    
    def list_installed_models(self) -> List[str]:
        """List all installed Ollama models.
        
        Returns:
            List of model names.
        """
        try:
            result = subprocess.run(
                ["ollama", "list"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split("\n")[1:]  # Skip header
                return [line.split()[0] for line in lines if line.strip()]
        except Exception:
            pass
        return []
    
    def close(self) -> None:
        """Clean up - nothing to clean for Ollama client."""
        pass
"""Ollama AI provider for local model integration."""

import json
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import urllib.request
import urllib.error


@dataclass
class OllamaModel:
    """Ollama model information."""
    name: str
    model: str
    modified_at: str
    size: int
    digest: str

    @property
    def size_gb(self) -> float:
        """Get size in GB."""
        return self.size / (1024 ** 3)


@dataclass
class OllamaResponse:
    """Ollama API response."""
    model: str
    created_at: str
    response: str
    done: bool
    context: Optional[List[int]] = None
    total_duration: Optional[int] = None
    load_duration: Optional[int] = None
    prompt_eval_count: Optional[int] = None
    prompt_eval_duration: Optional[int] = None
    eval_count: Optional[int] = None
    eval_duration: Optional[int] = None


class OllamaProvider:
    """Ollama API client for local AI analysis."""

    DEFAULT_HOST = "http://localhost:11434"

    def __init__(self, host: Optional[str] = None, timeout: int = 60):
        """Initialize Ollama provider.

        Args:
            host: Ollama server URL. Defaults to http://localhost:11434
            timeout: Request timeout in seconds.
        """
        self.host = host or self.DEFAULT_HOST
        self.timeout = timeout
        self._available = None

    def is_available(self) -> bool:
        """Check if Ollama server is available.

        Returns:
            True if server responds.
        """
        if self._available is not None:
            return self._available

        try:
            req = urllib.request.Request(f"{self.host}/api/tags")
            with urllib.request.urlopen(req, timeout=5) as response:
                self._available = response.status == 200
        except Exception:
            self._available = False

        return self._available

    def list_models(self) -> List[OllamaModel]:
        """List available models.

        Returns:
            List of OllamaModel objects.
        """
        try:
            req = urllib.request.Request(f"{self.host}/api/tags")
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                data = json.load(response)
                models = []
                for model_data in data.get("models", []):
                    model = OllamaModel(
                        name=model_data.get("name", ""),
                        model=model_data.get("model", ""),
                        modified_at=model_data.get("modified_at", ""),
                        size=model_data.get("size", 0),
                        digest=model_data.get("digest", ""),
                    )
                    models.append(model)
                return models
        except Exception:
            return []

    def pull_model(self, model_name: str) -> bool:
        """Pull a model from Ollama registry.

        Args:
            model_name: Name of model to pull.

        Returns:
            True if successful.
        """
        try:
            data = json.dumps({"name": model_name}).encode()
            req = urllib.request.Request(
                f"{self.host}/api/pull",
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout * 10) as response:
                # Streaming response - just check for success
                return True
        except Exception:
            return False

    def generate(
        self,
        model: str,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        top_p: float = 0.9,
    ) -> Optional[str]:
        """Generate text using a model.

        Args:
            model: Model name.
            prompt: User prompt.
            system: System prompt.
            temperature: Sampling temperature.
            top_p: Top-p sampling.

        Returns:
            Generated text or None on error.
        """
        payload = {
            "model": model,
            "prompt": prompt,
            "temperature": temperature,
            "top_p": top_p,
            "stream": False,
        }
        if system:
            payload["system"] = system

        try:
            data = json.dumps(payload).encode()
            req = urllib.request.Request(
                f"{self.host}/api/generate",
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                result = json.load(response)
                return result.get("response", "")
        except Exception:
            return None

    def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
    ) -> Optional[str]:
        """Chat with a model using messages format.

        Args:
            model: Model name.
            messages: List of message dicts with 'role' and 'content'.
            temperature: Sampling temperature.

        Returns:
            Generated response or None on error.
        """
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }

        try:
            data = json.dumps(payload).encode()
            req = urllib.request.Request(
                f"{self.host}/api/chat",
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                result = json.load(response)
                return result.get("message", {}).get("content", "")
        except Exception:
            return None


def main():
    """Test Ollama provider."""
    provider = OllamaProvider()

    if provider.is_available():
        print("Ollama is available")
        models = provider.list_models()
        for model in models:
            print(f"  - {model.name} ({model.size_gb:.1f} GB)")
    else:
        print("Ollama not available at http://localhost:11434")

    return 0


if __name__ == "__main__":
    exit(main())
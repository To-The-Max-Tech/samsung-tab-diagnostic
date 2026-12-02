"""OpenRouter AI provider for cloud model integration."""

import json
import os
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import urllib.request
import urllib.error


@dataclass
class OpenRouterModel:
    """OpenRouter model information."""
    id: str
    name: str
    description: str
    context_length: int
    pricing: Dict[str, float]
    architecture: Dict[str, Any]
    top_provider: Dict[str, Any]


@dataclass
class OpenRouterResponse:
    """OpenRouter API response."""
    id: str
    choices: List[Dict[str, Any]]
    created: int
    model: str
    usage: Dict[str, int]


class OpenRouterProvider:
    """OpenRouter API client for cloud AI analysis."""

    DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = 60,
    ):
        """Initialize OpenRouter provider.

        Args:
            api_key: OpenRouter API key. If not provided, reads from
                OPENROUTER_API_KEY environment variable.
            base_url: API base URL. Defaults to https://openrouter.ai/api/v1
            timeout: Request timeout in seconds.
        """
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        self.base_url = base_url or self.DEFAULT_BASE_URL
        self.timeout = timeout
        self._available = None

    def is_available(self) -> bool:
        """Check if API key is configured and service is reachable.

        Returns:
            True if configured and reachable.
        """
        if not self.api_key:
            return False

        if self._available is not None:
            return self._available

        try:
            req = urllib.request.Request(
                f"{self.base_url}/models",
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                self._available = response.status == 200
        except Exception:
            self._available = False

        return self._available

    def list_models(self) -> List[OpenRouterModel]:
        """List available models.

        Returns:
            List of OpenRouterModel objects.
        """
        if not self.is_available():
            return []

        try:
            req = urllib.request.Request(
                f"{self.base_url}/models",
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                data = json.load(response)
                models = []
                for model_data in data.get("data", []):
                    model = OpenRouterModel(
                        id=model_data.get("id", ""),
                        name=model_data.get("name", ""),
                        description=model_data.get("description", ""),
                        context_length=model_data.get("context_length", 0),
                        pricing=model_data.get("pricing", {}),
                        architecture=model_data.get("architecture", {}),
                        top_provider=model_data.get("top_provider", {}),
                    )
                    models.append(model)
                return models
        except Exception:
            return []

    def chat_completion(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        top_p: float = 1.0,
    ) -> Optional[str]:
        """Create a chat completion.

        Args:
            model: Model identifier (e.g., "anthropic/claude-3-opus").
            messages: List of message dicts with 'role' and 'content'.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens to generate.
            top_p: Top-p sampling.

        Returns:
            Generated response or None on error.
        """
        if not self.is_available():
            return None

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
        }
        if max_tokens:
            payload["max_tokens"] = max_tokens

        try:
            data = json.dumps(payload).encode()
            req = urllib.request.Request(
                f"{self.base_url}/chat/completions",
                data=data,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                result = json.load(response)
                choices = result.get("choices", [])
                if choices:
                    return choices[0].get("message", {}).get("content", "")
                return ""
        except urllib.error.HTTPError as e:
            # Log error details
            return None
        except Exception:
            return None

    def get_model_pricing(self, model_id: str) -> Optional[Dict[str, float]]:
        """Get pricing for a specific model.

        Args:
            model_id: Model identifier.

        Returns:
            Pricing dictionary or None.
        """
        models = self.list_models()
        for model in models:
            if model.id == model_id:
                return model.pricing
        return None


def main():
    """Test OpenRouter provider."""
    provider = OpenRouterProvider()

    if provider.is_available():
        print("OpenRouter is available")
        models = provider.list_models()
        print(f"Found {len(models)} models")
        for model in models[:5]:
            print(f"  - {model.id} ({model.context_length} ctx)")
    else:
        print("OpenRouter not available (check OPENROUTER_API_KEY)")

    return 0


if __name__ == "__main__":
    exit(main())
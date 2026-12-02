"""AI integration modules for diagnostic analysis."""

from samsung_diagnostic.ai.ollama import OllamaProvider
from samsung_diagnostic.ai.openrouter import OpenRouterProvider

__all__ = ["OllamaProvider", "OpenRouterProvider"]
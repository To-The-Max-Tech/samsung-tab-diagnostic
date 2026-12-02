"""Base class for AI providers."""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List


class AIProvider(ABC):
    """Abstract base class for AI providers."""
    
    @property
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the AI provider is available and configured."""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider name."""
        pass
    
    @abstractmethod
    def analyze(self, diagnostic_data: Dict[str, Any], max_tokens: int = 1000) -> Optional[str]:
        """Analyze diagnostic data and provide recommendations.
        
        Args:
            diagnostic_data: The diagnostic data to analyze.
            max_tokens: Maximum tokens for the response.
            
        Returns:
            Analysis text or None if unavailable.
        """
        pass
    
    @abstractmethod
    def generate_troubleshooting(self, diagnosis: str, context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Generate troubleshooting recommendations.
        
        Args:
            diagnosis: The diagnosis summary.
            context: Additional context for the recommendation.
            
        Returns:
            Troubleshooting steps or None if unavailable.
        """
        pass
    
    def check_health(self) -> Dict[str, Any]:
        """Check the health of the AI provider.
        
        Returns:
            Dictionary with health status.
        """
        return {
            "provider": self.name,
            "available": self.is_available,
        }
    
    def close(self) -> None:
        """Clean up resources."""
        pass
"""Abstract base class for LLM providers."""

from abc import ABC, abstractmethod
from typing import Optional


class BaseLLMProvider(ABC):
    """
    Abstract base class for all LLM providers.
    All providers must implement the generate() method.
    """

    def __init__(
            self,
            model_name: str,
            temperature: float = 0.7,
            max_tokens: int = 1000,
            **kwargs
    ):
        """
        Initialize LLM provider.

        Args:
            model_name: Name of the model to use
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens in response
            **kwargs: Additional provider-specific parameters
        """
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.extra_params = kwargs

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """
        Generate text from a prompt.

        Args:
            prompt: Input prompt
            **kwargs: Additional generation parameters

        Returns:
            Generated text response

        Raises:
            Exception: If generation fails
        """
        pass

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(model={self.model_name})"
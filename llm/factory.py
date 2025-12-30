"""Factory for creating LLM providers."""

from typing import Literal
from llm.base import BaseLLMProvider
from llm.ollama import OllamaProvider
from core.config import get_settings


def get_llm_provider(
        provider: Literal["ollama", "openai", "anthropic"] = None
) -> BaseLLMProvider:
    """
    Factory function to create LLM provider based on configuration.

    Args:
        provider: Override provider from config (optional)
    Returns:
        Initialized LLM provider instance
    Raises:
        ValueError: If provider is not supported

    Example:
        >>> llm = get_llm_provider()
        >>> response = llm.generate("Explain Python decorators")
    """
    settings = get_settings()

    # Use provided provider or fall back to config
    provider_name = provider or settings.llm_provider

    if provider_name == "ollama":
        return OllamaProvider(
            model_name=settings.llm_model_name,
        )

    elif provider_name == "openai":
        raise NotImplementedError("Anthropic provider not yet implemented")

    elif provider_name == "anthropic":
        raise NotImplementedError("openAI provider not yet implemented")

    else:
        raise ValueError(
            f"Unknown provider: {provider_name}. "
            f"Supported: ollama, openai, anthropic"
        )
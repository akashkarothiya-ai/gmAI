"""Ollama LLM provider implementation."""

import subprocess
from typing import Optional
from llm.base import BaseLLMProvider


class OllamaProvider(BaseLLMProvider):
    """
    Ollama provider for local LLM inference.
    Uses subprocess to call the 'ollama' CLI.
    """

    def __init__(
            self,
            model_name: str = "mistral",
            **kwargs
    ):
        """
        Initialize Ollama provider.
        """
        super().__init__(model_name, **kwargs)

    def generate(self, prompt: str, **kwargs) -> str:
        """
        Generate text using Ollama CLI.

        Args:
            prompt: Input prompt
        Returns:
            Generated text
        Raises:
            RuntimeError: If ollama command fails
        """
        try:
            result = subprocess.run(
                ["ollama", "run", self.model_name],
                input=prompt.encode("utf-8"),
                capture_output=True,
                timeout=60 # seconds
            )

            if result.returncode != 0:
                error_msg = result.stderr.decode("utf-8", errors="ignore").strip()
                raise RuntimeError(f"Ollama command failed: {error_msg}")

            return result.stdout.decode("utf-8", errors="ignore").strip()

        except subprocess.TimeoutExpired:
            raise RuntimeError(f"Ollama generation timed out after 60 seconds")
        except FileNotFoundError:
            raise RuntimeError(
                "Ollama CLI not found. Please install it: https://ollama.ai"
            )
        except Exception as e:
            raise RuntimeError(f"Ollama generation failed: {str(e)}")
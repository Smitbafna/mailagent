"""Base provider interface for mailagent LLM providers."""

from __future__ import annotations

import abc
import logging
from typing import Any

from mailagent.classification.models import EmailClassification
from mailagent.email.models import ParsedEmail

logger = logging.getLogger(__name__)


class ProviderError(Exception):
    """Base exception for provider-related errors."""


class ProviderTimeout(ProviderError):
    """Exception raised when a provider times out."""


class RateLimitError(ProviderError):
    """Exception raised when provider rate limit is exceeded."""


class Provider(abc.ABC):
    """Abstract base class for LLM email classification providers.

    Subclasses must implement the `classify` method and provide
    provider identity through `name` and `model_name` class attributes.
    """

    name: str = "base"
    model_name: str | None = None

    @abc.abstractmethod
    def classify(self, email: ParsedEmail) -> EmailClassification:
        """Classify an email using this provider.

        Args:
            email: The parsed email to classify.

        Returns:
            A validated EmailClassification instance.

        Raises:
            ProviderError: If classification fails for any reason.
            ProviderTimeout: If the provider times out.
            RateLimitError: If the provider rate limit is exceeded.
        """
        ...

    def validate_config(self, config: dict[str, Any]) -> bool:
        """Validate provider configuration.

        Args:
            config: Provider configuration dictionary.

        Returns:
            True if configuration is valid, False otherwise.
        """
        return bool(config)

    def get_provider_info(self) -> dict[str, str]:
        """Get provider identity information.

        Returns:
            Dictionary with provider name and model.
        """
        return {
            "name": self.name,
            "model": str(self.model_name) if self.model_name else "unknown",
        }

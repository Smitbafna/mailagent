"""Classification engine for mailagent."""

from __future__ import annotations

import logging

from mailagent.classification.fallback import classify_email as fallback_classify
from mailagent.classification.models import EmailClassification
from mailagent.email.models import ParsedEmail
from mailagent.providers.base import (
    Provider,
    ProviderError,
    ProviderTimeout,
    RateLimitError,
)

logger = logging.getLogger(__name__)


class ClassificationResult:
    """Result of email classification with source metadata."""

    def __init__(self, classification: EmailClassification, source: str) -> None:
        self.classification = classification
        self.source = source

    def __repr__(self) -> str:
        return f"ClassificationResult(category={self.classification.category!r}, source={self.source!r})"


class ClassificationEngine:
    """Engine that classifies emails using LLM provider with keyword fallback."""

    def __init__(
        self,
        *,
        provider_name: str | None = None,
        fallback_enabled: bool = True,
    ) -> None:
        self.provider_name = provider_name
        self.fallback_enabled = fallback_enabled
        self._provider: Provider | None = None
        self._provider_map: dict[str, type[Provider]] = {}

    def register_provider(self, name: str, provider_cls: type[Provider]) -> None:
        self._provider_map[name] = provider_cls
        logger.debug("Registered provider: %s", name)

    def set_provider(self, provider: Provider) -> None:
        self._provider = provider
        logger.debug("Set active provider: %s", type(provider).__name__)

    def classify(self, email: ParsedEmail) -> ClassificationResult:
        if self._provider is not None:
            try:
                classification = self._provider.classify(email)
                if not isinstance(classification, EmailClassification):
                    raise TypeError(
                        f"Provider did not return EmailClassification, got {type(classification)}"
                    )
                logger.debug(
                    "Classification using LLM provider: %s", self._provider_name
                )
                return ClassificationResult(
                    classification=classification,
                    source="llm",
                )
            except (ProviderError, ProviderTimeout, RateLimitError) as exc:
                logger.warning(
                    "LLM provider failed: %s, falling back to keyword classifier",
                    exc,
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Unexpected error from LLM provider: %s, falling back to keyword classifier",
                    exc,
                )

        if self.fallback_enabled:
            classification = fallback_classify(email)
            logger.info("Using keyword fallback classifier")
            return ClassificationResult(
                classification=classification,
                source="fallback",
            )

        msg = "No classification provider available and fallback is disabled"
        logger.error(msg)
        raise ProviderError(msg)

    def classify_with_provider(
        self, email: ParsedEmail, provider_name: str
    ) -> ClassificationResult:
        provider_cls = self._provider_map.get(provider_name)
        if provider_cls is None:
            msg = f"Unknown provider: {provider_name}"
            logger.error(msg)
            raise ProviderError(msg)

        provider = provider_cls()
        self.set_provider(provider)

        try:
            classification = provider.classify(email)
            if not isinstance(classification, EmailClassification):
                raise TypeError(
                    f"Provider {provider_name} did not return EmailClassification"
                )
            return ClassificationResult(
                classification=classification,
                source="llm",
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Provider %s failed: %s, falling back to keyword classifier",
                provider_name,
                exc,
            )
            from mailagent.classification.fallback import classify_email as fb_classify

            fallback_classification = fb_classify(email)
            return ClassificationResult(
                classification=fallback_classification,
                source="fallback",
            )

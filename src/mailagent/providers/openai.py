"""OpenAI provider for mailagent classification."""

from __future__ import annotations

import logging
import os
from typing import Any

from mailagent.classification.models import EmailClassification
from mailagent.email.models import ParsedEmail
from mailagent.providers.base import (
    Provider,
    ProviderError,
)

logger = logging.getLogger(__name__)

name = "openai"
model_name: str | None = None


class OpenAIProvider(Provider):
    """OpenAI provider for LLM-based email classification."""

    def __init__(
        self, *, model_name: str | None = None, timeout: float | None = None
    ) -> None:
        self.model_name = model_name or os.environ.get("OPENAI_MODEL")
        self.timeout = timeout or float(os.environ.get("OPENAI_TIMEOUT", "30"))

        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            msg = "OPENAI_API_KEY environment variable not set"
            logger.error(msg)
            raise ProviderError(msg)

        # Lazy import openai - it's an optional dependency
        import openai

        openai.api_key = api_key
        if self.model_name:
            logger.debug("Using OpenAI model: %s", self.model_name)

    def validate_config(self, config: dict[str, Any]) -> bool:
        if "model" in config:
            self.model_name = config["model"]
        if "timeout" in config:
            try:
                self.timeout = float(config["timeout"])
                if self.timeout <= 0:
                    raise ValueError("Timeout must be positive")
            except (ValueError, TypeError) as exc:
                logger.warning("Invalid timeout config: %s", exc)
                raise ProviderError(f"Invalid timeout: {exc}") from exc
        return bool(self.model_name)

    def get_provider_info(self) -> dict[str, str]:
        return {"name": self.name, "model": self.model_name or "unknown"}

    def classify(self, email: ParsedEmail) -> EmailClassification:
        if not self.model_name:
            msg = "No OpenAI model configured"
            logger.error(msg)
            raise ProviderError(msg)

        from mailagent.classification.prompts import build_classification_prompt

        body = email.text_body or ""
        if not body and email.html_body:
            import re

            body = re.sub(r"<[^>]+>", " ", email.html_body)
            body = re.sub(r"\s+", " ", body).strip()

        has_content = bool(email.subject or email.sender)

        if not has_content or not body:
            from mailagent.classification.prompts import MINIMAL_PROMPT_TEMPLATE

            safe_subject = (email.subject or "").replace("{", "{{").replace("}", "}}")
            safe_from = (email.sender or "").replace("{", "{{").replace("}", "}}")
            return MINIMAL_PROMPT_TEMPLATE.format(
                subject=safe_subject, from_=safe_from, body=safe_from
            )

        return build_classification_prompt(
            subject=email.subject or "",
            from_=email.sender or "",
            to=", ".join(email.to) if email.to else None,
            date=str(email.date) if email.date else "",
            body=body,
            minimal=False,
        )

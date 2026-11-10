"""Email classification models for mailagent."""

from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel, field_validator


class EmailClassification(BaseModel):
    """Structured classification result for an email.

    Attributes:
        category: Email category (work, personal, newsletter, notification,
            promotion, support, spam, other).
        intent: Primary purpose or intent of the email.
        confidence: Confidence score in the classification (0.0 to 1.0).
        urgency: Urgency level (low, normal, high, critical).
        summary: Brief summary of the email content.
        requires_reply: Whether a reply is expected or needed.
        labels: Additional tags/labels for the email.
    """

    # Valid categories and urgency levels
    CATEGORIES: ClassVar[list[str]] = [
        "work",
        "personal",
        "newsletter",
        "notification",
        "promotion",
        "support",
        "spam",
        "other",
    ]
    URGENCY_LEVELS: ClassVar[list[str]] = ["low", "normal", "high", "critical"]

    category: str
    intent: str
    confidence: float
    urgency: str
    summary: str
    requires_reply: bool
    labels: list[str] = []

    # Validated value sets
    _valid_categories: ClassVar[set[str]] = set(CATEGORIES)
    _valid_urgency: ClassVar[set[str]] = set(URGENCY_LEVELS)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        """Validate that category is one of the allowed values."""
        if v not in cls._valid_categories:
            msg = f"Invalid category '{v}'. Must be one of: {', '.join(cls.CATEGORIES)}"
            raise TypeError(msg)
        return v

    @field_validator("urgency")
    @classmethod
    def validate_urgency(cls, v: str) -> str:
        """Validate that urgency is one of the allowed values."""
        if v not in cls._valid_urgency:
            msg = (
                f"Invalid urgency '{v}'. Must be one of: "
                f"{', '.join(cls.URGENCY_LEVELS)}"
            )
            raise TypeError(msg)
        return v

    @field_validator("confidence")
    @classmethod
    def validate_confidence_range(cls, v: float) -> float:
        """Validate that confidence is between 0.0 and 1.0 inclusive."""
        if v < 0.0 or v > 1.0:
            msg = "Confidence must be between 0.0 and 1.0, got: {v}"
            raise TypeError(msg)
        return v

    @field_validator("labels", mode="after")
    @classmethod
    def validate_labels_is_list(cls, v) -> list[str]:
        """Ensure labels is a list of strings."""
        if not isinstance(v, list):
            msg = "Labels must be a list"
            raise TypeError(msg)
        return v

    def model_validate_json(cls, json_string: str) -> EmailClassification:
        """Validate from JSON string, applying constrained values."""
        data = super().model_validate_json(json_string)
        return data

    def model_dump(self, *args, **kwargs) -> dict:
        """Dump model values, ensuring labels is always a list."""
        kwargs.setdefault(
            "include",
            {
                "category",
                "intent",
                "confidence",
                "urgency",
                "summary",
                "requires_reply",
            },
        )
        result = super().model_dump(*args, **kwargs)
        if "labels" not in result:
            result["labels"] = []
        return result

    def __str__(self) -> str:
        """Return a human-readable string representation."""
        return (
            f"EmailClassification(category={self.category!r}, "
            f"intent={self.intent!r}, confidence={self.confidence:.2f}, "
            f"urgency={self.urgency!r})"
        )

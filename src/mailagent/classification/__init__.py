"""Classification engine for mailagent."""

from mailagent.classification.engine import ClassificationEngine
from mailagent.classification.fallback import classify_email
from mailagent.classification.models import EmailClassification
from mailagent.classification.prompts import build_classification_prompt

__all__ = [
    "ClassificationEngine",
    "EmailClassification",
    "build_classification_prompt",
    "classify_email",
]

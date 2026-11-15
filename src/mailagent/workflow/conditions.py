"""Condition evaluation logic for the workflow engine."""

from __future__ import annotations

from mailagent.classification.models import EmailClassification
from mailagent.email.models import ParsedEmail
from mailagent.workflow.models import ConditionSpec


def evaluate_condition(
    condition: ConditionSpec,
    email: ParsedEmail,
    classification: EmailClassification | None = None,
) -> bool:
    """Evaluate a single condition against a parsed email and optional classification."""
    if condition.category is not None:
        if condition.category != classification.category:
            return False
    if condition.intent is not None:
        if condition.intent.lower() not in classification.intent.lower():
            return False
    if condition.urgency is not None:
        if condition.urgency != classification.urgency:
            return False
    if condition.confidence is not None:
        if classification.confidence < condition.confidence:
            return False
    if condition.requires_reply is not None:
        if condition.requires_reply != classification.requires_reply:
            return False
    if condition.labels is not None:
        if not condition.labels:
            pass
        else:
            if not all(label in classification.labels for label in condition.labels):
                return False
    if condition.sender is not None:
        if email.sender is None or condition.sender.lower() != email.sender.lower():
            return False
    if condition.recipient is not None:
        if not any(
            condition.recipient.lower() == recipient.lower() for recipient in email.to
        ):
            return False
    if condition.subject_contains is not None:
        subject = (email.subject or "").lower()
        if condition.subject_contains.lower() not in subject:
            return False
    if condition.subject_matches is not None:
        import re

        try:
            pattern = re.compile(condition.subject_matches, re.IGNORECASE)
        except re.error:
            return False
        subject = email.subject or ""
        if not pattern.search(subject):
            return False
    if condition.body_contains is not None:
        text = (email.text_body or "").lower()
        if condition.body_contains.lower() not in text:
            return False
    return True


def evaluate_all(
    conditions: list[ConditionSpec],
    email: ParsedEmail,
    classification: EmailClassification | None = None,
) -> bool:
    """Evaluate all conditions with AND logic."""
    return all(evaluate_condition(c, email, classification) for c in conditions)


def evaluate_any(
    condition_groups: list[list[ConditionSpec]],
    email: ParsedEmail,
    classification: EmailClassification | None = None,
) -> bool:
    """Evaluate OR groups of conditions. Returns True if any group fully matches."""
    for group in condition_groups:
        if all(evaluate_condition(c, email, classification) for c in group):
            return True
    return False


def evaluate_workflow_conditions(
    conditions: WorkflowConditions,
    email: ParsedEmail,
    classification: EmailClassification | None = None,
) -> bool:
    """Evaluate a WorkflowConditions container."""
    if conditions.any:
        if evaluate_any(conditions.any, email, classification):
            return True
    return evaluate_all(conditions.all, email, classification)


def _match_category(
    condition: ConditionSpec, classification: EmailClassification
) -> bool:
    """Check if category matches."""
    return (
        condition.category is not None and condition.category == classification.category
    )


def _match_intent(
    condition: ConditionSpec, classification: EmailClassification
) -> bool:
    """Check if intent contains the specified substring."""
    if condition.intent is None:
        return True
    return condition.intent.lower() in classification.intent.lower()


def _match_urgency(
    condition: ConditionSpec, classification: EmailClassification
) -> bool:
    """Check if urgency matches."""
    return condition.urgency is not None and condition.urgency == classification.urgency


def _match_confidence(
    condition: ConditionSpec, classification: EmailClassification
) -> bool:
    """Check if confidence meets the threshold."""
    if condition.confidence is None:
        return True
    return classification.confidence >= condition.confidence


def _match_requires_reply(
    condition: ConditionSpec, classification: EmailClassification
) -> bool:
    """Check if requires_reply matches."""
    return (
        condition.requires_reply is not None
        and condition.requires_reply == classification.requires_reply
    )


def _match_labels(
    condition: ConditionSpec, classification: EmailClassification
) -> bool:
    """Check if labels contain all specified labels."""
    if not condition.labels:
        return True
    return all(label in classification.labels for label in condition.labels)


def _match_sender(condition: ConditionSpec, email: ParsedEmail) -> bool:
    """Check if sender matches."""
    if condition.sender is None:
        return True
    return condition.sender.lower() == email.sender.lower() if email.sender else False


def _match_recipient(condition: ConditionSpec, email: ParsedEmail) -> bool:
    """Check if recipient matches."""
    if not condition.recipient:
        return True
    return any(
        condition.recipient.lower() == recipient.lower() for recipient in email.to
    )


def _match_subject_contains(condition: ConditionSpec, email: ParsedEmail) -> bool:
    """Check if subject contains the specified string."""
    if condition.subject_contains is None:
        return True
    subject = email.subject or ""
    return condition.subject_contains.lower() in subject.lower()


def _match_subject_matches(condition: ConditionSpec, email: ParsedEmail) -> bool:
    """Check if subject matches the specified regular expression."""
    if condition.subject_matches is None:
        return True
    import re

    try:
        pattern = re.compile(condition.subject_matches, re.IGNORECASE)
    except re.error:
        return False
    subject = email.subject or ""
    return pattern.search(subject) is not None


def _match_body_contains(condition: ConditionSpec, email: ParsedEmail) -> bool:
    """Check if body text contains the specified keyword or phrase."""
    if condition.body_contains is None:
        return True
    text = email.text_body or ""
    return condition.body_contains.lower() in text.lower()

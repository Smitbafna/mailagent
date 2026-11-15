from __future__ import annotations

from typing import Any

from mailagent.classification.models import EmailClassification
from mailagent.email.models import ParsedEmail
from mailagent.workflow.models import (
    ConditionSpec,
    Workflow,
    WorkflowConditions,
    WorkflowMatch,
)


def evaluate_workflows(
    workflows: list[Workflow],
    email: ParsedEmail,
    classification: EmailClassification | None = None,
    classification_source: str | None = None,
) -> WorkflowMatch:
    """Evaluate workflows in order and return the first match.

    Workflows are evaluated in the configured order. Disabled workflows are
    skipped. The first matching workflow wins; subsequent workflows are not
    evaluated.

    Args:
        workflows: List of workflows to evaluate, in configured order.
        email: The parsed email to match against.
        classification: The email classification, if available.
        classification_source: Source of the classification (e.g., 'llm', 'fallback').

    Returns:
        A WorkflowMatch result containing the match status and details.
    """
    for workflow in workflows:
        # Skip disabled workflows
        if not workflow.enabled:
            continue

        # Evaluate conditions
        matched, match_reason, matched_conditions = _evaluate_conditions(
            workflow.conditions, email, classification
        )

        if matched:
            # Return the first matching workflow with its action plan
            return WorkflowMatch(
                matched=True,
                workflow_name=workflow.name,
                action_plan=workflow.actions,
                match_reason=match_reason,
                classification_source=classification_source,
                matched_conditions=matched_conditions,
            )

    # No workflow matched
    return WorkflowMatch.no_match(classification_source=classification_source)


def _evaluate_conditions(
    conditions: WorkflowConditions,
    email: ParsedEmail,
    classification: EmailClassification | None = None,
) -> tuple[bool, str, dict[str, Any]]:
    """Evaluate workflow conditions and return match status, reason, and details.

    Args:
        conditions: The workflow conditions to evaluate.
        email: The parsed email.
        classification: The email classification, if available.

    Returns:
        A tuple of (matched, match_reason, matched_conditions).
    """
    matched_conditions: dict[str, Any] = {}

    # Default AND logic: all conditions in 'all' must match
    if conditions.all:
        all_matched = True
        for condition in conditions.all:
            result = _condition_matches(condition, email, classification)
            matched_conditions[condition.__class__.__name__] = result
            if not result:
                all_matched = False
                break
        if all_matched:
            return True, "All conditions matched", matched_conditions
        # Build a concise reason for which condition failed
        failed = [
            c.__class__.__name__
            for c in conditions.all
            if not matched_conditions.get(c.__class__.__name__, True)
        ]
        reason = f"Condition failed: {', '.join(failed)}"
        return False, reason, matched_conditions

    # Check OR groups: any group in 'any' satisfying the condition
    if conditions.any:
        for i, group in enumerate(conditions.any):
            group_matched = True
            group_details: dict[str, Any] = {}
            for condition in group:
                result = _condition_matches(condition, email, classification)
                group_details[condition.__class__.__name__] = result
                if not result:
                    group_matched = False
                    break
            if group_matched:
                return True, f"OR group {i + 1} matched", matched_conditions
            # Track which conditions in this group failed
            failed = [
                c.__class__.__name__
                for c in group
                if not group_details.get(c.__class__.__name__, True)
            ]
            matched_conditions.update(group_details)

        reason = "No OR group matched"
        return False, reason, matched_conditions

    # No conditions defined - this is a match (empty conditions)
    return True, "No conditions defined", matched_conditions


def _condition_matches(
    condition: ConditionSpec,
    email: ParsedEmail,
    classification: EmailClassification | None = None,
) -> bool:
    """Check if a single condition matches the email and classification.

    Args:
        condition: The condition to evaluate.
        email: The parsed email.
        classification: The email classification, if available.

    Returns:
        True if the condition matches, False otherwise.
    """
    # Classification conditions (require classification)
    if (
        condition.category is not None
        or condition.intent is not None
        or condition.urgency is not None
        or condition.confidence is not None
        or condition.requires_reply is not None
        or condition.labels is not None
    ):
        if classification is None:
            # No classification available, condition cannot match
            return False

    # Check classification-based conditions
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
            pass  # empty labels means no constraint
        else:
            if not all(label in classification.labels for label in condition.labels):
                return False

    # Email-based conditions (work on parsed email directly)
    if condition.sender is not None:
        if condition.sender.lower() != (email.sender or "").lower():
            return False

    if condition.recipient is not None:
        if not any(
            condition.recipient.lower() == recipient.lower() for recipient in email.to
        ):
            return False

    if condition.subject_contains is not None:
        subject = email.subject or ""
        if condition.subject_contains.lower() not in subject.lower():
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
        text = email.text_body or ""
        if condition.body_contains.lower() not in text.lower():
            return False

    return True

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from mailagent.classification.models import EmailClassification


class ConditionSpec(BaseModel):
    """A single validated condition for workflow matching."""

    category: str | None = Field(
        None, description="Email category must equal this value"
    )
    intent: str | None = Field(
        None, description="Email intent must contain this substring"
    )
    urgency: str | None = Field(None, description="Email urgency must equal this value")
    confidence: float | None = Field(
        None, description="Email confidence must be >= this threshold"
    )
    requires_reply: bool | None = Field(
        None, description="Whether email requires reply must match this boolean"
    )
    labels: list[str] | None = Field(
        None, description="Email labels must contain all of these labels"
    )
    sender: str | None = Field(None, description="Sender email must match this address")
    recipient: str | None = Field(
        None, description="Recipient email must match this address"
    )
    subject_contains: str | None = Field(
        None, description="Subject must contain this string"
    )
    subject_matches: str | None = Field(
        None, description="Subject must match this regular expression"
    )
    body_contains: str | None = Field(
        None, description="Body text must contain this keyword or phrase"
    )
    model_config = {"extra": "forbid"}

    @field_validator("urgency")
    @classmethod
    def validate_urgency_value(cls, v: str | None) -> str | None:
        """Validate urgency is one of the allowed values."""
        if v is None:
            return v
        valid = EmailClassification.URGENCY_LEVELS
        if v not in valid:
            raise ValueError(
                f"Invalid urgency '{v}'. Must be one of: {', '.join(sorted(valid))}"
            )
        return v

    @field_validator("category")
    @classmethod
    def validate_category_value(cls, v: str | None) -> str | None:
        """Validate category is one of the allowed values."""
        if v is None:
            return v
        valid = EmailClassification.CATEGORIES
        if v not in valid:
            raise ValueError(
                f"Invalid category '{v}'. Must be one of: {', '.join(sorted(valid))}"
            )
        return v

    @field_validator("labels")
    @classmethod
    def validate_labels_is_list(cls, v: list[str] | None) -> list[str] | None:
        """Ensure labels is a list of strings."""
        if v is None:
            return v
        if not isinstance(v, list):
            raise TypeError("Labels must be a list")
        return v


class WorkflowConditions(BaseModel):
    """Container for workflow conditions, supporting AND/OR groupings."""

    all: list[WorkflowConditions] = Field(
        default_factory=list, description="Conditions that must all match (AND)"
    )
    any: list[list[WorkflowConditions]] = Field(
        default_factory=list, description="OR groups"
    )
    model_config = {"extra": "forbid"}


class ActionSpec(BaseModel):
    """Declarative specification for a single action."""

    type: str = Field(..., description="Action type: reply, ignore, notify, or webhook")
    label: str | None = Field(
        None, description="Optional user-defined label for the action"
    )
    config: dict[str, Any] = Field(
        default_factory=dict, description="Action-specific configuration"
    )

    @field_validator("type")
    @classmethod
    def validate_action_type(cls, v: str) -> str:
        allowed = {"reply", "ignore", "notify", "webhook"}
        if v not in allowed:
            msg = f"Unknown action type \\{v}\\. Must be one of: {chr(44).join(sorted(allowed))}"
            raise ValueError(msg)
        return v

    model_config = {"extra": "forbid"}


class Workflow(BaseModel):
    """A workflow to evaluate against a parsed email and its classification."""

    name: str = Field(..., description="Unique workflow name within an inbox")
    enabled: bool = Field(True, description="Whether the workflow is active")
    conditions: WorkflowConditions = Field(
        default_factory=WorkflowConditions, description="Condition configuration"
    )
    actions: list[ActionSpec] = Field(
        default_factory=list,
        description="Ordered list of declarative action specifications",
    )
    model_config = {"extra": "forbid"}


class WorkflowMatch(BaseModel):
    """Result of evaluating a workflow against a parsed email and classification."""

    matched: bool = Field(False, description="Whether a workflow matched")
    workflow_name: str | None = Field(
        None, description="Name of the matched workflow, if any"
    )
    action_plan: list[ActionSpec] = Field(
        default_factory=list,
        description="Declarative action plan from the matched workflow",
    )
    match_reason: str = Field(
        "", description="Concise reason for the match or no-match"
    )
    classification_source: str | None = Field(
        None, description="Classification source from M2 (e.g., \\llm\\, \\fallback\\)"
    )
    matched_conditions: dict[str, Any] = Field(
        default_factory=dict, description="Which conditions matched"
    )
    model_config = {"extra": "forbid"}

    @classmethod
    def no_match(
        cls, match_reason="No matching workflow found", classification_source=None
    ):
        """Create a no-match result."""
        return cls(
            matched=False,
            workflow_name=None,
            action_plan=[],
            match_reason=match_reason,
            classification_source=classification_source,
            matched_conditions={},
        )


__all__ = [
    "ActionSpec",
    "ConditionSpec",
    "Workflow",
    "WorkflowConditions",
    "WorkflowMatch",
]

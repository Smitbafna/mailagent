"""Action result model for mailagent M4."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ActionResult(BaseModel):
    """Structured result of action execution.

    Safe for logs: does not include email bodies, API keys, SMTP credentials,
    or webhook secrets in any field or metadata.
    """

    success: bool = Field(description="Whether the action completed successfully")
    action_type: str = Field(
        description="The type of action executed (reply, ignore, notify, webhook)"
    )
    message: str = Field(description="Human-readable result message")
    error_code: str | None = Field(
        default=None,
        description="Optional error code if the action failed",
    )
    metadata: dict[str, str | number | bool | None] = Field(
        default_factory=dict,
        description="Optional metadata safe for logs (no secrets or email bodies)",
    )

    model_config = {"extra": "forbid"}

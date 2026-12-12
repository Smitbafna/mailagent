from __future__ import annotations

"""Common action interface for mailagent M4."""

from typing import Any

from mailagent.actions.models import ActionResult
from mailagent.email.models import ParsedEmail
from mailagent.classification.models import EmailClassification
from mailagent.workflow.models import WorkflowMatch

ActionType = str


class ActionContext:
    """Context passed to action handlers for execution.

    Contains the email data, classification, workflow match information,
    and configuration needed to execute an action.
    """

    def __init__(
        self,
        *,
        email: ParsedEmail,
        classification: EmailClassification,
        workflow_match: WorkflowMatch,
        config: Any,
        smtp_config: dict[str, Any] | None = None,
        webhook_config: dict[str, Any] | None = None,
    ) -> None:
        self.email = email
        self.classification = classification
        self.workflow_match = workflow_match
        self.config = config
        self.smtp_config = smtp_config
        self.webhook_config = webhook_config


class ActionHandler:
    """Interface for an action type handler."""

    action_type: str

    def execute(self, context: ActionContext) -> ActionResult:
        """Execute the action with the given context.

        Args:
            context: The execution context containing email, classification,
                     workflow match, and configuration.

        Returns:
            An ActionResult describing the outcome of the action execution.
        """
        raise NotImplementedError(subclass=True)


def create_result(
    *,
    success: bool,
    action_type: ActionType,
    message: str,
    error_code: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> ActionResult:
    """Helper to create an ActionResult with consistent formatting.

    Args:
        success: Whether the action completed successfully.
        action_type: The type of action executed.
        message: Human-readable result message.
        error_code: Optional error code if the action failed.
        metadata: Optional metadata safe for logs.

    Returns:
        A validated ActionResult instance.
    """
    return ActionResult(
        success=success,
        action_type=action_type,
        message=message,
        error_code=error_code,
        metadata=metadata or {},
    )

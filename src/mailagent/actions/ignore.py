"""Ignore action handler for mailagent M4.

The "ignore" action means:
- Mark the message as handled by mailagent in its execution state.
- Do not send a reply.
- Do not delete the email.
- Do not permanently remove or move the message.

For M4, if the email backend has no message-flagging or state interface,
implement a safe local execution result and document the limitation.
"""

from __future__ import annotations

from mailagent.actions.base import ActionContext, ActionHandler, create_result
from mailagent.actions.models import ActionResult
from mailagent.classification.models import EmailClassification
from mailagent.email.models import ParsedEmail

logger = logging.getLogger(__name__)


@register_handler
class IgnoreHandler(ActionHandler):
    """Handler for the 'ignore' action type."""

    action_type = "ignore"

    def execute(
        self,
        context: ActionContext,
        action_config: dict[str, any],
        dry_run: bool = True,
    ) -> ActionResult:
        """Execute the ignore action.

        Marks the email as handled by mailagent without sending a reply,
        deleting, or moving the message.

        Args:
            context: The execution context with email, classification, config, etc.
            action_config: Configuration dict for the ignore action (unused).
            dry_run: Always a no-op for ignore; the result documents the action.

        Returns:
            An ActionResult indicating the ignore action was recorded.
        """
        # Record that the email was handled/ignored by mailagent
        # without sending a reply, deleting, or moving the message.
        # If the email backend later adds a state-flagging interface, this
        # is where it would be integrated.

        metadata: dict[str, str | int | bool | None] = {
            "action": "ignore",
            "email_id": context.email.message_id or "",
            "workflow": context.workflow_match.workflow_name or "",
        }

        return create_result(
            success=True,
            action_type=self.action_type,
            message="Email marked as ignored (no reply, no delete, no move)",
            metadata=metadata,
        )

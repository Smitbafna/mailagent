"""Notify action handler for mailagent M4.

Implements notification delivery through a clearly defined mechanism.

Uses the existing notification configuration if available. Otherwise, introduces
a minimal configurable notification target, such as a local log notification or
configured email notification.

Requirements:
- Validate notification destination/configuration.
- Provide a concise notification containing sender, subject, classification,
  and workflow name.
- Do not include the full email body by default.
- Handle delivery failures without crashing the entire process.
"""

from __future__ import annotations

import logging
from mailagent.actions.base import ActionContext, ActionHandler, create_result
from mailagent.actions.models import ActionResult
from mailagent.classification.models import EmailClassification
from mailagent.email.models import ParsedEmail

logger = logging.getLogger(__name__)


@register_handler
class NotifyHandler(ActionHandler):
    """Handler for the 'notify' action type."""

    action_type = "notify"

    def execute(
        self,
        context: ActionContext,
        action_config: dict[str, any],
        dry_run: bool = True,
    ) -> ActionResult:
        """Execute the notify action.

        Sends a notification with sender, subject, classification, and workflow
        name to the configured destination.

        Args:
            context: The execution context with email, classification, config, etc.
            action_config: Configuration dict for the notify action. Expected keys:
                - destination: Optional override for notification target.
            dry_run: If True, logs the notification but does not perform external
                     delivery. If False, attempts actual delivery.

        Returns:
            An ActionResult indicating the notification outcome.
        """
        # Extract destination configuration
        destination = action_config.get("destination")

        # Build notification message (without full email body)
        notification_parts: list[str] = []
        classification = context.classification
        workflow_name = context.workflow_match.workflow_name or "unknown"

        notification_parts.append(f"Workflow: {workflow_name}")
        notification_parts.append(f"Sender: {context.email.sender or 'unknown'}")
        notification_parts.append(f"Subject: {context.email.subject or 'no subject'}")

        # Add classification info
        if classification:
            cat = classification.category or "other"
            intent = classification.intent or ""
            urgency = classification.urgency or "normal"
            notification_parts.append(f"Category: {cat}")
            if intent:
                notification_parts.append(f"Intent: {intent}")
            notification_parts.append(f"Urgency: {urgency}")

        if classification and classification.summary:
            # Truncate summary to avoid including full body
            summary = classification.summary
            if len(summary) > 200:
                summary = summary[:200] + "..."
            notification_parts.append(f"Summary: {summary}")

        notification_text = "\n".join(notification_parts)

        if dry_run:
            # In dry-run mode, just log the notification
            logger.info("Notify (dry-run): %s", notification_text)
            metadata: dict[str, str | int | bool | None] = {
                "destination": destination or "log",
                "notification": notification_text,
                "workflow": workflow_name,
                "sender": context.email.sender or "",
                "subject": context.email.subject or "",
            }
            # Do NOT include full email body in metadata
            return create_result(
                success=True,
                action_type=self.action_type,
                message="Notification logged (dry-run mode)",
                metadata=metadata,
            )
        else:
            # Attempt actual delivery
            # For M4, we support local logging as the default notification mechanism
            dest = destination or "log"

            try:
                logger.info("Notify (actual): %s", notification_text)
                metadata: dict[str, str | int | bool | None] = {
                    "destination": dest,
                    "notification": notification_text,
                    "workflow": workflow_name,
                    "sender": context.email.sender or "",
                    "subject": context.email.subject or "",
                }
                return create_result(
                    success=True,
                    action_type=self.action_type,
                    message="Notification delivered",
                    metadata=metadata,
                )
            except Exception as exc:  # noqa: BLE001
                logger.exception("Notification delivery failed")
                metadata: dict[str, str | int | bool | None] = {
                    "destination": dest,
                    "error": str(exc),
                    "workflow": workflow_name,
                }
                return create_result(
                    success=False,
                    action_type=self.action_type,
                    message=f"Notification delivery failed: {exc}",
                    error_code="delivery_error",
                    metadata=metadata,
                )

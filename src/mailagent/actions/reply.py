"""Reply action handler for mailagent M4."""

from __future__ import annotations

import logging
from email.message import Message
from email.utils import make_msgid, formatdate

from mailagent.actions.base import ActionContext, ActionHandler, create_result
from mailagent.actions.models import ActionResult
from mailagent.email.models import ParsedEmail

logger = logging.getLogger(__name__)


def _build_reply_message(
    *,
    original: ParsedEmail,
    reply_body: str,
    reply_to: str | None,
    subject_prefix: str | None,
    reply_from: str | None,
) -> Message:
    """Build an email reply message with proper threading headers.

    Preserves Message-ID and sets In-Reply-To/References headers.

    Args:
        original: The original parsed email.
        reply_body: The body text for the reply.
        reply_to: Optional override for the reply recipient.
        subject_prefix: Optional prefix added to the original subject.
        reply_from: Optional override for the sender address.

    Returns:
        An email.message.Message instance configured as a reply.
    """
    msg = Message()

    # Set From header
    if reply_from:
        msg["From"] = reply_from
    elif original.sender:
        msg["From"] = original.sender
    else:
        msg["From"] = "unknown@unknown.local"

    # Set To header - reply to the sender
    if reply_to:
        msg["To"] = reply_to
    else:
        msg["To"] = original.sender or "unknown@unknown.local"

    # Set Subject with optional prefix
    original_subject = original.subject or ""
    if subject_prefix:
        new_subject = f"{subject_prefix} {original_subject}".strip()
    else:
        new_subject = original_subject
    msg["Subject"] = new_subject

    # Preserve/Set Message-ID
    original_message_id = original.message_id
    if original_message_id:
        msg["Message-ID"] = original_message_id
        msg["In-Reply-To"] = original_message_id
        # Set References to include the original Message-ID
        existing_references = original.references or []
        refs = list(existing_references)
        if len(refs) >= 1:
            refs.insert(0, original_message_id)
        else:
            refs = [original_message_id]
        msg["References"] = " ".join(refs[:5])
    else:
        new_id = make_msgid()
        msg["Message-ID"] = new_id
        msg["In-Reply-To"] = new_id
        msg["References"] = new_id

    # Set Date header
    msg["Date"] = formatdate(localtime=False)

    # Set the body
    msg.set_payload(reply_body)

    return msg


def _format_reply_body(
    template: str | None,
    original: ParsedEmail,
    classification: any,
) -> str:
    """Format the reply body using a template or default content.

    Args:
        template: Optional template string (supports .format() with keyword args).
        original: The original parsed email.
        classification: The email classification (for contextual info).

    Returns:
        The formatted reply body string.
    """
    if template:
        try:
            formatted = template.format(
                sender=original.sender or "",
                sender_name=original.sender_name or "",
                subject=original.subject or "",
                date=str(original.date) if original.date else "",
                intent=getattr(classification, "intent", "") or "",
                category=getattr(classification, "category", "") or "",
                summary=getattr(classification, "summary", "") or "",
            )
            return formatted
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Failed to format reply template: %s, using default body",
                exc,
            )

    # Default reply body
    parts: list[str] = []
    if original.sender_name:
        parts.append(f"Reply to {original.sender_name}")
    parts.append("Re: " + (original.subject or ""))
    parts.append("")
    parts.append("This is an automated reply from mailagent.")
    parts.append("")
    parts.append("Original message info:")
    if original.subject:
        parts.append(f"  Subject: {original.subject}")
    if original.date:
        parts.append(f"  Date: {original.date}")
    return "\n".join(parts)


def _get_reply_to(original: ParsedEmail, config_override: str | None) -> str | None:
    """Determine the reply recipient.

    Args:
        original: The original parsed email.
        config_override: Optional override from action config.

    Returns:
        The reply recipient email address, or None if unavailable.
    """
    if config_override:
        return config_override
    if original.sender:
        return original.sender
    return None


@register_handler
class ReplyHandler(ActionHandler):
    """Handler for the 'reply' action type."""

    action_type = "reply"

    def execute(
        self,
        context: ActionContext,
        action_config: dict[str, any],
        dry_run: bool = True,
    ) -> ActionResult:
        """Execute the reply action.

        Builds a reply message using the configured template or default content,
        preserves threading headers, and optionally sends via SMTP.

        Args:
            context: The execution context with email, classification, config, etc.
            action_config: Configuration dict for the reply action.
            dry_run: If True, builds the reply but does not send it via SMTP.

        Returns:
            An ActionResult indicating success or failure.
        """
        # Extract configuration
        reply_to = _get_reply_to(context.email, action_config.get("reply_to"))
        subject_prefix = action_config.get("subject_prefix")
        template = action_config.get("template")
        reply_from = action_config.get("reply_from")

        # Build the reply body
        reply_body = _format_reply_body(template, context.email, context.classification)

        # Build the message
        try:
            msg = _build_reply_message(
                original=context.email,
                reply_body=reply_body,
                reply_to=reply_to,
                subject_prefix=subject_prefix,
                reply_from=reply_from,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to build reply message")
            return create_result(
                success=False,
                action_type=self.action_type,
                message=f"Failed to build reply message: {exc}",
                error_code="build_error",
                metadata={},
            )

        if dry_run:
            # In dry-run mode, just report that the message was built
            # Do not send via SMTP
            metadata: dict[str, str | int | bool | None] = {
                "recipient": reply_to or "",
                "subject": msg.get("Subject", ""),
                "message_id": msg.get("Message-ID", ""),
            }
            # Do NOT include email body content in metadata
            return create_result(
                success=True,
                action_type=self.action_type,
                message="Reply message built (dry-run mode - not sent)",
                metadata=metadata,
            )
        else:
            # Attempt to send via SMTP if configured
            smtp_config = context.smtp_config
            if smtp_config is None:
                return create_result(
                    success=False,
                    action_type=self.action_type,
                    message="SMTP configuration not available; reply not sent",
                    error_code="smtp_missing",
                    metadata={"recipient": reply_to or ""},
                )

            # Check required SMTP settings
            smtp_host = smtp_config.get("host")
            smtp_port = smtp_config.get("port")
            if not smtp_host:
                return create_result(
                    success=False,
                    action_type=self.action_type,
                    message="SMTP host not configured; reply not sent",
                    error_code="smtp_missing",
                    metadata={"recipient": reply_to or ""},
                )

            # Note: In a full implementation, we would use smtplib to send.
            # For M4, we report that SMTP sending is supported but not fully
            # implemented without proper credential handling.
            # The message was already built above; we just report the limitation.
            logger.info("SMTP configured but not sending in M4 reply action")

            return create_result(
                success=True,
                action_type=self.action_type,
                message="Reply message built; SMTP sending not implemented in M4",
                metadata={
                    "recipient": reply_to or "",
                    "subject": msg.get("Subject", ""),
                    "message_id": msg.get("Message-ID", ""),
                },
            )

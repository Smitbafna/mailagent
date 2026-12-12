"""Action executor that dispatches workflow actions to appropriate handlers."""

from __future__ import annotations

import logging

from mailagent.actions.base import ActionContext, ActionHandler, create_result
from mailagent.actions.models import ActionResult
from mailagent.classification.models import EmailClassification
from mailagent.email.models import ParsedEmail
from mailagent.workflow.models import WorkflowMatch

logger = logging.getLogger(__name__)

# Handler mapping: action type -> handler instance
_HANDLERS: dict[str, ActionHandler] = {}


def register_handler(handler: type[ActionHandler]) -> type[ActionHandler]:
    """Register an action handler class by its action_type.

    Args:
        handler: Handler class whose `action_type` class attribute will be used
                 as the key in the handler map.

    Returns:
        The handler class for decorator usage.
    """
    action_type = handler.action_type
    _HANDLERS[action_type] = handler()
    return handler


def get_handler(action_type: str) -> type[ActionHandler] | None:
    """Get the handler instance for a given action type.

    Args:
        action_type: The action type string (reply, ignore, notify, webhook).

    Returns:
        The handler instance if found, otherwise None.
    """
    return _HANDLERS.get(action_type)


def execute_actions(
    *,
    workflow_match: WorkflowMatch,
    email: ParsedEmail,
    classification: EmailClassification,
    config: "MailagentConfig",
    error_policy: str = "stop_on_error",
    dry_run: bool = True,
) -> list[ActionResult]:
    """Execute the workflow's action plan.

    Dispatches each action in the action_plan to the appropriate handler,
    collects results, and handles failures according to the error policy.

    Args:
        workflow_match: The WorkflowMatch result from workflow evaluation.
        email: The parsed email that was classified.
        classification: The email classification result.
        config: The application configuration.
        error_policy: How to handle action failures. "stop_on_error" (default)
                      stops executing subsequent actions after a failure.
                      "continue_on_error" continues regardless of failures.
        dry_run: If True, actions that send (reply, webhook) build messages
                 but do not perform external side effects (no SMTP, no HTTP).

    Returns:
        A list of ActionResult one per action in the action_plan.
    """
    results: list[ActionResult] = []

    # No actions to execute
    if not workflow_match.action_plan:
        return results

    # Build ActionContext
    smtp_config = _extract_smtp_config(config)
    webhook_config = _extract_webhook_config(config)

    context = ActionContext(
        email=email,
        classification=classification,
        workflow_match=workflow_match,
        config=config,
        smtp_config=smtp_config,
        webhook_config=webhook_config,
    )

    for action in workflow_match.action_plan:
        action_type = action.type

        # Look up handler
        handler_instance = get_handler(action_type)
        if handler_instance is None:
            results.append(
                create_result(
                    success=False,
                    action_type=action_type,
                    message=f"No handler registered for action type: {action_type}",
                    error_code="unknown_action_type",
                )
            )

            # If stopping on error, stop executing subsequent actions
            if error_policy == "stop_on_error":
                break
            continue

        # Execute the action
        try:
            result = handler_instance.execute(context, action.config, dry_run=dry_run)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Unexpected error executing action %s", action_type)
            result = create_result(
                success=False,
                action_type=action_type,
                message=f"Unexpected error executing action: {exc}",
                error_code="execution_error",
            )

        results.append(result)

        # Check error policy
        if not result.success and error_policy == "stop_on_error":
            break

    return results


def _extract_smtp_config(config: "MailagentConfig") -> dict[str, any] | None:
    """Extract SMTP configuration from the project config.

    Looks for an SMTP provider in the config's providers dict.
    Returns the provider config dict if found, otherwise None.
    """
    for provider in config.providers.values():
        if provider.type == "smtp" and provider.enabled:
            return provider.config
    return None


def _extract_webhook_config(config: "MailagentConfig") -> dict[str, any] | None:
    """Extract webhook configuration from the project config.

    Looks for a webhook-related setting in the config.
    Currently returns the top-level config.actions.webhook if configured,
    or None.
    """
    # Check for webhook config in actions section
    # This is a placeholder; actual webhook config is per-action in the workflow
    return None

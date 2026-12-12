"""Webhook action handler for mailagent M4."""

from __future__ import annotations

import json
import logging
import ssl
import urllib.request
import urllib.error
from urllib.parse import urlparse

from mailagent.actions.base import ActionContext, ActionHandler, create_result
from mailagent.actions.models import ActionResult
from mailagent.classification.models import EmailClassification
from mailagent.email.models import ParsedEmail

logger = logging.getLogger(__name__)

# Default secure protocols allowed - HTTPS only
DEFAULT_ALLOWED_PROTOCOLS = ["https"]

# Hostnames to reject for SSRF prevention
_REJECTED_HOSTNAMES: set[str] = set()

# Pre-compute rejected hostnames at module import time
import socket as _socket_module

_loopback_addresses = {"127.0.0.1", "::1"}


def _send_webhook(
    url: str,
    payload: dict[str, any],
    method: str = "POST",
    timeout: float = 10.0,
    headers: dict[str, str] | None = None,
) -> dict[str, any]:
    """Send a webhook POST request.

    Args:
        url: The webhook URL to send to.
        payload: The JSON payload to send.
        method: HTTP method (default POST).
        timeout: Request timeout in seconds.
        headers: Optional dict of HTTP headers (authorization etc. will be
                 stripped for safety).

    Returns:
        A dict with keys: status_code, response_body, error.
    """
    result: dict[str, any] = {"status_code": None, "response_body": None, "error": None}

    # Serialize payload to JSON, excluding any keys that look like secrets
    safe_payload = {}
    for key, value in payload.items():
        # Do not send keys that could be secrets
        lower_key = key.lower()
        if any(
            substr in lower_key
            for substr in ("secret", "key", "token", "password", "auth")
        ):
            logger.warning(
                "Excluding potentially secret key from webhook payload: %s", key
            )
            continue
        safe_payload[key] = value

    json_payload = json.dumps(safe_payload).encode("utf-8")

    # Build request
    req = urllib.request.Request(
        url,
        data=json_payload,
        method=method,
    )
    req.add_header("Content-Type", "application/json")

    # Add provided headers (but strip authorization-related ones for safety)
    if headers:
        for key, value in headers.items():
            lower_key = key.lower()
            if any(
                substr in lower_key
                for substr in ("authorization", "auth", "secret", "token")
            ):
                logger.warning("Stripping sensitive header from webhook: %s", key)
                continue
            req.add_header(key, value)

    # Create SSL context for HTTPS - verify certificate
    ssl_context = ssl.create_default_context()

    try:
        with urllib.request.urlopen(
            req, context=ssl_context, timeout=timeout
        ) as response:
            result["status_code"] = response.getcode()
            result["response_body"] = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        result["status_code"] = exc.code
        result["response_body"] = exc.read().decode("utf-8", errors="replace")
        result["error"] = f"HTTP {exc.code}: {exc.reason}"
    except urllib.error.URLError as exc:
        result["error"] = f"URL error: {exc.reason}"
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"Request failed: {exc}"

    return result


class WebhookHandler(ActionHandler):
    action_type = "webhook"

    def execute(self, context, action_config, dry_run=True):
        import json
        from urllib.parse import urlparse

        url = action_config.get("url")
        method = action_config.get("method", "POST")
        timeout = action_config.get("timeout", 10)
        allow_http = action_config.get("allow_http", False)

        if not url:
            from mailagent.actions.models import ActionResult

            return ActionResult(
                success=False,
                action_type=self.action_type,
                message="Webhook URL not configured",
                error_code="missing_url",
                metadata={},
            )

        # Validate the URL security
        if allow_http:
            from mailagent.actions.webhook import _validate_webhook_url

            validated, rejection_reason = _validate_webhook_url(url)
            if not validated:
                from mailagent.actions.models import ActionResult

                return ActionResult(
                    success=False,
                    action_type=self.action_type,
                    message=f"Webhook URL validation failed: {rejection_reason}",
                    error_code="url_invalid",
                    metadata={"url": url},
                )
        else:
            parsed = urlparse(url)
            if parsed.scheme.lower() != "https":
                from mailagent.actions.models import ActionResult

                return ActionResult(
                    success=False,
                    action_type=self.action_type,
                    message=f"Webhook URL must use HTTPS by default (got: {parsed.scheme})",
                    error_code="url_invalid",
                    metadata={"url": url},
                )
            from mailagent.actions.webhook import _validate_webhook_url

            validated, rejection_reason = _validate_webhook_url(url)
            if not validated:
                from mailagent.actions.models import ActionResult

                return ActionResult(
                    success=False,
                    action_type=self.action_type,
                    message=f"Webhook URL validation failed: {rejection_reason}",
                    error_code="url_invalid",
                    metadata={"url": url},
                )

        if dry_run:
            from mailagent.actions.models import ActionResult

            metadata = {
                "url": url,
                "method": method,
                "note": "Dry-run: URL validated, HTTP request not sent",
            }
            return ActionResult(
                success=True,
                action_type=self.action_type,
                message="Webhook URL validated (dry-run mode - no request sent)",
                metadata=metadata,
            )

        # Actual delivery mode
        classification = context.classification
        workflow_name = context.workflow_match.workflow_name or "unknown"

        payload = {
            "workflow_name": workflow_name,
            "email_subject": context.email.subject or "",
            "email_sender": context.email.sender or "",
            "email_category": classification.category if classification else "",
            "email_intent": classification.intent if classification else "",
            "email_urgency": classification.urgency if classification else "",
            "action_plan": [
                {"type": a.type, "label": a.label}
                for a in context.workflow_match.action_plan
            ],
        }

        from mailagent.actions.webhook import _send_webhook

        result = _send_webhook(url=url, payload=payload, method=method, timeout=timeout)

        from mailagent.actions.models import ActionResult

        metadata = {
            "url": url,
            "method": method,
            "status_code": result.get("status_code"),
            "response": result.get("response_body"),
            "error": result.get("error"),
        }

        if result.get("error"):
            return ActionResult(
                success=False,
                action_type=self.action_type,
                message=f"Webhook delivery failed: {result['error']}",
                error_code="delivery_error",
                metadata=metadata,
            )

        if result.get("status_code", 200) >= 400:
            return ActionResult(
                success=False,
                action_type=self.action_type,
                message=f"Webhook returned non-success status: {result['status_code']}",
                error_code=f"http_{result['status_code']}",
                metadata=metadata,
            )

        return ActionResult(
            success=True,
            action_type=self.action_type,
            message=f"Webhook delivered successfully (status {result.get('status_code')})",
            metadata=metadata,
        )

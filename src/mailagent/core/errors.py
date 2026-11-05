"""Error types for mailagent."""

from __future__ import annotations


class MailagentError(Exception):
    """Base exception for all mailagent errors."""


class ConfigError(MailagentError):
    """Configuration-related errors."""


class ValidationError(MailagentError):
    """Configuration validation errors."""


class InboxError(MailagentError):
    """Inbox-related errors."""


class ProviderError(MailagentError):
    """Provider-related errors."""


class WorkflowError(MailagentError):
    """Workflow execution errors."""


__all__ = [
    "ConfigError",
    "InboxError",
    "MailagentError",
    "ProviderError",
    "ValidationError",
    "WorkflowError",
]

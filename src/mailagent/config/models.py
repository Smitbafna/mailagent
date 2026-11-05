"""Pydantic configuration models for mailagent."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ProviderConfig(BaseModel):
    """Configuration for an email provider."""

    name: str = Field(..., description="Unique identifier for the provider")
    type: str = Field(
        ..., description="Provider type identifier (e.g., imap, pop3, smtp)"
    )
    enabled: bool = Field(True, description="Whether the provider is enabled")
    config: dict[str, Any] = Field(
        default_factory=dict, description="Provider-specific configuration"
    )


class DefaultsConfig(BaseModel):
    """Default configuration values."""

    log_level: str = Field("INFO", description="Default log level for the application")


class InboxConfig(BaseModel):
    """Configuration for a Maildir inbox."""

    name: str = Field(..., description="Human-readable inbox name")
    path: str = Field(..., description="Filesystem path to the Maildir directory")
    provider: str = Field(
        ..., description="Name of the provider responsible for this inbox"
    )
    enabled: bool = Field(True, description="Whether the inbox is active")


class SettingsConfig(BaseModel):
    """Global application settings."""

    timeout_seconds: int = Field(30, description="Default timeout for API calls")
    max_retries: int = Field(3, description="Maximum number of retry attempts")


class MailagentConfig(BaseModel):
    """Root configuration model for mailagent."""

    providers: dict[str, ProviderConfig] = Field(
        default_factory=dict, description="Registered email providers"
    )
    defaults: DefaultsConfig = Field(
        default_factory=lambda: DefaultsConfig(),
        description="Default configuration values",
    )
    inboxes: dict[str, InboxConfig] = Field(
        default_factory=dict,
        description="Configured inboxes",
    )
    settings: SettingsConfig = Field(
        default_factory=lambda: SettingsConfig(),
        description="Global application settings",
    )

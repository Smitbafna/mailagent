"""Email parsing and normalization models for mailagent."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class AttachmentMetadata:
    """Metadata for an email attachment."""

    filename: str
    content_type: str | None
    content_disposition: str | None
    size_bytes: int


@dataclass
class ParsedEmail:
    """Normalized internal representation of an email message."""

    message_id: str | None
    in_reply_to: str | None
    references: list[str]
    subject: str
    sender: str | None
    sender_name: str | None
    to: list[str]
    cc: list[str]
    date: datetime | None
    text_body: str | None
    html_body: str | None
    attachments: list[AttachmentMetadata]

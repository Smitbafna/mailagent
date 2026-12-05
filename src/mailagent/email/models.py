"""Email parsing and normalization models for mailagent."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional


@dataclass
class AttachmentMetadata:
    """Metadata for an email attachment."""

    filename: str
    content_type: Optional[str]
    content_disposition: Optional[str]
    size_bytes: int


@dataclass
class ParsedEmail:
    """Normalized internal representation of an email message."""

    message_id: Optional[str]
    in_reply_to: Optional[str]
    references: List[str]
    subject: str
    sender: Optional[str]
    sender_name: Optional[str]
    to: List[str]
    cc: List[str]
    date: Optional[datetime]
    text_body: Optional[str]
    html_body: Optional[str]
    attachments: List[AttachmentMetadata]
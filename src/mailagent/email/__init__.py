"""Email parsing and normalization layer for mailagent."""

from __future__ import annotations

from .models import AttachmentMetadata, ParsedEmail
from .normalization import (
    extract_reply_prefix,
    normalize_address,
    normalize_message_id,
    normalize_subject,
    strip_reply_prefixes,
)
from .parser import parse_email

__all__ = [
    "AttachmentMetadata",
    "ParsedEmail",
    "extract_reply_prefix",
    "normalize_address",
    "normalize_message_id",
    "normalize_subject",
    "strip_reply_prefixes",
    "parse_email",
]

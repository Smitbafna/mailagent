"""Email parser using Python's standard library `email` package."""

from __future__ import annotations

import email
import email.policy
import logging
import re
from datetime import UTC, datetime
from email.utils import parseaddr, parsedate_to_datetime

from .models import AttachmentMetadata, ParsedEmail

logger = logging.getLogger(__name__)


def _decode_filename(s: str) -> str:
    """Decode MIME filename, falling back to raw string."""
    try:
        import email.utils

        result = email.utils.decode_rfc2231(s)
        if result and len(result) >= 3:
            return result[2]  # The filename is the third element
    except Exception as exc:  # noqa: BLE001
        # ruff: disable=BLE001,S110
        logger.debug("Failed to decode filename: %s", exc)
    return s


def _normalize_message_id(value: str | None) -> str | None:
    """Normalize a Message-ID by removing surrounding whitespace and angle brackets."""
    if value is None:
        return None
    v = value.strip()
    if not v:
        return None
    # Remove surrounding < >
    if v.startswith("<") and v.endswith(">"):
        v = v[1:-1]
    return v.strip()


def _normalize_subject(value: str) -> str:
    """Normalize subject whitespace while preserving content."""
    decoded = email.header.decode_header(value)
    parts: list[str] = []
    for item, encoding in decoded:
        if item is None:
            continue
        if isinstance(item, bytes):
            if encoding:
                parts.append(item.decode(encoding, errors="replace"))
            else:
                parts.append(item.decode("utf-8", errors="replace"))
        else:
            parts.append(str(item))
    text = " ".join(parts)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _parse_addresses(header_value: str) -> list[str]:
    """Parse email addresses from a header value into a list of normalized strings."""
    if not header_value.strip():
        return []
    addresses: list[str] = []
    try:
        parsed = parseaddr(header_value)
        if parsed[1]:
            addresses.append(parsed[1])
    except Exception as exc:
        logger.debug("Failed to parse addresses from: %s", header_value, exc_info=exc)
    if not addresses and header_value.strip():
        addresses.append(header_value.strip())
    return addresses


def _normalize_address(addr: str) -> str:
    """Normalize a single email address to a consistent representation."""
    _name, address = parseaddr(addr)
    if address:
        local, domain = address.split("@", 1) if "@" in address else (address, "")
        domain = domain.lower()
        address = f"{local}@{domain}"
    return address or addr


def _parse_date(raw: str | None) -> datetime | None:
    """Parse an email date string into a timezone-aware datetime."""
    if not raw:
        return None
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt
    except (ValueError, OverflowError) as exc:
        logger.debug("Failed to parse date: %s", raw, exc_info=exc)
        return None


def _extract_attachments(msg) -> list[AttachmentMetadata]:
    """Extract attachment metadata from a message.

    Uses walk() to handle nested multipart structures.
    Does NOT return attachment binary content.
    Returns unique attachments only.
    """
    attachments: list[AttachmentMetadata] = []
    seen: set[str] = set()  # Track by (filename, content_type) to avoid duplicates
    try:
        for part in msg.walk():
            # Skip multipart containers - only process leaf parts
            if part.is_multipart():
                continue

            content_disposition = part.get("Content-Disposition", "")
            is_attachment = (
                "attachment" in content_disposition.lower()
                or "inline" in content_disposition.lower()
            )

            filename = part.get_filename()
            has_filename = filename and filename.strip()

            # Only process if has filename or is marked as attachment
            if not has_filename and not is_attachment:
                continue

            # Decode filename
            filename = _decode_filename(filename) if filename else ""
            content_type = part.get_content_type()

            # Create a key for deduplication
            attach_key = (
                filename.lower().strip(),
                content_type.lower() if content_type else "",
            )
            if attach_key in seen:
                continue
            seen.add(attach_key)

            size_str = part.get("Content-Length")
            size_bytes = int(size_str) if size_str and size_str.isdigit() else 0

            attachments.append(
                AttachmentMetadata(
                    filename=filename,
                    content_type=content_type if has_filename else None,
                    content_disposition=content_disposition or None,
                    size_bytes=size_bytes,
                )
            )
    except Exception as exc:
        logger.warning("Unexpected error extracting attachments: %s", exc, exc_info=exc)
    return attachments


def _extract_body(msg) -> tuple[str | None, str | None]:
    """Extract text and HTML body from a message.

    Uses walk() to handle nested multipart structures.
    Ignores attachments when extracting body.
    """
    text_body: str | None = None
    html_body: str | None = None

    try:
        for part in msg.walk():
            # Skip multipart containers
            if part.is_multipart():
                continue

            content_type = part.get_content_type()
            payload = part.get_payload(decode=True)

            # Skip parts without payload
            if payload is None:
                continue

            charset = part.get_content_charset()

            if charset:
                try:
                    decoded = payload.decode(charset, errors="replace")
                except Exception as exc:  # noqa: BLE001
                    # ruff: disable=BLE001,S110
                    logger.debug(
                        "Failed to decode payload with charset %s: %s", charset, exc
                    )
                    decoded = payload.decode("utf-8", errors="replace")
            else:
                try:
                    decoded = payload.decode("utf-8", errors="replace")
                except Exception as exc:  # noqa: BLE001
                    # ruff: disable=BLE001,S110
                    logger.debug("Failed to decode payload: %s", exc)
                    continue

            if content_type == "text/plain":
                if text_body is None:
                    text_body = decoded
            elif content_type == "text/html" and html_body is None:
                html_body = decoded
    except Exception as exc:
        logger.warning("Unexpected error extracting body: %s", exc, exc_info=exc)

    return text_body, html_body


def parse_email(raw: bytes) -> ParsedEmail:
    """Parse raw RFC 5322 email data into a normalized ParsedEmail.

    Args:
        raw: Raw email bytes (RFC 5322 format).

    Returns:
        A ParsedEmail instance with extracted and normalized fields.

    Raises:
        ValueError: If the raw bytes cannot be parsed as a valid email message.
    """
    if not raw:
        msg = "Empty email raw data"
        raise ValueError(msg)

    try:
        msg = email.message_from_bytes(raw, policy=email.policy.default)
    except Exception as exc:
        msg = f"Failed to parse email: {exc}"
        raise ValueError(msg) from exc

    # --- Message-ID ---
    message_id_raw = msg.get("Message-ID")
    message_id = _normalize_message_id(message_id_raw)

    # --- In-Reply-To ---
    in_reply_to_raw = msg.get("In-Reply-To")
    in_reply_to = _normalize_message_id(in_reply_to_raw)

    # --- References ---
    references_raw = msg.get("References", "")
    references: list[str] = []
    if references_raw:
        refs = references_raw.split()
        for ref in refs:
            normalized = _normalize_message_id(ref)
            if normalized:
                references.append(normalized)

    # --- Subject ---
    subject_raw = msg.get("Subject", "")
    subject = _normalize_subject(subject_raw) if subject_raw else ""

    # --- Sender and Sender Name ---
    sender_raw = msg.get("Sender")
    sender: str | None = None
    sender_name: str | None = None
    if sender_raw:
        addr = parseaddr(sender_raw)
        if addr[1]:
            sender = _normalize_address(addr[1])
            sender_name = addr[0] or None

    # --- To, CC ---
    to_raw = msg.get("To", "")
    cc_raw = msg.get("Cc", "")
    to = _parse_addresses(to_raw)
    cc = _parse_addresses(cc_raw)

    # --- Date ---
    date_raw = msg.get("Date")
    date = _parse_date(date_raw)

    # --- Bodies and Attachments ---
    is_multipart = msg.is_multipart()

    if is_multipart:
        text_body, html_body = _extract_body(msg)
        attachments = _extract_attachments(msg)
    else:
        text_body, html_body = _extract_body(msg)
        attachments = []

    # Handle case where message is not recognized as multipart
    # but has a payload that could be a body
    if not is_multipart and (text_body is None and html_body is None):
        payload = msg.get_payload(decode=True)
        if payload:
            try:
                charset = msg.get_content_charset()
                if charset:
                    try:
                        decoded = payload.decode(charset, errors="replace")
                    except Exception as exc:  # noqa: BLE001
                        # ruff: disable=BLE001,S110
                        logger.debug(
                            "Failed to decode payload with charset %s: %s", charset, exc
                        )
                        decoded = payload.decode("utf-8", errors="replace")
                else:
                    decoded = payload.decode("utf-8", errors="replace")
                content_type = msg.get_content_type()
                if content_type == "text/plain" or not content_type:
                    text_body = decoded if text_body is None else text_body
                elif content_type == "text/html" or not content_type:
                    html_body = decoded if html_body is None else html_body
            except Exception as exc:  # noqa: BLE001
                # ruff: disable=BLE001,S110
                logger.warning(
                    "Failed to extract body from non-multipart email: %s", exc
                )

    return ParsedEmail(
        message_id=message_id,
        in_reply_to=in_reply_to,
        references=references,
        subject=subject,
        sender=sender,
        sender_name=sender_name,
        to=to,
        cc=cc,
        date=date,
        text_body=text_body,
        html_body=html_body,
        attachments=attachments,
    )

"""Deterministic email normalization helpers."""

from __future__ import annotations
import email
from email.utils import parseaddr

from .models import ParsedEmail


def normalize_message_id(value: str | None) -> str | None:
    """Normalize a message ID by stripping whitespace and angle brackets.

    Args:
        value: Raw message ID string, possibly with surrounding whitespace
               and/or angle brackets.

    Returns:
        Normalized message ID with whitespace and angle brackets removed,
        or None if the input was None/empty.
    """
    if not value:
        return None
    v = value.strip()
    if not v:
        return None
    # Remove surrounding < >
    if v.startswith("<") and v.endswith(">"):
        v = v[1:-1]
    return v.strip()


def normalize_address(addr: str) -> str:
    """Normalize an email address to a consistent representation.

    Lowercases the domain part and strips whitespace.

    Args:
        addr: Raw email address string.

    Returns:
        Normalized address with lowercased domain.
    """
    name, address = parseaddr(addr)
    if address:
        local, domain = (address.split("@", 1) if "@" in address else (address, ""))
        domain = domain.lower()
        address = f"{local}@{domain}"
    return address or addr


def normalize_subject(value: str) -> str:
    """Normalize subject whitespace while preserving content.

    Decodes encoded-word patterns (e.g. =?UTF-8?B?...?=) and collapses
    multiple whitespace to single space.

    Does NOT remove meaningful subject content.

    Args:
        value: Raw subject string.

    Returns:
        Normalized subject string.
    """
    import re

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


def extract_reply_prefix(subject: str) -> tuple[str, str]:
    """Extract a leading 'Re:' (or similar) reply prefix from a subject.

    Returns a tuple of (prefix, rest) where *prefix* includes the
    reply marker(s) and *rest* is the remaining subject text.

    Args:
        subject: Normalized subject string.

    Returns:
        (prefix, rest) tuple. If no reply prefix is found, prefix is ""
        and rest is the full subject.
    """
    s = subject.strip()
    # Check for leading "Re:" or "Re :" pattern (case-insensitive)
    # Only match at the very beginning of the subject
    import re

    m = re.match(r"^(re\s*:?\s*)(.*)", s, flags=re.IGNORECASE)
    if m:
        prefix = m.group(1).rstrip()
        return prefix, m.group(2).strip()
    return "", s


def strip_reply_prefixes(subject: str) -> str:
    """Remove leading reply prefixes from a subject.

    Strips repeated "Re:" prefixes deterministically.

    Args:
        subject: Subject string, possibly with leading "Re:" prefixes.

    Returns:
        Subject with leading reply prefixes removed.
    """
    s = subject.strip()
    import re

    # Repeatedly strip leading "Re:" patterns
    while True:
        m = re.match(r"^(\s*re\s*:\s*)(.*)", s, flags=re.IGNORECASE)
        if m:
            s = m.group(2).strip()
        else:
            break
    return s

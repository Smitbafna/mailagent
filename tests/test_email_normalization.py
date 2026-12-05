"""Tests for the mailagent email normalization helpers."""

from __future__ import annotations

import pytest

from mailagent.email.normalization import (
    normalize_message_id,
    normalize_address,
    normalize_subject,
    extract_reply_prefix,
    strip_reply_prefixes,
)


class TestNormalization:
    """Test email normalization functionality."""

    def test_normalize_message_id(self):
        """Test message ID normalization."""
        # With angle brackets
        assert normalize_message_id("<msg123@example.com>") == "msg123@example.com"
        # Without angle brackets
        assert normalize_message_id("msg123@example.com") == "msg123@example.com"
        # With whitespace
        assert normalize_message_id("  <msg123@example.com>  ") == "msg123@example.com"
        # None input
        assert normalize_message_id(None) is None
        # Empty string
        assert normalize_message_id("") is None

    def test_normalize_address(self):
        """Test email address normalization."""
        # Simple address - domain is lowercased, local part preserved
        result = normalize_address("user@example.com")
        assert result == "user@example.com"
        # Address with name
        result = normalize_address("User Name <user@example.com>")
        assert result == "user@example.com"
        # Domain lowercasing - local part preserved as-is
        result = normalize_address("User@EXAMPLE.COM")
        assert result == "User@example.com"

    def test_normalize_subject(self):
        """Test subject normalization."""
        # Simple subject
        assert normalize_subject("Hello World") == "Hello World"
        # Subject with multiple whitespaces
        assert normalize_subject("Hello   World") == "Hello World"
        # Leads/trailing whitespace
        assert normalize_subject("  Hello World  ") == "Hello World"

    def test_extract_reply_prefix(self):
        """Test reply prefix extraction."""
        # Standard "Re:" prefix
        prefix, rest = extract_reply_prefix("Re: Meeting tomorrow")
        assert prefix == "Re:"
        assert rest == "Meeting tomorrow"

        # No reply prefix
        prefix, rest = extract_reply_prefix("Meeting tomorrow")
        assert prefix == ""
        assert rest == "Meeting tomorrow"

        # Case insensitive
        prefix, rest = extract_reply_prefix("re: Meeting tomorrow")
        assert prefix.lower() == "re:"

    def test_strip_reply_prefixes(self):
        """Test stripping reply prefixes."""
        # Single Re:
        assert strip_reply_prefixes("Re: Meeting tomorrow") == "Meeting tomorrow"
        # Multiple Re: prefixes
        assert strip_reply_prefixes("Re: Re: Meeting tomorrow") == "Meeting tomorrow"
        # No prefix
        assert strip_reply_prefixes("Meeting tomorrow") == "Meeting tomorrow"
        # Lowercase re:
        assert strip_reply_prefixes("re: Meeting tomorrow") == "Meeting tomorrow"
        # Re: with space
        assert strip_reply_prefixes("Re : Meeting tomorrow") == "Meeting tomorrow"

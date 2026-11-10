"""Tests for the mailagent email parser."""

from __future__ import annotations

import pytest

from mailagent.email.models import AttachmentMetadata, ParsedEmail
from mailagent.email.parser import parse_email


# Fixtures
@pytest.fixture
def simple_email():
    with open("tests/fixtures/emails/simple.eml", "rb") as f:
        return f.read()


@pytest.fixture
def html_only_email():
    with open("tests/fixtures/emails/html_only.eml", "rb") as f:
        return f.read()


@pytest.fixture
def multipart_alt_email():
    with open("tests/fixtures/emails/multipart_alt.eml", "rb") as f:
        return f.read()


@pytest.fixture
def with_attachment_email():
    with open("tests/fixtures/emails/with_attachment.eml", "rb") as f:
        return f.read()


@pytest.fixture
def nested_multipart_email():
    with open("tests/fixtures/emails/nested_multipart.eml", "rb") as f:
        return f.read()


@pytest.fixture
def encoded_subject_email():
    with open("tests/fixtures/emails/encoded_subject.eml", "rb") as f:
        return f.read()


@pytest.fixture
def missing_headers_email():
    with open("tests/fixtures/emails/missing_headers.eml", "rb") as f:
        return f.read()


@pytest.fixture
def invalid_date_email():
    with open("tests/fixtures/emails/invalid_date.eml", "rb") as f:
        return f.read()


@pytest.fixture
def malformed_mime_email():
    with open("tests/fixtures/emails/malformed_mime.eml", "rb") as f:
        return f.read()


@pytest.fixture
def thread_headers_email():
    with open("tests/fixtures/emails/thread_headers.eml", "rb") as f:
        return f.read()


class TestParser:
    """Test email parsing functionality."""

    def test_simple_plain_text(self, simple_email):
        """Test parsing a simple plain-text email."""
        email_data = parse_email(simple_email)
        assert isinstance(email_data, ParsedEmail)
        assert email_data.message_id == "msg12345@example.com"
        assert email_data.in_reply_to is None
        assert email_data.references == []
        assert email_data.subject == "Test message"
        assert email_data.sender is None
        assert email_data.sender_name is None
        assert email_data.to == ["jane.smith@example.com"]
        assert email_data.cc == []
        assert email_data.date is not None
        assert email_data.text_body.strip() == "This is a plain text body."
        assert email_data.html_body is None
        assert email_data.attachments == []

    def test_html_only_email(self, html_only_email):
        """Test parsing an HTML-only email."""
        email_data = parse_email(html_only_email)
        assert isinstance(email_data, ParsedEmail)
        assert (
            email_data.text_body.strip()
            == "<html><body><p>This is an HTML-only email.</p></body></html>"
        )
        assert email_data.html_body is None

    def test_multipart_alternative(self, multipart_alt_email):
        """Test parsing a multipart alternative email."""
        email_data = parse_email(multipart_alt_email)
        assert isinstance(email_data, ParsedEmail)
        assert email_data.text_body.strip() == "This is the plain text body."
        assert (
            email_data.html_body.strip()
            == "<html><body><p>This is the <b>HTML</b> body.</p></body></html>"
        )

    def test_email_with_attachment(self, with_attachment_email):
        """Test parsing an email with an attachment."""
        email_data = parse_email(with_attachment_email)
        assert isinstance(email_data, ParsedEmail)
        assert len(email_data.attachments) == 1
        attachment = email_data.attachments[0]
        assert isinstance(attachment, AttachmentMetadata)
        assert attachment.filename == "document.png"
        assert attachment.content_type == "image/png"
        assert attachment.size_bytes == 0

    def test_nested_multipart(self, nested_multipart_email):
        """Test parsing a nested multipart email."""
        email_data = parse_email(nested_multipart_email)
        assert isinstance(email_data, ParsedEmail)
        assert email_data.text_body.strip() == "Plain text part."
        assert (
            email_data.html_body.strip()
            == "<html><body><p>HTML content</p></body></html>"
        )
        assert len(email_data.attachments) == 1
        attachment = email_data.attachments[0]
        assert attachment.filename == "photo.jpg"
        assert attachment.content_type == "image/jpeg"

    def test_encoded_subject(self, encoded_subject_email):
        """Test parsing an email with encoded subject and sender name."""
        email_data = parse_email(encoded_subject_email)
        assert isinstance(email_data, ParsedEmail)
        assert email_data.subject == "Test error message"

    def test_missing_headers(self, missing_headers_email):
        """Test parsing an email with missing headers."""
        email_data = parse_email(missing_headers_email)
        assert isinstance(email_data, ParsedEmail)
        assert email_data.message_id is None
        assert email_data.date is None
        assert email_data.sender is None
        assert email_data.subject == "No from or date"
        assert email_data.to == ["someone@example.com"]

    def test_invalid_date(self, invalid_date_email):
        """Test parsing an email with an invalid date."""
        email_data = parse_email(invalid_date_email)
        assert isinstance(email_data, ParsedEmail)
        assert email_data.date is None

    def test_malformed_mime(self, malformed_mime_email):
        """Test parsing malformed MIME content gracefully."""
        email_data = parse_email(malformed_mime_email)
        # Should not crash - should produce a ParsedEmail with default/None values
        assert isinstance(email_data, ParsedEmail)

    def test_thread_headers(self, thread_headers_email):
        """Test parsing an email with thread headers."""
        email_data = parse_email(thread_headers_email)
        assert isinstance(email_data, ParsedEmail)
        assert email_data.message_id == "thread1@example.com"
        assert email_data.in_reply_to == "thread0@example.com"
        assert email_data.references == ["thread0@example.com", "thread2@example.com"]
        assert email_data.to == ["list@example.com"]
        assert email_data.cc == ["someone@example.com"]

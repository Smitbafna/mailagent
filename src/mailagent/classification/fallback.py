"""Keyword-based fallback classifier for mailagent."""

from __future__ import annotations

from mailagent.classification.models import EmailClassification
from mailagent.email.models import ParsedEmail

KEYWORD_RULES: dict[str, dict[str, list[str]]] = {
    "spam": {
        "subject": [
            "free money",
            "earn money",
            "quick cash",
            "inheritance",
            "nigerian",
            "scam",
            "viagra",
            "cialis",
            "discount",
            "pharmacy",
        ],
        "body": [
            "free money",
            "earn money",
            "quick cash",
            "inheritance",
            "nigerian",
            "scam",
            "viagra",
            "cialis",
            "discount",
            "pharmacy",
        ],
        "sender": [],
    },
    "promotion": {
        "subject": [
            "newsletter",
            "weekly digest",
            "monthly update",
            "deals",
            "sale",
            "discount",
            "special offer",
            "coupon",
        ],
        "body": [
            "newsletter",
            "weekly digest",
            "monthly update",
            "deals",
            "sale",
            "discount",
            "special offer",
            "coupon",
        ],
        "sender": [],
    },
    "newsletter": {
        "subject": ["subscribe", "unsubscribe", "newsletter"],
        "body": ["subscribe", "unsubscribe", "newsletter"],
        "sender": [],
    },
    "notification": {
        "subject": [
            "alert",
            "notification",
            "warning",
            "reminder",
            "completed",
            "failed",
            "success",
        ],
        "body": [
            "alert",
            "notification",
            "warning",
            "reminder",
            "completed",
            "failed",
            "success",
        ],
        "sender": [],
    },
    "support": {
        "subject": [
            "support",
            "help",
            "ticket",
            "inquiry",
            "request",
            "solve",
            "issue",
        ],
        "body": ["support", "help", "ticket", "inquiry", "request", "solve", "issue"],
        "sender": [],
    },
    "work": {
        "subject": [
            "meeting",
            "project",
            "task",
            "deadline",
            "approval",
            "schedule",
            "review",
            "hello",
            "follow up",
        ],
        "body": [
            "meeting",
            "project",
            "task",
            "deadline",
            "approval",
            "schedule",
            "review",
        ],
        "sender": ["@company", "@work"],
    },
    "personal": {
        "subject": ["hi", "hello", "thanks", "family", "friend", "weekend"],
        "body": ["hi", "hello", "thanks", "family", "friend", "weekend"],
        "sender": [],
    },
}


def _score_keywords(text: str, keywords: list[str]) -> int:
    """Count how many keywords match in text."""
    if not text or not keywords:
        return 0
    text_lower = text.lower()
    count = 0
    for keyword in keywords:
        if keyword.lower() in text_lower:
            count += 1
    return count


def classify_email(email: ParsedEmail) -> EmailClassification:
    """Classify an email using deterministic keyword rules.

    The classifier scans subject, sender, and body text against known
    keyword patterns for each category. The first category with a
    non-zero match wins. If no rules match, "other" is returned with
    low confidence.

    Args:
        email: The parsed email to classify.

    Returns:
        A valid EmailClassification instance.
    """
    # Compute scores for each category
    category_scores: dict[str, int] = {}

    for category, rules in KEYWORD_RULES.items():
        score = 0

        # Check subject keywords
        subject = email.subject or ""
        score += _score_keywords(subject, rules.get("subject", []))

        # Check body keywords
        body = email.text_body or ""
        score += _score_keywords(body, rules.get("body", []))

        # Check sender keywords
        sender = ""
        if email.sender:
            sender = email.sender.lower()
        score += _score_keywords(sender, rules.get("sender", []))

        category_scores[category] = score

    # Find the best matching category
    best_category = (
        max(category_scores, key=category_scores.get) if category_scores else "other"
    )
    best_score = category_scores.get(best_category, 0)

    # Determine urgency based on keywords
    urgency = "normal"
    urgency_keywords = {
        "spam": ["urgent", "important", "attention"],
        "support": ["urgent", "critical", "high priority"],
    }
    for cat, kws in urgency_keywords.items():
        if cat == best_category:
            for kw in kws:
                if kw in (email.text_body or "").lower():
                    urgency = "high"
                    break

    # Determine requires_reply
    requires_reply = best_category in {"support", "work", "personal"}

    # Determine labels
    labels: list[str] = []
    if best_score > 0:
        # Add simple labels based on category
        label_map = {
            "spam": ["spam"],
            "promotion": ["promotional"],
            "newsletter": ["newsletter"],
            "notification": ["notif"],
            "support": ["support"],
            "work": ["work"],
            "personal": ["personal"],
        }
        labels = label_map.get(best_category, [])

    # Use lower confidence for keyword-based classification
    confidence = 0.7 if best_score > 0 else 0.3

    return EmailClassification(
        category=best_category,
        intent=_derive_intent(best_category, email),
        confidence=confidence,
        urgency=urgency,
        summary=_derive_summary(best_category, email),
        requires_reply=requires_reply,
        labels=labels,
    )


def _derive_intent(category: str, email: ParsedEmail) -> str:
    """Derive a brief intent phrase from the email and category."""
    subject = email.subject or ""

    if category == "spam":
        return "unsolicited commercial or phishing message"
    if category == "promotion":
        return "commercial offer or marketing material"
    if category == "newsletter":
        return "subscription update or newsletter"
    if category == "notification":
        return "system or informational notification"
    if category == "support":
        return "user inquiry or support request"
    if category == "work":
        if "meeting" in subject.lower():
            return "meeting scheduling or coordination"
        if "project" in subject.lower() or "task" in subject.lower():
            return "work assignment or project update"
        return "work-related communication"
    if category == "personal":
        return "personal message or greeting"
    return "general communication"


def _derive_summary(category: str, email: ParsedEmail) -> str:
    """Derive a brief summary from the email content."""
    subject = email.subject or ""

    if category == "spam":
        return "unsolicited commercial or potentially malicious email"
    if category == "promotion":
        return f"marketing email about: {subject[:80] if subject else 'offer'}"
    if category == "newsletter":
        return "email newsletter subscription update"
    if category == "notification":
        return "system or informational notification"
    if category == "support":
        return f"support request: {subject[:80] if subject else ''}"
    if category == "work":
        return f"work communication: {subject[:80] if subject else ''}"
    if category == "personal":
        return f"personal message: {subject[:80] if subject else ''}"
    return "general email"

"""
Size limits for text and PDFs.

Example: a question longer than 1,000 characters, or a PDF with more
than 10 pages, is refused with a clear message. This stops someone
from pasting a whole book and running up the AI bill.
"""

import logging

from guards.core import GuardOutcome, get_guard_mode
from guards.errors import GuardBlocked

logger = logging.getLogger("guards")

MAX_PAGES = 10

# Longest text allowed for each kind of input (in characters).
MAX_CHARS = {
    "question": 1_000,
    "resume": 30_000,
    "job": 20_000,
}

MESSAGES = {
    "question": (
        "Your question is too long. Please keep it under "
        "1,000 characters."
    ),
    "resume": (
        "This resume has too much text. Please upload a shorter "
        "resume (up to about 10 pages)."
    ),
    "job": (
        "This job description is too long. Please paste up to "
        "20,000 characters."
    ),
}

PAGES_MESSAGE = (
    "This PDF has too many pages. Please upload a PDF with "
    "at most 10 pages."
)


def limits_guard(text: str, kind: str) -> GuardOutcome:
    if len(text) > MAX_CHARS[kind]:
        return GuardOutcome(
            text=text,
            findings=[f"too_long:{kind}"],
            block=True,
            rule="too_long",
            message=MESSAGES[kind],
        )

    return GuardOutcome(text=text)


def check_page_count(page_count: int) -> None:
    """Refuse PDFs with too many pages (before reading their text)."""
    mode = get_guard_mode()

    if mode == "off" or page_count <= MAX_PAGES:
        return

    logger.warning(
        "guard=check_page_count mode=%s findings=too_many_pages", mode
    )

    if mode == "enforce":
        raise GuardBlocked(rule="too_many_pages", message=PAGES_MESSAGE)
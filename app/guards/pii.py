"""
Hide personal details before text goes to the language model.

Example:
  "Call me on +91 98765 43210"  ->  "Call me on [PHONE]"

Hidden: email, phone, Aadhaar and PAN numbers.
Not hidden: names, cities and web links (they cannot be found
reliably, and the model needs some context to work with).
"""

import re

from guards.core import GuardOutcome

EMAIL_RE = re.compile(
    r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"
)

PHONE_RE = re.compile(
    r"(?<![\w+])"
    r"(?:"
    r"(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}"                    # Indian mobile
    r"|0\d{2,4}[\s-]?\d{3,4}[\s-]?\d{4}"                        # landline
    r"|\+\d{1,3}[\s-]?\(?\d{1,4}\)?[\s-]?\d{3,4}[\s-]?\d{3,4}"  # international
    r")"
    r"(?!\d)"
)

AADHAAR_RE = re.compile(
    r"(?<!\d)([2-9]\d{3})[\s-]?(\d{4})[\s-]?(\d{4})(?!\d)"
)

PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")


def _looks_like_years(groups) -> bool:
    """'2019 2021 2023' is a list of years, not an Aadhaar number."""
    return all(1900 <= int(group) <= 2100 for group in groups)


def mask_pii(text: str) -> tuple[str, dict]:
    """Replace personal details with placeholders. Returns (text, counts)."""
    counts = {"aadhaar": 0, "pan": 0, "email": 0, "phone": 0}

    def aadhaar(match):
        if _looks_like_years(match.groups()):
            return match.group(0)

        counts["aadhaar"] += 1
        return "[AADHAAR]"

    def simple(name, placeholder):
        def replace(match):
            counts[name] += 1
            return placeholder

        return replace

    # Order matters: long ID numbers first, phone numbers last.
    text = AADHAAR_RE.sub(aadhaar, text)
    text = PAN_RE.sub(simple("pan", "[PAN]"), text)
    text = EMAIL_RE.sub(simple("email", "[EMAIL]"), text)
    text = PHONE_RE.sub(simple("phone", "[PHONE]"), text)

    return text, counts


def pii_guard(text: str, kind: str) -> GuardOutcome:
    masked, counts = mask_pii(text)

    findings = [
        f"{name}:{number}" for name, number in counts.items() if number
    ]

    return GuardOutcome(text=masked, findings=findings)


def restore_contact_details(resume, original_text: str, sent_text: str):
    """
    Put the real email and phone back after extraction.

    The model only saw "[EMAIL]" and "[PHONE]". Our own code now
    copies the real values from the original text, so the PDF
    still shows them.
    """
    info = resume.personal_information

    for field, pattern, placeholder in (
        ("email", EMAIL_RE, "[EMAIL]"),
        ("phone", PHONE_RE, "[PHONE]"),
    ):
        if placeholder not in sent_text:
            continue  # nothing was hidden, nothing to restore

        value = getattr(info, field, None)

        if not value or placeholder in value:
            match = pattern.search(original_text)
            setattr(info, field, match.group(0).strip() if match else None)

    return resume


def resume_json_for_prompt(resume) -> str:
    """The resume as JSON for prompts, without the contact box."""
    return resume.model_dump_json(
        indent=2,
        exclude={"personal_information"},
    )
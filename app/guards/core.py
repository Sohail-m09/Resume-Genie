"""
Input guards for Resume Genie.

Every piece of free text that can reach the language model passes
through run_guards() first. A guard is a small function. Later steps
add guards to the GUARDS list, and nothing else has to change.

Mode (environment variable GUARD_MODE):
  off      guards do nothing
  log      guards run and log what they find; the text is NOT changed
  enforce  guards change the text or block it (default)

Logs contain only rule names, never the text itself.
"""
import logging
import os
from dataclasses import dataclass, field
from typing import Callable

from guards.errors import DEFAULT_MESSAGE, GuardBlocked

logger = logging.getLogger("guards")

VALID_MODES = ("off", "log", "enforce")
DEFAULT_MODE = "enforce"

# resume: resume text, job: job description text, question: coach question
KINDS = ("resume", "job", "question")


@dataclass
class GuardOutcome:
    text: str
    findings: list[str] = field(default_factory=list)
    block: bool = False
    rule: str = ""
    message: str = ""  # what the user sees when blocked


# A guard takes (text, kind) and returns a GuardOutcome.
Guard = Callable[[str, str], GuardOutcome]

# Later steps add guards here, in the order they should run.
GUARDS: list[Guard] = []


def get_guard_mode() -> str:
    mode = os.getenv("GUARD_MODE", DEFAULT_MODE).strip().lower()

    # An unknown value falls back to the safe default.
    return mode if mode in VALID_MODES else DEFAULT_MODE


def run_guards(text: str | None, kind: str) -> str | None:
    """Run every guard on the text and return the text to use."""
    if kind not in KINDS:
        raise ValueError(f"Unknown guard kind: {kind}")

    mode = get_guard_mode()

    if mode == "off" or not text or not GUARDS:
        return text

    current = text

    for guard in GUARDS:
        outcome = guard(current, kind)
        name = getattr(guard, "__name__", "guard")

        if outcome.findings:
            logger.warning(
                "guard=%s kind=%s mode=%s findings=%s",
                name,
                kind,
                mode,
                ",".join(outcome.findings),
            )

        if mode == "enforce":
            if outcome.block:
                raise GuardBlocked(
                    rule=outcome.rule or name,
                    message=outcome.message or DEFAULT_MESSAGE,
                )

            current = outcome.text

        elif outcome.block:
            logger.warning(
                "guard=%s kind=%s mode=log would_block=True", name, kind
            )

    return current if mode == "enforce" else text
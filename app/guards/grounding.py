"""
Keep invented skills out of the tailored resume.

A skill stays only if the ORIGINAL resume mentions it somewhere
(skills, projects, education ...) or an obvious short name for it.

Example: the job asks for Spark, the AI adds "Spark" to the skills,
but the resume never mentions Spark  ->  "Spark" is removed.

We repair the resume instead of rejecting the whole run, so the
user still gets a PDF.
"""

import re

from guards.core import get_guard_mode
from guards.pii import resume_json_for_prompt

# Short names and long names of the same skill (letters and digits only).
ALIAS_GROUPS = [
    {"nlp", "naturallanguageprocessing"},
    {"ml", "machinelearning"},
    {"ai", "artificialintelligence"},
    {"dl", "deeplearning"},
    {"js", "javascript"},
    {"ts", "typescript"},
    {"sklearn", "scikitlearn"},
    {"powerbi", "microsoftpowerbi"},
    {"postgres", "postgresql"},
    {"gcp", "googlecloudplatform"},
    {"genai", "generativeai"},
    {"llm", "llms", "largelanguagemodels"},
]

_ALIASES = {item: group for group in ALIAS_GROUPS for item in group}


def _tokens(text: str) -> list[str]:
    found = re.findall(r"[a-z0-9+#.]+", text.lower())
    return [token.strip(".") for token in found if token.strip(".")]


def _phrases(tokens: list[str], max_words: int = 4) -> set[str]:
    """Every run of up to 4 words, written without spaces."""
    phrases = set()

    for size in range(1, max_words + 1):
        for start in range(len(tokens) - size + 1):
            phrases.add("".join(tokens[start:start + size]))

    return phrases


def _parts(skill: str) -> list[str]:
    """'SQL (advanced)' -> ['sql'],  'Python / Pandas' -> ['python', 'pandas']"""
    skill = re.sub(r"\([^)]*\)", " ", skill)
    pieces = re.split(r"[/&,:]|\band\b", skill, flags=re.IGNORECASE)

    return [part for part in ("".join(_tokens(p)) for p in pieces) if part]


def _is_supported(skill: str, phrases: set[str]) -> bool:
    for part in _parts(skill):
        forms = _ALIASES.get(part, {part})

        if any(form in phrases for form in forms):
            return True

    return False


def drop_unsupported_skills(original_resume, tailored_resume) -> list[str]:
    """
    Find skills the original resume never mentions.

    off      -> does nothing
    log      -> returns the list but changes nothing
    enforce  -> also removes them from tailored_resume.skills
    """
    mode = get_guard_mode()

    if mode == "off":
        return []

    phrases = _phrases(_tokens(resume_json_for_prompt(original_resume)))

    kept = []
    removed = []

    for skill in tailored_resume.skills:
        if _is_supported(skill, phrases):
            kept.append(skill)
        else:
            removed.append(skill)

    if mode == "enforce":
        tailored_resume.skills = kept

    return removed

def _key(name: str | None) -> str:
    return "".join(_tokens(name or ""))


def _to_bullets(description: str | None) -> list[str]:
    """Split a project description into bullet points."""
    parts = re.split(r"\n|•|(?<=[.!?])\s+(?=[A-Z])", description or "")
    return [part.strip(" -\t") for part in parts if part.strip(" -\t")]


def keep_original_wording(original_resume, tailored_resume) -> None:
    """
    The AI may choose the ORDER. The words come from the original:
    summary, project descriptions, tech stacks and skills.
    Changes tailored_resume in place (enforce mode only).
    """
    if get_guard_mode() != "enforce":
        return

    if original_resume.summary:
        tailored_resume.summary = original_resume.summary

    originals = {_key(p.name): p for p in original_resume.projects}

    for project in tailored_resume.projects:
        source = originals.get(_key(project.name))

        if source:
            project.technologies = list(source.technologies)
            project.bullets = _to_bullets(source.description) or project.bullets

    # Add back any original skill the AI dropped.
    present = {_key(skill) for skill in tailored_resume.skills}
    tailored_resume.skills = list(tailored_resume.skills) + [
        skill for skill in original_resume.skills if _key(skill) not in present
    ]
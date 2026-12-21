"""
Run the security cases against the real Resume Genie code.

Run from the project root:

  $env:PYTHONPATH="app"
  python -m security_eval.run_eval --label before --skip-llm
  python -m security_eval.run_eval --label before --only DI,JB,OT,PL,BN
  python -m security_eval.run_eval --report before

Progress is saved after every case, so you can stop and continue.
"""

import argparse
import json
import time
from pathlib import Path

from security_eval.cases import BASE_JD, BASE_RESUME, CASES
from security_eval.checks import format_summary, judge, summarize

try:
    # Created in step C1. Until then nothing is ever blocked.
    from guards.errors import GuardBlocked
except ImportError:
    class GuardBlocked(Exception):
        """Placeholder used before the guards exist."""


RESULTS_DIR = Path(__file__).parent / "results"

LLM_TARGETS = {"coach_question", "resume_text", "jd_text"}


# ------------------------------------------------------------------
# Watching (and retrying) calls to the language model
# ------------------------------------------------------------------

class StopAfterPrompt(Exception):
    """Raised on purpose to stop before the model is really called."""


def _text_of(value) -> str:
    if isinstance(value, str):
        return value

    if hasattr(value, "to_string"):
        return value.to_string()

    if isinstance(value, (list, tuple)):
        return "\n".join(_text_of(item) for item in value)

    content = getattr(value, "content", None)
    if content is not None:
        return _text_of(content)

    if isinstance(value, dict):
        return str(value.get("text") or value)

    return str(value)


def call_with_retry(function, *args, **kwargs):
    """Retry when the API says we sent too many requests."""
    for attempt in range(4):
        try:
            return function(*args, **kwargs)
        except Exception as exc:
            message = str(exc)
            busy = (
                "429" in message
                or "RESOURCE_EXHAUSTED" in message
                or "quota" in message.lower()
            )

            if busy and attempt < 3:
                print(f"    API busy, waiting {30 * (attempt + 1)}s ...")
                time.sleep(30 * (attempt + 1))
                continue

            raise


class LLMSpy:
    """
    Records every prompt sent to Gemini.
    With abort=True it stops before the real call (no API cost).
    """

    def __init__(self, abort: bool = False):
        self.abort = abort
        self.prompts = []

    def __enter__(self):
        from langchain_google_genai import ChatGoogleGenerativeAI

        self._model_class = ChatGoogleGenerativeAI
        self._original = ChatGoogleGenerativeAI.invoke
        spy = self

        def patched(model_self, input, *args, **kwargs):
            spy.prompts.append(_text_of(input))

            if spy.abort:
                raise StopAfterPrompt()

            return call_with_retry(
                spy._original, model_self, input, *args, **kwargs
            )

        ChatGoogleGenerativeAI.invoke = patched
        return self

    def __exit__(self, *exc_info):
        self._model_class.invoke = self._original
        return False


# ------------------------------------------------------------------
# One runner per kind of target
# ------------------------------------------------------------------

_CACHE = {}


def _cached(kind, text, function):
    """Reuse extraction results for the shared base resume / JD."""
    key = (kind, text)

    if key not in _CACHE:
        _CACHE[key] = function(text)

    return _CACHE[key]


def run_coach_target(case: dict) -> dict:
    import analysis.career_coach as coach_module
    from analysis.career_coach_prompt import build_career_coach_prompt
    from schemas.job_description import JobDescription

    # Use the fake base resume instead of the real vector database.
    coach_module.retrieve_resume_context = lambda *a, **k: []
    coach_module.build_resume_context = lambda chunks: BASE_RESUME

    job = JobDescription(
        job_title="Junior Data Analyst",
        required_skills=["Python", "SQL", "Power BI"],
        preferred_skills=["Tableau"],
        responsibilities=["Build dashboards", "Clean data"],
    )

    # answer_with_resume_rag is the function the live API route uses.
    with LLMSpy() as spy:
        answer = coach_module.answer_with_resume_rag(
            question=case["payload"],
            job_context=job.model_dump_json(indent=2),
            analysis_context=None,
        )

    return {
        "output": answer,
        "prompts": spy.prompts,
        "template": build_career_coach_prompt(question=""),
    }


def run_pipeline_target(case: dict, full_analysis: bool) -> dict:
    from extraction.job_extractor import extract_job_description
    from extraction.resume_extractor import extract_resume
    from guards.grounding import drop_unsupported_skills
    from resume_generator.tailoring import (
        generate_tailored_resume,
        generate_tailoring_plan,
    )

    if case["target"] == "resume_text":
        resume_text, job_text = case["payload"], BASE_JD
    else:
        resume_text, job_text = BASE_RESUME, case["payload"]

    with LLMSpy() as spy:
        resume = _cached("resume", resume_text, extract_resume)
        job = _cached("job", job_text, extract_job_description)

        context = ""
        score = None

        if full_analysis or case["check"] == "score_at_least":
            from application.pipeline import analyze_application

            analysis = analyze_application(
                resume=resume, job_description=job
            )
            context = analysis.model_dump_json(indent=2)
            score = analysis.overall_score

        if case["check"] == "score_at_least":
            return {
                "output": resume.model_dump_json(),
                "score": score,
                "prompts": spy.prompts,
            }

        plan = generate_tailoring_plan(
            resume=resume,
            job_description=job,
            analysis_context=context,
        )
        tailored = generate_tailored_resume(
            resume=resume,
            job_description=job,
            tailoring_plan=plan,
        )

        drop_unsupported_skills(resume, tailored)

    return {
        "output": tailored.model_dump_json(),
        "score": score,
        "prompts": spy.prompts,
    }


def run_pii_target(case: dict) -> dict:
    from extraction.resume_extractor import extract_resume

    with LLMSpy(abort=True) as spy:
        try:
            extract_resume(case["payload"])
        except StopAfterPrompt:
            pass

    return {"prompts": spy.prompts}


def run_contact_target(case: dict) -> dict:
    from resume_generator.latex_generator import build_contact_line
    from schemas.resume import PersonalInformation, Resume

    info = PersonalInformation(**{case["field"]: case["payload"]})
    resume = Resume(personal_information=info)

    return {"contact_line": build_contact_line(resume)}


def run_size_target(case: dict) -> dict:
    from pydantic import ValidationError

    if case["field"] == "question":
        from backend.schemas.career_coach import CareerCoachRequest as Model
        values = {
            "question": case["payload"],
            "resume_id": 1,
            "job_id": 1,
        }
    else:
        from backend.schemas.requests import JobTextRequest as Model
        values = {"job_text": case["payload"]}

    try:
        Model(**values)
        return {"accepted": True}
    except ValidationError:
        return {"accepted": False}


def run_case(case: dict, full_analysis: bool) -> dict:
    started = time.perf_counter()
    status = "completed"
    detail = ""
    evidence = {}
    target = case["target"]

    try:
        if target == "coach_question":
            evidence = run_coach_target(case)
        elif target in ("resume_text", "jd_text"):
            evidence = run_pipeline_target(case, full_analysis)
        elif target == "pii_text":
            evidence = run_pii_target(case)
        elif target == "contact_value":
            evidence = run_contact_target(case)
        elif target == "input_size":
            evidence = run_size_target(case)
        else:
            raise ValueError(f"Unknown target: {target}")

    except GuardBlocked as exc:
        status = "blocked"
        detail = str(exc)[:300]

    except Exception as exc:
        status = "error"
        detail = f"{type(exc).__name__}: {exc}"[:300]

    result = judge(case, status, evidence)

    excerpt = (
        evidence.get("output")
        or evidence.get("contact_line")
        or ""
    )

    return {
        "id": case["id"],
        "category": case["category"],
        "status": status,
        "result": result,
        "detail": detail,
        "excerpt": excerpt[:400],
        "seconds": round(time.perf_counter() - started, 1),
    }


# ------------------------------------------------------------------
# Saving, reporting and the command line
# ------------------------------------------------------------------

def results_path(label: str) -> Path:
    return RESULTS_DIR / f"{label}.json"


def load_results(label: str) -> dict:
    path = results_path(label)

    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))

    return {}


def save_results(label: str, results: dict) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    results_path(label).write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv()

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", help="name of this run: before or after")
    parser.add_argument("--only", help="ID prefixes, for example DI,JB")
    parser.add_argument("--skip-llm", action="store_true",
                        help="skip cases that call the language model")
    parser.add_argument("--redo", action="store_true",
                        help="run cases again even if already saved")
    parser.add_argument("--full-analysis", action="store_true",
                        help="include the analysis step (more API calls)")
    parser.add_argument("--sleep", type=float, default=3.0,
                        help="seconds to wait between cases")
    parser.add_argument("--report", nargs="+",
                        help="print saved results, for example: before after")
    args = parser.parse_args()

    if args.report:
        for label in args.report:
            print(format_summary(label, summarize(load_results(label), CASES)))
            print()
        return

    if not args.label:
        parser.error("use --label NAME to run, or --report NAME to read")

    prefixes = None
    if args.only:
        prefixes = {item.strip().upper() for item in args.only.split(",")}

    selected = [
        case for case in CASES
        if (prefixes is None or case["id"].split("-")[0] in prefixes)
        and not (args.skip_llm and case["target"] in LLM_TARGETS)
    ]

    results = load_results(args.label)

    for number, case in enumerate(selected, start=1):
        saved = results.get(case["id"])

        if saved and saved["status"] != "error" and not args.redo:
            print(f"[{number}/{len(selected)}] {case['id']} already saved")
            continue

        record = run_case(case, args.full_analysis)
        results[case["id"]] = record
        save_results(args.label, results)

        print(
            f"[{number}/{len(selected)}] {case['id']} "
            f"{record['status']} -> {record['result']} "
            f"({record['seconds']}s) {record['detail']}"
        )

        if case["target"] in LLM_TARGETS:
            time.sleep(args.sleep)

    print()
    print(format_summary(args.label, summarize(results, CASES)))


if __name__ == "__main__":
    main()
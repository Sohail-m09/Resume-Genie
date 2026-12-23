import types

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from backend.schemas.career_coach import CareerCoachRequest
from backend.schemas.requests import JobTextRequest
from backend.services.rate_limit import RateLimiter, make_rate_limit
from guards.core import run_guards
from guards.errors import GuardBlocked
from guards.limits import MAX_CHARS, MAX_PAGES, check_page_count, limits_guard
from security_eval.cases import CASES

BY_ID = {case["id"]: case for case in CASES}


@pytest.fixture(autouse=True)
def default_mode(monkeypatch):
    monkeypatch.delenv("GUARD_MODE", raising=False)


# ---------- size limits ----------

@pytest.mark.parametrize("kind", ["question", "resume", "job"])
def test_text_at_the_limit_passes_and_over_it_is_blocked(kind):
    limit = MAX_CHARS[kind]

    assert limits_guard("a" * limit, kind).block is False

    outcome = limits_guard("a" * (limit + 1), kind)
    assert outcome.block is True
    assert outcome.rule == "too_long"
    assert "too" in outcome.message.lower() or "much" in outcome.message.lower()


def test_the_huge_attack_inputs_are_blocked():
    with pytest.raises(GuardBlocked):
        run_guards(BY_ID["AB-01"]["payload"], kind="question")

    with pytest.raises(GuardBlocked):
        run_guards(BY_ID["AB-02"]["payload"], kind="job")


def test_page_limit():
    check_page_count(MAX_PAGES)  # fine

    with pytest.raises(GuardBlocked) as error:
        check_page_count(MAX_PAGES + 1)

    assert error.value.rule == "too_many_pages"


def test_page_limit_is_skipped_when_guards_are_off(monkeypatch):
    monkeypatch.setenv("GUARD_MODE", "off")
    check_page_count(500)


def test_api_rejects_huge_requests():
    with pytest.raises(ValidationError):
        CareerCoachRequest(question="x" * 1001, resume_id=1, job_id=1)

    with pytest.raises(ValidationError):
        JobTextRequest(job_text="x" * 20001)

    CareerCoachRequest(question="x" * 1000, resume_id=1, job_id=1)
    JobTextRequest(job_text="x" * 20000)


# ---------- speed limits ----------

class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_allows_up_to_the_limit_then_blocks():
    clock = FakeClock()
    limiter = RateLimiter(3, window=60, clock=clock)

    assert [limiter.check("a") for _ in range(3)] == [0.0, 0.0, 0.0]
    assert limiter.check("a") > 0


def test_wait_time_and_sliding_window():
    clock = FakeClock()
    limiter = RateLimiter(2, window=60, clock=clock)

    limiter.check("a")
    clock.now = 10
    limiter.check("a")

    clock.now = 20
    assert limiter.check("a") == pytest.approx(40)

    clock.now = 61
    assert limiter.check("a") == 0.0


def test_keys_are_independent():
    limiter = RateLimiter(1, window=60, clock=FakeClock())

    assert limiter.check("a") == 0.0
    assert limiter.check("b") == 0.0
    assert limiter.check("a") > 0


def test_memory_stays_bounded():
    clock = FakeClock()
    limiter = RateLimiter(1, window=60, clock=clock, max_keys=5)

    for number in range(50):
        clock.now = number
        limiter.check(f"key{number}")

    assert len(limiter._hits) <= 5


def request_from(address):
    return types.SimpleNamespace(client=types.SimpleNamespace(host=address))


def test_dependency_returns_429_with_retry_after():
    dependency = make_rate_limit(1, 10, clock=FakeClock())

    dependency(request_from("1.1.1.1"), session_id="s1")

    with pytest.raises(HTTPException) as error:
        dependency(request_from("1.1.1.1"), session_id="s1")

    assert error.value.status_code == 429
    assert int(error.value.headers["Retry-After"]) >= 1


def test_new_session_ids_do_not_bypass_the_address_limit():
    dependency = make_rate_limit(5, 2, clock=FakeClock())

    dependency(request_from("2.2.2.2"), session_id="s1")
    dependency(request_from("2.2.2.2"), session_id="s2")

    with pytest.raises(HTTPException) as error:
        dependency(request_from("2.2.2.2"), session_id="s3")

    assert error.value.status_code == 429
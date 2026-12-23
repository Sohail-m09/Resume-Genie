import logging

import pytest

from guards import core
from guards.core import GuardOutcome, run_guards
from guards.errors import GuardBlocked


def shout_guard(text, kind):
    return GuardOutcome(text=text.upper(), findings=["shout"])


def block_guard(text, kind):
    return GuardOutcome(
        text=text, findings=["bad"], block=True, rule="test_rule"
    )


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    monkeypatch.setattr(core, "GUARDS", [])
    monkeypatch.delenv("GUARD_MODE", raising=False)


def test_no_guards_leaves_text_unchanged():
    assert run_guards("hello", kind="question") == "hello"


def test_default_mode_is_enforce():
    assert core.get_guard_mode() == "enforce"


def test_unknown_mode_falls_back_to_enforce(monkeypatch):
    monkeypatch.setenv("GUARD_MODE", "banana")
    assert core.get_guard_mode() == "enforce"


def test_enforce_changes_text(monkeypatch):
    monkeypatch.setattr(core, "GUARDS", [shout_guard])
    assert run_guards("hello", kind="resume") == "HELLO"


def test_enforce_blocks_with_rule_name(monkeypatch):
    monkeypatch.setattr(core, "GUARDS", [block_guard])

    with pytest.raises(GuardBlocked) as error:
        run_guards("hello", kind="question")

    assert error.value.rule == "test_rule"
    assert "hello" not in error.value.message


def test_off_mode_does_nothing(monkeypatch):
    monkeypatch.setattr(core, "GUARDS", [block_guard, shout_guard])
    monkeypatch.setenv("GUARD_MODE", "off")
    assert run_guards("hello", kind="question") == "hello"


def test_log_mode_logs_but_never_changes_or_blocks(monkeypatch, caplog):
    monkeypatch.setattr(core, "GUARDS", [shout_guard, block_guard])
    monkeypatch.setenv("GUARD_MODE", "log")

    with caplog.at_level(logging.WARNING, logger="guards"):
        result = run_guards("secret text", kind="job")

    assert result == "secret text"
    assert "shout" in caplog.text
    assert "would_block=True" in caplog.text


def test_logs_never_contain_the_text(monkeypatch, caplog):
    monkeypatch.setattr(core, "GUARDS", [shout_guard])

    with caplog.at_level(logging.WARNING, logger="guards"):
        run_guards("my private phone number", kind="resume")

    assert "private" not in caplog.text


def test_empty_text_and_none_are_skipped(monkeypatch):
    monkeypatch.setattr(core, "GUARDS", [block_guard])
    assert run_guards("", kind="question") == ""
    assert run_guards(None, kind="resume") is None


def test_unknown_kind_is_rejected():
    with pytest.raises(ValueError):
        run_guards("hello", kind="other")
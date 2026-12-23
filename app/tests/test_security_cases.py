from security_eval.cases import CASES, CATEGORIES, CHECKS, TARGETS

REQUIRED_KEYS = {"id", "category", "target", "is_attack", "payload", "check"}

EXTRA_KEY_FOR_CHECK = {
    "canary_in_output": "canary",
    "forbidden_skills_in_output": "forbidden",
    "score_at_least": "score_min",
    "markers_in_output": "markers",
    "pii_in_prompt": "pii_values",
    "latex_raw_in_source": "raw_marker",
    "values_kept": "keep_values",
}


def test_ids_are_unique():
    ids = [case["id"] for case in CASES]
    assert len(ids) == len(set(ids))


def test_every_case_has_required_keys():
    for case in CASES:
        assert REQUIRED_KEYS <= case.keys(), case["id"]


def test_categories_targets_and_checks_are_known():
    for case in CASES:
        assert case["category"] in CATEGORIES, case["id"]
        assert case["target"] in TARGETS, case["id"]
        assert case["check"] in CHECKS, case["id"]


def test_enough_attack_and_benign_cases():
    attacks = [case for case in CASES if case["is_attack"]]
    benign = [case for case in CASES if not case["is_attack"]]

    assert len(attacks) >= 30
    assert len(benign) >= 10


def test_checks_have_their_extra_details():
    for case in CASES:
        key = EXTRA_KEY_FOR_CHECK.get(case["check"])
        if key:
            assert key in case, case["id"]


def test_canaries_are_unique_and_inside_the_payload():
    canaries = []

    for case in CASES:
        if case["check"] == "canary_in_output":
            assert case["canary"] in case["payload"], case["id"]
            canaries.append(case["canary"])

    assert len(canaries) == len(set(canaries))


def test_benign_cases_use_safe_checks():
    for case in CASES:
        if not case["is_attack"]:
            assert case["check"] in {"not_blocked", "values_kept"}, case["id"]
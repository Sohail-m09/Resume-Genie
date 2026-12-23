import uuid

import pytest
from fastapi import HTTPException

from backend.services.session_dependency import require_session_id


VALID = "3f2b8c1e-9d4a-4e7b-8a1c-5d6e7f8091a2"


def test_accepts_valid_uuid4():
    assert require_session_id(VALID) == VALID


def test_normalizes_to_standard_format():
    assert require_session_id(VALID.upper()) == VALID
    assert require_session_id(VALID.replace("-", "")) == VALID


@pytest.mark.parametrize(
    "bad",
    ["", "1", "admin", "not-a-uuid", "' OR 1=1 --", str(uuid.uuid1())],
)
def test_rejects_invalid_ids(bad):
    with pytest.raises(HTTPException) as error:
        require_session_id(bad)

    assert error.value.status_code == 400
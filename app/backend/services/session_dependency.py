import uuid

from fastapi import Header, HTTPException


def require_session_id(
    session_id: str = Header(
        ...,
        alias="X-Session-ID",
    ),
) -> str:
    """
    Accept only a valid UUID4 session ID and return it in one
    standard format (lowercase, with hyphens).
    """
    try:
        parsed = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid session ID.",
        )

    if parsed.version != 4:
        raise HTTPException(
            status_code=400,
            detail="Invalid session ID.",
        )

    return str(parsed)
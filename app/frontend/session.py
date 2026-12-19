import uuid

import streamlit as st


SESSION_KEY = "resume_genie_session_id"


def is_valid_session_id(value) -> bool:
    """Return True only for a valid UUID4 string."""
    try:
        return uuid.UUID(str(value)).version == 4
    except ValueError:
        return False


def get_session_id() -> str:
    """
    Return a persistent guest session ID.

    The ID is stored in Streamlit session state and kept in the
    browser URL as a query parameter. An invalid ID in the URL is
    replaced with a new one.
    """

    if SESSION_KEY not in st.session_state:

        existing_session_id = st.query_params.get(SESSION_KEY)

        if existing_session_id and is_valid_session_id(
            existing_session_id
        ):
            st.session_state[SESSION_KEY] = existing_session_id

        else:
            new_session_id = str(uuid.uuid4())

            st.session_state[SESSION_KEY] = new_session_id
            st.query_params[SESSION_KEY] = new_session_id

    return st.session_state[SESSION_KEY]
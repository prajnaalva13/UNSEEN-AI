"""Anonymous browser session security."""

import secrets
from flask import session


def get_session_owner():
    owner = session.get("owner_id")

    if not isinstance(owner, str) or len(owner) != 64:
        owner = secrets.token_hex(32)
        session["owner_id"] = owner

    session.permanent = True

    return owner

"""Plays a customer who reads the code in her inbox, for tests and scores."""
import json

from chat import Chats


def last_code(chats: Chats) -> str:
    """The code in the newest email."""
    with open(chats.verifier.outbox) as f:
        return json.loads(f.readlines()[-1])["code"]


def verified_chat(chats: Chats, email: str) -> str:
    """A new chat that went through the real code step. Return its id.

    Reads the last code in the outbox: one customer at a time per outbox.
    """
    session_id = chats.send_code(email)
    if not chats.check_code(session_id, last_code(chats)):
        raise ValueError("the code did not work")
    return session_id

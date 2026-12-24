"""The one-time code: it proves that the customer reads this email.

In this build the email is a fake: the code goes to data/outbox.jsonl.
"""
import hmac
import json
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from tools import ORDERS

VALID_SECONDS = 10 * 60
MAX_TRIES = 3
OUTBOX = "data/outbox.jsonl"


@dataclass
class Pending:
    email: str
    code: str
    expires: float
    tries: int = 0


class Verifier:
    """The open codes, one per chat. They stay in memory."""

    def __init__(self, outbox: str = OUTBOX,
                 clock: Callable[[], float] = time.monotonic):
        self.outbox = outbox
        self.clock = clock
        self.pending: dict[str, Pending] = {}
        self.lock = threading.Lock()  # the service answers in threads

    def start(self, chat_id: str, email: str) -> None:
        """Send a new code; the chat's old one stops working.

        Returns nothing, so nobody learns whether the email is a customer's.
        """
        email = email.strip().lower()
        with self.lock:
            now = self.clock()
            for old in [key for key, pending in self.pending.items()
                        if now >= pending.expires]:
                del self.pending[old]
            self.pending.pop(chat_id, None)
            if email not in {order["customer"] for order in ORDERS}:
                return
            code = f"{secrets.randbelow(10**6):06d}"
            with open(self.outbox, "a") as f:
                f.write(json.dumps({"to": email, "code": code}) + "\n")
            self.pending[chat_id] = Pending(email, code, now + VALID_SECONDS)

    def check(self, chat_id: str, code: str) -> str | None:
        """The customer's email if the code is right, or None."""
        with self.lock:
            pending = self.pending.get(chat_id)
            if pending is None:
                return None
            if self.clock() >= pending.expires:
                del self.pending[chat_id]
                return None
            pending.tries += 1
            # As bytes: compare_digest refuses text such as "１２３".
            right = hmac.compare_digest(code.strip().encode(),
                                        pending.code.encode())
            if right or pending.tries >= MAX_TRIES:
                del self.pending[chat_id]
            return pending.email if right else None

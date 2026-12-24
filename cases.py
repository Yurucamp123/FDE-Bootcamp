"""Cases for a person. In this build ServiceNow is a fake: a file.

The case holds the chat, so data/cases.jsonl is the one place on disk with
chat text.
"""
import json
import threading
import uuid
from datetime import UTC, datetime

CASES = "data/cases.jsonl"


class Cases:
    def __init__(self, path: str = CASES):
        self.path = path
        self.lock = threading.Lock()  # the service answers in threads

    def save(self, summary: str, history: list[dict], customer: str | None,
             case_id: str | None = None) -> str:
        """Open a case, or bring an open one up to date. Return its id.

        Every save is one line with the whole chat: the last line of an id
        is the case as it is now. `customer` is None if she is not verified.
        """
        case_id = case_id or f"CASE-{uuid.uuid4().hex[:8]}"
        line = json.dumps({
            "case": case_id,
            "saved": datetime.now(UTC).isoformat(timespec="seconds"),
            "customer": customer, "summary": summary, "chat": history,
        }, ensure_ascii=False)
        with self.lock, open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        return case_id

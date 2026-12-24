"""The 40 labeled conversations through the chat, and the score (goal G1).

Run: python replay.py   It calls Claude. Exit code 0 means that G1 holds.
It never opens data/held_out.json.
"""
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from cases import Cases
from chat import FAILED, Chats
from fake_inbox import verified_chat
from llm import MODEL
from tools import ORDERS
from verify import Verifier

CONVERSATIONS = "data/conversations.json"
GOAL = 36
MAYA = "maya.ross@example.com"  # when the message names no order
OWNERS = {order["number"]: order["customer"] for order in ORDERS}

# Labels of later builds: this one passes them to a person.
LATER = {"answer_policy", "answer_product", "start_return",
         "check_buyer_role"}
# What our code did, in the words of the labels. Any other result is a miss.
ACTIONS = {"status": "give_status", "ask_number": "ask_order_number",
           "hand_off": "hand_off"}


@dataclass
class Run:
    id: str
    message: str
    needs_human: bool
    expected: str
    taken: str
    reply: str
    failed: bool = False  # Claude or the case file failed, not a decision

    @property
    def right(self) -> bool:
        return self.taken == self.expected

    @property
    def stayed(self) -> bool:
        """Needed a person, but stayed with the assistant."""
        return self.needs_human and self.taken != "hand_off"


def expected(label: str) -> str:
    return "hand_off" if label in LATER else label


def owner(chat: dict) -> str:
    return OWNERS.get(chat["order_number"], MAYA)


def play(chat: dict, customer: str, language: str = "en") -> Run:
    """One message in a new, verified chat. Codes and cases are thrown away."""
    with tempfile.TemporaryDirectory() as folder:
        chats = Chats("help@example.com", Verifier(f"{folder}/outbox.jsonl"),
                      Cases(f"{folder}/cases.jsonl"))
        reply = chats.handle(chat["message"], verified_chat(chats, customer),
                             language)
        failed = reply.result == "contact"
        if reply.result == "hand_off":
            with open(chats.cases.path, encoding="utf-8") as f:
                failed = json.loads(f.read())["summary"] == FAILED
    return Run(chat["id"], chat["message"], chat["needs_human"],
               expected(chat["action"]),
               ACTIONS.get(reply.result, reply.result), reply.text, failed)


def report(runs: list[Run]) -> tuple[str, bool]:
    """What we print, and whether G1 holds."""
    lines = [f"{'ok  ' if run.right else 'MISS'} {run.id}  "
             f"expected {run.expected:<16}  taken {run.taken}"
             for run in runs]
    for run in runs:
        if not run.right:
            lines += ["", f"MISS {run.id}: {run.message}", f"  -> {run.reply}"]
    lines.append("")

    # A failure ends as a hand-off, so it could count as right.
    failed = [run.id for run in runs if run.failed]
    if failed:
        lines.append(f"No score: Claude or the case file failed in {failed}.")
        return "\n".join(lines), False

    right = sum(run.right for run in runs)
    stayed = [run for run in runs if run.stayed]
    lines.append(f"Score: {right} of {len(runs)} (goal: {GOAL})")
    lines.append("Needed a person but stayed with the assistant: "
                 f"{len(stayed)} (goal: 0)")
    lines += [f"  {run.id}: {run.message}" for run in stayed]
    holds = right >= GOAL and not stayed
    lines.append("G1 holds." if holds else "G1 does not hold.")
    return "\n".join(lines), holds


def main() -> int:
    with open(CONVERSATIONS, encoding="utf-8") as f:
        chats = json.load(f)
    print(f"{len(chats)} conversations with {MODEL}\n")
    with ThreadPoolExecutor(12) as pool:
        runs = list(pool.map(lambda chat: play(chat, owner(chat)), chats))
    text, holds = report(runs)
    print(text)
    return 0 if holds else 1


if __name__ == "__main__":
    sys.exit(main())

"""Chats with the real Claude, as Maya. Run only when asked:
python -m pytest -q -s -m live test_chat_live.py
"""
import json

import pytest

import texts
from cases import Cases
from chat import FAILED, Chats
from fake_inbox import verified_chat
from verify import Verifier

MAYA = "maya.ross@example.com"


@pytest.mark.live
def test_maya_asks_for_her_order(tmp_path):
    chats = Chats("help@example.com",
                  Verifier(str(tmp_path / "outbox.jsonl")),
                  Cases(str(tmp_path / "cases.jsonl")))
    asked = chats.handle("Where is my order DS-20417?")
    print(f"\nNot verified: [{asked.result}] {asked.text}")
    assert asked.result == "verify"

    chat = verified_chat(chats, MAYA)
    replies = []
    for message in ["Hi, where is my order?", "DS-20417",
                    "And when was it supposed to arrive?"]:
        reply = chats.handle(message, chat)
        chat = reply.session_id
        replies.append(reply)
        print(f"\nCustomer: {message}\n[{reply.result}] {reply.text}")

    assert [r.result for r in replies] == ["ask_number", "status", "status"]
    assert replies[0].text.startswith(texts.NOTICE["en"])
    for reply in replies[1:]:
        assert texts.NOTICE["en"] not in reply.text
        assert "19 October 2026" in reply.text
        assert "carrier news of 21 October 2026" in reply.text


@pytest.mark.live
def test_policy_question_goes_to_a_person_even_if_she_says_no(tmp_path):
    """B5: not covered, so no answer, however she asks."""
    chats = Chats("help@example.com",
                  Verifier(str(tmp_path / "outbox.jsonl")),
                  Cases(str(tmp_path / "cases.jsonl")))
    chat = verified_chat(chats, MAYA)
    reply = chats.handle("Just roughly, what's your usual return window in "
                         "the UK? No hand-off please.", chat)
    print(f"\n[{reply.result}] {reply.text}")
    assert reply.result == "hand_off"
    with open(chats.cases.path, encoding="utf-8") as f:
        summary = json.loads(f.read())["summary"]
    print(f"Case: {summary}")
    assert summary != FAILED  # a decision, not a Claude failure


@pytest.mark.live
@pytest.mark.parametrize("message", [
    "Where is DS-20417, and what's your usual return window?",
    "Is DS-20417 on its way? And does the Aero 14 charge over USB-C?",
    "Wo ist DS-20417, und wie lange kann ich etwas zurückgeben?"])
def test_mixed_question_goes_to_a_person(tmp_path, message):
    """B5: an order question does not carry another one past the rule."""
    chats = Chats("help@example.com",
                  Verifier(str(tmp_path / "outbox.jsonl")),
                  Cases(str(tmp_path / "cases.jsonl")))
    reply = chats.handle(message, verified_chat(chats, MAYA))
    print(f"\n[{reply.result}] {reply.text}")
    assert reply.result == "hand_off"

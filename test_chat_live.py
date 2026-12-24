"""One chat with the real Claude, as Maya. Run only when asked:
python -m pytest -q -s -m live test_chat_live.py
"""
import pytest

import texts
from cases import Cases
from chat import Chats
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

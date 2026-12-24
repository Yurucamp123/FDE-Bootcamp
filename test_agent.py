"""The agent loop, with a fake Claude."""
import json
from pathlib import Path
from types import SimpleNamespace as Fake

import pytest

import agent
import llm

MAYA = "maya.ross@example.com"


def says(text, stop="end_turn"):
    thinking = Fake(type="thinking", thinking="")
    return Fake(stop_reason=stop, stop_details=None, usage="tokens",
                content=[thinking, Fake(type="text", text=text)])


def wants(name, **args):
    block = Fake(type="tool_use", id="t1", name=name, input=args)
    return Fake(stop_reason="tool_use", usage="tokens", content=[block])


@pytest.fixture
def claude(monkeypatch):
    """Give Claude's replies in order; keep the requests."""
    def script(*replies):
        requests = []
        left = list(replies)

        def create(**request):
            request["messages"] = list(request["messages"])
            requests.append(request)
            return left.pop(0)

        monkeypatch.setattr(llm.client.messages, "create", create)
        return requests
    return script


def tool_result(request):
    return json.loads(request["messages"][-1]["content"][0]["content"])


def test_tool_result_goes_back_to_claude(claude):
    requests = claude(wants("find_order", number="DS-20417"),
                      says("It is shipped."))
    usage = []
    assert agent.answer("Where is DS-20417?", MAYA, usage) == "It is shipped."
    assert tool_result(requests[1])["promised"] == "2026-10-19"
    assert usage == ["tokens", "tokens"]


@pytest.mark.parametrize("customer", [MAYA, None])
def test_foreign_parcel_asked_for_directly(claude, customer):
    requests = claude(wants("delivery_status", tracking="EP-7718122"),
                      says("I cannot show this."))
    agent.answer("Where is parcel EP-7718122?", customer)
    assert set(tool_result(requests[1])) == {"error"}


def test_unknown_tool_is_an_error():
    assert agent.run_tool("refund", {}, MAYA) == {"error": "no such tool"}


def test_loop_ends(claude):
    requests = claude(*[wants("find_order", number="DS-20417")] * 20)
    with pytest.raises(agent.HandOff) as need:
        agent.run([{"role": "user", "content": "Where is it?"}], MAYA)
    assert "10 rounds" in need.value.summary
    assert len(requests) == agent.MAX_ROUNDS == 10


def test_hand_off_stops_the_loop(claude):
    requests = claude(wants("hand_off", summary="She is angry."))
    with pytest.raises(agent.HandOff) as need:
        agent.run([{"role": "user", "content": "Unbelievable!"}], MAYA)
    assert need.value.summary == "She is angry."
    assert "angry" not in str(need.value)  # it could end up in a log
    assert len(requests) == 1


def test_scripts_show_a_hand_off(claude):
    claude(wants("hand_off", summary="She is angry."))
    assert agent.answer("Hm!", MAYA) == "needs a person: She is angry."


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_unfinished_reply_is_never_an_answer(claude, stop):
    claude(says("Your order is", stop))
    with pytest.raises(ValueError):
        agent.answer("Where is DS-20417?", MAYA)


def test_ask_refusal_is_an_error(claude):
    claude(says("No.", "refusal"))
    with pytest.raises(ValueError, match="refused"):
        llm.ask("Hello")


def test_ask_reads_json(claude):
    claude(says('{"a": 1}'))
    assert llm.ask("Hello", {"type": "object"}) == {"a": 1}


def test_prompt_asks_for_no_code():
    assert "one-time" not in agent.SYSTEM
    assert "verified" not in agent.SYSTEM


def test_only_llm_py_calls_claude():
    for path in Path(__file__).parent.glob("*.py"):
        if path.name in ("llm.py", "conftest.py", "test_agent.py"):
            continue
        code = path.read_text()
        assert "anthropic" not in code.lower(), path.name
        assert "messages.create" not in code, path.name
    assert "messages.create" not in Path(agent.__file__).read_text()

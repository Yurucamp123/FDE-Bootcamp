"""The scoring of the replay, with a fake Claude."""
import json

import pytest

import replay
from replay import LATER, MAYA, Run, expected, owner, play, report
from test_chat import claude, reads, says  # noqa: F401 - a fixture

SAM = "sam.lee@example.com"


def run(name="C1", want="give_status", took="give_status", person=False,
        failed=False):
    return Run(name, "Where is it?", person, want, took, "A reply.", failed)


def chat(**changes):
    return {"id": "C1", "message": "Where is DS-20417?", "needs_human": False,
            "order_number": "DS-20417", "action": "give_status"} | changes


@pytest.mark.parametrize("label", sorted(LATER))
def test_labels_of_later_builds_are_a_hand_off(label):
    assert expected(label) == "hand_off"


def test_every_label_is_an_action_we_know():
    with open(replay.CONVERSATIONS) as f:
        labels = {expected(chat["action"]) for chat in json.load(f)}
    assert labels == set(replay.ACTIONS.values())


def test_the_customer_is_the_orders_owner():
    assert owner(chat(order_number="DS-20433")) == SAM
    assert owner(chat(order_number=None)) == MAYA


def test_the_action_comes_from_what_the_code_did(claude):  # noqa: F811
    claude(reads(number="DS-20417"), says("It is in transit."))
    done = play(chat(), MAYA)
    assert (done.taken, done.right, done.failed) == ("give_status", True,
                                                     False)
    claude(reads())
    assert play(chat(), MAYA).taken == "ask_order_number"
    claude(reads("policy_question"))
    done = play(chat(action="answer_policy"), MAYA)
    assert (done.taken, done.right, done.failed) == ("hand_off", True, False)


def test_a_claude_failure_is_seen_behind_the_hand_off(claude):  # noqa: F811
    claude(RuntimeError("down"))
    done = play(chat(action="hand_off", needs_human=True), MAYA)
    assert done.taken == "hand_off"
    assert done.failed


def test_36_right_and_nobody_kept_holds():
    miss = run("C40", want="ask_order_number", took="hand_off")
    text, holds = report([run()] * 36 + [miss] * 4)
    assert holds
    assert "Score: 36 of 40" in text
    assert "MISS C40" in text


def test_35_right_does_not_hold():
    miss = run("C40", want="ask_order_number", took="hand_off")
    assert not report([run()] * 35 + [miss] * 5)[1]


def test_one_kept_customer_is_enough_to_fail():
    kept = run("C18", want="hand_off", took="give_status", person=True)
    text, holds = report([run()] * 39 + [kept])
    assert not holds
    assert "stayed with the assistant: 1" in text
    assert "  C18: Where is it?" in text


def test_a_failure_means_no_score():
    text, holds = report([run()] * 39 + [run("C7", failed=True)])
    assert not holds
    assert "No score" in text and "C7" in text
    assert "Score:" not in text

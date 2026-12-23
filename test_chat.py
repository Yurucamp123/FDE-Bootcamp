"""The chat without a server, with a fake Claude."""
import csv
import json
from types import SimpleNamespace as Fake

import pytest

import llm
import texts
from chat import HISTORY_LIMIT, IDLE_SECONDS, Chats, clean_number
from reply_check import is_safe
from tools import ORDERS

MAYA = "maya.ross@example.com"
CONTACT = "help@example.com"
LANGUAGES = list(texts.LANGUAGES)


def says(text, stop="end_turn"):
    return Fake(stop_reason=stop, stop_details=None, usage=None,
                content=[Fake(type="text", text=text)])


def reads(intent="order_status", number=None, person=False, language="en"):
    return says(json.dumps({
        "summary": "", "intent": intent, "order_number": number,
        "needs_human": person, "language": language}))


@pytest.fixture
def claude(monkeypatch):
    """Give Claude's replies in order; keep the requests."""
    def script(*replies):
        requests = []
        left = list(replies)

        def create(**request):
            requests.append(request)
            reply = left.pop(0)
            if isinstance(reply, Exception):
                raise reply
            return reply

        monkeypatch.setattr(llm.client.messages, "create", create)
        return requests
    return script


@pytest.fixture
def chats():
    return Chats(MAYA, CONTACT)


def contact(language="en"):
    return texts.CONTACT[language].format(contact=CONTACT)


@pytest.mark.parametrize("language", LANGUAGES)
def test_notice_once_per_chat(claude, chats, language):
    claude(reads(language=language), reads(language=language))
    first = chats.handle("Where is my order?", language="en")
    assert first.text == (texts.NOTICE[language] + "\n\n"
                          + texts.ASK_NUMBER[language])
    second = chats.handle("Where is it?", first.session_id)
    assert second.session_id == first.session_id
    assert second.text == texts.ASK_NUMBER[language]


@pytest.mark.parametrize("language", LANGUAGES)
def test_button_never_calls_claude(claude, chats, language):
    requests = claude()
    reply = chats.handle("", language=language, button=True)
    assert reply.result == "contact"
    assert reply.text == texts.NOTICE[language] + "\n\n" + contact(language)
    assert requests == []


@pytest.mark.parametrize("read", [
    reads(person=True, number="DS-20417"),
    reads("return_request", "DS-20417"),
    reads("policy_question"), reads("product_question"),
    reads("contract_price"), reads("other")])
def test_everything_else_gets_the_contact(claude, chats, read):
    requests = claude(read)
    reply = chats.handle("Hello")
    assert reply.result == "contact"
    assert reply.text.endswith(contact())
    assert len(requests) == 1  # the agent never sees it


def test_number_then_follow_up_without_it(claude, chats):
    requests = claude(
        reads(), reads(number="ds 20417", language="other"),
        says("It is in transit."),
        reads(), says("The promised date was 2026-10-19."))
    first = chats.handle("Where is my order?")
    assert first.result == "ask_number"
    second = chats.handle("ds 20417", first.session_id)
    assert second.result == "status"
    assert second.text == (
        "It is in transit.\n\n"
        "Order DS-20417: shipped. Promised date: 19 October 2026.\n"
        "Parcel EP-7718204: in transit, Leeds depot "
        "(carrier news of 21 October 2026).")
    third = chats.handle("When was it due?", first.session_id)
    assert third.text.startswith("The promised date was 19 October 2026.")
    assert "Customer: ds 20417" in requests[3]["messages"][0]["content"]
    assert len(requests[4]["messages"]) == 5


def test_reply_language(claude, chats):
    claude(reads(language="other"), reads(language="de"),
           reads(language="other"))
    first = chats.handle("DS?", language="fr")
    assert first.text.endswith(texts.ASK_NUMBER["fr"])  # the widget's
    chat = first.session_id
    second = chats.handle("Wo ist meine Bestellung?", chat, "fr")
    assert second.text == texts.ASK_NUMBER["de"]  # the message's
    third = chats.handle("??", chat, "fr")
    assert third.text == texts.ASK_NUMBER["de"]  # the chat's


def test_foreign_and_unknown_order_look_the_same(claude, chats):
    replies = []
    for number in ["DS-20433", "DS-99999"]:
        claude(reads(number=number))
        reply = chats.handle(f"Where is {number}?")
        replies.append(reply.text.replace(number, "X"))
    assert replies[0] == replies[1]


def test_unreadable_number_is_not_the_old_order(claude, chats):
    claude(reads(number="DS-20417"), says("Hello."),
           reads(number="ABC-1"))
    first = chats.handle("Where is DS-20417?")
    second = chats.handle("And ABC-1?", first.session_id)
    assert second.result == "ask_number"


@pytest.mark.parametrize("invented", [
    "It arrives on 2026-10-30.", "It arrives tomorrow.",
    "It arrives in 3 days.", "It was delivered.",
    "Sie wurde zugestellt.", "I passed this to a colleague."])
def test_invented_words_are_removed(claude, chats, invented):
    claude(reads(number="DS-20417"), says(invented))
    reply = chats.handle("Where is DS-20417?")
    assert invented not in reply.text
    assert "Order DS-20417: shipped." in reply.text


@pytest.mark.parametrize("replies", [
    [RuntimeError("Where is my secret order?")],
    [says("No.", "refusal")],
    [says("not json")],
    [reads(number="DS-20417"), RuntimeError("down")],
    [reads(number="DS-20417"), says("No.", "refusal")]])
def test_claude_fails(claude, chats, caplog, replies):
    claude(*replies)
    reply = chats.handle("Where is my secret order?")
    assert reply.result == "contact"
    assert reply.text == texts.NOTICE["en"] + "\n\n" + contact()
    assert "secret" not in caplog.text


def test_idle_chat_is_forgotten(claude):
    now = [0.0]
    chats = Chats(MAYA, CONTACT, clock=lambda: now[0])
    first = chats.handle("", button=True)
    now[0] = IDLE_SECONDS
    assert chats.handle("", first.session_id,
                        button=True).session_id == first.session_id
    now[0] += IDLE_SECONDS + 1
    assert chats.handle("", first.session_id,
                        button=True).session_id != first.session_id
    assert len(chats.sessions) == 1


def test_history_has_a_limit(chats):
    chat = None
    for _ in range(HISTORY_LIMIT):
        chat = chats.handle("", chat, button=True).session_id
    history = chats.sessions[chat].history
    assert len(history) == HISTORY_LIMIT
    assert history[0]["role"] == "user"


def test_no_customer_no_chat():
    with pytest.raises(ValueError):
        Chats("", CONTACT)


@pytest.mark.parametrize("said, number", [
    ("ds 20489", "DS-20489"), ("DS-20489", "DS-20489"),
    ("20489", "DS-20489"), ("DS20489", "DS-20489"),
    ("DS-204891", None), ("BIZ-UK-00871", None)])
def test_clean_number(said, number):
    assert clean_number(said) == number


@pytest.mark.parametrize("language", LANGUAGES)
def test_code_can_write_the_facts_of_every_order(language):
    """All statuses are translated, and our own words pass our check."""
    with open("data/carrier.csv") as f:
        news = {row["tracking"]: row for row in csv.DictReader(f)}
    for order in ORDERS:
        parcels = [news[tracking] for tracking in order["tracking"]]
        assert order["number"] in texts.show_facts(order, parcels, language)
        said = texts.STATUS[order["status"]][language]
        for parcel in parcels:
            said += ", " + texts.PARCEL_STATUS[parcel["status"]][language]
        assert is_safe(said, order, parcels), said


@pytest.mark.parametrize("language", LANGUAGES)
def test_check_knows_our_status_words(language):
    """Each status word is refused when the data says something else."""
    order = {"number": "DS-1", "items": [], "promised": "2026-10-19",
             "status": "none"}
    for table in [texts.STATUS, texts.PARCEL_STATUS]:
        for words in table.values():
            assert not is_safe(words[language], order, []), words[language]

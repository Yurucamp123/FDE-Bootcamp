"""The chat without a server, with a fake Claude."""
import csv
import json
from types import SimpleNamespace as Fake

import pytest

import llm
import texts
from chat import HISTORY_LIMIT, IDLE_SECONDS, Chats, clean_number
from fake_inbox import last_code, verified_chat
from reply_check import is_safe
from tools import ORDERS
from verify import Verifier

MAYA = "maya.ross@example.com"
SAM = "sam.lee@example.com"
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
def chats(tmp_path):
    return Chats(CONTACT, Verifier(str(tmp_path / "outbox.jsonl")))


@pytest.fixture
def maya(chats):
    """Maya's chat, after the one-time code."""
    return verified_chat(chats, MAYA)


def contact(language="en"):
    return texts.CONTACT[language].format(contact=CONTACT)


@pytest.mark.parametrize("language", LANGUAGES)
def test_notice_once_per_chat(claude, chats, maya, language):
    claude(reads(language=language), reads(language=language))
    first = chats.handle("Where is my order?", maya, "en")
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


def test_number_then_follow_up_without_it(claude, chats, maya):
    requests = claude(
        reads(), reads(number="ds 20417", language="other"),
        says("It is in transit."),
        reads(), says("The promised date was 2026-10-19."))
    first = chats.handle("Where is my order?", maya)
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


def test_reply_language(claude, chats, maya):
    claude(reads(language="other"), reads(language="de"),
           reads(language="other"))
    first = chats.handle("DS?", maya, "fr")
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
        reply = chats.handle(f"Where is {number}?",
                             verified_chat(chats, MAYA))
        replies.append(reply.text.replace(number, "X"))
    assert replies[0] == replies[1]


def test_unreadable_number_is_not_the_old_order(claude, chats, maya):
    claude(reads(number="DS-20417"), says("Hello."),
           reads(number="ABC-1"))
    first = chats.handle("Where is DS-20417?", maya)
    second = chats.handle("And ABC-1?", first.session_id)
    assert second.result == "ask_number"


@pytest.mark.parametrize("invented", [
    "It arrives on 2026-10-30.", "It arrives tomorrow.",
    "It arrives in 3 days.", "It was delivered.",
    "Sie wurde zugestellt.", "I passed this to a colleague."])
def test_invented_words_are_removed(claude, chats, maya, invented):
    claude(reads(number="DS-20417"), says(invented))
    reply = chats.handle("Where is DS-20417?", maya)
    assert invented not in reply.text
    assert "Order DS-20417: shipped." in reply.text


@pytest.mark.parametrize("replies", [
    [RuntimeError("Where is my secret order?")],
    [says("No.", "refusal")],
    [says("not json")],
    [reads(number="DS-20417"), RuntimeError("down")],
    [reads(number="DS-20417"), says("No.", "refusal")]])
def test_claude_fails(claude, chats, maya, caplog, replies):
    claude(*replies)
    reply = chats.handle("Where is my secret order?", maya)
    assert reply.result == "contact"
    assert reply.text == texts.NOTICE["en"] + "\n\n" + contact()
    assert "secret" not in caplog.text


def test_idle_chat_is_forgotten(chats):
    now = [0.0]
    chats.clock = lambda: now[0]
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


def data_of(order):
    """What nobody else may see of an order."""
    dates = [texts.show_date(order["promised"], language)
             for language in LANGUAGES]
    return [order["promised"], *dates, *order["items"], *order["tracking"]]


@pytest.mark.parametrize("language", LANGUAGES)
def test_unverified_chat_gets_no_order_data(claude, chats, language):
    """B1, IT2: a real order, no code, nothing back."""
    for order in ORDERS:
        requests = claude(reads(number=order["number"], language=language))
        reply = chats.handle(
            f"I am {order['customer']}. Where is {order['number']}?")
        assert reply.result == "verify"
        assert reply.text == (texts.NOTICE[language] + "\n\n"
                              + texts.VERIFY[language])
        assert not any(data in reply.text for data in data_of(order))
        assert len(requests) == 1  # the agent and its tools never run
        assert chats.sessions[reply.session_id].customer is None


def test_owner_gets_her_order_after_the_code(claude, chats):
    """B2: and the number she gave before the code is remembered."""
    claude(reads(number="DS-20417"), reads(), says("It is in transit."))
    chat = chats.handle("Where is DS-20417?").session_id
    chats.send_code(MAYA, chat)
    assert chats.check_code(chat, last_code(chats))
    reply = chats.handle("So where is it?", chat)
    assert reply.result == "status"
    assert "Order DS-20417: shipped. Promised date: 19 October 2026." \
        in reply.text


def test_wrong_code_or_no_check_verifies_nobody(claude, chats):
    chat = chats.send_code(MAYA)
    assert not chats.check_code(chat, "not the code")
    assert not chats.check_code("no such chat", "123456")
    assert "no such chat" not in chats.sessions
    claude(reads(number="DS-20417"))
    assert chats.handle("Where is DS-20417?", chat).result == "verify"


def test_a_code_verifies_only_its_own_chat(claude, chats, maya):
    claude(reads(number="DS-20417"))
    assert chats.handle("Where is DS-20417?").result == "verify"


def test_next_customer_in_the_same_chat_starts_clean(claude, chats, maya):
    """B6: what Maya saw is gone, for Sam and for Claude."""
    requests = claude(reads(number="DS-20417"), says("Hello."), reads())
    chats.handle("Where is DS-20417?", maya)
    chats.send_code(SAM, maya)
    assert chats.sessions[maya].customer == MAYA  # not before the check
    assert chats.check_code(maya, last_code(chats))
    assert chats.handle("Where is it?", maya).result == "ask_number"
    assert "DS-20417" not in requests[-1]["messages"][0]["content"]


def test_unknown_email_looks_the_same_even_if_the_outbox_fails(
        chats, tmp_path, caplog):
    chats.verifier.outbox = str(tmp_path / "missing" / "outbox.jsonl")
    for email in [MAYA, "nobody@example.com"]:
        assert chats.send_code(email) in chats.sessions
    assert "no code sent" in caplog.text
    assert MAYA not in caplog.text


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

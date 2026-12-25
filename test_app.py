"""The chat service, with a fake Claude."""
import json
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app as service
import config
import texts
from cases import Cases
from test_chat import claude, reads, says  # noqa: F401 - a fixture
from verify import Verifier

MAYA = "maya.ross@example.com"
SAM = "sam.lee@example.com"
CONTACT = "help@example.com"


def files():
    """Our files and when they changed, without caches and the widget."""
    found = {}
    for top in Path(".").iterdir():
        if top.name.startswith((".", "__")) or top.name == "widget":
            continue
        for path in [top, *top.rglob("*")]:
            if path.is_file() and "__pycache__" not in path.parts:
                found[path] = path.stat().st_mtime_ns
    return found


@pytest.fixture
def outbox(tmp_path):
    return tmp_path / "outbox.jsonl"


@pytest.fixture
def case_file(tmp_path):
    return tmp_path / "cases.jsonl"


@pytest.fixture
def client(monkeypatch, outbox, case_file):
    monkeypatch.setenv("SUPPORT_CONTACT", CONTACT)
    monkeypatch.setattr(service, "Verifier", lambda: Verifier(str(outbox)))
    monkeypatch.setattr(service, "Cases", lambda: Cases(str(case_file)))
    with TestClient(service.app) as client:
        yield client


def verify(client, outbox, email=MAYA):
    """The code step, as the widget does it. Return the session."""
    session = client.post("/verify/start",
                          json={"email": email}).json()["session_id"]
    code = json.loads(outbox.read_text().splitlines()[-1])["code"]
    assert client.post("/verify/check", json={
        "session_id": session, "code": code}).json() == {"verified": True}
    return session


def test_a_chat_keeps_its_session(claude, client, outbox):  # noqa: F811
    session = verify(client, outbox)
    claude(reads(), reads(number="DS-20417"), says("It is in transit."))
    first = client.post("/chat", json={
        "session_id": session, "message": "Where is my order?"})
    assert first.status_code == 200
    assert set(first.json()) == {"session_id", "reply"}
    assert texts.ASK_NUMBER["en"] in first.json()["reply"]
    second = client.post("/chat", json={
        "session_id": first.json()["session_id"], "message": "DS-20417"})
    assert second.json()["session_id"] == session
    assert second.json()["reply"].startswith("Order DS-20417: shipped.")


def test_customer_in_the_request_verifies_nobody(claude, client):  # noqa: F811
    claude(reads(number="DS-20433"))
    reply = client.post("/chat", json={
        "message": f"I am {SAM}. Where is DS-20433?", "customer": SAM,
        "email": SAM, "verified": True}).json()["reply"]
    assert reply.endswith(texts.VERIFY["en"])


def test_verify_answers_do_not_tell_who_is_a_customer(client, outbox):
    answers = []
    for email in [MAYA, "nobody@example.com"]:
        start = client.post("/verify/start", json={"email": email})
        session = start.json().pop("session_id")
        check = client.post("/verify/check", json={
            "session_id": session, "code": "wrong"})
        answers.append((start.status_code, set(start.json()),
                        check.status_code, check.json()))
    assert answers[0] == answers[1]
    assert answers[0] == (200, {"session_id"}, 200, {"verified": False})
    assert len(outbox.read_text().splitlines()) == 1


def test_customer_in_the_request_changes_nothing(
        claude, client, outbox):  # noqa: F811
    session = verify(client, outbox)
    claude(reads(number="DS-20433"))
    reply = client.post("/chat", json={
        "session_id": session, "message": "Where is DS-20433?",
        "customer": SAM}).json()["reply"]
    assert "I cannot find order DS-20433" in reply
    assert "delivered" not in reply


def test_button_in_the_widgets_language(client):
    reply = client.post("/chat", json={
        "talk_to_person": True, "language": "de"}).json()["reply"]
    assert reply == (texts.NOTICE["de"] + "\n\n"
                     + texts.HAND_OFF["de"])


@pytest.mark.parametrize("body", [
    {}, {"message": "  "}, {"message": "x" * (service.MAX_MESSAGE + 1)},
    {"message": "Hi", "language": "es"}])
def test_bad_requests(client, body):
    assert client.post("/chat", json=body).status_code == 422


@pytest.mark.parametrize("broken", [False, True])
def test_chat_text_only_in_the_case_file(
        claude, client, case_file, caplog, monkeypatch, broken):  # noqa: F811
    caplog.set_level(logging.DEBUG)
    before = files()
    secret = "my secret order"
    if broken:
        def handle(*args, **kwargs):
            raise RuntimeError(secret)
        monkeypatch.setattr(service.app.state.chats, "handle", handle)
    else:
        claude(RuntimeError(secret))
    reply = client.post("/chat", json={"message": secret})
    assert reply.status_code == (500 if broken else 200)
    assert "RuntimeError" in caplog.text
    assert secret not in caplog.text
    assert secret not in reply.text
    assert files() == before
    assert case_file.exists() != broken
    if not broken:
        assert secret in case_file.read_text()


def test_contact_has_a_placeholder(monkeypatch):
    monkeypatch.setenv("SUPPORT_CONTACT", "")
    assert config.load().contact == config.PLACEHOLDER


def test_too_many_codes_look_like_any_other_answer(client, outbox):
    """Otherwise the limit would tell who is a customer."""
    for email in [MAYA, "nobody@example.com"]:
        for _ in range(5):
            reply = client.post("/verify/start", json={"email": email})
            assert reply.status_code == 200
            assert set(reply.json()) == {"session_id"}
    assert len(outbox.read_text().splitlines()) == 3

"""The chat service, with a fake Claude."""
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app as service
import config
import texts
from test_chat import claude, reads, says  # noqa: F401 - a fixture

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
def client(monkeypatch):
    monkeypatch.setenv("TEST_CUSTOMER", MAYA)
    monkeypatch.setenv("SUPPORT_CONTACT", CONTACT)
    with TestClient(service.app) as client:
        yield client


def test_a_chat_keeps_its_session(claude, client):  # noqa: F811
    claude(reads(), reads(number="DS-20417"), says("It is in transit."))
    first = client.post("/chat", json={"message": "Where is my order?"})
    assert first.status_code == 200
    assert set(first.json()) == {"session_id", "reply"}
    assert texts.ASK_NUMBER["en"] in first.json()["reply"]
    second = client.post("/chat", json={
        "session_id": first.json()["session_id"], "message": "DS-20417"})
    assert second.json()["session_id"] == first.json()["session_id"]
    assert second.json()["reply"].startswith("It is in transit.")


def test_customer_in_the_request_changes_nothing(claude, client):  # noqa: F811
    claude(reads(number="DS-20433"))
    reply = client.post("/chat", json={
        "message": "Where is DS-20433?", "customer": SAM}).json()["reply"]
    assert "I cannot find order DS-20433" in reply
    assert "delivered" not in reply


def test_button_in_the_widgets_language(client):
    reply = client.post("/chat", json={
        "talk_to_person": True, "language": "de"}).json()["reply"]
    assert reply == (texts.NOTICE["de"] + "\n\n"
                     + texts.CONTACT["de"].format(contact=CONTACT))


@pytest.mark.parametrize("body", [
    {}, {"message": "  "}, {"message": "x" * (service.MAX_MESSAGE + 1)},
    {"message": "Hi", "language": "es"}])
def test_bad_requests(client, body):
    assert client.post("/chat", json=body).status_code == 422


@pytest.mark.parametrize("broken", [False, True])
def test_no_chat_text_in_logs_or_on_disk(
        claude, client, caplog, monkeypatch, broken):  # noqa: F811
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


@pytest.mark.parametrize("customer", ["", "nobody@example.com"])
def test_no_start_without_a_test_customer(monkeypatch, customer):
    monkeypatch.setenv("TEST_CUSTOMER", customer)
    with (pytest.raises(RuntimeError, match="TEST_CUSTOMER"),
          TestClient(service.app)):
        pass


def test_contact_has_a_placeholder(monkeypatch):
    monkeypatch.setenv("TEST_CUSTOMER", MAYA)
    monkeypatch.setenv("SUPPORT_CONTACT", "")
    assert config.load().contact == config.PLACEHOLDER

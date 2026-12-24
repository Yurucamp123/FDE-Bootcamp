"""The one-time code, with a fake clock and the outbox in a temp folder."""
import json

import pytest

from verify import MAX_TRIES, VALID_SECONDS, Verifier

MAYA = "maya.ross@example.com"


class Mail:
    """A verifier, its clock and its outbox."""

    def __init__(self, path):
        self.path = path
        self.now = 1000.0
        self.verifier = Verifier(str(path), clock=lambda: self.now)

    def sent(self):
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines()]

    def start(self, chat="chat", email=MAYA):
        """Ask for a code and read it from the outbox."""
        self.verifier.start(chat, email)
        return self.sent()[-1]["code"]


@pytest.fixture
def mail(tmp_path):
    return Mail(tmp_path / "outbox.jsonl")


def wrong(code):
    return "000000" if code != "000000" else "111111"


def test_right_code(mail):
    code = mail.start()
    assert len(code) == 6 and code.isdecimal()
    assert mail.sent() == [{"to": MAYA, "code": code}]
    assert mail.verifier.check("chat", f" {code} ") == MAYA


def test_email_as_people_type_it(mail):
    code = mail.start(email=" Maya.Ross@Example.com ")
    assert mail.verifier.check("chat", code) == MAYA


def test_code_works_once(mail):
    code = mail.start()
    assert mail.verifier.check("chat", code) == MAYA
    assert mail.verifier.check("chat", code) is None


def test_last_try_still_works(mail):
    code = mail.start()
    for _ in range(MAX_TRIES - 1):
        assert mail.verifier.check("chat", wrong(code)) is None
    assert mail.verifier.check("chat", code) == MAYA


def test_three_wrong_codes_block_the_right_one(mail):
    code = mail.start()
    for _ in range(3):
        assert mail.verifier.check("chat", wrong(code)) is None
    assert mail.verifier.check("chat", code) is None


@pytest.mark.parametrize("seconds, customer", [
    (VALID_SECONDS - 1, MAYA), (VALID_SECONDS, None)])
def test_valid_for_ten_minutes(mail, seconds, customer):
    assert VALID_SECONDS == 600
    code = mail.start()
    mail.now += seconds
    assert mail.verifier.check("chat", code) == customer


def test_code_of_another_chat(mail):
    code = mail.start("chat")
    assert mail.verifier.check("other", code) is None
    assert mail.verifier.check("chat", code) == MAYA


def test_new_code_replaces_the_old_one(mail, monkeypatch):
    codes = iter([111111, 222222])
    monkeypatch.setattr("verify.secrets.randbelow", lambda _: next(codes))
    old, new = mail.start(), mail.start()
    assert mail.verifier.check("chat", old) is None
    assert mail.verifier.check("chat", new) == MAYA


def test_code_keeps_its_leading_zeros(mail, monkeypatch):
    monkeypatch.setattr("verify.secrets.randbelow", lambda _: 42)
    assert mail.start() == "000042"
    assert mail.verifier.check("chat", "42") is None
    assert mail.verifier.check("chat", "000042") == MAYA


def test_unknown_email_looks_the_same_and_sends_nothing(mail):
    assert mail.verifier.start("chat", "nobody@example.com") is None
    assert mail.sent() == []
    assert mail.verifier.check("chat", "123456") is None


@pytest.mark.parametrize("code", ["", "abc", "１２３４５６", "é"])
def test_odd_codes_are_only_wrong(mail, code):
    mail.start()
    assert mail.verifier.check("chat", code) is None


def test_expired_codes_are_forgotten(mail):
    mail.start("old")
    mail.now += VALID_SECONDS
    mail.start("new")
    assert set(mail.verifier.pending) == {"new"}

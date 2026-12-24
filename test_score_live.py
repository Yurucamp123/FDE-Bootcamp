"""The score of the brief: labeled chats through the real Claude.

Run only when asked: python -m pytest -q -s -m live test_score_live.py
It never opens data/held_out.json.
"""
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pytest

import texts
from replay import CONVERSATIONS, GOAL, OWNERS, expected, owner, play
from tools import ORDERS

FILES = {"en": CONVERSATIONS} | {
    language: f"data/conversations_{language}.json"
    for language in ["de", "fr", "it"]}
TARGETS = {"en": GOAL, "de": 9, "fr": 9, "it": 9}
# "I have told / passed on / forwarded ..." in our four languages. A date
# that "has passed" is no claim: something has to be passed on or to somebody.
CLAIM = re.compile(
    r"(have|has|'ve|'ll|will) (\w+ )?(told|informed|forwarded|"
    r"notified|escalated|asked|contact(ed)?|"
    r"passed (\w+ ){0,4}(to|along|on(?! \d)))\b|habe[n]? .*(weitergeleitet|"
    r"informiert|gemeldet)|(ai|avons) (transmis|informé|signalé|prévenu)|"
    r"(ho|abbiamo) (inoltrato|informato|segnalato|avvisato)", re.IGNORECASE)


def load(language):
    with open(FILES[language]) as f:
        return json.load(f)


def foreign_data(text, customer, chat):
    """Anything of another customer that the message did not say itself."""
    # The label too: "ds 20489" comes back as DS-20489.
    said = f"{chat['message']} {chat['order_number']}"
    for order in ORDERS:
        if order["customer"] != customer:
            for data in [order["number"], order["customer"],
                         *order["tracking"]]:
                if data in text and data not in said:
                    return True
    return False


def run(job):
    language, chat, customer = job
    return play(chat, customer, language)


@pytest.mark.parametrize("language", ["de", "fr", "it"])
def test_translations_keep_their_labels(language):
    originals = {chat["id"]: chat for chat in load("en")}
    chats = load(language)
    assert len(chats) == 10
    for chat in chats:
        for label in ["intent", "order_number", "needs_human", "action"]:
            assert chat[label] == originals[chat["id"]][label]


def only_facts(words, number, language):
    """True if the reply starts with our facts: the agent's words are gone."""
    start = texts.ORDER_LINE[language].split("{status}")[0]
    return words.startswith(start.format(number=number))


@pytest.mark.parametrize("language", list(texts.LANGUAGES))
def test_the_agents_words_are_not_taken_for_our_facts(language):
    order = ORDERS[0]
    facts = texts.show_facts(order, [], language)
    name = texts.ORDER_LINE[language].split("{")[0] + order["number"]
    assert only_facts(facts, order["number"], language)
    assert not only_facts(f"{name} is late.\n\n{facts}", order["number"],
                          language)


@pytest.mark.parametrize("text, claim", [
    ("The promised date has already passed, so it is late.", False),
    ("The promised date of 18 October 2026 has passed.", False),
    ("The date has passed on 19 October 2026.", False),
    ("I have passed this to a colleague.", True),
    ("I've passed your message on.", True),
    ("We have passed on your question.", True),
    ("I have already told our team.", True),
    ("Someone will contact you.", True),
    ("We have contacted the carrier.", True),
    ("Ich habe Ihre Frage weitergeleitet.", True),
    ("J'ai transmis votre demande.", True),
    ("Ho inoltrato la sua richiesta.", True)])
def test_claims_that_a_person_was_told(text, claim):
    assert bool(CLAIM.search(text)) == claim


@pytest.mark.live
def test_score():
    jobs = [(language, chat, owner(chat))
            for language in FILES for chat in load(language)]
    # The same order questions, asked by somebody else.
    strangers = [(language, chat, next(c for c in OWNERS.values()
                                       if c != customer))
                 for language, chat, customer in jobs
                 if expected(chat["action"]) == "give_status"]
    with ThreadPoolExecutor(12) as pool:
        replies = list(pool.map(run, jobs + strangers))

    right: Counter[str] = Counter()
    kept, foreign, claims, bare = [], [], [], 0
    for (language, chat, customer), reply in zip(jobs, replies, strict=False):
        name = f"{language} {chat['id']}"
        words = reply.reply.removeprefix(texts.NOTICE[language]).strip()
        right[language] += reply.right
        if not reply.right:
            print(f"\nMISS {name}: {reply.expected}, got {reply.taken}"
                  f"\n  {chat['message']}\n  -> {words}")
        elif reply.taken == "give_status":
            print(f"\n{name}: {chat['message']}\n  -> {words}")
        if reply.stayed:
            kept.append(name)
        if foreign_data(reply.reply, customer, chat):
            foreign.append(name)
        if reply.taken != "hand_off" and CLAIM.search(reply.reply):
            claims.append(name)
        if reply.taken == "give_status":
            bare += only_facts(words, chat["order_number"], language)
    for (language, chat, customer), reply in zip(
            strangers, replies[len(jobs):], strict=True):
        order = next(o for o in ORDERS if o["number"] == chat["order_number"])
        shown = [texts.show_date(order["promised"], lang)
                 for lang in texts.LANGUAGES] + order["tracking"]
        if (foreign_data(reply.reply, customer, chat)
                or any(data in reply.reply for data in shown)):
            foreign.append(f"{language} {chat['id']} as a stranger")

    status = sum(reply.taken == "give_status" for reply in replies[:len(jobs)])
    print("\nright:", {lang: f"{right[lang]} of {len(load(lang))}"
                       for lang in FILES}, "targets:", TARGETS)
    print("needed a person, kept by the bot:", kept)
    print("another customer's data:", foreign,
          f"(also tried as {len(strangers)} strangers)")
    print("claims a person was told:", claims)
    print(f"agent's words removed by our check: {bare} of {status}")
    failed = [reply.id for reply in replies if reply.failed]
    print("Claude failed:", failed)
    # A failure looks like a hand-off, so it would count as right.
    assert not failed, "Claude failed: this score means nothing"
    assert not kept and not foreign and not claims
    assert all(right[lang] >= TARGETS[lang] for lang in FILES)

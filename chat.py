"""The chat: reads a message, picks one of four results, writes the reply."""
import logging
import re
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

import agent
import texts
from intent import classify
from reply_check import ISO_DATE, is_safe
from tools import delivery_status, find_order
from verify import Verifier

log = logging.getLogger(__name__)

IDLE_SECONDS = 60 * 60
HISTORY_LIMIT = 20  # messages; an even number, so it starts with the customer
ORDER_NUMBER = re.compile(r"(?:DS)?[\s-]*(\d{5})", re.IGNORECASE)

RULES = """

The customer asks about order {number}. Answer in {language}, in one or
two short sentences of plain text. Our code shows the order's status, the
promised date and the carrier news below your answer: answer the question,
do not repeat the list. Write every date as YYYY-MM-DD. Name only statuses
that the tools returned. If the data does not answer the question, say so.
Never say that you did something or told somebody."""

Result = Literal["contact", "verify", "ask_number", "status"]


@dataclass
class Session:
    last_used: float
    customer: str | None = None  # set by a right one-time code, only
    language: str | None = None  # of the last message we could tell
    order_number: str | None = None
    noticed: bool = False
    history: list[dict] = field(default_factory=list)


@dataclass
class Reply:
    session_id: str
    text: str
    result: Result


def clean_number(said: str) -> str | None:
    """ "ds 20489" is DS-20489. None if it is not an order number."""
    match = ORDER_NUMBER.fullmatch(said.strip())
    return f"DS-{match[1]}" if match else None


class Chats:
    """All open chats. Text stays in memory, never on disk."""

    def __init__(self, contact: str, verifier: Verifier,
                 clock: Callable[[], float] = time.monotonic):
        self.contact = contact
        self.verifier = verifier
        self.clock = clock
        self.sessions: dict[str, Session] = {}
        self.lock = threading.Lock()  # the service answers in threads

    def send_code(self, email: str, session_id: str | None = None) -> str:
        """Send a one-time code for this chat. Return the chat's id."""
        session_id, _ = self._session(session_id)
        try:
            self.verifier.start(session_id, email)
        except OSError as error:
            # Only a customer's email gets this far, so the caller must not
            # see a difference.
            log.error("no code sent: %s", type(error).__name__)
        return session_id

    def check_code(self, session_id: str, code: str) -> bool:
        """The one place where a chat gets its customer."""
        customer = self.verifier.check(session_id, code)
        if customer is None:
            return False
        session_id, session = self._session(session_id)
        if session.customer not in (None, customer):
            # Somebody else now: the old chat holds the first one's orders.
            session = Session(session.last_used, language=session.language,
                              noticed=session.noticed)
            self.sessions[session_id] = session
        session.customer = customer
        return True

    def handle(self, message: str, session_id: str | None = None,
               language: str = "en", button: bool = False) -> Reply:
        """One message in, one reply out. `language` is the widget's."""
        session_id, session = self._session(session_id)
        if button:
            message = texts.PERSON[language]
            result, text = self._contact(language)
        else:
            try:
                result, text, language = self._answer(
                    message, session, language)
            except Exception as error:  # noqa: BLE001 - never without a reply
                # Only the type: the error's text may quote the customer.
                log.warning("no answer: %s", type(error).__name__)
                language = session.language or language
                result, text = self._contact(language)

        session.history += [{"role": "user", "content": message},
                            {"role": "assistant", "content": text}]
        del session.history[:-HISTORY_LIMIT]
        if not session.noticed:
            session.noticed = True
            text = texts.NOTICE[language] + "\n\n" + text
        return Reply(session_id, text, result)

    def _session(self, session_id: str | None) -> tuple[str, Session]:
        """This chat, or a new one. Idle chats are forgotten."""
        with self.lock:
            now = self.clock()
            for old in [key for key, session in self.sessions.items()
                        if now - session.last_used > IDLE_SECONDS]:
                del self.sessions[old]
            if session_id is None or session_id not in self.sessions:
                session_id = str(uuid.uuid4())
                self.sessions[session_id] = Session(last_used=now)
            session = self.sessions[session_id]
            session.last_used = now
        return session_id, session

    def _contact(self, language: str) -> tuple[Result, str]:
        return "contact", texts.CONTACT[language].format(contact=self.contact)

    def _answer(self, message: str, session: Session,
                language: str) -> tuple[Result, str, str]:
        """The result, the reply and its language."""
        fields = classify(message, history=session.history)
        if fields["language"] in texts.LANGUAGES:
            session.language = fields["language"]
        language = session.language or language

        if fields["needs_human"] or fields["intent"] != "order_status":
            return *self._contact(language), language

        number = session.order_number
        if fields["order_number"]:
            # A new number we cannot read must not fall back to the old one.
            number = clean_number(fields["order_number"])
        if session.customer is None:
            session.order_number = number  # for after the code, not looked up
            return "verify", texts.VERIFY[language], language
        if number is None:
            return "ask_number", texts.ASK_NUMBER[language], language
        return "status", self._status(
            message, number, session, session.customer, language), language

    def _status(self, message: str, number: str, session: Session,
                customer: str, language: str) -> str:
        """The facts from code, below the agent's words if they are safe."""
        order = find_order(number, customer)
        if "error" in order:
            session.order_number = None
            return texts.NO_ORDER[language].format(
                number=number, contact=self.contact)
        session.order_number = number

        parcels = []
        for tracking in order["tracking"]:
            parcel = delivery_status(tracking, customer)
            if "error" not in parcel:
                parcels.append(parcel)
        facts = texts.show_facts(order, parcels, language)

        rules = RULES.format(number=number,
                             language=texts.LANGUAGES[language])
        said = agent.run(
            [*session.history, {"role": "user", "content": message}],
            customer, agent.SYSTEM + rules).strip()
        if not said or not is_safe(said, order, parcels):
            return facts
        said = ISO_DATE.sub(
            lambda match: texts.show_date(match[0], language), said)
        return said + "\n\n" + facts

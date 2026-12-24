"""The chat service: the widget sends a message, we reply.

Start it with: uvicorn app:app
"""
import logging
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, model_validator

import config
from cases import Cases
from chat import Chats
from verify import Verifier

log = logging.getLogger(__name__)

MAX_MESSAGE = 2000  # characters


@asynccontextmanager
async def lifespan(app: FastAPI):
    """A chat has no customer until a one-time code is checked."""
    app.state.chats = Chats(config.load().contact, Verifier(), Cases())
    yield


app = FastAPI(title="DemoStore chat", lifespan=lifespan)


class ChatIn(BaseModel):
    session_id: str | None = Field(None, max_length=100)
    message: str = Field("", max_length=MAX_MESSAGE)
    language: Literal["en", "de", "fr", "it"] = "en"  # the widget's
    talk_to_person: bool = False  # the button; the message is not read

    @model_validator(mode="after")
    def has_a_message(self):
        if not self.talk_to_person and not self.message.strip():
            raise ValueError("the message is empty")
        return self


class ChatOut(BaseModel):
    session_id: str
    reply: str


class CodeIn(BaseModel):
    session_id: str | None = Field(None, max_length=100)
    email: str = Field(min_length=1, max_length=254)


class CodeOut(BaseModel):
    session_id: str  # and nothing else: never whether the email is known


class CheckIn(BaseModel):
    session_id: str = Field(max_length=100)
    code: str = Field(max_length=20)


class CheckOut(BaseModel):
    verified: bool


@app.post("/verify/start")
def verify_start(body: CodeIn, request: Request) -> CodeOut:
    """Send a one-time code. The answer is the same for every email."""
    chats: Chats = request.app.state.chats
    return CodeOut(session_id=chats.send_code(body.email, body.session_id))


@app.post("/verify/check")
def verify_check(body: CheckIn, request: Request) -> CheckOut:
    """Is the code right? If so, the chat belongs to that customer."""
    chats: Chats = request.app.state.chats
    return CheckOut(verified=chats.check_code(body.session_id, body.code))


@app.post("/chat")
def chat(body: ChatIn, request: Request) -> ChatOut:
    """One message in, one reply out."""
    chats: Chats = request.app.state.chats
    try:
        reply = chats.handle(body.message, body.session_id, body.language,
                             button=body.talk_to_person)
    except Exception as error:  # noqa: BLE001 - logged by type only
        # Only the type: the error's text may quote the customer.
        log.error("chat failed: %s", type(error).__name__)
        raise HTTPException(500, "The chat failed.") from None
    return ChatOut(session_id=reply.session_id, reply=reply.text)

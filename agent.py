"""The agent loop: Claude asks for tools, our code runs them."""
import json

import llm
from tools import TOOLS, delivery_status, find_order

SYSTEM = """You are the DemoStore support assistant.
Answer questions about orders with the tools, in two or three
short sentences. Never guess a date or a status. If a tool
returns an error, say that you cannot show this order here."""
MAX_ROUNDS = 10


class HandOff(Exception):
    """This chat needs a person. The summary is for that person."""

    def __init__(self, summary):
        super().__init__("a person is needed")  # no chat text in the logs
        self.summary = summary


def run_tool(name, args, customer):
    """Run the tool Claude asked for, for our customer."""
    if name == "find_order":
        return find_order(args["number"], customer)
    if name == "delivery_status":
        return delivery_status(args["tracking"], customer)
    return {"error": "no such tool"}


def answer(message, customer, usage=None):
    """Answer one message, without a chat before it. Opens no case."""
    try:
        return run([{"role": "user", "content": message}], customer,
                   usage=usage)
    except HandOff as need:
        return f"needs a person: {need.summary}"


def run(messages, customer, system=SYSTEM, usage=None):
    """Loop until Claude stops asking for tools, or wants a person."""
    messages = list(messages)
    for _ in range(MAX_ROUNDS):
        response = llm.chat(messages, system, TOOLS, usage)
        if response.stop_reason == "end_turn":
            return llm.text_of(response)
        if response.stop_reason != "tool_use":
            raise ValueError(f"no answer: {response.stop_reason}")
        messages.append({"role": "assistant",
                         "content": response.content})
        results = []
        for block in response.content:
            if block.type == "tool_use" and block.name == "hand_off":
                raise HandOff(block.input["summary"])
            if block.type == "tool_use":
                result = run_tool(block.name, block.input,
                                  customer)
                results.append({"type": "tool_result",
                                "tool_use_id": block.id,
                                "content": json.dumps(result)})
        messages.append({"role": "user", "content": results})
    raise HandOff(f"The assistant found no answer in {MAX_ROUNDS} rounds.")

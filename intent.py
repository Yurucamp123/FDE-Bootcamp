"""What the customer wants: the shape of the answer, and classify."""
from llm import MODEL, ask

SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "intent": {
            "type": "string",
            "enum": ["order_status", "return_request",
                     "policy_question", "product_question",
                     "contract_price", "small_talk", "other"],
        },
        "order_number": {"type": ["string", "null"]},
        "needs_human": {"type": "boolean"},
        "also_asks": {"type": "boolean"},
        "language": {"type": "string",
                     "enum": ["en", "de", "fr", "it", "other"]},
    },
    "required": ["summary", "intent", "order_number", "needs_human",
                 "also_asks", "language"],
    "additionalProperties": False,
}

PROMPT = """You read one message from a DemoStore customer.
First explain in one sentence what the customer wants.
Then choose the intent. small_talk is only for a message that is nothing
but a greeting, thanks or a goodbye; if it asks or wants anything, or if
the thanks are sarcastic, it is not small_talk.
Copy the order number if there is one.
Set needs_human if the customer asks for a person, is angry, or has a
problem that the order's status cannot solve: a parcel marked delivered
that is not there, damage, a wrong charge, or a change to an order.
The same goes for a refund, a cancellation, compensation or refusing the
parcel, even if she only announces it or ties it to a condition such as
the day the parcel comes, and even if she also asks where the order is.
A customer is also angry without saying so: she is fed up, sarcastic, or
complains that a failed delivery cost her time or money. This counts even
if the message is about where an order is.
A calm question about when or where an order comes, even a late one, does
not need a person.
Set also_asks if the message asks about an order's status or delivery and
also asks a second, separate question about something else: returns,
warranty, payment or another policy, a product, or a price. Every question
about the order, its parcels or its dates is part of the first one.
Set language to the language of the message, or to other if it is
another language or too short to tell.
"""

SO_FAR = """
The chat so far is only there to understand the message. Take the
order number and the language from the message alone.

Chat so far:
"""


def classify(message, model=MODEL, usage=None, history=()):
    """Ask Claude what one customer message is about."""
    prompt = PROMPT
    if history:
        prompt += SO_FAR
        for turn in history:
            who = "Customer" if turn["role"] == "user" else "Assistant"
            prompt += f"{who}: {turn['content']}\n"
    return ask(prompt + "\nMessage: " + message, SCHEMA, model, usage)

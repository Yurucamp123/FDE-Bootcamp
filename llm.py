"""Talk to Claude: every call goes through this file."""
import json

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()
client = Anthropic()
MODEL = "claude-sonnet-5-5"


def send(usage, **request):
    """Make one call. A refusal is an error, never an answer."""
    response = client.messages.create(max_tokens=1000, **request)
    if usage is not None:
        usage.append(response.usage)
    if response.stop_reason == "refusal":
        details = response.stop_details
        category = details.category if details else None
        raise ValueError(f"Claude refused: {category}")
    return response


def text_of(response):
    """The text of a response, without its other blocks."""
    parts = [block.text for block in response.content
             if block.type == "text"]
    if not parts:
        raise ValueError(f"no text, stopped: {response.stop_reason}")
    return "".join(parts)


def ask(prompt, schema=None, model=MODEL, usage=None):
    """Send one prompt. Return the text, or a dict that fits the schema."""
    config = {"effort": "low"}
    if schema:
        config["format"] = {"type": "json_schema", "schema": schema}
    response = send(
        usage,
        model=model,
        output_config=config,
        messages=[{"role": "user", "content": prompt}],
    )
    text = text_of(response)
    if schema:
        return json.loads(text)
    return text


def chat(messages, system, tools, usage=None):
    """One step of a chat with tools. Return the whole response."""
    return send(
        usage,
        model=MODEL,
        output_config={"effort": "low"},
        system=system,
        tools=tools,
        messages=messages,
    )

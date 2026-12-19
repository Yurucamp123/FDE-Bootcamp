
import json

"""Talk to Claude: one function for every call."""
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()
client = Anthropic()
MODEL = "claude-sonnet-5-5"

def ask(prompt, schema=None, model=MODEL, usage=None):
    """Send one prompt. Return the text, or a dict that fits the schema."""
    config = {"effort": "low"}
    if schema:
        config["format"] = {"type": "json_schema", "schema": schema}
    response = client.messages.create(
        model=model,
        max_tokens=1000,
        output_config=config,
        messages=[{"role": "user", "content": prompt}],
    )
    if usage is not None:
        usage.append(response.usage)
    text = response.content[-1].text
    if schema:
        return json.loads(text)
    return text;

# whole = ask(QUESTION)
# print(whole)

# check("whole_response", whole=whole)

# def ask(prompt):
#     """Send one prompt and return the text of the reply."""
#     response = client.messages.create(
#         model=MODEL,
#         max_tokens=1000,
#         output_config={"effort": "low"},
#         messages=[{"role": "user", "content": prompt}],
#     )
#     return response.content[-1].text

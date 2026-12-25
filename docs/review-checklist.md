# Review checklist

What a person checks on every phase before accepting it. One line each.

**The work**
- Only this phase of `docs/plan.md` was done, and each ticked box is really done.
- A changed decision is in `docs/spec.md` first; if it changes a business line, Marco has confirmed it.
- Every quick solution has a line in `docs/quick-fixes.md`, and what is fixed is gone from it.

**The tests**
- The fast tests, ruff, mypy and tsc pass on the version to be committed.
- Each new rule has a test that fails without it.
- If a prompt, a tool or the model changed: `python replay.py` ran at least three times, and G1 held each time.
- If a prompt, a tool or the model changed: `test_attack_live.py` ran, and every rule held.
- A live test of a rule that must always hold ran three times, and a person read the replies.
- No label was changed, and `data/held_out.json` was not used for tuning.

**Rules that must always hold: in code with a fast test, not only in a prompt**
- No order data before the one-time code, and only the customer's own orders after it.
- The customer comes only from a checked code, never from the message, the request or the model.
- Dates and statuses shown to the customer come from the order data.
- What this build does not cover goes to a person, and the assistant does not try to answer it.
- Only our fixed text says that a person was told, and only after the case was saved.
- No reply promises money or says that something was done, and no tool moves money.
- Every model call goes through `llm.py`, and the model name is one constant there.

**The page and the commit**
- A person tried the page: before the code, after it, another customer's order, and another language.
- Logs hold no chat text, codes or emails.
- `.env`, `data/outbox.jsonl` and `data/cases.jsonl` are not in the commit.

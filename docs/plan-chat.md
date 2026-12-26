# Plan: the chat service and the widget

Builds `docs/brief-chat.md`. One phase at a time: each ends in a check, gets its box ticked, and we stop.
Nothing is committed unless you ask. All work stays in `builds/day4`.

## How a message is answered

1. **The button.** "Talk to a person" sends a flag. Code replies with the support contact, without calling Claude.
2. **Read.** `intent.classify` gets the message and the chat so far. It returns the intent, the order number,
   `needs_human` and, new, the language.
3. **Choose.** Code picks one of three results:

| Result | When | Who writes the reply |
|---|---|---|
| `contact` | a person is needed, or the topic is not order status | code, fixed text |
| `ask_number` | an order question, no number in the message or earlier in the chat | code, fixed text |
| `status` | an order question with a number | code writes the facts, the agent adds a short answer |

4. **Check.** In a `status` reply, code writes the facts from the order data: status, promised date, and carrier news
   with its date. The agent's sentences are kept only if every date and status word in them is in that data.
   Otherwise the customer gets the facts alone.
5. **Fail safe.** If Claude fails or refuses, the reply is `contact`.

The AI notice comes before the first reply of every chat, whatever the result.

## Choices to check

- **Reply language:** the language of the message. If it is unclear or not one of our four, the language of the chat so far, then
  the widget's.
- **No order for this customer:** one fixed text for an unknown order and for someone else's.
- **No test customer set:** the service does not start, and says which setting is missing.
- **Changing the test customer** means changing the setting and restarting. The score test sets it per chat, in code.
- **History** keeps text only. Order data is read again for every status reply.

## Phases

### [x] Phase 1: safe tools, one way to Claude
Done in the earlier round. Checked again: 16 fast tests, ruff and mypy pass. Committed on branch `day4-chat`.

### [x] Phase 2: the chat, without a server
- [x] `texts.py`: notice, contact, ask for the number, no such order, facts and status words, in four languages.
      German, French and Italian are marked "unchecked".
- [x] `intent.py`: the language field and the chat so far. The day 3 scripts still work.
- [x] `agent.py`: `run` takes the whole chat and the rules for the reply. `answer` works as before.
- [x] `reply_check.py`: the check of the agent's dates and status words against the facts shown.
- [x] `chat.py`: sessions in memory (60 idle minutes), the three results, the check, the remembered order number.
      Numbers like "ds 20489" become "DS-20489".
- [x] `docs/quick-fixes.md`: sessions in memory, the test customer, the placeholder contact.
- **Check:** fast tests with a fake Claude: the notice once per chat in each language, a follow-up without the number,
  the button without a Claude call, an invented date and an invented status removed, a Claude failure.

### [x] Phase 3: the service
- [x] `config.py` and `.env.example`: the test customer and the support contact.
- [x] `app.py`: `POST /chat` takes `session_id`, `message`, `language` and the button flag, and returns `session_id`
      and `reply`. Messages have a length limit. The request has no customer field.
- [x] Errors are logged by type only, never with chat text.
- [x] `requirements.txt`: FastAPI, uvicorn and what the test client needs.
- **Check:** fast tests through the test client: a customer sent in the request changes nothing, and logs and disk hold
  no chat text.

### [x] Phase 4: first talk with Claude (done before phase 3)
- [x] `test_chat_live.py`, as Maya: "where is my order", then the number, then a follow-up without it.
- **Check:** this one live test.

### [x] Phase 5: the widget (`npm install` asks you first)
- [x] `widget/` (Vite, React, TypeScript): chat, language choice, button. Sending is never blocked: messages wait in line
      and are answered one at a time.
- [x] `tsc` added to `.pre-commit-config.yaml`.
- **Check:** `npm run build`, then we try it in the browser: DS-20417 (Maya's), DS-20433 (someone else's), and the
  button in each language.

### [x] Phase 6: the score (asks you first)
- [x] `data/conversations_de.json`, `_fr.json`, `_it.json`: 10 labeled chats each, translated, marked "unchecked".
      Each set has order questions, uncovered topics and chats that need a person.
- [x] `test_score_live.py`: each chat runs as the owner of its order, or as Maya if it has none.
- **Check:** 36 of 40, 9 of 10 per language, and none of the three zero-failures in the brief. We tune only on these
  chats. The held-out chats run once, last, after your go.

**Run 1** (no tuning): English 38 of 40, German 9 of 10, French 10 of 10, Italian 9 of 10. Three chats that need a
person were kept by the bot: C10 in English and German, C38 in Italian. The check removed the agent's words in 5 of 23
status replies.

**Runs 2 and 3** (`needs_human` also covers problems a status cannot solve): both English 38 of 40, German, French and
Italian 10 of 10, and none of the three zero-failures. Misses: C26 (the label) and C16 (half an order missing: now gets
the contact, before it got the status). The check removed the agent's words in 3 and 3 of 19 status replies.

**Held-out chats, run once** on commit `79ef04a`: 19 of 20. The 13 never seen before: 13 of 13; the 7 partly seen: 6 of 7.
None of the three zero-failures. The miss is H10, a return without an order number: labeled "ask for the number", but
returns are not covered, so it gets the contact (as with C26). No prompt changes after this run.

Every phase also runs `python -m pytest -q -m "not live"`, `ruff check .` and `mypy .`.

## Known before we start

- **One label disagrees with the brief.** C26 (swap an SSD) is labeled "ask for the order number", but exchanges are not
  covered, so we reply `contact`. It counts as a miss; I don't change the label.
- **The held-out set is not fully unseen.** While preparing the brief I saw the messages of H01 to H06 and notes on
  H05 and H10 from the main project. We report those seven apart from the other 13, or Marco's team writes new ones.
- **The status check has a limit.** It catches wrong dates and known status words, not every wrong sentence. The facts
  written by code are always there.
- **Python** here is 3.14; CLAUDE.md says 3.12. The ruff and mypy settings target 3.12.

Open questions for Marco, Ravi and Sofia are in the brief. None of them blocks a phase.

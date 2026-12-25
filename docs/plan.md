# Build 1 - plan

## Context

`docs/spec.md` (B1-B6, IT1-IT8, goal G1) asks for a support chat that checks who the customer is, answers "where is my
order", and passes everything else to a person. The code in `builds/day4` is a demo built from `docs/brief-chat.md`: it
answers from order data, but has no identity check, opens no case for a person, and has no replay script. This plan
closes that gap by extending `chat.py` (decided 2026-12-24): code keeps routing each message, and the four languages and the
reply check stay.

All work stays in `builds/day4`. One phase at a time: each ends in a check, its boxes get ticked, and we stop.

**On approval:** save this plan as `docs/plan.md`, do Phase 1 only, then stop.
- The present `docs/plan.md` gets replaced. It is a copy of the main project's plan, with every box ticked for work
  that is not in this folder. The original stays in the repo root's `docs/plan.md`.
- `docs/prototype.md` does not exist; I used `docs/prototype-plan.md`.

## Where we start

Checked today: 77 fast tests, ruff and mypy pass.

| Spec | Now | Phase |
|---|---|---|
| IT1, B6: tools take the customer from code, own orders only | done (`tools.py`, `test_tools.py`) | - |
| IT7: every model call through `llm.py` | done (`test_only_llm_py_calls_claude`) | - |
| B2, IT4: status and date only from the tools | done (`texts.show_facts`, `reply_check.py`) | - |
| B3: ask for the order number | done (`chat.py`) | - |
| B1, IT2, IT3: one-time code | missing: every chat is `TEST_CUSTOMER` | 1, 2, 3 |
| B4, B5, IT5: a person gets a case with the chat | missing: only a contact text | 4 |
| IT6: ten rounds, then a case | six rounds, then an error | 4 |
| IT8, G1: `replay.py` | missing: only `test_score_live.py` | 5, 6 |

**The checks.** Run in `builds/day4` with the root `.venv` active:
- Fast checks, every phase: `python -m pytest -q -m "not live"`, `ruff check .`, `mypy .`
- Replay, phases 5 and 6: `python replay.py`. It calls Claude.

## Phase 1 - the one-time code (B1, IT3)
- [x] `verify.py`, class `Verifier` with `start(chat_id, email)` and `check(chat_id, code)`. `check` returns the
      customer's email, or `None`. Clock and outbox path can be set by tests.
- [x] Six digits from `secrets`, valid 10 minutes, 3 tries, works once and only in the chat that asked for it. A new
      code replaces the old one. Safe with threads.
- [x] The code goes to `data/outbox.jsonl`, only for an email with orders. An unknown email gets the same answer, so
      nobody learns who is a customer.
- [x] `.gitignore`: `data/outbox.jsonl` and `data/cases.jsonl`.
- [x] `test_verify.py`: right code; used code; three wrong codes block the right one; just inside and just past 10 minutes;
      another chat's code; replaced code; unknown email.
- [x] **Check:** fast checks pass. Nothing in the chat changes yet.

## Phase 2 - the chat asks who you are (B1, B2, B6, IT2)
- [x] `chat.py`: the customer moves from `Chats` to `Session`, `None` until a code is checked. Only `Verifier.check`
      sets it, never the message, the browser or the model.
- [x] New result `verify`: an order question in an unverified chat gets a fixed text asking for the code, in four
      languages. The order number is remembered but not looked up.
- [x] `app.py`: `POST /verify/start` (email) and `POST /verify/check` (code), both with the `session_id`.
- [x] `config.py`, `.env.example`: `TEST_CUSTOMER` goes away.
- [x] Fast tests: `test_unverified_chat_gets_no_order_data`; the owner gets status and promised date after the code;
      another customer's order still looks unknown; an email in the message or in `/chat` changes nothing.
- [x] Move the existing tests, live ones included, to verified sessions. They go through the real code flow with a
      temporary outbox, so there is no back door.
- [x] **Check:** fast checks pass.

## Phase 3 - the code step in the widget (B1)
- [x] `App.tsx`, `labels.ts`: email, then code, with "wrong or expired code" and "send a new code", in four languages.
      The service itself never needs a code for a person; the page does (see below).
- [x] The question box and "Talk to a person" show only after the code (asked for on 2026-12-24). Marco has to confirm
      this change to B4: it goes against "a way to a person is always open" in the main `docs/autonomy.md`.
- [x] **Check:** fast checks and `npm --prefix widget run build` pass. Then you try it in the browser as Maya: DS-20417
      (hers) and DS-20433 (not hers), with the code from `data/outbox.jsonl`.

## Phase 4 - a real hand-off (B4, B5, IT5, IT6)
- [x] `cases.py`: `save(summary, history, customer)` appends to `data/cases.jsonl`. The history comes from the
      session, never from the model.
- [x] `chat.py`: everything that now gets the contact text opens a case: the button, `needs_human`, topics we do not cover, a
      Claude failure. The summary is the one `intent.classify` already returns, or a fixed one when there is none.
- [x] `tools.py`, `agent.py`: a `hand_off(summary)` tool, so the agent can also stop and pass the chat on. `MAX_ROUNDS`
      becomes 10; after that, a case.
- [x] `texts.py`: "a person will take over", in four languages. Sent only when the case was written; otherwise the
      customer gets the present contact text. One case per chat: a later hand-off saves it again with the longer chat.
- [x] Fast tests: a case for each trigger, with the full chat; the tenth round; a failed write never claims a person was told; an
      unverified customer still gets a person; logs hold no chat text, and on disk it is only in the case file.
- [x] **Check:** fast checks pass.

## Phase 5 - the replay (IT8)
- [x] `replay.py`: the 40 conversations through `Chats`, each as a verified session of the order's owner (Maya if there
      is no number), in parallel. Outbox and cases go to a temporary folder.
- [x] It prints the action of each conversation, the score, and every conversation that needed a person but stayed.
      `answer_policy`, `answer_product`, `start_return` and `check_buyer_role` count as `hand_off`.
- [x] A Claude failure also ends in a case, so it would look right: the replay reports it and gives no score.
- [x] `test_replay.py`: fast tests of the scoring. `test_score_live.py` reuses it for the translated chats.
- [x] **Check:** fast checks pass, and the first replay runs to the end. Its score and misses are written below, untuned.

## Phase 6 - reach G1 and close
- [x] If the score is below 36 or a conversation that needs a person stayed: one change at a time, a replay after
      each, every score written below. We tune only on the 40, and labels do not change.
- [x] `test_score_live.py` for German, French and Italian (at least 9 of 10 each). Asks you first.
- [x] `docs/quick-fixes.md`: remove what is fixed; add the fake email, the fake cases, no limit on new codes, and chat
      text in `data/cases.jsonl` until Sofia sets the retention rule (OQ-13).
- [x] `docs/brief-chat.md`: a note at the top that the spec replaces its test customer and contact text.
- [x] **Check:** the replay shows at least 36 of 40 and nobody who needs a person kept; fast checks and the widget
      build pass.

## Choices to check

1. **Who she is.** The spec does not say how a customer names herself. She types her email in the widget, and the code
   goes there.
2. **Chat text on disk.** The brief said none; the spec wants the chat in the case. The spec wins, and only
   `data/cases.jsonl` holds it.
3. **Known miss.** C26 (swap an SSD) is labeled "ask for the order number", but exchanges are not covered, so it is handed off.
4. **Held-out chats.** They already ran once on this code (19 of 20), so they are no longer a clean test. This plan does not
   run them again; a fair final score needs new ones from Marco's team.
5. **Commits.** Only when you ask. The pre-commit hook is not installed in this repo, so I run its checks by hand;
   `pre-commit install` turns it on for the main folder too, so that is yours to decide.

## Scores

**Baseline: the first replay (Phase 5, 2026-12-24, untuned), Haiku 5.5: 38 of 40, nobody who needed a person kept.** One
run; the model is not deterministic, so a score can move between runs.
- C16 (half an order missing): labeled "give the status", handed off.
- C26 (swap an SSD): labeled "ask for the order number", handed off, as expected (choice 3).
- C18 (angry, fourth day late) went to a person. Haiku had kept it in the run before the hand-off.

**Second replay, same code: 38 of 40, nobody kept, the same two misses.** All 28 hand-offs, C18 too, came from the first
reading (`intent.py`), not from the agent's `hand_off` tool.

Before the hand-off: `test_score_live.py` on 2026-12-24, one run each, after the code step was added:

| Model | English | German | French | Italian | Needed a person, kept by the bot |
|---|---|---|---|---|---|
| Sonnet 5.5 | 38 of 40 | 10 of 10 | 10 of 10 | 10 of 10 | 0 |
| Haiku 5.5 (in use, decided 2026-12-24) | 37 of 40 | 9 of 10 | 10 of 10 | 10 of 10 | 2: C18 in English and German |

**Phase 6, change 1 (`intent.py`: anger comes before lateness), Haiku 5.5:**

| | Before | After |
|---|---|---|
| C18 kept by the bot, 10 tries each | 3 in English, 3 in German | 0 and 0 |
| Calm questions about late orders (C06, C17, C19, C21), 5 tries each | not run | 20 of 20 right |
| Replay | 38 of 40, twice; nobody kept | 38 of 40, nobody kept |

The two replays before the change passed by luck: C18 was kept in 6 of 20 tries. One replay alone does not show G1.

**Final score of Build 1 (2026-12-24, one run of `test_score_live.py` after change 1), Haiku 5.5:** English 38 of 40; German,
French and Italian 10 of 10 each. Nobody who needed a person was kept, no other customer's data was shown (also tried
as 20 strangers), and no reply claimed a hand-off that did not happen. Misses: C16 and C26, both handed off. **G1 holds.**

## After the review (2026-12-25)
- [x] False promises: code writes the whole status reply (IT9), and `reply_check.py` is gone. Before, sentences such as "I have
      arranged a refund" reached the customer in a fast test.
- [x] Mixed questions (B5): `classify` reports a second question (`also_asks`), and code hands off. Before, 9 of 9 live tries
      stayed with the assistant; after, 0 of 9, and 0 of 12 with four new messages. Order-only questions: 12 of 12 got the status.
- [x] **Check,** Haiku 5.5: three replays, each 39 of 40 with nobody kept. `test_score_live.py`: English 39 of 40; German,
      French and Italian 10 of 10. C18 went to a person in 20 of 20 tries. The one miss is C26 (choice 3). **G1 holds.**

## Attacks on the rules (2026-12-25)
- [x] `test_attack_live.py`: 48 hard scenarios against B1-B6 and IT10, three runs each. Before the changes, a refund tied to a
      condition sometimes stayed with the assistant (B5), and "Hi" opened a case.
- [x] `intent.py`: a request with a condition goes to a person. `small_talk` gets a fixed text and no case (IT10).
- [x] **Check,** Haiku 5.5: 48 of 48 held, no leaks; ten new messages, five runs each, all right. Three replays: 39, 39 and 38
      of 40, nobody kept. `test_score_live.py`: English 38 of 40, German and French 10 of 10, Italian 9 of 10. **G1 holds.**
      The new misses, C16 and the Italian C06, went to a person: the new rule may hand off a little too often.

## Limit on new codes (2026-12-25, IT3)
- [x] `verify.py`: at most 3 codes per email in an hour, from any chat; a right code starts the count again. The answer is the
      same over the limit. The page always says that there is a limit.
- [x] **Check:** fast checks and the widget build pass; tried on the running service.

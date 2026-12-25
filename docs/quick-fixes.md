# Quick fixes

Done the quick way for the demo. Each needs the right way before real customers.

| Where | Quick now | The right way |
|---|---|---|
| `chat.py` | Chats live in the memory of one process; a restart ends them | A store with the retention rule Sofia sets (OQ-13) |
| `verify.py` | The email is a fake: codes go to `data/outbox.jsonl`, in plain text | A real email service; codes are never written to a file |
| `verify.py` | At most 3 codes per email in an hour, counted in memory: a restart clears it, nothing limits one visitor who tries many emails, and somebody else can use up a customer's codes for an hour | The count in a store, and a limit per visitor in front of the service |
| `cases.py` | ServiceNow is a fake: cases go to `data/cases.jsonl`, and nobody reads them, but the customer reads that a person takes over | Real ServiceNow cases, and a person who answers in the chat |
| `cases.py` | Chat text and the customer's email stay in `data/cases.jsonl` for good | The retention rule Sofia sets (OQ-13) |
| `intent.py` | The rule for angry customers was written with one labeled chat (C18) in view | Measured on new messages from Marco's team |
| `chat.py` | One order per message: with two numbers, only one is answered. "The order before that one" shows the same order again | Facts for every order the customer names |
| `texts.py` | German, French and Italian are unchecked | A native speaker on Marco's team reads them |
| `config.py` | The support contact is a placeholder | The real contact, from Marco |
| `widget/` | Before the code, the page shows no way to a person: whoever cannot get a code is stuck | Marco decides: a button or a support contact on the code step |
| `chat.py` | A status reply shows every fact and does not answer the exact question; the agent runs only to decide on a hand-off, about 5 seconds per reply | Measure if the agent still finds what `intent.py` misses; if not, drop that call |
| `intent.py` | A person is needed, or a second question is there: Claude decides, code only follows | Measured on new messages from Marco's team |

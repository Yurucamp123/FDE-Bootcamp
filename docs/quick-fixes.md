# Quick fixes

Done the quick way for the demo. Each needs the right way before real customers.

| Where | Quick now | The right way |
|---|---|---|
| `chat.py` | Chats live in the memory of one process; a restart ends them | A store with the retention rule Sofia sets (OQ-13) |
| `chat.py` | Every chat belongs to one test customer | An identity check, for example a one-time code |
| `chat.py` | One order per message: with two numbers, only one is answered | Facts for every order the customer names |
| `texts.py` | German, French and Italian are unchecked | A native speaker on Marco's team reads them |
| `config.py` | The support contact is a placeholder | The real contact, from Marco |
| `reply_check.py` | Finds wrong dates and statuses by word lists | Measured on real replies, with a person reading a sample |
| `widget/` | Before the code, the page shows no way to a person: whoever cannot get a code is stuck | Marco decides: a button or a support contact on the code step |

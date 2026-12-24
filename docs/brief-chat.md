# Brief: the chat service and the widget

> **Replaced in part (2026-12-24).** Build 1 follows `docs/spec.md`. The one test customer is gone: a customer proves who
> she is with a one-time code. Instead of the support contact she gets a person: a case with the chat is saved in
> `data/cases.jsonl`, so chat text does go to disk. The contact text is left only for when no case can be saved.

Marco's agents answer "where is my order" chats all day. This first version answers those chats from order data and
points everything else to a person. It is for demo and internal use: Lena, Marco and his agents play the customer.

## What we build

1. **A chat service** (Python, FastAPI) on top of the existing agent and its two order tools.
2. **A chat widget** (React, TypeScript): one simple page, run locally, with the chat, a language choice that starts
   from the browser's language, and a "Talk to a person" button.

How it answers:

| The customer | The chat |
|---|---|
| asks about an order and gives its number | gives the status, the promised date and the last carrier news |
| asks about an order without a number | asks for the number; follow-up questions remember it |
| asks for a person, is angry, or asks anything else | sends a fixed text with the support contact |

An AI notice comes before the first reply. Everything works in English, German, French and Italian.

## Limits

- **Customer:** one test customer, set on the server. The chat text, the browser and the model cannot change it.
- **Own orders only:** another customer's order and an unknown order get the same answer.
- **Dates and statuses** come only from the order data, and code checks them. Carrier news always shows its date.
- **Fixed texts** are written by us, not by the model. They never say that a person was told, because nobody was.
- **Storage:** chat text stays in memory; none goes to disk or logs. A restart or 60 idle minutes ends a chat.
- **If Claude fails or refuses,** the customer gets the support contact text.
- **Data:** the fake orders and carrier file in `data/`. Every model call goes through `llm.py`.
- All work stays in `builds/day4`.

## Good enough to show

- At least 36 of the 40 labeled chats get the right action. Topics this version does not cover count as right when
  they get the support contact.
- At least 9 of 10 translated chats in each of German, French and Italian.
- Zero chats that need a person kept by the bot, zero with another customer's data, zero that claim a person was told.
- The 20 held-out chats run once, at the very end.

## Out of scope

- Real customers, and the identity check they need (one-time code)
- Ledgerline, the carrier's server, ServiceNow, Confluence and Atlas
- Opening a case or passing the chat to an agent
- Returns, refunds, policy and product questions, contract prices
- Placing the widget on the real website, a finished design, deployment

## Still open

None of these blocks the build; until answered, we use the choice on the right.

| Question | Who | Until then |
|---|---|---|
| Which support contact do we show? | Marco | a placeholder |
| Who checks the German, French and Italian texts? | Marco | marked "unchecked" |
| How old may carrier news be? (OQ-5) | Ravi | any age, always with its date |
| What may be stored, and for how long? (OQ-13) | Sofia | nothing |

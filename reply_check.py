"""May the customer see what the agent wrote? Code decides, not Claude.

It is strict on purpose: a dropped sentence costs little, because the
customer always gets the facts written by code. It knows dates and status
words, not meaning: a wrong sentence without either can still pass.
"""
import re
import unicodedata

ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")

# How a status is said in our four languages (start of the word is enough).
SAID = {
    "processing": r"process(ing|ed)|being prepared|bearbeit|"
                  r"en préparation|en cours de traitement|lavorazione|"
                  r"elaborazione",
    "partly shipped": r"part(ly|ially) (shipped|dispatched)|"
                      r"teilweise ver|partiellement expédi|"
                      r"parzialmente spedit|spedit\w* in parte",
    "shipped": r"shipped|dispatched|versandt|verschickt|versendet|"
               r"expédié|spedit",
    "in transit": r"in transit|on (its|the|their) way|unterwegs|en transit|"
                  r"en route|in viaggio",
    "out for delivery": r"out for delivery|in zustellung|"
                        r"en cours de livraison|in consegna",
    "delivered": r"delivered|zugestellt|geliefert|ausgeliefert|"
                 r"livrée?s?\b|consegnat",
}
# What else is true when the data has this status.
ALSO = {"partly shipped": {"shipped"}, "out for delivery": {"in transit"}}

# Days without a date. The agent has to write YYYY-MM-DD, so these are
# guesses ("may" is checked apart: it is also an English verb).
DAY_WORDS = re.compile(
    r"\b(today|tonight|tomorrow|yesterday|(mon|tues|wednes|thurs|fri|satur|"
    r"sun)days?|weekend|(next|this|last) week|"
    r"january|february|march|april|june|july|august|september|october|"
    r"november|december|"
    r"heute|morgen|übermorgen|gestern|montag|dienstag|mittwoch|donnerstag|"
    r"freitag|samstag|sonntag|wochenende|(nächste|diese|letzte)[rn]? woche|"
    r"januar|februar|märz|mai|juni|juli|oktober|dezember|"
    r"aujourd|demain|hier|lundi|mardi|mercredi|jeudi|vendredi|samedi|"
    r"dimanche|semaine|janvier|février|mars|avril|juin|juillet|août|"
    r"septembre|octobre|novembre|décembre|"
    r"oggi|domani|ieri|lunedì|martedì|mercoledì|giovedì|venerdì|sabato|"
    r"domenica|settimana|gennaio|febbraio|marzo|aprile|maggio|giugno|"
    r"luglio|agosto|settembre|ottobre|dicembre)\b")
MAY = re.compile(r"\bMay\b")

# Only our own text says that a person was told, after the case is written.
PEOPLE = re.compile(
    r"\b(team|colleague|forwarded|escalated|passed (it|this|you)|informed|"
    r"notified|kolleg|mitarbeiter|weitergeleitet|informiert|"
    r"collègue|équipe|transmis|informé|"
    r"collega|colleghi|squadra|inoltrat|informato)")


def is_safe(text: str, order: dict, parcels: list[dict]) -> bool:
    """True if every date and status word in the text is in the data."""
    text = unicodedata.normalize("NFC", text)
    dates = {order["promised"]} | {parcel["date"] for parcel in parcels}
    if not set(ISO_DATE.findall(text)) <= dates:
        return False
    if MAY.search(text):
        return False

    known = [order["number"], *order["items"]]
    for parcel in parcels:
        known += [parcel["tracking"], parcel["place"]]
    rest = ISO_DATE.sub(" ", text).casefold()
    for name in known:
        rest = rest.replace(name.casefold(), " ")
    # Any number left is another date, a number of days or another order.
    if re.search(r"\d", rest):
        return False
    if DAY_WORDS.search(rest) or PEOPLE.search(rest):
        return False

    true = {order["status"]} | {parcel["status"] for parcel in parcels}
    for status in list(true):
        true |= ALSO.get(status, set())
    return all(status in true or not re.search(words, rest)
               for status, words in SAID.items())

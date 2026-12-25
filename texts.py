"""Every text our code sends, in four languages. Claude writes none of them.

English is ours. German, French and Italian are UNCHECKED: a native speaker
on Marco's team has to read them before customers see them.
"""
from datetime import date

LANGUAGES = {"en": "English", "de": "German", "fr": "French",
             "it": "Italian"}
UNCHECKED = {"de", "fr", "it"}

NOTICE = {
    "en": "I am DemoStore's AI assistant, not a person. "
          "I can make mistakes.",
    "de": "Ich bin der KI-Assistent von DemoStore, kein Mensch. "
          "Ich kann Fehler machen.",
    "fr": "Je suis l'assistant IA de DemoStore, pas une personne. "
          "Je peux faire des erreurs.",
    "it": "Sono l'assistente IA di DemoStore, non una persona. "
          "Posso commettere errori.",
}

# Only after the case was written: it says that a person was told.
HAND_OFF = {
    "en": "I have passed this chat to our support team. A person will take "
          "over and can read what we wrote here.",
    "de": "Ich habe diesen Chat an unser Support-Team weitergegeben. Ein "
          "Mensch übernimmt und kann lesen, was wir hier geschrieben "
          "haben.",
    "fr": "J'ai transmis cette conversation à notre service client. Une "
          "personne va prendre le relais et peut lire nos échanges.",
    "it": "Ho inoltrato questa chat al nostro servizio clienti. Una "
          "persona se ne occuperà e potrà leggere ciò che abbiamo scritto.",
}

# When no case could be written. Never says that a person was told.
CONTACT = {
    "en": "Our support team can help you with this. Please contact them "
          "here: {contact}. In this chat I can only look up the status "
          "of an order.",
    "de": "Dabei kann Ihnen unser Support-Team helfen. Bitte wenden Sie "
          "sich an: {contact}. In diesem Chat kann ich nur den Status "
          "einer Bestellung nachsehen.",
    "fr": "Notre service client peut vous aider. Contactez-le ici : "
          "{contact}. Dans ce chat, je peux seulement consulter le "
          "statut d'une commande.",
    "it": "Il nostro servizio clienti può aiutarla. Lo contatti qui: "
          "{contact}. In questa chat posso solo controllare lo stato "
          "di un ordine.",
}

# For a greeting as well as for thanks: nothing was asked, so no case.
SMALL_TALK = {
    "en": "Happy to help. If you want to know where an order is, send me "
          "its number. It looks like DS-12345.",
    "de": "Gern. Wenn Sie wissen möchten, wo eine Bestellung ist, schicken "
          "Sie mir die Nummer. Sie sieht so aus: DS-12345.",
    "fr": "Avec plaisir. Si vous voulez savoir où est une commande, "
          "envoyez-moi son numéro. Il ressemble à DS-12345.",
    "it": "Volentieri. Se vuole sapere dov'è un ordine, mi mandi il "
          "numero. È simile a DS-12345.",
}

ASK_NUMBER = {
    "en": "What is your order number? It looks like DS-12345.",
    "de": "Wie lautet Ihre Bestellnummer? Sie sieht so aus: DS-12345.",
    "fr": "Quel est votre numéro de commande ? Il ressemble à DS-12345.",
    "it": "Qual è il numero del suo ordine? È simile a DS-12345.",
}

# An order question before the one-time code is checked.
VERIFY = {
    "en": "Before I can show you an order, I need to check who you are. "
          "Please enter the email address of your order. If we know it, "
          "we send you a six-digit code.",
    "de": "Bevor ich Ihnen eine Bestellung zeigen kann, muss ich prüfen, "
          "wer Sie sind. Bitte geben Sie die E-Mail-Adresse Ihrer "
          "Bestellung ein. Wenn wir sie kennen, senden wir Ihnen einen "
          "sechsstelligen Code.",
    "fr": "Avant de vous montrer une commande, je dois vérifier votre "
          "identité. Saisissez l'adresse e-mail de votre commande. Si nous "
          "la connaissons, nous vous envoyons un code à six chiffres.",
    "it": "Prima di mostrarle un ordine, devo verificare la sua identità. "
          "Inserisca l'indirizzo e-mail del suo ordine. Se lo conosciamo, "
          "le inviamo un codice di sei cifre.",
}

# The same text for an unknown order and for another customer's order.
NO_ORDER = {
    "en": "I cannot find order {number} for you. Please check the number. "
          "If it is right, contact our support team: {contact}.",
    "de": "Ich kann die Bestellung {number} für Sie nicht finden. Bitte "
          "prüfen Sie die Nummer. Wenn sie stimmt, wenden Sie sich an "
          "unser Support-Team: {contact}.",
    "fr": "Je ne trouve pas de commande {number} pour vous. Vérifiez le "
          "numéro. S'il est correct, contactez notre service client : "
          "{contact}.",
    "it": "Non trovo l'ordine {number} a suo nome. Controlli il numero. "
          "Se è corretto, contatti il nostro servizio clienti: {contact}.",
}

# What the "Talk to a person" button says for the customer.
PERSON = {
    "en": "I want to talk to a person.",
    "de": "Ich möchte mit einem Menschen sprechen.",
    "fr": "Je veux parler à une personne.",
    "it": "Vorrei parlare con una persona.",
}

ORDER_LINE = {
    "en": "Order {number}: {status}. Promised date: {promised}.",
    "de": "Bestellung {number}: {status}. Zugesagter Termin: {promised}.",
    "fr": "Commande {number} : {status}. Date promise : {promised}.",
    "it": "Ordine {number}: {status}. Data prevista: {promised}.",
}

PARCEL_LINE = {
    "en": "Parcel {tracking}: {status}, {place} "
          "(carrier news of {date}).",
    "de": "Paket {tracking}: {status}, {place} "
          "(Stand des Paketdienstes vom {date}).",
    "fr": "Colis {tracking} : {status}, {place} "
          "(information du transporteur du {date}).",
    "it": "Pacco {tracking}: {status}, {place} "
          "(notizia del corriere del {date}).",
}

NO_NEWS = {
    "en": "There is no carrier news yet.",
    "de": "Vom Paketdienst gibt es noch keine Nachricht.",
    "fr": "Le transporteur n'a pas encore donné d'information.",
    "it": "Non ci sono ancora notizie del corriere.",
}

# Below the facts, which may not answer what she asked. The words in quotes
# are the button's, as in widget/src/labels.ts.
MORE = {
    "en": "If this does not answer your question, use \"Talk to a person\".",
    "de": "Wenn das Ihre Frage nicht beantwortet, nutzen Sie bitte „Mit "
          "einem Menschen sprechen“.",
    "fr": "Si cela ne répond pas à votre question, utilisez « Parler à une "
          "personne ».",
    "it": "Se questo non risponde alla sua domanda, usi \"Parla con una "
          "persona\".",
}

STATUS = {
    "processing": {"en": "processing", "de": "in Bearbeitung",
                   "fr": "en préparation", "it": "in lavorazione"},
    "shipped": {"en": "shipped", "de": "versandt",
                "fr": "expédiée", "it": "spedito"},
    "partly shipped": {"en": "partly shipped", "de": "teilweise versandt",
                       "fr": "partiellement expédiée",
                       "it": "spedito in parte"},
    "delivered": {"en": "delivered", "de": "zugestellt",
                  "fr": "livrée", "it": "consegnato"},
}

# Not one table with STATUS: French says "livrée" for an order, "livré" for
# a parcel.
PARCEL_STATUS = {
    "in transit": {"en": "in transit", "de": "unterwegs",
                   "fr": "en transit", "it": "in transito"},
    "out for delivery": {"en": "out for delivery", "de": "in Zustellung",
                         "fr": "en cours de livraison",
                         "it": "in consegna"},
    "delivered": {"en": "delivered", "de": "zugestellt",
                  "fr": "livré", "it": "consegnato"},
}

# Depots and hubs are names and stay as the carrier writes them.
PLACE = {
    "front door": {"en": "front door", "de": "Haustür",
                   "fr": "porte d'entrée", "it": "porta d'ingresso"},
    "reception": {"en": "reception", "de": "Empfang",
                  "fr": "réception", "it": "reception"},
}

MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"],
    "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
           "August", "September", "Oktober", "November", "Dezember"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
           "août", "septembre", "octobre", "novembre", "décembre"],
    "it": ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno",
           "luglio", "agosto", "settembre", "ottobre", "novembre",
           "dicembre"],
}


def show_date(iso: str, language: str) -> str:
    """2026-10-21 as a customer reads it: 21 October 2026."""
    day = date.fromisoformat(iso)
    number = str(day.day)
    if language == "de":
        number += "."
    if day.day == 1 and language == "fr":
        number = "1er"
    if day.day == 1 and language == "it":
        number = "1º"
    return f"{number} {MONTHS[language][day.month - 1]} {day.year}"


def show_facts(order: dict, parcels: list[dict], language: str) -> str:
    """The order and its carrier news, straight from the data."""
    lines = [ORDER_LINE[language].format(
        number=order["number"],
        status=STATUS[order["status"]][language],
        promised=show_date(order["promised"], language))]
    for parcel in parcels:
        place = PLACE.get(parcel["place"], {})
        lines.append(PARCEL_LINE[language].format(
            tracking=parcel["tracking"],
            status=PARCEL_STATUS[parcel["status"]][language],
            place=place.get(language, parcel["place"]),
            date=show_date(parcel["date"], language)))
    if not parcels:
        lines.append(NO_NEWS[language])
    return "\n".join(lines)

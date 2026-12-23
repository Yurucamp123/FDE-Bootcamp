// The words on the page. German, French and Italian are UNCHECKED, like the
// texts in texts.py: a native speaker on Marco's team has to read them.

export const LANGUAGES = {
  en: "English",
  de: "Deutsch",
  fr: "Français",
  it: "Italiano",
};

export type Language = keyof typeof LANGUAGES;

interface Labels {
  title: string;
  language: string;
  person: string;
  askForPerson: string; // what the button says for the customer
  hint: string;
  question: string;
  send: string;
  typing: string;
  waiting: string; // this message is in line behind another one
  error: string;
}

export const LABELS: Record<Language, Labels> = {
  en: {
    title: "DemoStore help",
    language: "Language",
    person: "Talk to a person",
    askForPerson: "I want to talk to a person.",
    hint: "Ask where your order is.",
    question: "Your question",
    send: "Send",
    typing: "The assistant is typing…",
    waiting: "Waiting for the reply before this one…",
    error: "Something went wrong. Please try again.",
  },
  de: {
    title: "DemoStore Hilfe",
    language: "Sprache",
    person: "Mit einem Menschen sprechen",
    askForPerson: "Ich möchte mit einem Menschen sprechen.",
    hint: "Fragen Sie, wo Ihre Bestellung ist.",
    question: "Ihre Frage",
    send: "Senden",
    typing: "Der Assistent schreibt…",
    waiting: "Wartet auf die vorige Antwort…",
    error: "Etwas ist schiefgegangen. Bitte versuchen Sie es noch einmal.",
  },
  fr: {
    title: "Aide DemoStore",
    language: "Langue",
    person: "Parler à une personne",
    askForPerson: "Je veux parler à une personne.",
    hint: "Demandez où est votre commande.",
    question: "Votre question",
    send: "Envoyer",
    typing: "L'assistant écrit…",
    waiting: "En attente de la réponse précédente…",
    error: "Une erreur s'est produite. Veuillez réessayer.",
  },
  it: {
    title: "Assistenza DemoStore",
    language: "Lingua",
    person: "Parla con una persona",
    askForPerson: "Vorrei parlare con una persona.",
    hint: "Chieda dov'è il suo ordine.",
    question: "La sua domanda",
    send: "Invia",
    typing: "L'assistente sta scrivendo…",
    waiting: "In attesa della risposta precedente…",
    error: "Qualcosa è andato storto. Riprovi.",
  },
};

/** The first language of the browser that we speak, or English. */
export function browserLanguage(): Language {
  for (const tag of navigator.languages) {
    const code = tag.slice(0, 2).toLowerCase();
    if (code in LANGUAGES) return code as Language;
  }
  return "en";
}

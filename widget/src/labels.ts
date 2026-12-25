// The words on the page. German, French and Italian are UNCHECKED, like the
// texts in texts.py: a native speaker on Marco's team has to read them.

export const LANGUAGES = {
  en: "English",
  de: "Deutsch",
  fr: "Français",
  it: "Italiano",
};

export type Language = keyof typeof LANGUAGES;

export interface Labels {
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
  verify: string;
  email: string;
  sendCode: string;
  codeSent: (email: string) => string; // never says if we know it
  code: string;
  checkCode: string;
  wrongCode: string;
  newCode: string;
  otherEmail: string;
  verified: string;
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
    verify: "To see your order, first confirm your email address.",
    email: "Your email address",
    sendCode: "Send code",
    codeSent: (email) =>
      `If we know ${email}, we have sent a six-digit code there. It is valid for 10 minutes. We send at most 3 codes an hour.`,
    code: "Six-digit code",
    checkCode: "Confirm",
    wrongCode:
      "This code is wrong or has expired. After three wrong tries you need a new one.",
    newCode: "Send a new code",
    otherEmail: "Use another email",
    verified: "Your email is confirmed. You can ask about your orders.",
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
    verify:
      "Um Ihre Bestellung zu sehen, bestätigen Sie bitte zuerst Ihre E-Mail-Adresse.",
    email: "Ihre E-Mail-Adresse",
    sendCode: "Code senden",
    codeSent: (email) =>
      `Wenn wir ${email} kennen, haben wir einen sechsstelligen Code dorthin gesendet. Er ist 10 Minuten gültig. Wir senden höchstens 3 Codes pro Stunde.`,
    code: "Sechsstelliger Code",
    checkCode: "Bestätigen",
    wrongCode:
      "Dieser Code ist falsch oder abgelaufen. Nach drei falschen Versuchen brauchen Sie einen neuen.",
    newCode: "Neuen Code senden",
    otherEmail: "Andere E-Mail-Adresse",
    verified:
      "Ihre E-Mail-Adresse ist bestätigt. Sie können jetzt nach Ihren Bestellungen fragen.",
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
    verify:
      "Pour voir votre commande, confirmez d'abord votre adresse e-mail.",
    email: "Votre adresse e-mail",
    sendCode: "Envoyer le code",
    codeSent: (email) =>
      `Si nous connaissons ${email}, nous y avons envoyé un code à six chiffres. Il est valable 10 minutes. Nous envoyons au maximum 3 codes par heure.`,
    code: "Code à six chiffres",
    checkCode: "Confirmer",
    wrongCode:
      "Ce code est faux ou a expiré. Après trois essais incorrects, il vous en faut un nouveau.",
    newCode: "Envoyer un nouveau code",
    otherEmail: "Utiliser une autre adresse",
    verified:
      "Votre adresse e-mail est confirmée. Vous pouvez demander où sont vos commandes.",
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
    verify:
      "Per vedere il suo ordine, confermi prima il suo indirizzo e-mail.",
    email: "Il suo indirizzo e-mail",
    sendCode: "Invia il codice",
    codeSent: (email) =>
      `Se conosciamo ${email}, vi abbiamo inviato un codice di sei cifre. È valido per 10 minuti. Inviamo al massimo 3 codici all'ora.`,
    code: "Codice di sei cifre",
    checkCode: "Conferma",
    wrongCode:
      "Questo codice è errato o scaduto. Dopo tre tentativi errati ne serve uno nuovo.",
    newCode: "Invia un nuovo codice",
    otherEmail: "Usa un altro indirizzo",
    verified:
      "Il suo indirizzo e-mail è confermato. Può chiedere dei suoi ordini.",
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

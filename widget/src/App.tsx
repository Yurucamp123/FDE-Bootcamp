import { type FormEvent, Fragment, useEffect, useRef, useState } from "react";
import { browserLanguage, LABELS, type Language, LANGUAGES } from "./labels";
import Verify from "./Verify";

/** A question and, later, its reply. They wait in line for each other. */
interface Turn {
  id: number;
  question: string;
  state: "waiting" | "typing" | "answered" | "failed";
  reply: string;
}

interface ChatReply {
  session_id: string;
  reply: string;
}

const MAX_MESSAGE = 2000; // as in app.py

async function post<T>(path: string, body: object): Promise<T> {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`status ${response.status}`);
  return response.json();
}

export default function App() {
  const [language, setLanguage] = useState<Language>(browserLanguage);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState("");
  // Only for the page: the service decides what a chat may see.
  const [verified, setVerified] = useState(false);
  const sessionId = useRef<string | null>(null);
  const queue = useRef(Promise.resolve()); // ends when the last one is answered
  const nextId = useRef(0);
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const labels = LABELS[language];

  useEffect(() => {
    document.documentElement.lang = language;
    document.title = labels.title;
  }, [language, labels]);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [turns]);

  function update(id: number, change: Partial<Turn>) {
    setTurns((old) =>
      old.map((turn) => (turn.id === id ? { ...turn, ...change } : turn)),
    );
  }

  /** Always accepts a message. It is sent when all earlier ones are done. */
  function send(message: string, talkToPerson = false) {
    const id = nextId.current++;
    setTurns((old) => [
      ...old,
      { id, question: message, state: "waiting", reply: "" },
    ]);
    queue.current = queue.current.then(() =>
      deliver(id, message, talkToPerson),
    );
    input.current?.focus();
  }

  /** Never throws: a failed message must not stop the ones behind it. */
  async function deliver(id: number, message: string, talkToPerson: boolean) {
    update(id, { state: "typing" });
    try {
      const data = await post<ChatReply>("/chat", {
        session_id: sessionId.current,
        message,
        language,
        talk_to_person: talkToPerson,
      });
      // Another id is a new chat: the service forgot the idle one.
      if (data.session_id !== sessionId.current) setVerified(false);
      sessionId.current = data.session_id;
      update(id, { state: "answered", reply: data.reply });
    } catch {
      update(id, { state: "failed", reply: labels.error });
    }
  }

  /** In line with the messages, so that all of them share one chat. */
  function inLine<T>(request: () => Promise<T>): Promise<T> {
    const result = queue.current.then(request);
    queue.current = result.then(
      () => undefined,
      () => undefined,
    );
    return result;
  }

  function sendCode(email: string) {
    return inLine(async () => {
      const data = await post<{ session_id: string }>("/verify/start", {
        session_id: sessionId.current,
        email,
      });
      sessionId.current = data.session_id;
    });
  }

  function checkCode(code: string) {
    return inLine(async () => {
      const data = await post<{ verified: boolean }>("/verify/check", {
        session_id: sessionId.current,
        code,
      });
      return data.verified;
    });
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    const message = text.trim();
    if (!message) return;
    setText("");
    send(message);
  }

  return (
    <main className="chat">
      <header>
        <h1>{labels.title}</h1>
        <select
          aria-label={labels.language}
          value={language}
          onChange={(event) => setLanguage(event.target.value as Language)}
        >
          {Object.entries(LANGUAGES).map(([code, name]) => (
            <option key={code} value={code}>
              {name}
            </option>
          ))}
        </select>
      </header>

      {verified ? (
        <p className="verified" role="status">
          {labels.verified}
        </p>
      ) : (
        <Verify
          labels={labels}
          sendCode={sendCode}
          checkCode={checkCode}
          onVerified={() => setVerified(true)}
        />
      )}

      <div className="messages" role="log" aria-live="polite">
        {verified && turns.length === 0 && (
          <p className="hint">{labels.hint}</p>
        )}
        {turns.map((turn) => (
          <Fragment key={turn.id}>
            <p className="message customer">{turn.question}</p>
            {turn.state === "waiting" && (
              <p className="status waiting">{labels.waiting}</p>
            )}
            {turn.state === "typing" && (
              <p className="status">{labels.typing}</p>
            )}
            {turn.state === "answered" && (
              <p className="message assistant">{turn.reply}</p>
            )}
            {turn.state === "failed" && (
              <p className="message error">{turn.reply}</p>
            )}
          </Fragment>
        ))}
        <div ref={end} />
      </div>

      {verified && (
        <footer>
          <form onSubmit={submit}>
            <input
              ref={input}
              autoFocus
              aria-label={labels.question}
              placeholder={labels.question}
              value={text}
              maxLength={MAX_MESSAGE}
              onChange={(event) => setText(event.target.value)}
            />
            <button type="submit">{labels.send}</button>
          </form>
          <button
            type="button"
            className="person"
            onClick={() => send(labels.askForPerson, true)}
          >
            {labels.person}
          </button>
        </footer>
      )}
    </main>
  );
}

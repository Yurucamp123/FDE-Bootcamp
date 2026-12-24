import { type FormEvent, useState } from "react";
import type { Labels } from "./labels";

/** "code" means we asked for one. We never learn if the email is known. */
type Step = "email" | "code";

interface Props {
  labels: Labels;
  sendCode: (email: string) => Promise<void>;
  checkCode: (code: string) => Promise<boolean>;
  onVerified: () => void;
}

/** The code step: her email, then the six digits we sent there. */
export default function Verify(props: Props) {
  const { labels } = props;
  const [step, setStep] = useState<Step>("email");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<"wrongCode" | "error" | null>(null);

  /** One request at a time: a double click must not use up a try. */
  async function run(request: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setProblem(null);
    try {
      await request();
    } catch {
      setProblem("error");
    } finally {
      setBusy(false);
    }
  }

  function send() {
    return run(async () => {
      await props.sendCode(email.trim());
      setCode("");
      setStep("code");
    });
  }

  function check() {
    return run(async () => {
      if (await props.checkCode(code.trim())) {
        props.onVerified();
      } else {
        setCode("");
        setProblem("wrongCode");
      }
    });
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (step === "email") void send();
    else void check();
  }

  return (
    <section className="verify" aria-label={labels.verify}>
      <p role="status">
        {step === "email" ? labels.verify : labels.codeSent(email.trim())}
      </p>
      <form onSubmit={submit}>
        {step === "email" ? (
          <input
            key="email"
            type="email"
            autoComplete="email"
            aria-label={labels.email}
            placeholder={labels.email}
            value={email}
            maxLength={254} // as in app.py
            required
            onChange={(event) => setEmail(event.target.value)}
          />
        ) : (
          <input
            key="code"
            autoFocus
            inputMode="numeric"
            autoComplete="one-time-code"
            aria-label={labels.code}
            placeholder={labels.code}
            value={code}
            maxLength={20} // as in app.py; room for spaces around a paste
            required
            onChange={(event) => setCode(event.target.value)}
          />
        )}
        <button type="submit" disabled={busy}>
          {step === "email" ? labels.sendCode : labels.checkCode}
        </button>
      </form>
      {problem && (
        <p className="problem" role="alert">
          {labels[problem]}
        </p>
      )}
      {step === "code" && (
        <p>
          <button type="button" className="link" disabled={busy} onClick={send}>
            {labels.newCode}
          </button>
          <button
            type="button"
            className="link"
            disabled={busy}
            onClick={() => {
              setProblem(null);
              setStep("email");
            }}
          >
            {labels.otherEmail}
          </button>
        </p>
      )}
    </section>
  );
}

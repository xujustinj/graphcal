import { FormEvent, useState } from "react";

interface ChatPanelProps {
  messages: { id: string; role: "user" | "assistant"; content: string }[];
  pending: boolean;
  onSend: (message: string) => Promise<void>;
}

export function ChatPanel({ messages, pending, onSend }: ChatPanelProps) {
  const [draft, setDraft] = useState("");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const message = draft.trim();
    if (!message || pending) {
      return;
    }
    setDraft("");
    await onSend(message);
  }

  return (
    <section className="chat-panel">
      <header>
        <h1>GraphCal</h1>
        <p>Tell the graph about your life in plain language.</p>
      </header>

      <div className="chat-log">
        {messages.length === 0 ? (
          <div className="chat-empty">
            Try: "I met Alice in 2023" or "I work at Acme Corp since 2024-01-15"
          </div>
        ) : (
          messages.map((message) => (
            <article key={message.id} className={`chat-message ${message.role}`}>
              <span>{message.role === "user" ? "You" : "GraphCal"}</span>
              <p>{message.content}</p>
            </article>
          ))
        )}
      </div>

      <form className="chat-form" onSubmit={handleSubmit}>
        <textarea
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="I moved to Brooklyn last year..."
          rows={4}
          disabled={pending}
        />
        <button type="submit" disabled={pending || !draft.trim()}>
          {pending ? "Extracting..." : "Send"}
        </button>
      </form>
    </section>
  );
}

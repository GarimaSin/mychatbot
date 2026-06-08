"use client";

import { FormEvent, useMemo, useRef, useState } from "react";
import { sendChatMessage, sendFeedback } from "@/lib/api";
import type { CitationSource } from "@/lib/types";

type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  confidence?: number;
  needsHandoff?: boolean;
  sources?: CitationSource[];
  backendMessageId?: string;
};

const starterQuestions = [
  "How long does shipping take?",
  "What is your refund policy?",
  "Can I change my order after placing it?"
];

export default function ChatWidget() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content: "Hi! I am SupportPilot AI. Ask me a question about the uploaded support knowledge base."
    }
  ]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | undefined>();
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const lastAssistantId = useMemo(() => {
    return [...messages].reverse().find((msg) => msg.role === "assistant" && msg.backendMessageId)?.backendMessageId;
  }, [messages]);

  async function submitMessage(messageText: string) {
    const trimmed = messageText.trim();
    if (!trimmed || isSending) return;
    setInput("");
    setError(null);
    setIsSending(true);

    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: trimmed
    };
    setMessages((prev) => [...prev, userMessage]);

    try {
      const response = await sendChatMessage({ message: trimmed, session_id: sessionId });
      setSessionId(response.session_id);
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: response.answer,
          confidence: response.confidence,
          needsHandoff: response.needs_handoff,
          sources: response.sources,
          backendMessageId: response.message_id
        }
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setIsSending(false);
      inputRef.current?.focus();
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    submitMessage(input);
  }

  async function onFeedback(rating: 1 | -1) {
    if (!lastAssistantId) return;
    try {
      await sendFeedback(lastAssistantId, rating);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send feedback");
    }
  }

  return (
    <div className="glass shadow-soft flex h-[720px] max-h-[calc(100vh-4rem)] flex-col overflow-hidden rounded-[2rem]">
      <div className="border-b border-white/60 bg-white/50 px-6 py-5">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-black text-slate-950">Support Chat</h2>
            <p className="text-sm text-slate-500">Grounded answers with citations</p>
          </div>
          <div className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-700">Online</div>
        </div>
      </div>

      <div className="scrollbar-thin flex-1 space-y-4 overflow-y-auto px-5 py-6">
        {messages.map((message) => (
          <div key={message.id} className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[86%] rounded-3xl px-5 py-4 shadow-sm ${message.role === "user" ? "bg-slate-950 text-white" : "bg-white text-slate-800"}`}>
              <p className="whitespace-pre-wrap text-sm leading-6">{message.content}</p>
              {message.role === "assistant" && typeof message.confidence === "number" && (
                <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
                  <span className="rounded-full bg-blue-50 px-2.5 py-1 font-bold text-blue-700">
                    Confidence {Math.round(message.confidence * 100)}%
                  </span>
                  {message.needsHandoff && (
                    <span className="rounded-full bg-amber-50 px-2.5 py-1 font-bold text-amber-700">Human handoff suggested</span>
                  )}
                </div>
              )}
              {message.sources && message.sources.length > 0 && (
                <div className="mt-4 space-y-2">
                  <p className="text-xs font-black uppercase tracking-wide text-slate-400">Sources</p>
                  {message.sources.map((source) => (
                    <details key={source.chunk_id} className="rounded-2xl border border-slate-100 bg-slate-50 p-3 text-xs text-slate-600">
                      <summary className="cursor-pointer font-bold text-slate-700">
                        {source.title} • chunk {source.chunk_index} • score {source.score.toFixed(2)}
                      </summary>
                      <p className="mt-2 leading-5">{source.content_preview}</p>
                    </details>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {isSending && (
          <div className="flex justify-start">
            <div className="rounded-3xl bg-white px-5 py-4 text-sm text-slate-500 shadow-sm">Thinking with your knowledge base…</div>
          </div>
        )}
      </div>

      <div className="border-t border-white/60 bg-white/50 p-5">
        <div className="mb-3 flex flex-wrap gap-2">
          {starterQuestions.map((question) => (
            <button
              key={question}
              onClick={() => submitMessage(question)}
              className="rounded-full bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 shadow-sm ring-1 ring-slate-200 hover:bg-slate-50"
            >
              {question}
            </button>
          ))}
        </div>
        {error && <div className="mb-3 rounded-2xl bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">{error}</div>}
        <form onSubmit={onSubmit} className="flex gap-3">
          <input
            ref={inputRef}
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Type your question…"
            className="min-w-0 flex-1 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-100"
          />
          <button
            type="submit"
            disabled={isSending}
            className="rounded-2xl bg-blue-600 px-5 py-3 text-sm font-black text-white shadow-sm hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            Send
          </button>
        </form>
        <div className="mt-3 flex justify-end gap-2">
          <button onClick={() => onFeedback(1)} className="text-xs font-bold text-slate-500 hover:text-emerald-700">Helpful</button>
          <button onClick={() => onFeedback(-1)} className="text-xs font-bold text-slate-500 hover:text-rose-700">Not helpful</button>
        </div>
      </div>
    </div>
  );
}

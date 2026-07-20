"use client";

import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { sendMessage } from "../../lib/api";

const AGENT_LABELS = {
  billing: "Billing",
  technical: "Technical",
  product: "Product",
  complaint: "Complaint",
  faq: "FAQ",
};

export default function ChatPage() {
  const router = useRouter();
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "Hi! I'm the TechMart support assistant. Ask me about orders, refunds, products, or technical issues.",
      agents_used: [],
    },
  ]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [isTyping, setIsTyping] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) {
      router.push("/");
    }
  }, [router]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isTyping]);

  async function handleSend(e) {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isTyping) return;

    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setInput("");
    setIsTyping(true);

    try {
      const result = await sendMessage(trimmed, sessionId);
      setSessionId(result.session_id);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: result.answer,
          agents_used: result.agents_used || [],
          sources: result.sources || [],
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "Something went wrong reaching support. Please try again in a moment.",
          agents_used: [],
        },
      ]);
    } finally {
      setIsTyping(false);
    }
  }

  function handleLogout() {
    localStorage.removeItem("token");
    router.push("/");
  }

  return (
    <main className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="border-b border-[var(--color-border)] bg-[var(--color-surface)] px-5 py-3.5 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[var(--color-navy)] flex items-center justify-center">
            <span className="font-display text-white text-xs font-semibold">TM</span>
          </div>
          <span className="font-display font-semibold text-[var(--color-navy)]">TechMart Support</span>
        </div>
        <button
          onClick={handleLogout}
          className="text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text)] transition"
        >
          Sign out
        </button>
      </header>

      {/* Chat window */}
      <div ref={scrollRef} className="chat-scroll flex-1 overflow-y-auto px-4 py-6">
        <div className="max-w-2xl mx-auto flex flex-col gap-4">
          {messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[80%] ${msg.role === "user" ? "order-2" : ""}`}>
                {msg.role === "assistant" && msg.agents_used?.length > 0 && (
                  <div className="flex gap-1.5 mb-1.5 flex-wrap">
                    {msg.agents_used.map((agent) => (
                      <span
                        key={agent}
                        className={`tag-${agent} text-xs font-medium px-2 py-0.5 rounded-full`}
                      >
                        {AGENT_LABELS[agent] || agent}
                      </span>
                    ))}
                  </div>
                )}
                <div
                  className={`px-4 py-2.5 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap ${
                    msg.role === "user"
                      ? "bg-[var(--color-navy)] text-white rounded-br-sm"
                      : "bg-[var(--color-surface)] border border-[var(--color-border)] rounded-bl-sm"
                  }`}
                >
                  {msg.content}
                </div>
                {msg.role === "assistant" && msg.sources?.length > 0 && (
                  <p className="text-xs text-[var(--color-text-muted)] mt-1 px-1">
                    Source{msg.sources.length > 1 ? "s" : ""}: {msg.sources.join(", ")}
                  </p>
                )}
              </div>
            </div>
          ))}

          {isTyping && (
            <div className="flex justify-start">
              <div className="bg-[var(--color-surface)] border border-[var(--color-border)] rounded-2xl rounded-bl-sm px-4 py-3 flex gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-text-muted)] animate-bounce [animation-delay:-0.3s]" />
                <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-text-muted)] animate-bounce [animation-delay:-0.15s]" />
                <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-text-muted)] animate-bounce" />
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Input bar */}
      <form onSubmit={handleSend} className="border-t border-[var(--color-border)] bg-[var(--color-surface)] px-4 py-3.5">
        <div className="max-w-2xl mx-auto flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about orders, refunds, products, or technical issues..."
            className="flex-1 px-4 py-2.5 rounded-full border border-[var(--color-border)] focus:outline-none focus:ring-2 focus:ring-[var(--color-accent)] text-sm"
          />
          <button
            type="submit"
            disabled={isTyping || !input.trim()}
            className="px-5 py-2.5 rounded-full bg-[var(--color-navy)] hover:bg-[var(--color-navy-light)] text-white text-sm font-medium transition disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </form>
    </main>
  );
}
"use client";
import { useState, useRef, useEffect } from "react";
import Link from "next/link";
import { Send, Bot, User, Zap, BarChart2, Users } from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Message {
  role: "user" | "assistant";
  content: string;
  actions?: any[];
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content: "Hi! I'm your AI marketing assistant. I can help you segment customers, craft messages, and launch campaigns.\n\nTry: 'Show me my customer stats' or 'Reach out to high-value customers who haven't ordered in 60 days'"
    }
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [history, setHistory] = useState<any[]>([]);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function sendMessage() {
    if (!input.trim() || loading) return;
    const userMsg = input.trim();
    setInput("");
    setLoading(true);

    const newMessages: Message[] = [...messages, { role: "user", content: userMsg }];
    setMessages(newMessages);
    const newHistory = [...history, { role: "user", content: userMsg }];

    try {
      const res = await fetch(`${API}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: newHistory })
      });
      const data = await res.json();
      setHistory(data.messages);
      setMessages([...newMessages, {
        role: "assistant",
        content: data.reply,
        actions: data.actions_taken
      }]);
    } catch (e) {
      setMessages([...newMessages, { role: "assistant", content: "Sorry, something went wrong. Please try again." }]);
    }
    setLoading(false);
  }

  return (
    <div className="flex flex-col h-screen bg-gray-950">
      <div className="flex items-center justify-between px-6 py-4 border-b border-gray-800 bg-gray-900">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-violet-600 flex items-center justify-center">
            <Zap size={16} />
          </div>
          <span className="font-semibold text-lg">Xeno CRM</span>
          <span className="text-xs bg-violet-900 text-violet-300 px-2 py-0.5 rounded-full">AI Agent</span>
        </div>
        <nav className="flex gap-4 text-sm text-gray-400">
          <Link href="/dashboard" className="flex items-center gap-1 hover:text-white transition"><BarChart2 size={14} /> Dashboard</Link>
          <Link href="/customers" className="flex items-center gap-1 hover:text-white transition"><Users size={14} /> Customers</Link>
        </nav>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-6 space-y-4">
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            {msg.role === "assistant" && (
              <div className="w-8 h-8 rounded-full bg-violet-700 flex items-center justify-center flex-shrink-0 mt-1">
                <Bot size={14} />
              </div>
            )}
            <div className={`max-w-2xl ${msg.role === "user" ? "bg-violet-700 text-white" : "bg-gray-800 text-gray-100"} rounded-2xl px-4 py-3 text-sm leading-relaxed`}>
              <div className="whitespace-pre-wrap">{msg.content}</div>
              {msg.actions && msg.actions.length > 0 && (
                <div className="mt-3 pt-3 border-t border-gray-700 space-y-1">
                  {msg.actions.map((a, j) => (
                    <div key={j} className="text-xs text-gray-400 flex items-center gap-1">
                      <span className="text-violet-400">⚡</span>
                      <span className="font-mono">{a.tool}</span>
                      {a.result?.member_count !== undefined && <span className="text-green-400">→ {a.result.member_count} customers</span>}
                      {a.result?.sent_to !== undefined && <span className="text-green-400">→ sent to {a.result.sent_to}</span>}
                    </div>
                  ))}
                </div>
              )}
            </div>
            {msg.role === "user" && (
              <div className="w-8 h-8 rounded-full bg-gray-700 flex items-center justify-center flex-shrink-0 mt-1">
                <User size={14} />
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="flex gap-3 justify-start">
            <div className="w-8 h-8 rounded-full bg-violet-700 flex items-center justify-center">
              <Bot size={14} />
            </div>
            <div className="bg-gray-800 rounded-2xl px-4 py-3 text-sm">
              <div className="flex gap-1">
                <span className="animate-bounce" style={{animationDelay:'0ms'}}>●</span>
                <span className="animate-bounce" style={{animationDelay:'150ms'}}>●</span>
                <span className="animate-bounce" style={{animationDelay:'300ms'}}>●</span>
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {messages.length === 1 && (
        <div className="px-4 pb-2 flex flex-wrap gap-2 justify-center">
          {[
            "Show customer stats",
            "Find VIP customers (spend > 10000)",
            "Re-engage customers inactive for 90 days",
            "Show all campaigns"
          ].map(s => (
            <button key={s} onClick={() => setInput(s)}
              className="text-xs bg-gray-800 text-gray-300 hover:bg-gray-700 px-3 py-1.5 rounded-full transition">
              {s}
            </button>
          ))}
        </div>
      )}

      <div className="px-4 pb-6 pt-2">
        <div className="flex gap-2 bg-gray-800 rounded-2xl p-2 max-w-3xl mx-auto">
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === "Enter" && sendMessage()}
            placeholder="Ask anything — 'Reach VIP customers with a discount offer'..."
            className="flex-1 bg-transparent text-sm text-white placeholder-gray-500 outline-none px-2"
          />
          <button onClick={sendMessage} disabled={loading || !input.trim()}
            className="bg-violet-600 hover:bg-violet-500 disabled:opacity-40 text-white rounded-xl px-4 py-2 transition">
            <Send size={16} />
          </button>
        </div>
      </div>
    </div>
  );
}
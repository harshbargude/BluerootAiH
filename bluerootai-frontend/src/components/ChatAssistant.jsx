import React, { useEffect, useMemo, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';

const apiBaseFallback = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:5000';
const rawChatBase = import.meta.env.VITE_CHAT_API_BASE || apiBaseFallback;
const CHAT_ENDPOINT = `0.0.0.0:8000/chat`;

const SparkleIcon = () => (
  <svg className="w-5 h-5 text-cyan-100" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
  </svg>
);

const SendIcon = () => (
  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
  </svg>
);

const UserIcon = () => (
  <svg className="w-4 h-4 text-indigo-100" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
  </svg>
);

const BotIcon = () => (
  <svg className="w-4 h-4 text-cyan-100" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
  </svg>
);

const customStyles = `
  ::-webkit-scrollbar { width: 8px; height: 8px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: #334155; border-radius: 4px; }
  ::-webkit-scrollbar-thumb:hover { background: #475569; }
`;

const INITIAL_MESSAGES = [
  {
    role: 'model',
    text: "Hi! I'm your hydroponics assistant. Paste any live readings (pH, TDS, turbidity, temperature) and I'll recommend remedies or next steps."
  }
];

export default function ChatAssistant({ latestReading }) {
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState(INITIAL_MESSAGES);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const latestSummary = useMemo(() => {
    if (!latestReading) return '';
    const { ph, tds, turb, temp, ts } = latestReading;
    return [
      `Latest readings (${new Date(ts).toLocaleTimeString()}):`,
      `• pH: ${ph?.toFixed ? ph.toFixed(2) : ph ?? 'N/A'}`,
      `• TDS: ${tds?.toFixed ? tds.toFixed(2) : tds ?? 'N/A'} ppm`,
      `• Turbidity: ${turb?.toFixed ? turb.toFixed(2) : turb ?? 'N/A'} NTU`,
      `• Temperature: ${temp?.toFixed ? temp.toFixed(2) : temp ?? 'N/A'} °C`
    ].join('\n');
  }, [latestReading]);

  useEffect(() => {
    if (!isOpen) return;
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isOpen]);

  useEffect(() => {
    if (isOpen) inputRef.current?.focus();
  }, [isOpen]);

  const sendMessage = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = { role: 'user', text: input.trim() };
    const historyPayload = messages.map(msg => ({
      role: msg.role,
      parts: [{ text: msg.text }]
    }));
    console.log(historyPayload);

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await fetch(CHAT_ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMessage.text, history: historyPayload })
      });

      if (!response.body) throw new Error('ReadableStream not supported.');

      setMessages(prev => [...prev, { role: 'model', text: '' }]);
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let done = false;

      while (!done) {
        const { value, done: streamDone } = await reader.read();
        done = streamDone;
        if (!value) continue;
        const chunk = decoder.decode(value, { stream: true });
        setMessages(prev => {
          const last = prev[prev.length - 1];
          if (!last || last.role !== 'model') return prev;
          const updated = [...prev];
          updated[updated.length - 1] = { ...last, text: last.text + chunk };
          return updated;
        });
      }
    } catch (error) {
      console.error('Chat error:', error);
      setMessages(prev => [
        ...prev,
        { role: 'model', text: '**Error:** Could not connect to the AI assistant.' }
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed bottom-6 right-6 z-40 flex flex-col items-end gap-3">
      <style>{customStyles}</style>

      {isOpen && (
        <div className="w-[min(90vw,380px)] h-[520px] bg-slate-950/95 text-slate-100 rounded-3xl border border-cyan-500/20 shadow-2xl shadow-cyan-900/30 backdrop-blur-xl flex flex-col overflow-hidden">
          <header className="px-5 py-4 bg-slate-900/70 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-2xl bg-gradient-to-br from-cyan-500/30 to-blue-600/30 border border-cyan-500/30">
                <SparkleIcon />
              </div>
              <div>
                <p className="text-sm font-semibold">Remedy Assistant</p>
              </div>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="text-slate-400 hover:text-white transition"
              aria-label="Close chat"
            >
              ✕
            </button>
          </header>

          <div className="flex-1 overflow-y-auto px-4 py-3 space-y-4">
            {messages.map((msg, idx) => (
              <div
                key={`${msg.role}-${idx}`}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div className={`flex max-w-[85%] gap-2 ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
                  <div
                    className={`w-8 h-8 rounded-full flex items-center justify-center border shadow ${msg.role === 'user'
                      ? 'bg-gradient-to-br from-indigo-600 to-purple-600 border-indigo-400/40'
                      : 'bg-slate-800 border-slate-700'
                    }`}
                  >
                    {msg.role === 'user' ? <UserIcon /> : <BotIcon />}
                  </div>
                  <div
                    className={`px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap ${msg.role === 'user'
                      ? 'bg-gradient-to-br from-indigo-600/90 to-purple-700/90 text-white rounded-tr-sm'
                      : 'bg-slate-900/80 border border-slate-800/60 rounded-tl-sm'
                    }`}
                  >
                    {msg.role === 'model' ? (
                      <div className="prose prose-invert prose-sm max-w-none">
                        <ReactMarkdown>{msg.text}</ReactMarkdown>
                      </div>
                    ) : (
                      msg.text
                    )}
                  </div>
                </div>
              </div>
            ))}

            {isLoading && (
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <div className="w-6 h-6 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center animate-pulse">
                  <BotIcon />
                </div>
                Thinking...
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="px-4 pb-4 space-y-3">
            {latestSummary && (
              <button
                type="button"
                className="w-full text-xs text-left px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 hover:border-cyan-500/40 transition"
                onClick={() => setInput(prev => (prev ? `${prev}\n\n${latestSummary}` : latestSummary))}
              >
                Paste latest readings
              </button>
            )}
            <div className="flex items-center gap-2 bg-slate-900/70 border border-slate-800 rounded-2xl px-3 py-2">
              <input
                ref={inputRef}
                type="text"
                className="flex-1 bg-transparent text-sm text-slate-100 placeholder-slate-500 focus:outline-none"
                placeholder="Share readings or symptoms..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
                disabled={isLoading}
              />
              <button
                onClick={sendMessage}
                disabled={isLoading || !input.trim()}
                className="p-2 rounded-xl bg-gradient-to-r from-cyan-600 to-blue-600 disabled:opacity-40"
                aria-label="Send message"
              >
                <SendIcon />
              </button>
            </div>
            <p className="text-[10px] text-slate-500 text-center">
              AI suggestions may be inaccurate. Cross-check critical actions.
            </p>
          </div>
        </div>
      )}

      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="w-14 h-14 rounded-full bg-gradient-to-br from-cyan-500 to-blue-600 shadow-xl shadow-cyan-900/30 border border-white/10 flex items-center justify-center text-white hover:scale-105 transition"
        aria-label="Open AI assistant"
      >
        <SparkleIcon />
      </button>
    </div>
  );
}


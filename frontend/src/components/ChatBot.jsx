import React, { useState, useRef, useEffect } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { MessageCircle, X, Send, Sparkles, ExternalLink } from 'lucide-react';
import { sendChat, resetChat } from '../api';
import { cn } from '../lib/utils';

export default function ChatBot() {
  const [open,     setOpen]     = useState(false);
  const [messages, setMessages] = useState([
    {
      role: 'bot',
      text: "Hi! I'm your career AI assistant. I can help you with skill gaps, career roadmaps, interview tips, and course recommendations. What would you like to know?"
    }
  ]);
  const [input,    setInput]    = useState('');
  const [loading,  setLoading]  = useState(false);
  const bottomRef = useRef();

  // Logged-in users key chat history by their real user_id (auth-verified
  // server-side). Guests get their own random per-browser id instead of a
  // shared literal 'guest', so anonymous visitors don't see each other's
  // chat history.
  const userId = (() => {
    const loggedIn = localStorage.getItem('user_id');
    if (loggedIn) return loggedIn;
    let guestId = localStorage.getItem('guest_session_id');
    if (!guestId) {
      guestId = `guest-${crypto.randomUUID()}`;
      localStorage.setItem('guest_session_id', guestId);
    }
    return guestId;
  })();
  const userName = localStorage.getItem('name');

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || loading) return;
    const userMsg = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', text: userMsg }]);
    setLoading(true);

    try {
      const res = await sendChat({ message: userMsg, session_id: userId, user_name: userName });
      setMessages(prev => [...prev, { role: 'bot', text: res.data.response, sources: res.data.sources }]);
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'bot',
        text: 'Sorry, I had trouble connecting. Make sure the API server is running.'
      }]);
    }
    setLoading(false);
  };

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const suggestions = [
    "What skills do I need for AI Engineer?",
    "Build me a career roadmap",
    "What roles match my skills?",
    "Interview tips for ML Engineer",
  ];

  return (
    <>
      {/* Floating trigger */}
      <button
        onClick={() => setOpen(o => !o)}
        className="fixed bottom-6 right-6 z-[1000] flex h-14 w-14 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-card-hover transition-transform hover:scale-105"
        aria-label="Open Career AI chat"
      >
        {open ? <X size={22} /> : <MessageCircle size={22} />}
      </button>

      {/* Backdrop (click to close) */}
      <AnimatePresence>
        {open && (
          <motion.div
            className="fixed inset-0 z-[998] bg-black/20"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setOpen(false)}
          />
        )}
      </AnimatePresence>

      {/* Right-side drawer */}
      <AnimatePresence>
        {open && (
          <motion.div
            className="fixed right-0 top-0 z-[999] flex h-full w-full max-w-[420px] flex-col border-l border-border bg-card shadow-card-hover"
            initial={{ x: '100%' }}
            animate={{ x: 0 }}
            exit={{ x: '100%' }}
            transition={{ type: 'tween', duration: 0.25, ease: 'easeOut' }}
          >
            {/* Header */}
            <div className="flex items-center gap-3 border-b border-border px-5 py-4">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10 text-primary">
                <Sparkles size={18} />
              </div>
              <div>
                <p className="text-sm font-semibold text-foreground">Career AI</p>
                <p className="flex items-center gap-1 text-xs text-success">
                  <span className="h-1.5 w-1.5 rounded-full bg-success" /> Online
                </p>
              </div>
              <button
                onClick={() => {
                  setMessages([{ role: 'bot', text: "Hi! I'm your career AI assistant. How can I help?" }]);
                  resetChat(userId).catch(() => {});
                }}
                className="ml-auto text-xs text-muted-foreground hover:text-foreground"
              >
                Clear
              </button>
              <button onClick={() => setOpen(false)} className="text-muted-foreground hover:text-foreground">
                <X size={18} />
              </button>
            </div>

            {/* Messages */}
            <div className="flex flex-1 flex-col gap-3 overflow-y-auto p-4">
              {messages.map((msg, i) => (
                <div key={i} className={cn('flex', msg.role === 'user' ? 'justify-end' : 'justify-start')}>
                  <div
                    className={cn(
                      'max-w-[82%] whitespace-pre-wrap break-words rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed',
                      msg.role === 'user'
                        ? 'rounded-br-md bg-primary text-primary-foreground'
                        : 'rounded-bl-md bg-muted text-foreground'
                    )}
                  >
                    <div>{msg.text}</div>
                    {msg.sources?.length > 0 && (
                      <div className="mt-2 space-y-1 border-t border-border pt-2 text-xs">
                        {msg.sources.map(source => (
                          <a
                            key={source.id}
                            href={source.url || undefined}
                            target={source.url ? '_blank' : undefined}
                            rel="noreferrer"
                            className="flex items-center gap-1 text-primary hover:underline"
                          >
                            [{source.id}] {source.role}{source.url && <ExternalLink size={10} />}
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {loading && (
                <div className="flex justify-start">
                  <div className="flex gap-1 rounded-2xl rounded-bl-md bg-muted px-4 py-3">
                    {[0, 0.15, 0.3].map(delay => (
                      <span
                        key={delay}
                        className="h-1.5 w-1.5 animate-pulse rounded-full bg-muted-foreground"
                        style={{ animationDelay: `${delay}s` }}
                      />
                    ))}
                  </div>
                </div>
              )}
              <div ref={bottomRef} />
            </div>

            {/* Suggestions */}
            {messages.length === 1 && (
              <div className="flex flex-wrap gap-1.5 px-4 pb-2">
                {suggestions.map((s, i) => (
                  <button
                    key={i}
                    onClick={() => setInput(s)}
                    className="rounded-full border border-border bg-muted px-2.5 py-1 text-xs text-muted-foreground transition-colors hover:border-primary/50 hover:text-primary"
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}

            {/* Input */}
            <div className="flex items-end gap-2 border-t border-border p-3">
              <textarea
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={handleKey}
                placeholder="Ask about skills, roles, roadmaps..."
                rows={1}
                className="max-h-20 min-h-[36px] flex-1 resize-none rounded-xl text-sm"
              />
              <button
                onClick={sendMessage}
                disabled={loading || !input.trim()}
                className={cn(
                  'flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-full transition-colors',
                  input.trim() ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground'
                )}
              >
                <Send size={15} />
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}

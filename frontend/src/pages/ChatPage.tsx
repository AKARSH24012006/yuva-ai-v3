/**
 * AI Chat — ChatGPT-level experience with typewriter streaming simulation,
 * code block rendering, copy/regenerate/stop, full keyboard accessibility.
 */
import { useState, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useSearchParams } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import {
  Send, Bot, User, Copy, ThumbsUp, ThumbsDown, RotateCcw,
  Sparkles, Lightbulb, Square, Check,
} from "lucide-react";
import clsx from "clsx";
import toast from "react-hot-toast";
import { Badge, ConfidenceBadge, CodeBlock, toastStyle } from "@/components/ui";
import { useAgentChat, useTypewriter } from "@/hooks/useAgentChat";
import type { RetrievedSource } from "@/types/api";

interface Turn {
  role: "user" | "agent";
  content: string;
  agent?: string;
  confidence?: number | null;
  sources?: RetrievedSource[];
}

const AGENTS = [
  { value: "career_agent",    label: "Career Agent",    color: "brand" as const, emoji: "🧭" },
  { value: "resume_agent",    label: "Resume Agent",    color: "pink" as const,  emoji: "📄" },
  { value: "skill_gap_agent", label: "Skill Gap",       color: "teal" as const,  emoji: "🎯" },
];

const PROMPTS_BY_AGENT: Record<string, string[]> = {
  career_agent: [
    "What career should I pursue with Python and ML?",
    "How do I break into the AI/ML field as a fresher?",
    "Compare Data Science vs Software Engineering",
    "What companies hire AI freshers in India?",
  ],
  resume_agent: [
    "Score my resume for an AI engineer role",
    "What skills am I missing for product companies?",
    "How do I improve my resume ATS score?",
    "Should I list LangGraph on my resume?",
  ],
  skill_gap_agent: [
    "What skills do I need to become a full-stack developer?",
    "How long to learn ML from scratch?",
    "What's missing from my current skill set for FAANG?",
    "Recommend a learning path for backend engineering",
  ],
};

/* ─── Typing dots while backend is pending ───────────────── */
function ThinkingIndicator({ agent }: { agent: string }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      className="flex gap-3 max-w-3xl mr-auto"
      role="status"
      aria-label={`${agent} is thinking`}
    >
      <div className="w-8 h-8 rounded-xl bg-gradient-brand flex items-center justify-center flex-shrink-0 shadow-glow-sm">
        <Bot size={15} className="text-white" aria-hidden />
      </div>
      <div className="glass rounded-2xl rounded-tl-sm px-5 py-4 flex items-center gap-3">
        <div className="flex items-center gap-1.5">
          {[0, 1, 2].map((i) => (
            <motion.span
              key={i}
              className="w-1.5 h-1.5 rounded-full bg-brand-400 block"
              animate={{ y: [0, -5, 0] }}
              transition={{ duration: 0.55, repeat: Infinity, delay: i * 0.14 }}
              aria-hidden
            />
          ))}
        </div>
        <span className="text-xs text-white/40 italic">Thinking…</span>
      </div>
    </motion.div>
  );
}

/* ─── Streaming agent bubble ─────────────────────────────── */
function AgentBubble({
  turn,
  isLatest,
  onCopy,
  onLike,
  onRegenerate,
  liked,
}: {
  turn: Turn;
  isLatest: boolean;
  onCopy: (text: string) => void;
  onLike: (dir: "up" | "down") => void;
  onRegenerate: () => void;
  liked: "up" | "down" | null;
}) {
  const { displayed, isTyping } = useTypewriter(isLatest ? turn.content : null, 12);
  const text = isLatest ? displayed : turn.content;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="flex gap-3 max-w-3xl mr-auto"
    >
      <div className="w-8 h-8 rounded-xl bg-gradient-brand flex items-center justify-center flex-shrink-0 mt-0.5 shadow-glow-sm" aria-hidden>
        <Bot size={15} className="text-white" />
      </div>

      <div className="flex flex-col gap-2 min-w-0 flex-1">
        <div className="glass rounded-2xl rounded-tl-sm px-4 py-3.5 text-sm text-white/90 leading-relaxed">
          <div className="prose prose-invert prose-sm max-w-none prose-p:my-1.5 prose-ul:my-1 prose-li:my-0.5 prose-headings:text-white prose-strong:text-white">
            <ReactMarkdown
              components={{
                code({ inline, className, children, ...rest }: { inline?: boolean; className?: string; children?: React.ReactNode }) {
                  const lang = (className ?? "").replace("language-", "");
                  if (!inline && String(children).includes("\n")) {
                    return <CodeBlock code={String(children).trimEnd()} language={lang || undefined} />;
                  }
                  return (
                    <code
                      className="bg-white/10 px-1 py-0.5 rounded text-xs font-mono text-teal-300"
                      {...rest}
                    >
                      {children}
                    </code>
                  );
                },
              }}
            >
              {text}
            </ReactMarkdown>
          </div>
          {isTyping && (
            <span className="cursor-blink inline-block w-0.5 h-4 bg-brand-400 ml-0.5 align-middle" aria-hidden />
          )}
        </div>

        {/* Meta row — only show after typing finishes */}
        {!isTyping && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.1 }}
            className="flex flex-wrap items-center gap-2"
          >
            <ConfidenceBadge confidence={turn.confidence ?? null} />
            {turn.sources?.slice(0, 2).map((s) => (
              s.source_url ? (
                <a
                  key={s.title}
                  href={s.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 px-2 py-0.5 glass rounded-full text-xs text-white/50 hover:text-white/80 transition-colors border border-white/10"
                >
                  📄 {s.title}
                </a>
              ) : (
                <Badge key={s.title} color="gray">📄 {s.title}</Badge>
              )
            ))}

            <div className="flex items-center gap-0.5 ml-auto" role="group" aria-label="Message actions">
              <ActionButton onClick={() => onCopy(turn.content)} label="Copy response" icon={<Copy size={12} />} />
              <ActionButton
                onClick={() => onLike("up")}
                label="Helpful"
                icon={<ThumbsUp size={12} />}
                active={liked === "up"}
                activeClass="text-teal-400"
              />
              <ActionButton
                onClick={() => onLike("down")}
                label="Not helpful"
                icon={<ThumbsDown size={12} />}
                active={liked === "down"}
                activeClass="text-red-400"
              />
              {isLatest && (
                <ActionButton onClick={onRegenerate} label="Regenerate" icon={<RotateCcw size={12} />} />
              )}
            </div>
          </motion.div>
        )}
      </div>
    </motion.div>
  );
}

function ActionButton({
  onClick, label, icon, active = false, activeClass = "",
}: {
  onClick: () => void;
  label: string;
  icon: React.ReactNode;
  active?: boolean;
  activeClass?: string;
}) {
  return (
    <button
      onClick={onClick}
      aria-label={label}
      title={label}
      className={clsx(
        "p-1.5 rounded-lg transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500",
        active ? activeClass : "text-white/25 hover:text-white/60 hover:bg-white/5"
      )}
    >
      {icon}
    </button>
  );
}

/* ─── Main page ─────────────────────────────────────────── */
export function ChatPage() {
  const [searchParams] = useSearchParams();
  const defaultAgent = searchParams.get("agent") || "career_agent";
  const [agent, setAgent] = useState(defaultAgent);
  const [message, setMessage] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [liked, setLiked] = useState<Record<number, "up" | "down" | null>>({});
  const [copied, setCopied] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const chat = useAgentChat();

  // Scroll to bottom whenever turns change or AI is thinking
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns, chat.isPending]);

  const autoResize = useCallback(() => {
    const el = textareaRef.current;
    if (el) {
      el.style.height = "auto";
      el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
    }
  }, []);

  const handleSend = useCallback(async (msg?: string) => {
    const text = (msg ?? message).trim();
    if (!text) return;
    setMessage("");
    if (textareaRef.current) textareaRef.current.style.height = "auto";
    setTurns((t) => [...t, { role: "user", content: text }]);

    try {
      const result = await chat.mutateAsync({ session_id: sessionId, message: text, agent });
      setSessionId(result.session_id);
      setTurns((t) => [...t, {
        role: "agent",
        content: result.reply,
        agent: result.agent,
        confidence: result.confidence,
        sources: result.sources,
      }]);
    } catch {
      toast.error("Failed to get a response. Please try again.", toastStyle);
      // Remove the optimistic user turn on hard failure
      setTurns((t) => t.slice(0, -1));
    }
  }, [message, sessionId, agent, chat]);

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  function copyText(text: string) {
    navigator.clipboard.writeText(text).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
      toast.success("Copied to clipboard", toastStyle);
    }).catch(() => toast.error("Could not copy", toastStyle));
  }

  function regenerate() {
    const lastUserTurn = [...turns].reverse().find((t) => t.role === "user");
    if (!lastUserTurn || chat.isPending) return;
    setTurns((t) => t.slice(0, -1));
    handleSend(lastUserTurn.content);
  }

  function toggleLike(index: number, dir: "up" | "down") {
    setLiked((l) => ({ ...l, [index]: l[index] === dir ? null : dir }));
  }

  const agentInfo = AGENTS.find((a) => a.value === agent) ?? AGENTS[0];
  const prompts = PROMPTS_BY_AGENT[agent] ?? PROMPTS_BY_AGENT.career_agent;
  const isEmpty = turns.length === 0;
  const lastAgentIndex = turns.reduceRight((acc, t, i) => acc === -1 && t.role === "agent" ? i : acc, -1);

  return (
    <div className="flex flex-col h-full bg-surface" role="main">
      {/* ── Agent selector ─────────────────────────────── */}
      <div
        className="flex items-center gap-2 px-3 sm:px-4 py-3 border-b border-white/8 flex-shrink-0 overflow-x-auto"
        role="tablist"
        aria-label="Select AI agent"
      >
        {AGENTS.map((a) => (
          <button
            key={a.value}
            role="tab"
            aria-selected={agent === a.value}
            onClick={() => setAgent(a.value)}
            className={clsx(
              "flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium transition-all whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500",
              agent === a.value
                ? "bg-brand-500/20 text-brand-400 border border-brand-500/30"
                : "text-white/40 hover:text-white hover:bg-white/5"
            )}
          >
            <span aria-hidden>{a.emoji}</span>
            {a.label}
          </button>
        ))}
        <div className="flex-1 min-w-0" aria-hidden />
        <Badge color={agentInfo.color} className="flex-shrink-0" aria-hidden>
          {agentInfo.emoji} {agentInfo.label}
        </Badge>
      </div>

      {/* ── Messages ───────────────────────────────────── */}
      <div
        className="flex-1 overflow-y-auto px-3 sm:px-4 md:px-6 py-6 space-y-5"
        role="log"
        aria-label="Conversation"
        aria-live="polite"
      >
        {/* Empty state */}
        {isEmpty && (
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex flex-col items-center justify-center min-h-[60vh] text-center"
          >
            <motion.div
              animate={{ y: [0, -8, 0] }}
              transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
              className="w-16 h-16 rounded-2xl bg-gradient-brand flex items-center justify-center mb-6 shadow-glow"
              aria-hidden
            >
              <Sparkles size={28} className="text-white" />
            </motion.div>
            <h2 className="text-xl font-semibold mb-2">
              Chat with {agentInfo.emoji} {agentInfo.label}
            </h2>
            <p className="text-white/40 text-sm mb-8 max-w-sm leading-relaxed">
              Every answer comes with a confidence score and cited knowledge sources.
            </p>
            <div
              className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-lg"
              role="list"
              aria-label="Suggested questions"
            >
              {prompts.map((p) => (
                <motion.button
                  key={p}
                  role="listitem"
                  whileHover={{ scale: 1.01, y: -1 }}
                  whileTap={{ scale: 0.99 }}
                  onClick={() => handleSend(p)}
                  className="flex items-start gap-2 p-3 glass rounded-xl text-sm text-white/60 hover:text-white hover:bg-white/8 transition-all text-left group focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
                >
                  <Lightbulb
                    size={14}
                    className="text-brand-400 flex-shrink-0 mt-0.5 group-hover:scale-110 transition-transform"
                    aria-hidden
                  />
                  {p}
                </motion.button>
              ))}
            </div>
          </motion.div>
        )}

        {/* Conversation turns */}
        <AnimatePresence initial={false}>
          {turns.map((turn, i) =>
            turn.role === "user" ? (
              <motion.div
                key={`u-${i}`}
                initial={{ opacity: 0, x: 10, y: 4 }}
                animate={{ opacity: 1, x: 0, y: 0 }}
                transition={{ duration: 0.2 }}
                className="flex gap-3 max-w-2xl ml-auto flex-row-reverse"
              >
                <div
                  className="w-8 h-8 rounded-xl bg-brand-500/30 flex items-center justify-center flex-shrink-0 mt-0.5"
                  aria-hidden
                >
                  <User size={15} className="text-brand-300" />
                </div>
                <p className="rounded-2xl rounded-tr-sm px-4 py-3 text-sm text-white bg-brand-500/20 leading-relaxed">
                  {turn.content}
                </p>
              </motion.div>
            ) : (
              <AgentBubble
                key={`a-${i}`}
                turn={turn}
                isLatest={i === lastAgentIndex && !chat.isPending}
                onCopy={copyText}
                onLike={(dir) => toggleLike(i, dir)}
                onRegenerate={regenerate}
                liked={liked[i] ?? null}
              />
            )
          )}
        </AnimatePresence>

        {/* Thinking state */}
        <AnimatePresence>
          {chat.isPending && <ThinkingIndicator agent={agentInfo.label} />}
        </AnimatePresence>

        <div ref={bottomRef} aria-hidden />
      </div>

      {/* ── Input ──────────────────────────────────────── */}
      <div className="flex-shrink-0 px-3 sm:px-4 pb-4 pt-2 border-t border-white/8">
        <div className="glass-strong rounded-2xl p-3 flex gap-2 items-end max-w-3xl mx-auto relative">
          <label htmlFor="chat-input" className="sr-only">
            Message {agentInfo.label}
          </label>
          <textarea
            id="chat-input"
            ref={textareaRef}
            value={message}
            onChange={(e) => { setMessage(e.target.value); autoResize(); }}
            onKeyDown={handleKeyDown}
            placeholder={`Message ${agentInfo.emoji} ${agentInfo.label}…`}
            rows={1}
            aria-label={`Message ${agentInfo.label}`}
            disabled={chat.isPending}
            className="flex-1 bg-transparent text-sm text-white placeholder-white/30 resize-none outline-none leading-relaxed py-1 max-h-40 disabled:opacity-60"
          />
          <div className="flex items-center gap-1 flex-shrink-0">
            {chat.isPending ? (
              /* Stop generation button */
              <motion.button
                initial={{ scale: 0.8, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                whileTap={{ scale: 0.9 }}
                onClick={() => chat.reset()}
                aria-label="Stop generation"
                title="Stop generation"
                className="w-9 h-9 rounded-xl flex items-center justify-center bg-red-500/20 text-red-400 hover:bg-red-500/30 border border-red-500/30 transition-all"
              >
                <Square size={13} fill="currentColor" />
              </motion.button>
            ) : (
              <motion.button
                whileTap={{ scale: 0.9 }}
                onClick={() => handleSend()}
                disabled={!message.trim()}
                aria-label="Send message"
                className={clsx(
                  "w-9 h-9 rounded-xl flex items-center justify-center transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500",
                  message.trim()
                    ? "bg-brand-500 text-white shadow-glow-sm hover:bg-brand-600 active:scale-95"
                    : "bg-white/5 text-white/20 cursor-not-allowed"
                )}
              >
                {copied ? <Check size={15} className="text-teal-400" /> : <Send size={15} />}
              </motion.button>
            )}
          </div>
        </div>
        <p className="text-center text-xs text-white/20 mt-2" aria-hidden>
          Enter to send · Shift+Enter for newline
        </p>
      </div>
    </div>
  );
}

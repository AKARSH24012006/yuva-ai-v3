/**
 * AI CAREER PLAN GENERATOR — Signature Feature
 *
 * Calls /agents/pipeline (the real LangGraph multi-agent system) and
 * visualizes the response from 3 collaborating agents:
 *   career_agent → skill_gap_agent → resume_agent → verifier
 *
 * This is the most technically differentiated feature in the app —
 * it demonstrates the multi-agent collaboration pipeline that makes
 * YUVA AI distinct from a single-prompt chatbot.
 */
import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { motion, AnimatePresence } from "framer-motion";
import ReactMarkdown from "react-markdown";
import {
  Sparkles, Brain, Target, FileText, CheckCircle,
  AlertTriangle, ArrowRight, RefreshCw, Zap, ChevronDown,
} from "lucide-react";
import { Card, Button, Badge, Progress, ConfidenceBadge, ErrorState, toastStyle } from "@/components/ui";
import { usePipelineChat } from "@/hooks/useAgentChat";
import { apiClient } from "@/lib/api";
import toast from "react-hot-toast";
import type { PipelineChatResponse, PipelineStage, StudentProfile } from "@/types/api";
import clsx from "clsx";

const STAGE_META: Record<string, { label: string; icon: typeof Brain; color: "brand" | "pink" | "teal"; desc: string }> = {
  career_agent:    { label: "Career Direction",   icon: Brain,    color: "brand", desc: "What career path fits your profile" },
  skill_gap_agent: { label: "Skill Gap Analysis",  icon: Target,   color: "teal",  desc: "What you need to learn next" },
  resume_agent:    { label: "Resume Alignment",    icon: FileText, color: "pink",  desc: "How your resume matches the role" },
};

const EXAMPLE_PROMPTS = [
  "I love Python and machine learning — help me build a career plan",
  "I'm good at React and want to become a senior frontend engineer",
  "I want to transition from backend Java to AI/ML engineering",
  "Plan my career as a fresher targeting FAANG in 2 years",
];

/* ─── Stage card ─────────────────────────────────────────── */
function StageCard({ stage, index }: { stage: PipelineStage; index: number }) {
  const [expanded, setExpanded] = useState(index === 0);
  const meta = STAGE_META[stage.agent];
  if (!meta) return null;

  const Icon = meta.icon;

  return (
    <motion.div
      initial={{ opacity: 0, x: -12 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.15 }}
      className={clsx(
        "glass rounded-2xl overflow-hidden border",
        meta.color === "brand" ? "border-brand-500/20" :
        meta.color === "teal"  ? "border-teal-400/20"  :
                                  "border-pink-500/20"
      )}
    >
      <button
        onClick={() => setExpanded(!expanded)}
        aria-expanded={expanded}
        className="w-full flex items-center gap-4 p-4 text-left hover:bg-white/3 transition-colors group focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
      >
        <div className={clsx(
          "w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0",
          meta.color === "brand" ? "bg-brand-500/20" :
          meta.color === "teal"  ? "bg-teal-400/20"  : "bg-pink-500/20"
        )}>
          <Icon size={18} className={
            meta.color === "brand" ? "text-brand-400" :
            meta.color === "teal"  ? "text-teal-300"  : "text-pink-400"
          } />
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-semibold text-white">{meta.label}</span>
            <ConfidenceBadge confidence={stage.confidence} />
          </div>
          <p className="text-xs text-white/40 mt-0.5">{meta.desc}</p>
        </div>

        <motion.div animate={{ rotate: expanded ? 180 : 0 }} transition={{ duration: 0.2 }} className="flex-shrink-0">
          <ChevronDown size={16} className="text-white/30" />
        </motion.div>
      </button>

      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2, ease: "easeInOut" }}
            className="overflow-hidden border-t border-white/8"
          >
            <div className="p-4 space-y-3">
              <div className="prose prose-invert prose-sm max-w-none prose-p:my-1.5 prose-li:my-0.5">
                <ReactMarkdown>{stage.reply}</ReactMarkdown>
              </div>
              {stage.sources.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  <span className="text-xs text-white/30">Sources:</span>
                  {stage.sources.map((s) => (
                    <Badge key={s.title} color="gray">📄 {s.title}</Badge>
                  ))}
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

/* ─── Result view ────────────────────────────────────────── */
function ResultView({ result, onReset }: { result: PipelineChatResponse; onReset: () => void }) {
  return (
    <div className="space-y-5">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass-strong rounded-2xl p-5 relative overflow-hidden"
      >
        <div className="absolute inset-0 bg-gradient-to-r from-brand-500/10 via-transparent to-pink-500/5 pointer-events-none" />
        <div className="relative flex flex-col sm:flex-row sm:items-center gap-4">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-1">
              <div className="w-6 h-6 rounded-lg bg-gradient-brand flex items-center justify-center">
                <Sparkles size={12} className="text-white" />
              </div>
              <span className="text-sm font-semibold text-brand-400">AI Career Plan Generated</span>
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-xs text-white/40">
                Final confidence: <strong className="text-white">{Math.round(result.final_confidence * 100)}%</strong>
              </span>
              <span className="text-xs text-white/30">·</span>
              <span className="text-xs text-white/40">3 agents collaborated</span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {result.conflicts_detected.length > 0 && (
              <Badge color="yellow">
                <AlertTriangle size={10} />
                {result.conflicts_detected.length} conflict{result.conflicts_detected.length > 1 ? "s" : ""}
              </Badge>
            )}
            <Button variant="ghost" size="sm" onClick={onReset} icon={<RefreshCw size={13} />}>
              New plan
            </Button>
          </div>
        </div>
      </motion.div>

      {/* Confidence meter */}
      <div className="grid grid-cols-3 gap-3">
        {result.stages.map((stage, i) => {
          const meta = STAGE_META[stage.agent];
          if (!meta) return null;
          return (
            <motion.div
              key={stage.agent}
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: i * 0.1 }}
              className="glass rounded-xl p-3 text-center"
            >
              <p className="text-xs text-white/40 mb-1 truncate">{meta.label}</p>
              <p className="text-xl font-bold text-white">{Math.round(stage.confidence * 100)}%</p>
              <Progress
                value={stage.confidence * 100}
                color={meta.color === "teal" ? "teal" : meta.color === "pink" ? "pink" : "brand"}
                className="mt-1.5"
              />
            </motion.div>
          );
        })}
      </div>

      {/* Conflict warnings */}
      {result.conflicts_detected.length > 0 && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="flex items-start gap-3 glass rounded-xl p-4 border border-yellow-400/20"
        >
          <AlertTriangle size={16} className="text-yellow-400 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-sm font-medium text-yellow-300 mb-1">Verifier flagged inconsistencies</p>
            {result.conflicts_detected.map((c, i) => (
              <p key={i} className="text-xs text-white/50 leading-relaxed">{c}</p>
            ))}
          </div>
        </motion.div>
      )}

      {/* Agent stages */}
      <div className="space-y-3">
        <h3 className="text-sm font-semibold text-white/70 flex items-center gap-2">
          <span>Agent reasoning chain</span>
          <ArrowRight size={13} className="text-white/30" />
        </h3>
        {result.stages.map((stage, i) => (
          <StageCard key={stage.agent} stage={stage} index={i} />
        ))}
      </div>

      {/* Final synthesized output */}
      <Card className="bg-gradient-to-b from-brand-500/10 to-transparent">
        <div className="flex items-center gap-2 mb-3">
          <CheckCircle size={16} className="text-teal-400" />
          <h3 className="font-semibold text-white">Your personalized career plan</h3>
          <Badge color="teal"><Zap size={10} />Verified by AI</Badge>
        </div>
        <div className="prose prose-invert prose-sm max-w-none prose-p:my-2 prose-li:my-1 prose-headings:text-white">
          <ReactMarkdown>{result.final_reply}</ReactMarkdown>
        </div>
      </Card>
    </div>
  );
}

/* ─── Main page ─────────────────────────────────────────── */
export function AIRoadmapPage() {
  const [prompt, setPrompt] = useState("");
  const [result, setResult] = useState<PipelineChatResponse | null>(null);
  const pipeline = usePipelineChat();

  const { data: profile } = useQuery<StudentProfile>({
    queryKey: ["profile"],
    queryFn: async () => (await apiClient.get("/profile/me")).data,
  });

  // Pre-fill a tailored prompt when we have profile data
  useEffect(() => {
    if (profile?.interests?.length && !prompt) {
      const interests = profile.interests.slice(0, 3).join(", ");
      const domain = profile.target_domains?.[0] ?? "AI engineering";
      setPrompt(`I'm skilled in ${interests}. Help me plan my career path toward ${domain}.`);
    }
  }, [profile]);

  async function handleGenerate() {
    if (!prompt.trim()) return;
    try {
      const data = await pipeline.mutateAsync(prompt.trim());
      setResult(data);
    } catch {
      toast.error("Failed to generate your career plan. Please try again.", toastStyle);
    }
  }

  function reset() {
    setResult(null);
    pipeline.reset();
  }

  return (
    <div className="min-h-full bg-surface p-4 md:p-6 space-y-5">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center gap-4">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <div className="w-7 h-7 rounded-xl bg-gradient-brand flex items-center justify-center">
              <Sparkles size={14} className="text-white" />
            </div>
            <h1 className="text-2xl font-bold">AI Career Plan Generator</h1>
          </div>
          <p className="text-white/50 text-sm">
            3 specialized agents collaborate in real-time to build your personalized roadmap.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs text-white/40">
          <span className="flex items-center gap-1"><Brain size={11} />Career Agent</span>
          <ArrowRight size={11} />
          <span className="flex items-center gap-1"><Target size={11} />Skill Gap</span>
          <ArrowRight size={11} />
          <span className="flex items-center gap-1"><FileText size={11} />Resume</span>
          <ArrowRight size={11} />
          <span className="flex items-center gap-1"><CheckCircle size={11} />Verifier</span>
        </div>
      </div>

      {/* Input phase */}
      <AnimatePresence mode="wait">
        {!result ? (
          <motion.div
            key="input"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            className="space-y-4"
          >
            <Card className="space-y-4">
              <div>
                <label htmlFor="career-prompt" className="block text-sm font-medium text-white/70 mb-2">
                  Describe your background and career goal
                </label>
                <textarea
                  id="career-prompt"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="e.g. I'm a 3rd-year CS student with Python and ML skills, targeting AI/ML engineering roles at product companies…"
                  rows={4}
                  className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-sm text-white placeholder-white/30 resize-none outline-none leading-relaxed focus:border-brand-500/50"
                />
                <p className="mt-1.5 text-xs text-white/30">
                  Be specific — mention your skills, target role, timeline, or constraints.
                </p>
              </div>

              <Button
                onClick={handleGenerate}
                loading={pipeline.isPending}
                disabled={!prompt.trim() || pipeline.isPending}
                size="lg"
                className="w-full sm:w-auto"
                icon={<Sparkles size={15} />}
              >
                {pipeline.isPending ? "3 agents collaborating…" : "Generate my career plan"}
              </Button>

              {pipeline.isPending && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="space-y-2"
                >
                  {[
                    { label: "🧭 Career Agent — analyzing your profile", done: true },
                    { label: "🎯 Skill Gap Agent — finding missing skills", done: false },
                    { label: "📄 Resume Agent — scoring alignment", done: false },
                    { label: "✅ Verifier — synthesizing final plan", done: false },
                  ].map(({ label }, i) => (
                    <motion.div
                      key={label}
                      initial={{ opacity: 0, x: -8 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.6 }}
                      className="flex items-center gap-2 text-xs text-white/50"
                    >
                      <motion.div
                        animate={{ rotate: 360 }}
                        transition={{ repeat: Infinity, duration: 1.2, delay: i * 0.6, ease: "linear" }}
                        className="w-3 h-3 border border-brand-500/50 border-t-brand-500 rounded-full flex-shrink-0"
                      />
                      {label}
                    </motion.div>
                  ))}
                </motion.div>
              )}
            </Card>

            {/* Example prompts */}
            <div>
              <p className="text-xs text-white/40 mb-2 uppercase tracking-wider">Examples</p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {EXAMPLE_PROMPTS.map((p) => (
                  <motion.button
                    key={p}
                    whileHover={{ scale: 1.01 }}
                    whileTap={{ scale: 0.99 }}
                    onClick={() => setPrompt(p)}
                    className="text-left p-3 glass rounded-xl text-sm text-white/50 hover:text-white hover:bg-white/8 transition-all flex items-start gap-2 group focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
                  >
                    <Lightbulb
                      size={13}
                      className="text-brand-400 flex-shrink-0 mt-0.5 group-hover:scale-110 transition-transform"
                    />
                    {p}
                  </motion.button>
                ))}
              </div>
            </div>

            {pipeline.isError && (
              <ErrorState
                title="Generation failed"
                message="The pipeline couldn't complete. This may mean the backend is starting up — please wait a moment and try again."
                onRetry={handleGenerate}
              />
            )}
          </motion.div>
        ) : (
          <motion.div
            key="result"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
          >
            <ResultView result={result} onReset={reset} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function Lightbulb({ size, className }: { size: number; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className={className}>
      <path d="M9 18h6M10 22h4M12 2a7 7 0 0 1 4 12.73V17a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1v-2.27A7 7 0 0 1 12 2z" />
    </svg>
  );
}

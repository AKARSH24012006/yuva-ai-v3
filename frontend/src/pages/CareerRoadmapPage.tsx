import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, ChevronDown, Clock, ExternalLink, Lock, Zap } from "lucide-react";
import { Card, Badge, Button } from "@/components/ui";

interface Milestone {
  id: string;
  title: string;
  phase: string;
  status: "done" | "active" | "upcoming" | "locked";
  duration: string;
  skills: string[];
  resources: { label: string; href: string }[];
  desc: string;
  xp: number;
}

const ROADMAP: Milestone[] = [
  {
    id: "1", phase: "Foundation", title: "Python & Data Structures", status: "done", duration: "4 weeks",
    skills: ["Python", "DSA", "OOP"], xp: 500,
    desc: "Master Python fundamentals and core data structures — the foundation every ML engineer needs.",
    resources: [
      { label: "CS50P – Harvard", href: "https://cs50.harvard.edu/python/" },
      { label: "LeetCode Top 150", href: "https://leetcode.com/studyplan/top-interview-150/" },
    ],
  },
  {
    id: "2", phase: "Foundation", title: "Mathematics for ML", status: "done", duration: "3 weeks",
    skills: ["Linear Algebra", "Statistics", "Calculus"], xp: 400,
    desc: "Build the mathematical intuition behind machine learning algorithms.",
    resources: [
      { label: "3Blue1Brown – Linear Algebra", href: "https://www.youtube.com/playlist?list=PLZHQObOWTQDPD3MizzM2xVFitgF8hE_ab" },
    ],
  },
  {
    id: "3", phase: "Core ML", title: "Scikit-Learn & Classical ML", status: "active", duration: "5 weeks",
    skills: ["scikit-learn", "Feature Engineering", "Model Evaluation"], xp: 600,
    desc: "Build and evaluate real ML models. Learn the full pipeline from data to prediction.",
    resources: [
      { label: "Kaggle ML Course", href: "https://www.kaggle.com/learn/intro-to-machine-learning" },
      { label: "Hands-On ML (Book)", href: "https://github.com/ageron/handson-ml3" },
    ],
  },
  {
    id: "4", phase: "Deep Learning", title: "PyTorch & Neural Networks", status: "upcoming", duration: "6 weeks",
    skills: ["PyTorch", "CNNs", "RNNs", "Transformers"], xp: 800,
    desc: "Go deep into neural networks. Build image classifiers, sequence models, and attention mechanisms.",
    resources: [
      { label: "fast.ai – Practical Deep Learning", href: "https://course.fast.ai" },
      { label: "PyTorch Tutorial", href: "https://pytorch.org/tutorials/" },
    ],
  },
  {
    id: "5", phase: "Specialization", title: "LLMs & Agentic AI", status: "locked", duration: "8 weeks",
    skills: ["LangChain", "LangGraph", "RAG", "Prompt Engineering"], xp: 1000,
    desc: "Build production-grade LLM applications and multi-agent systems.",
    resources: [],
  },
  {
    id: "6", phase: "Deployment", title: "MLOps & Production", status: "locked", duration: "4 weeks",
    skills: ["Docker", "FastAPI", "CI/CD", "Cloud"], xp: 700,
    desc: "Ship ML models to production. Build APIs, containerize, and monitor in the wild.",
    resources: [],
  },
];

const STATUS_COLORS = { done: "teal", active: "brand", upcoming: "gray", locked: "gray" } as const;
const PHASE_COLORS: Record<string, string> = {
  Foundation: "bg-teal-400/20 text-teal-300 border-teal-400/30",
  "Core ML": "bg-brand-500/20 text-brand-400 border-brand-500/30",
  "Deep Learning": "bg-pink-500/20 text-pink-400 border-pink-500/30",
  Specialization: "bg-yellow-400/20 text-yellow-300 border-yellow-400/30",
  Deployment: "bg-brand-500/20 text-brand-400 border-brand-500/30",
};

export function CareerRoadmapPage() {
  const [expanded, setExpanded] = useState<string | null>("3");

  const done = ROADMAP.filter((m) => m.status === "done").length;
  const totalXp = ROADMAP.filter((m) => m.status === "done").reduce((s, m) => s + m.xp, 0);

  return (
    <div className="min-h-full bg-surface p-4 md:p-6 space-y-5">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center gap-4">
        <div className="flex-1">
          <h1 className="text-2xl font-bold">Career Roadmap</h1>
          <p className="text-white/50 text-sm mt-0.5">AI/ML Engineer Track · {done}/{ROADMAP.length} milestones complete</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 px-3 py-2 glass rounded-xl">
            <Zap size={14} className="text-brand-400" />
            <span className="text-sm font-semibold text-white">{totalXp.toLocaleString()} XP</span>
          </div>
        </div>
      </div>

      {/* Progress overview */}
      <Card>
        <div className="flex items-center justify-between mb-3">
          <span className="text-sm text-white/60">Overall Progress</span>
          <span className="text-sm font-semibold text-white">{Math.round((done / ROADMAP.length) * 100)}%</span>
        </div>
        <div className="h-3 rounded-full bg-white/10 overflow-hidden relative">
          <motion.div
            className="h-full rounded-full bg-gradient-to-r from-brand-500 via-pink-500 to-teal-400"
            initial={{ width: 0 }}
            animate={{ width: `${(done / ROADMAP.length) * 100}%` }}
            transition={{ duration: 1, ease: "easeOut" }}
          />
          {/* Glow */}
          <motion.div
            className="absolute right-0 top-0 bottom-0 w-6 rounded-full blur-sm bg-pink-400/60"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 1.1 }}
            style={{ right: `${100 - (done / ROADMAP.length) * 100}%` }}
          />
        </div>
        <div className="flex justify-between mt-2 text-xs text-white/30">
          <span>Start</span>
          <span>AI/ML Engineer</span>
        </div>
      </Card>

      {/* Timeline */}
      <div className="relative pl-6">
        {/* Vertical line */}
        <div className="absolute left-2.5 top-0 bottom-0 w-0.5 bg-white/10" />

        <div className="space-y-3">
          {ROADMAP.map((m, i) => (
            <motion.div key={m.id} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.07 }}>
              {/* Phase separator */}
              {(i === 0 || ROADMAP[i - 1].phase !== m.phase) && (
                <div className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border mb-2 ml-2 ${PHASE_COLORS[m.phase] ?? "bg-white/10 text-white/50"}`}>
                  {m.phase}
                </div>
              )}

              <div className="relative">
                {/* Dot */}
                <div className={`absolute -left-4 top-4 w-4 h-4 rounded-full border-2 flex items-center justify-center ${
                  m.status === "done" ? "bg-teal-400 border-teal-400" :
                  m.status === "active" ? "bg-brand-500 border-brand-500 shadow-glow-sm" :
                  "bg-surface-2 border-white/20"
                }`}>
                  {m.status === "done" && <CheckCircle size={10} className="text-surface" />}
                  {m.status === "active" && <motion.div animate={{ scale: [1, 1.2, 1] }} transition={{ repeat: Infinity, duration: 1.5 }} className="w-2 h-2 rounded-full bg-white" />}
                  {m.status === "locked" && <Lock size={8} className="text-white/30" />}
                </div>

                {/* Card */}
                <div
                  className={`glass rounded-2xl overflow-hidden transition-shadow duration-200 ${m.status === "active" ? "border border-brand-500/30 shadow-glow-sm" : ""} ${m.status === "locked" ? "opacity-50" : ""}`}
                >
                  {/* Header */}
                  <button
                    className="w-full flex items-center gap-3 p-4 text-left hover:bg-white/3 transition-colors"
                    onClick={() => setExpanded(expanded === m.id ? null : m.id)}
                    disabled={m.status === "locked"}
                  >
                    <div className="flex-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-semibold text-white">{m.title}</span>
                        <Badge color={STATUS_COLORS[m.status]}>
                          {m.status === "done" ? "✓ Done" : m.status === "active" ? "In Progress" : m.status === "locked" ? "🔒 Locked" : "Upcoming"}
                        </Badge>
                      </div>
                      <div className="flex items-center gap-3 mt-1 text-xs text-white/40">
                        <span className="flex items-center gap-1"><Clock size={11} />{m.duration}</span>
                        <span className="flex items-center gap-1"><Zap size={11} />{m.xp} XP</span>
                      </div>
                    </div>
                    <motion.div animate={{ rotate: expanded === m.id ? 180 : 0 }} transition={{ duration: 0.2 }}>
                      <ChevronDown size={16} className="text-white/30" />
                    </motion.div>
                  </button>

                  {/* Expanded content */}
                  <AnimatePresence initial={false}>
                    {expanded === m.id && (
                      <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.25, ease: "easeInOut" }}
                        className="overflow-hidden border-t border-white/8"
                      >
                        <div className="p-4 space-y-4">
                          <p className="text-sm text-white/60">{m.desc}</p>

                          <div>
                            <p className="text-xs text-white/40 uppercase tracking-wider mb-2">Skills you'll learn</p>
                            <div className="flex flex-wrap gap-1.5">
                              {m.skills.map((s) => <Badge key={s} color="brand">{s}</Badge>)}
                            </div>
                          </div>

                          {m.resources.length > 0 && (
                            <div>
                              <p className="text-xs text-white/40 uppercase tracking-wider mb-2">Resources</p>
                              <div className="space-y-1.5">
                                {m.resources.map((r) => (
                                  <a
                                    key={r.label}
                                    href={r.href}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="flex items-center gap-2 text-sm text-brand-400 hover:text-brand-300 transition-colors group"
                                  >
                                    <ExternalLink size={12} className="group-hover:scale-110 transition-transform" />
                                    {r.label}
                                  </a>
                                ))}
                              </div>
                            </div>
                          )}

                          {m.status === "active" && (
                            <Button size="sm">Mark as complete → +{m.xp} XP</Button>
                          )}
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  );
}

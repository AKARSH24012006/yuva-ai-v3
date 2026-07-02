/**
 * Public landing page — the "raised $20M startup" front door.
 */
import { motion, useScroll, useTransform } from "framer-motion";
import { Link } from "react-router-dom";
import { ArrowRight, Sparkles, Brain, Map, FileText, Zap, ChevronDown } from "lucide-react";
import { Button } from "@/components/ui";

const FEATURES = [
  { icon: Brain, title: "Multi-Agent AI", desc: "Career, Resume, and Skill Gap agents collaborate to give you the most complete guidance — not a single chatbot, but a coordinated team.", color: "brand" },
  { icon: Map, title: "Career Roadmap", desc: "Visualize your exact path from where you are today to your dream role, with skills, milestones, and timeline laid out clearly.", color: "pink" },
  { icon: FileText, title: "Resume Intelligence", desc: "Real-time resume scoring, ATS compatibility analysis, skill gap detection, and salary prediction backed by industry data.", color: "teal" },
  { icon: Zap, title: "Explainable AI", desc: "Every recommendation comes with a confidence score, reasoning chain, and cited sources — you always know why you got that advice.", color: "brand" },
];

const STATS = [
  { value: "4", label: "AI Agents" },
  { value: "8", label: "Knowledge Sources" },
  { value: "100%", label: "Explainable" },
  { value: "Free", label: "To Start" },
];

const STEPS = [
  { n: "01", title: "Tell us about yourself", desc: "Add your interests, skills, and target domains. Takes 2 minutes." },
  { n: "02", title: "Choose your agent", desc: "Career, Resume, or Skill Gap — each agent has a specialized focus." },
  { n: "03", title: "Get your plan", desc: "Receive a personalized roadmap with confidence scores and cited sources." },
];

const FAQs = [
  { q: "Do I need a credit card?", a: "No. YUVA AI is completely free to use. Just sign up and start." },
  { q: "How is this different from ChatGPT?", a: "YUVA AI uses specialized agents trained on career data, not a general-purpose model. Every answer comes with a confidence score and cited knowledge sources." },
  { q: "What data does it use?", a: "A curated knowledge base of scholarships, skill roadmaps, industry trends, university data, and interview prep guides — all cited transparently." },
  { q: "Can I use my own OpenAI key?", a: "Yes. Set DEFAULT_LLM_PROVIDER=openai and your key in the .env file if you're self-hosting." },
];

export function LandingPage() {
  const { scrollYProgress } = useScroll();
  const heroY = useTransform(scrollYProgress, [0, 0.3], [0, -60]);

  return (
    <div className="min-h-screen bg-surface text-white overflow-x-hidden">

      {/* ── Nav ─────────────────────────────────────────── */}
      <header className="fixed top-0 left-0 right-0 z-50 flex items-center justify-between px-6 md:px-12 py-4 glass border-b border-white/8">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-xl bg-gradient-brand flex items-center justify-center">
            <Sparkles size={15} className="text-white" />
          </div>
          <span className="font-bold tracking-tight">YUVA AI</span>
        </div>
        <div className="hidden md:flex items-center gap-6 text-sm text-white/60">
          <a href="#features" className="hover:text-white transition-colors">Features</a>
          <a href="#how" className="hover:text-white transition-colors">How it works</a>
          <a href="#faq" className="hover:text-white transition-colors">FAQ</a>
        </div>
        <div className="flex items-center gap-3">
          <Link to="/login"><Button variant="ghost" size="sm">Sign in</Button></Link>
          <Link to="/register"><Button size="sm">Get started <ArrowRight size={14} /></Button></Link>
        </div>
      </header>

      {/* ── Hero ────────────────────────────────────────── */}
      <section className="relative min-h-screen flex flex-col items-center justify-center text-center px-6 pt-24 overflow-hidden">
        {/* Background blobs */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute top-1/4 left-1/4 w-96 h-96 rounded-full bg-brand-500/15 blur-3xl animate-blob" />
          <div className="absolute top-1/3 right-1/4 w-80 h-80 rounded-full bg-pink-500/15 blur-3xl animate-blob animation-delay-2000" />
          <div className="absolute bottom-1/3 left-1/3 w-72 h-72 rounded-full bg-teal-400/10 blur-3xl animate-blob animation-delay-4000" />
          {/* Grid */}
          <div className="absolute inset-0 bg-grid-pattern bg-[size:40px_40px] opacity-30" />
        </div>

        <motion.div style={{ y: heroY }} className="relative z-10 max-w-4xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full glass border border-brand-500/30 text-sm text-brand-400 mb-8"
          >
            <Sparkles size={14} />
            Multi-Agent AI Career Guidance · Built for Indian Students
          </motion.div>

          <motion.h1
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, delay: 0.1 }}
            className="text-5xl md:text-7xl font-extrabold leading-tight mb-6"
          >
            Your AI-Powered
            <br />
            <span className="gradient-text">Career Intelligence</span>
            <br />
            Platform
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.25 }}
            className="text-xl text-white/60 max-w-2xl mx-auto mb-10 leading-relaxed"
          >
            Multiple specialized AI agents collaborate to guide your career — with confidence scores,
            cited sources, and an explainable reasoning chain on every answer.
          </motion.p>

          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, delay: 0.4 }}
            className="flex flex-col sm:flex-row items-center justify-center gap-4"
          >
            <Link to="/register">
              <Button size="lg" className="w-full sm:w-auto shadow-glow">
                Start for free · No credit card
                <ArrowRight size={16} />
              </Button>
            </Link>
            <Link to="/login">
              <Button variant="secondary" size="lg" className="w-full sm:w-auto">
                Sign in
              </Button>
            </Link>
          </motion.div>

          {/* Stats */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6 }}
            className="mt-16 flex items-center justify-center gap-8 md:gap-16"
          >
            {STATS.map(({ value, label }) => (
              <div key={label} className="text-center">
                <p className="text-2xl md:text-3xl font-extrabold gradient-text">{value}</p>
                <p className="text-xs text-white/40 mt-0.5 uppercase tracking-widest">{label}</p>
              </div>
            ))}
          </motion.div>
        </motion.div>

        {/* Scroll cue */}
        <motion.div
          animate={{ y: [0, 8, 0] }}
          transition={{ repeat: Infinity, duration: 2 }}
          className="absolute bottom-8 left-1/2 -translate-x-1/2 text-white/20"
        >
          <ChevronDown size={24} />
        </motion.div>
      </section>

      {/* ── Features ─────────────────────────────────────── */}
      <section id="features" className="py-28 px-6 max-w-6xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <h2 className="text-4xl font-bold mb-4">Built different</h2>
          <p className="text-lg text-white/50 max-w-xl mx-auto">Not a wrapper around ChatGPT. A purpose-built system with real explainability.</p>
        </motion.div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {FEATURES.map(({ icon: Icon, title, desc, color }, i) => (
            <motion.div
              key={title}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.1 }}
              whileHover={{ y: -4 }}
              className="glass rounded-2xl p-6 group cursor-default shadow-glass hover:shadow-glow transition-shadow duration-300"
            >
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center mb-4 ${color === "brand" ? "bg-brand-500/20" : color === "pink" ? "bg-pink-500/20" : "bg-teal-400/20"}`}>
                <Icon size={20} className={color === "brand" ? "text-brand-400" : color === "pink" ? "text-pink-400" : "text-teal-300"} />
              </div>
              <h3 className="text-lg font-semibold mb-2">{title}</h3>
              <p className="text-sm text-white/50 leading-relaxed">{desc}</p>
            </motion.div>
          ))}
        </div>
      </section>

      {/* ── How it works ─────────────────────────────────── */}
      <section id="how" className="py-28 px-6 relative">
        <div className="absolute inset-0 bg-gradient-to-b from-brand-500/5 to-transparent pointer-events-none" />
        <div className="max-w-4xl mx-auto">
          <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">How it works</h2>
            <p className="text-white/50">Three steps to your personalized career plan</p>
          </motion.div>
          <div className="space-y-6">
            {STEPS.map(({ n, title, desc }, i) => (
              <motion.div
                key={n}
                initial={{ opacity: 0, x: -20 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.15 }}
                className="flex gap-6 glass rounded-2xl p-6"
              >
                <div className="w-12 h-12 rounded-2xl bg-brand-500/20 border border-brand-500/30 flex items-center justify-center text-xl font-extrabold text-brand-400 flex-shrink-0">
                  {n}
                </div>
                <div>
                  <h3 className="text-lg font-semibold mb-1">{title}</h3>
                  <p className="text-white/50 text-sm">{desc}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* ── FAQ ──────────────────────────────────────────── */}
      <section id="faq" className="py-28 px-6 max-w-3xl mx-auto">
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="text-center mb-16">
          <h2 className="text-4xl font-bold mb-4">Questions</h2>
        </motion.div>
        <div className="space-y-3">
          {FAQs.map(({ q, a }, i) => (
            <motion.details
              key={q}
              initial={{ opacity: 0, y: 10 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.08 }}
              className="glass rounded-2xl p-5 group cursor-pointer"
            >
              <summary className="flex items-center justify-between font-medium text-white list-none">
                {q}
                <ChevronDown size={16} className="text-white/40 group-open:rotate-180 transition-transform" />
              </summary>
              <p className="mt-3 text-white/50 text-sm leading-relaxed">{a}</p>
            </motion.details>
          ))}
        </div>
      </section>

      {/* ── CTA ──────────────────────────────────────────── */}
      <section className="py-28 px-6 text-center relative overflow-hidden">
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-brand-500/20 rounded-full blur-3xl" />
        </div>
        <motion.div initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} className="relative">
          <h2 className="text-4xl md:text-5xl font-extrabold mb-6">Start building your career today</h2>
          <p className="text-white/50 text-lg mb-10">Free, open-source, and explainable.</p>
          <Link to="/register">
            <Button size="lg" className="shadow-glow">
              <Sparkles size={16} />
              Get started free
              <ArrowRight size={16} />
            </Button>
          </Link>
        </motion.div>
      </section>

      {/* ── Footer ───────────────────────────────────────── */}
      <footer className="border-t border-white/8 py-8 px-6 text-center text-white/30 text-sm">
        <div className="flex items-center justify-center gap-2 mb-3">
          <Sparkles size={14} className="text-brand-400" />
          <span className="font-semibold text-white/60">YUVA AI</span>
        </div>
        <p>Built for IEEE TENCON 2026 · Open source · Made with ♥ for Indian students</p>
      </footer>
    </div>
  );
}

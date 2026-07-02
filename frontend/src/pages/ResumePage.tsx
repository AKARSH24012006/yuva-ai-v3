import { motion } from "framer-motion";
import { RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";
import { Zap, AlertTriangle, CheckCircle, MessageSquare } from "lucide-react";
import { Link } from "react-router-dom";
import { Card, Badge, Progress, Button } from "@/components/ui";

/* Simulated report — in production, wire this to the /agents/chat resume_agent */
const SCORE = 72;
const ATS_SCORE = 68;

const SKILL_MATCH = [
  { skill: "Python", score: 90 },
  { skill: "ML", score: 75 },
  { skill: "SQL", score: 60 },
  { skill: "Docker", score: 45 },
  { skill: "System Design", score: 30 },
  { skill: "Cloud", score: 25 },
];

const STRENGTHS = ["Strong Python foundation", "Relevant project experience", "Good academic CGPA", "Hackathon wins"];
const GAPS = ["No Docker/containerization experience", "Missing cloud platform skills", "No deployed production projects", "Limited system design knowledge"];
const KEYWORDS = ["Kubernetes", "AWS/GCP", "PyTorch Lightning", "MLflow", "REST API design"];

const PIE_DATA = [
  { name: "Strong", value: 40, color: "#63ffda" },
  { name: "Average", value: 35, color: "#6c63ff" },
  { name: "Gaps", value: 25, color: "#ff63b8" },
];

export function ResumePage() {
  return (
    <div className="min-h-full bg-surface p-4 md:p-6 space-y-5">
      <div className="flex flex-col md:flex-row md:items-center gap-4">
        <div className="flex-1">
          <h1 className="text-2xl font-bold">Resume Intelligence</h1>
          <p className="text-white/50 text-sm mt-0.5">AI-powered analysis for AI/ML Engineer roles</p>
        </div>
        <Link to="/chat?agent=resume_agent">
          <Button icon={<MessageSquare size={14} />}>Chat with Resume Agent</Button>
        </Link>
      </div>

      {/* Score cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {/* Main score ring */}
        <Card className="flex flex-col items-center py-6 bg-gradient-to-b from-brand-500/10 to-transparent">
          <p className="text-xs text-white/50 uppercase tracking-widest mb-4">Resume Score</p>
          <div className="relative w-28 h-28">
            <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
              <circle cx="50" cy="50" r="42" fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="10" />
              <motion.circle
                cx="50" cy="50" r="42"
                fill="none" stroke="url(#scoreGrad)" strokeWidth="10"
                strokeLinecap="round"
                strokeDasharray={`${2 * Math.PI * 42}`}
                initial={{ strokeDashoffset: 2 * Math.PI * 42 }}
                animate={{ strokeDashoffset: 2 * Math.PI * 42 * (1 - SCORE / 100) }}
                transition={{ duration: 1.5, ease: "easeOut" }}
              />
              <defs>
                <linearGradient id="scoreGrad" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#6c63ff" /><stop offset="100%" stopColor="#ff63b8" />
                </linearGradient>
              </defs>
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <motion.span
                initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.5 }}
                className="text-3xl font-extrabold text-white"
              >
                {SCORE}
              </motion.span>
              <span className="text-xs text-white/40">/ 100</span>
            </div>
          </div>
          <Badge color="brand" className="mt-4">Above Average</Badge>
        </Card>

        {/* ATS + Salary */}
        <Card className="flex flex-col justify-between py-6">
          <div className="text-center">
            <p className="text-xs text-white/50 uppercase tracking-widest mb-1">ATS Compatibility</p>
            <p className="text-4xl font-extrabold text-teal-300">{ATS_SCORE}%</p>
            <p className="text-xs text-white/40 mt-1">Good for most ATS systems</p>
          </div>
          <div className="border-t border-white/8 pt-4 mt-4 text-center">
            <p className="text-xs text-white/50 uppercase tracking-widest mb-1">Salary Range</p>
            <p className="text-xl font-bold text-white">₹8–18 LPA</p>
            <p className="text-xs text-white/40 mt-0.5">Fresher AI/ML roles, India</p>
          </div>
        </Card>

        {/* Distribution pie */}
        <Card className="flex flex-col items-center py-4">
          <p className="text-xs text-white/50 uppercase tracking-widest mb-2">Profile Distribution</p>
          <ResponsiveContainer width="100%" height={130}>
            <PieChart>
              <Pie data={PIE_DATA} cx="50%" cy="50%" innerRadius={35} outerRadius={55} dataKey="value" strokeWidth={0}>
                {PIE_DATA.map((entry) => <Cell key={entry.name} fill={entry.color} fillOpacity={0.85} />)}
              </Pie>
            </PieChart>
          </ResponsiveContainer>
          <div className="flex gap-3 text-xs mt-1">
            {PIE_DATA.map((d) => (
              <div key={d.name} className="flex items-center gap-1 text-white/50">
                <div className="w-2 h-2 rounded-full" style={{ background: d.color }} />
                {d.name}
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* Skill match radar */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card>
          <h2 className="font-semibold text-white mb-4">Skill Match vs. Role</h2>
          <ResponsiveContainer width="100%" height={200}>
            <RadarChart data={SKILL_MATCH}>
              <PolarGrid stroke="rgba(255,255,255,0.08)" />
              <PolarAngleAxis dataKey="skill" tick={{ fill: "rgba(255,255,255,0.4)", fontSize: 10 }} />
              <Radar dataKey="score" stroke="#6c63ff" fill="#6c63ff" fillOpacity={0.25} />
            </RadarChart>
          </ResponsiveContainer>
        </Card>

        <Card>
          <h2 className="font-semibold text-white mb-4">Skill Breakdown</h2>
          <div className="space-y-3">
            {SKILL_MATCH.map(({ skill, score }) => (
              <div key={skill}>
                <div className="flex justify-between text-xs text-white/50 mb-1">
                  <span>{skill}</span>
                  <span className="font-medium text-white">{score}%</span>
                </div>
                <Progress value={score} color={score >= 70 ? "teal" : score >= 50 ? "brand" : "pink"} />
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* Strengths / Gaps / Keywords */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <div className="flex items-center gap-2 mb-3">
            <CheckCircle size={15} className="text-teal-400" />
            <h2 className="font-semibold text-white">Strengths</h2>
          </div>
          <ul className="space-y-2">
            {STRENGTHS.map((s) => (
              <li key={s} className="flex items-start gap-2 text-sm text-white/70">
                <span className="text-teal-400 flex-shrink-0">✓</span>{s}
              </li>
            ))}
          </ul>
        </Card>

        <Card>
          <div className="flex items-center gap-2 mb-3">
            <AlertTriangle size={15} className="text-pink-400" />
            <h2 className="font-semibold text-white">Gaps to Fill</h2>
          </div>
          <ul className="space-y-2">
            {GAPS.map((g) => (
              <li key={g} className="flex items-start gap-2 text-sm text-white/70">
                <span className="text-pink-400 flex-shrink-0">!</span>{g}
              </li>
            ))}
          </ul>
        </Card>

        <Card>
          <div className="flex items-center gap-2 mb-3">
            <Zap size={15} className="text-brand-400" />
            <h2 className="font-semibold text-white">Missing Keywords</h2>
          </div>
          <div className="flex flex-wrap gap-2">
            {KEYWORDS.map((k) => (
              <Badge key={k} color="pink">{k}</Badge>
            ))}
          </div>
          <p className="text-xs text-white/40 mt-3">Add these to your resume to improve ATS score</p>
        </Card>
      </div>

      {/* CTA */}
      <Card className="bg-gradient-to-r from-brand-500/10 to-pink-500/5 flex flex-col md:flex-row md:items-center gap-4">
        <div className="flex-1">
          <h3 className="font-semibold text-white mb-1">Get a detailed breakdown</h3>
          <p className="text-sm text-white/50">Chat with the Resume Agent for a personalized, point-by-point improvement plan.</p>
        </div>
        <Link to="/chat?agent=resume_agent">
          <Button icon={<MessageSquare size={14} />}>Ask Resume Agent</Button>
        </Link>
      </Card>
    </div>
  );
}

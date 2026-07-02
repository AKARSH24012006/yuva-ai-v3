import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer,
  XAxis, Tooltip, AreaChart, Area,
} from "recharts";
import {
  Sparkles, ArrowRight, Brain, FileText, Zap, MessageSquare,
  Award, Target, ChevronRight, Wand2,
} from "lucide-react";
import { Card, StatCard, Progress, Badge, Button, Skeleton, PageSkeleton, ErrorState } from "@/components/ui";
import { apiClient } from "@/lib/api";
import type { StudentProfile } from "@/types/api";

/* ─── Static data for UI richness while backend catches up ── */
const SKILL_RADAR = [
  { skill: "Python", score: 85 },
  { skill: "ML", score: 70 },
  { skill: "SQL", score: 60 },
  { skill: "React", score: 55 },
  { skill: "DSA", score: 75 },
  { skill: "System Design", score: 40 },
];

const ACTIVITY = [
  { day: "Mon", chats: 2 },
  { day: "Tue", chats: 5 },
  { day: "Wed", chats: 3 },
  { day: "Thu", chats: 7 },
  { day: "Fri", chats: 4 },
  { day: "Sat", chats: 6 },
  { day: "Sun", chats: 3 },
];

const QUICK_ACTIONS = [
  { label: "AI Career Plan", href: "/ai-roadmap", icon: Wand2, color: "pink" as const, badge: "New" },
  { label: "Chat with AI", href: "/chat", icon: MessageSquare, color: "brand" as const, badge: null },
  { label: "Skill Gap", href: "/chat?agent=skill_gap_agent", icon: Target, color: "teal" as const, badge: null },
  { label: "Resume Score", href: "/resume", icon: FileText, color: "brand" as const, badge: null },
];

const ACHIEVEMENTS = [
  { label: "First Chat", emoji: "💬", earned: true },
  { label: "Profile Complete", emoji: "✅", earned: true },
  { label: "7-Day Streak", emoji: "🔥", earned: true },
  { label: "Resume Expert", emoji: "📄", earned: false },
  { label: "Career Master", emoji: "🏆", earned: false },
];

const MOTIVATIONS = [
  "Every expert was once a beginner. Keep going.",
  "Your skills are your superpower. Sharpen them daily.",
  "The best investment you can make is in yourself.",
  "Small steps every day lead to massive results.",
];

export function DashboardPage() {
  const { data: profile, isLoading, isError, refetch } = useQuery<StudentProfile>({
    queryKey: ["profile"],
    queryFn: async () => (await apiClient.get("/profile/me")).data,
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return (
    <div className="p-6">
      <ErrorState
        title="Couldn't load your dashboard"
        message="There was a problem connecting to the server."
        onRetry={() => refetch()}
      />
    </div>
  );

  const quote = MOTIVATIONS[new Date().getDay() % MOTIVATIONS.length];
  const firstName = "Dennis"; // ideally from user context

  return (
    <div className="min-h-full bg-surface p-4 md:p-6 space-y-5">
      {/* ── Welcome ───────────────────────────────────────── */}
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass-strong rounded-2xl p-6 relative overflow-hidden"
      >
        {/* subtle gradient bg */}
        <div className="absolute inset-0 bg-gradient-to-r from-brand-500/10 via-transparent to-pink-500/5 pointer-events-none" />
        <div className="relative flex flex-col md:flex-row md:items-center gap-4">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-1">
              <span className="text-2xl">👋</span>
              <h1 className="text-2xl font-bold">Good morning, {firstName}!</h1>
            </div>
            <p className="text-white/50 text-sm italic mt-1">{quote}</p>
          </div>
          <Link to="/chat">
            <Button icon={<Sparkles size={15} />} className="flex-shrink-0">
              Ask AI Copilot
            </Button>
          </Link>
        </div>
      </motion.div>

      {/* ── Stats row ─────────────────────────────────────── */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <StatCard label="Resume Score" value="72/100" sub="+8 this week" icon={<FileText size={16} className="text-brand-400" />} color="brand" />
        <StatCard label="Day Streak" value="7 🔥" sub="Personal best!" icon={<Award size={16} className="text-pink-400" />} color="pink" />
        <StatCard label="Skills Tracked" value={(profile?.interests?.length ?? 0) + " / 10"} sub="Keep adding" icon={<Brain size={16} className="text-teal-300" />} color="teal" />
        <StatCard label="XP This Week" value="340" sub="+120 yesterday" icon={<Zap size={16} className="text-brand-400" />} color="brand" />
      </div>

      {/* ── Main grid ─────────────────────────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">

        {/* Skill radar */}
        <Card className="lg:col-span-1">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-white">Skill Radar</h2>
            <Badge color="brand">6 skills</Badge>
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <RadarChart data={SKILL_RADAR}>
              <PolarGrid stroke="rgba(255,255,255,0.08)" />
              <PolarAngleAxis dataKey="skill" tick={{ fill: "rgba(255,255,255,0.4)", fontSize: 10 }} />
              <Radar dataKey="score" stroke="#6c63ff" fill="#6c63ff" fillOpacity={0.2} />
            </RadarChart>
          </ResponsiveContainer>
        </Card>

        {/* Weekly activity */}
        <Card className="lg:col-span-1">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-white">Weekly Activity</h2>
            <Badge color="teal">This week</Badge>
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <AreaChart data={ACTIVITY} margin={{ top: 5, right: 5, bottom: 0, left: -20 }}>
              <defs>
                <linearGradient id="chatGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6c63ff" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#6c63ff" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="day" tick={{ fill: "rgba(255,255,255,0.3)", fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ background: "#1a1a33", border: "1px solid rgba(255,255,255,0.1)", borderRadius: 12, color: "#fff" }} />
              <Area type="monotone" dataKey="chats" stroke="#6c63ff" fill="url(#chatGrad)" strokeWidth={2} dot={false} />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        {/* Career progress */}
        <Card className="lg:col-span-1">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-white">Career Progress</h2>
            <span className="text-xs text-white/40">AI/ML Track</span>
          </div>
          <div className="space-y-4">
            {[
              { label: "Python & ML Basics", pct: 85, color: "brand" as const },
              { label: "Deep Learning", pct: 60, color: "brand" as const },
              { label: "MLOps & Deployment", pct: 30, color: "pink" as const },
              { label: "System Design", pct: 20, color: "pink" as const },
            ].map(({ label, pct, color }) => (
              <div key={label}>
                <div className="flex justify-between text-xs text-white/50 mb-1.5">
                  <span>{label}</span>
                  <span className="font-medium text-white">{pct}%</span>
                </div>
                <Progress value={pct} color={color} />
              </div>
            ))}
          </div>
        </Card>

        {/* Quick actions */}
        <Card>
          <h2 className="font-semibold text-white mb-3">Quick Actions</h2>
          <div className="grid grid-cols-2 gap-2">
            {QUICK_ACTIONS.map(({ label, href, icon: Icon, color, badge }) => (
              <Link key={label} to={href} aria-label={label}>
                <motion.div
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className={`relative flex flex-col items-center gap-2 p-3 rounded-xl text-xs font-medium text-center transition-colors cursor-pointer ${
                    color === "brand" ? "bg-brand-500/15 hover:bg-brand-500/25 text-brand-400"
                    : color === "pink" ? "bg-pink-500/15 hover:bg-pink-500/25 text-pink-400"
                    : "bg-teal-400/15 hover:bg-teal-400/25 text-teal-300"
                  }`}
                >
                  {badge && (
                    <span className="absolute -top-1.5 -right-1.5 px-1.5 py-0.5 text-[9px] font-bold bg-pink-500 text-white rounded-full leading-none">
                      {badge}
                    </span>
                  )}
                  <Icon size={18} aria-hidden />
                  {label}
                </motion.div>
              </Link>
            ))}
          </div>
        </Card>

        {/* Profile summary */}
        <Card>
          <h2 className="font-semibold text-white mb-3">Your Profile</h2>
          {isLoading ? (
            <div className="space-y-2">
              <Skeleton className="h-4 w-3/4" />
              <Skeleton className="h-4 w-1/2" />
              <Skeleton className="h-4 w-2/3" />
            </div>
          ) : (
            <div className="space-y-3">
              <div className="flex justify-between text-sm">
                <span className="text-white/50">Institution</span>
                <span className="text-white font-medium text-right max-w-[55%] truncate">{profile?.institution || "Not set"}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-white/50">CGPA</span>
                <span className="text-white font-medium">{profile?.cgpa ?? "—"}</span>
              </div>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {(profile?.interests ?? []).slice(0, 5).map((i) => (
                  <Badge key={i} color="brand">{i}</Badge>
                ))}
                {!profile?.interests?.length && <span className="text-xs text-white/30">Add interests in your profile →</span>}
              </div>
              <Link to="/profile">
                <Button variant="ghost" size="sm" className="mt-1 w-full text-white/50">
                  Edit profile <ChevronRight size={13} />
                </Button>
              </Link>
            </div>
          )}
        </Card>

        {/* Achievements */}
        <Card>
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold text-white">Achievements</h2>
            <Badge color="yellow">3 / 5</Badge>
          </div>
          <div className="grid grid-cols-5 gap-2">
            {ACHIEVEMENTS.map(({ label, emoji, earned }) => (
              <motion.div
                key={label}
                whileHover={{ scale: 1.1 }}
                title={label}
                className={`flex flex-col items-center gap-1 p-2 rounded-xl cursor-default ${earned ? "opacity-100" : "opacity-25 grayscale"}`}
              >
                <span className="text-2xl">{emoji}</span>
                <span className="text-[9px] text-white/50 text-center leading-tight">{label}</span>
              </motion.div>
            ))}
          </div>
        </Card>

        {/* Today's tip */}
        <Card className="md:col-span-2 lg:col-span-3 bg-gradient-to-r from-brand-500/10 to-pink-500/5">
          <div className="flex flex-col md:flex-row md:items-center gap-4">
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-2">
                <Sparkles size={15} className="text-brand-400" />
                <span className="text-sm font-semibold text-brand-400">AI Insight of the Day</span>
              </div>
              <p className="text-white/80 text-sm leading-relaxed">
                Based on your profile, your strongest path is <strong className="text-white">AI/ML Engineering</strong>.
                Focus on completing your PyTorch fundamentals next — it's the highest-leverage skill gap based on current hiring data.
              </p>
            </div>
            <Link to="/chat">
              <Button size="sm">
                Ask AI for details <ArrowRight size={13} />
              </Button>
            </Link>
          </div>
        </Card>
      </div>
    </div>
  );
}

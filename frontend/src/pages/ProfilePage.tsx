import { useState, type FormEvent } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import clsx from "clsx";
import { Edit3, Check, Plus, X, Award, Zap, Brain } from "lucide-react";
import { Button, Card, Badge, Progress, Input, StatCard, PageSkeleton, ErrorState, toastStyle } from "@/components/ui";
import { apiClient } from "@/lib/api";
import type { StudentProfile } from "@/types/api";
import toast from "react-hot-toast";

const INTEREST_SUGGESTIONS = [
  "python", "machine learning", "react", "javascript", "data science",
  "sql", "docker", "system design", "deep learning", "nlp", "computer vision",
];

export function ProfilePage() {
  const qc = useQueryClient();
  const { data: profile, isLoading, isError, refetch } = useQuery<StudentProfile>({
    queryKey: ["profile"],
    queryFn: async () => (await apiClient.get("/profile/me")).data,
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return (
    <div className="p-6">
      <ErrorState
        title="Couldn't load your profile"
        message="There was a problem connecting to the server."
        onRetry={() => refetch()}
      />
    </div>
  );

  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({ institution: "", cgpa: "", bio: "" });
  const [interests, setInterests] = useState<string[]>([]);
  const [newInterest, setNewInterest] = useState("");

  const updateMutation = useMutation({
    mutationFn: async (data: Partial<StudentProfile>) => (await apiClient.patch("/profile/me", data)).data,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["profile"] });
      toast.success("Profile updated!", toastStyle);
      setEditing(false);
    },
  });

  function startEditing() {
    if (!profile) return;
    setForm({ institution: profile.institution ?? "", cgpa: profile.cgpa?.toString() ?? "", bio: profile.bio ?? "" });
    setInterests(profile.interests ?? []);
    setEditing(true);
  }

  function handleSave(e: FormEvent) {
    e.preventDefault();
    updateMutation.mutate({
      institution: form.institution || null,
      cgpa: form.cgpa ? parseFloat(form.cgpa) : null,
      bio: form.bio || null,
      interests,
    });
  }

  function addInterest(tag: string) {
    const t = tag.toLowerCase().trim();
    if (t && !interests.includes(t)) setInterests([...interests, t]);
    setNewInterest("");
  }

  function removeInterest(tag: string) {
    setInterests(interests.filter((i) => i !== tag));
  }

  const completeness = (() => {
    if (!profile) return 0;
    let s = 0;
    if (profile.institution) s += 25;
    if (profile.cgpa) s += 20;
    if ((profile.interests?.length ?? 0) >= 3) s += 30;
    if (profile.bio) s += 15;
    if ((profile.target_domains?.length ?? 0) >= 1) s += 10;
    return s;
  })();

  return (
    <div className="min-h-full bg-surface p-4 md:p-6 space-y-5">
      {/* Header card */}
      <Card className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-r from-brand-500/10 to-pink-500/5 pointer-events-none" />
        <div className="relative flex flex-col md:flex-row items-start md:items-center gap-5">
          {/* Avatar */}
          <motion.div
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="relative"
          >
            <div className="w-20 h-20 rounded-2xl bg-gradient-brand flex items-center justify-center shadow-glow text-3xl font-bold text-white">
              D
            </div>
            <span className="absolute -top-1 -right-1 text-lg">⭐</span>
          </motion.div>

          <div className="flex-1">
            <div className="flex items-center gap-3 flex-wrap">
              <h1 className="text-2xl font-bold">Dennis Akarsh</h1>
              <Badge color="brand"><Zap size={11} />Level 4</Badge>
              <Badge color="teal">AI/ML Track</Badge>
            </div>
            <p className="text-white/50 text-sm mt-1">{profile?.institution || "SRM Institute of Science and Technology"}</p>
            <p className="text-white/40 text-xs mt-0.5">CGPA: {profile?.cgpa ?? "—"} · B.Tech CSE · Expected 2028</p>

            <div className="mt-3 max-w-sm">
              <div className="flex justify-between text-xs text-white/40 mb-1">
                <span>Profile completeness</span>
                <span className="font-medium text-white">{completeness}%</span>
              </div>
              <Progress value={completeness} color="brand" />
            </div>
          </div>

          <Button onClick={startEditing} variant="secondary" size="sm" icon={<Edit3 size={14} />}>
            Edit
          </Button>
        </div>
      </Card>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <StatCard label="XP Earned" value="2,400" icon={<Zap size={16} className="text-brand-400" />} />
        <StatCard label="Chats" value="42" color="pink" icon={<Brain size={16} className="text-pink-400" />} />
        <StatCard label="Badges" value="3" color="teal" icon={<Award size={16} className="text-teal-300" />} />
        <StatCard label="Streak" value="7 🔥" icon={<Award size={16} className="text-yellow-400" />} color="pink" />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Bio & details */}
        <Card>
          <h2 className="font-semibold text-white mb-4">About</h2>
          {editing ? (
            <form onSubmit={handleSave} className="space-y-3">
              <Input label="Institution" value={form.institution} onChange={(e) => setForm({ ...form, institution: e.target.value })} placeholder="Your university" />
              <Input label="CGPA" type="number" step="0.01" min="0" max="10" value={form.cgpa} onChange={(e) => setForm({ ...form, cgpa: e.target.value })} placeholder="8.45" />
              <div>
                <label className="block text-sm font-medium text-white/70 mb-1.5">Bio</label>
                <textarea
                  value={form.bio}
                  onChange={(e) => setForm({ ...form, bio: e.target.value })}
                  placeholder="Tell your career story…"
                  rows={3}
                  className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white placeholder-white/30 resize-none outline-none"
                />
              </div>
              <div className="flex gap-2">
                <Button type="submit" loading={updateMutation.isPending} size="sm" icon={<Check size={14} />}>Save</Button>
                <Button type="button" variant="ghost" size="sm" onClick={() => setEditing(false)}>Cancel</Button>
              </div>
            </form>
          ) : (
            <div className="space-y-3 text-sm">
              <Row label="Institution" value={profile?.institution ?? "—"} />
              <Row label="CGPA" value={profile?.cgpa?.toString() ?? "—"} />
              <Row label="Education" value="B.Tech Computer Science" />
              <Row label="Location" value="Sonipat, Haryana" />
              {profile?.bio && <p className="text-white/60 leading-relaxed pt-1">{profile.bio}</p>}
            </div>
          )}
        </Card>

        {/* Skills / Interests */}
        <Card>
          <h2 className="font-semibold text-white mb-4">Skills & Interests</h2>
          {editing ? (
            <div className="space-y-3">
              <div className="flex flex-wrap gap-1.5">
                {interests.map((t) => (
                  <motion.span key={t} initial={{ scale: 0 }} animate={{ scale: 1 }} className="inline-flex items-center gap-1 px-2.5 py-1 bg-brand-500/20 text-brand-400 rounded-full text-xs border border-brand-500/30">
                    {t}
                    <button onClick={() => removeInterest(t)} className="hover:text-red-400 transition-colors"><X size={10} /></button>
                  </motion.span>
                ))}
              </div>
              <div className="flex gap-2">
                <input
                  value={newInterest}
                  onChange={(e) => setNewInterest(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), addInterest(newInterest))}
                  placeholder="Add a skill…"
                  className="flex-1 bg-white/5 border border-white/10 rounded-xl px-3 py-2 text-sm text-white placeholder-white/30 outline-none"
                />
                <Button size="sm" onClick={() => addInterest(newInterest)} icon={<Plus size={14} />}>Add</Button>
              </div>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {INTEREST_SUGGESTIONS.filter((s) => !interests.includes(s)).slice(0, 6).map((s) => (
                  <button key={s} onClick={() => addInterest(s)} className="px-2 py-0.5 glass rounded-full text-xs text-white/40 hover:text-white hover:bg-white/10 transition-colors">
                    + {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="flex flex-wrap gap-2">
              {(profile?.interests ?? []).map((t) => <Badge key={t} color="brand">{t}</Badge>)}
              {!profile?.interests?.length && (
                <button onClick={startEditing} className="text-sm text-white/30 hover:text-brand-400 transition-colors">
                  + Add your first skill
                </button>
              )}
            </div>
          )}
        </Card>

        {/* Achievements */}
        <Card className="md:col-span-2">
          <h2 className="font-semibold text-white mb-4">Achievements</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {[
              { emoji: "💬", label: "First Chat", desc: "Asked your first question", earned: true },
              { emoji: "✅", label: "Profile Pro", desc: "Completed your profile", earned: true },
              { emoji: "🔥", label: "7-Day Streak", desc: "7 days in a row", earned: true },
              { emoji: "📄", label: "Resume Expert", desc: "Score your resume 3×", earned: false },
              { emoji: "🏆", label: "Career Master", desc: "Get 10 career recommendations", earned: false },
              { emoji: "🎯", label: "Skill Hunter", desc: "Add 10 skills to your profile", earned: false },
              { emoji: "⚡", label: "Quick Learner", desc: "Complete a roadmap step", earned: false },
              { emoji: "🌟", label: "Top Performer", desc: "Reach Level 10", earned: false },
            ].map(({ emoji, label, desc, earned }) => (
              <motion.div
                key={label}
                whileHover={{ scale: 1.03 }}
                className={clsx("p-3 rounded-xl text-center transition-all", earned ? "glass border border-brand-500/20" : "bg-white/3 opacity-40 grayscale")}
              >
                <div className="text-3xl mb-1">{emoji}</div>
                <p className="text-xs font-semibold text-white">{label}</p>
                <p className="text-[10px] text-white/40 mt-0.5">{desc}</p>
              </motion.div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between">
      <span className="text-white/40">{label}</span>
      <span className="text-white font-medium text-right max-w-[55%] truncate">{value}</span>
    </div>
  );
}

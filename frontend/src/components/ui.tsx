/**
 * Core design system components.
 * Every visual primitive used across pages lives here.
 */
import { forwardRef, type ButtonHTMLAttributes, type PropsWithChildren, type ReactNode } from "react";
import clsx from "clsx";
import { motion } from "framer-motion";
import { Loader2 } from "lucide-react";

/* ─── Button ──────────────────────────────────────────────── */
interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
  icon?: ReactNode;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = "primary", size = "md", loading, icon, className, children, disabled, ...props }, ref) => {
    const base = "inline-flex items-center justify-center gap-2 font-medium rounded-xl transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed relative overflow-hidden";
    const variants = {
      primary: "bg-brand-500 hover:bg-brand-600 text-white shadow-glow-sm hover:shadow-glow active:scale-95",
      secondary: "glass text-white hover:bg-white/10 active:scale-95",
      ghost: "text-white/60 hover:text-white hover:bg-white/5 active:scale-95",
      danger: "bg-red-500/20 hover:bg-red-500/30 text-red-400 border border-red-500/30",
    };
    const sizes = { sm: "px-3 py-1.5 text-xs", md: "px-4 py-2 text-sm", lg: "px-6 py-3 text-base" };

    return (
      <motion.button
        ref={ref}
        whileTap={{ scale: 0.97 }}
        className={clsx(base, variants[variant], sizes[size], className)}
        disabled={disabled || loading}
        {...(props as any)}
      >
        {/* ripple gradient overlay on hover */}
        <span className="absolute inset-0 bg-white/0 hover:bg-white/5 transition-colors rounded-xl" />
        {loading ? <Loader2 className="animate-spin" size={14} /> : icon}
        <span className="relative">{children}</span>
      </motion.button>
    );
  }
);
Button.displayName = "Button";

/* ─── Card ────────────────────────────────────────────────── */
export function Card({ children, className, hover = false }: PropsWithChildren<{ className?: string; hover?: boolean }>) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={hover ? { y: -2, boxShadow: "0 20px 40px rgba(0,0,0,0.4)" } : undefined}
      transition={{ duration: 0.2 }}
      className={clsx("glass rounded-2xl p-5 shadow-glass", className)}
    >
      {children}
    </motion.div>
  );
}

/* ─── Badge ───────────────────────────────────────────────── */
type BadgeColor = "brand" | "pink" | "teal" | "yellow" | "red" | "gray";
const badgeColors: Record<BadgeColor, string> = {
  brand: "bg-brand-500/20 text-brand-400 border border-brand-500/30",
  pink: "bg-pink-500/20 text-pink-400 border border-pink-500/30",
  teal: "bg-teal-400/20 text-teal-300 border border-teal-400/30",
  yellow: "bg-yellow-400/20 text-yellow-300 border border-yellow-400/30",
  red: "bg-red-400/20 text-red-300 border border-red-400/30",
  gray: "bg-white/5 text-white/50 border border-white/10",
};
export function Badge({ children, color = "brand", className }: PropsWithChildren<{ color?: BadgeColor; className?: string }>) {
  return (
    <span className={clsx("inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium", badgeColors[color], className)}>
      {children}
    </span>
  );
}

/* ─── Input ───────────────────────────────────────────────── */
interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  icon?: ReactNode;
}
export function Input({ label, error, icon, className, ...props }: InputProps) {
  return (
    <div className="w-full">
      {label && <label className="block text-sm font-medium text-white/70 mb-1.5">{label}</label>}
      <div className="relative">
        {icon && <span className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30">{icon}</span>}
        <input
          className={clsx(
            "w-full bg-white/5 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white placeholder-white/30 transition-all",
            icon && "pl-10",
            error ? "border-red-400/50" : "",
            className
          )}
          {...props}
        />
      </div>
      {error && <p className="mt-1 text-xs text-red-400">{error}</p>}
    </div>
  );
}

/* ─── Skeleton ────────────────────────────────────────────── */
export function Skeleton({ className }: { className?: string }) {
  return <div className={clsx("skeleton rounded-lg", className)} />;
}

/* ─── Progress bar ────────────────────────────────────────── */
export function Progress({ value, max = 100, color = "brand", className }: { value: number; max?: number; color?: "brand" | "pink" | "teal"; className?: string }) {
  const pct = Math.min(100, (value / max) * 100);
  const colors = { brand: "from-brand-500 to-pink-500", pink: "from-pink-500 to-brand-500", teal: "from-teal-400 to-brand-500" };
  return (
    <div className={clsx("h-2 rounded-full bg-white/10 overflow-hidden", className)}>
      <motion.div
        className={clsx("h-full rounded-full bg-gradient-to-r", colors[color])}
        initial={{ width: 0 }}
        animate={{ width: `${pct}%` }}
        transition={{ duration: 0.8, ease: "easeOut" }}
      />
    </div>
  );
}

/* ─── Stat card ───────────────────────────────────────────── */
export function StatCard({ label, value, sub, icon, color = "brand" }: { label: string; value: string | number; sub?: string; icon?: ReactNode; color?: "brand" | "pink" | "teal" }) {
  const colors = { brand: "from-brand-500/20 to-brand-500/5", pink: "from-pink-500/20 to-pink-500/5", teal: "from-teal-400/20 to-teal-400/5" };
  return (
    <Card hover className={clsx("bg-gradient-to-br relative overflow-hidden", colors[color])}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs text-white/50 uppercase tracking-wider">{label}</p>
          <motion.p
            className="mt-1 text-2xl font-bold text-white"
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
          >
            {value}
          </motion.p>
          {sub && <p className="mt-0.5 text-xs text-white/40">{sub}</p>}
        </div>
        {icon && (
          <div className="p-2 rounded-xl bg-white/10">{icon}</div>
        )}
      </div>
    </Card>
  );
}

/* ─── ConfidenceBadge (updated) ──────────────────────────── */
export function ConfidenceBadge({ confidence }: { confidence: number | null }) {
  if (confidence === null) return null;
  const pct = Math.round(confidence * 100);
  const color: BadgeColor = pct >= 70 ? "teal" : pct >= 40 ? "yellow" : "red";
  return <Badge color={color}>{pct}% confidence</Badge>;
}

/* ─── ErrorState ─────────────────────────────────────────── */
export function ErrorState({
  title = "Something went wrong",
  message = "An error occurred. Please try again.",
  onRetry,
}: {
  title?: string;
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex flex-col items-center justify-center gap-4 py-16 text-center"
    >
      <div className="w-14 h-14 rounded-2xl bg-red-500/15 border border-red-500/20 flex items-center justify-center">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" className="text-red-400">
          <path d="M12 9v4M12 17h.01M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
      <div>
        <p className="font-semibold text-white">{title}</p>
        <p className="text-sm text-white/50 mt-0.5 max-w-xs">{message}</p>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="inline-flex items-center gap-2 px-4 py-2 glass rounded-xl text-sm text-white/70 hover:text-white hover:bg-white/10 transition-colors"
          aria-label="Retry"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" /><path d="M3 3v5h5" />
          </svg>
          Try again
        </button>
      )}
    </motion.div>
  );
}

/* ─── PageSkeleton ───────────────────────────────────────── */
export function PageSkeleton() {
  return (
    <div className="p-4 md:p-6 space-y-5 animate-pulse" aria-label="Loading…" aria-busy="true">
      <div className="glass rounded-2xl p-6 space-y-3">
        <Skeleton className="h-7 w-48" />
        <Skeleton className="h-4 w-72" />
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="glass rounded-2xl p-5 space-y-2">
            <Skeleton className="h-3 w-20" />
            <Skeleton className="h-8 w-16" />
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {Array.from({ length: 3 }).map((_, i) => (
          <div key={i} className="glass rounded-2xl p-5 space-y-3">
            <Skeleton className="h-4 w-32" />
            <Skeleton className="h-36 w-full" />
            <Skeleton className="h-3 w-48" />
          </div>
        ))}
      </div>
    </div>
  );
}

/* ─── CodeBlock (for chat markdown) ─────────────────────── */
export function CodeBlock({ code, language }: { code: string; language?: string }) {
  function copy() {
    navigator.clipboard.writeText(code).catch(() => undefined);
  }
  return (
    <div className="relative group my-2 rounded-xl overflow-hidden border border-white/10">
      {language && (
        <div className="flex items-center justify-between bg-white/5 px-3 py-1.5 border-b border-white/10">
          <span className="text-xs text-white/40 font-mono">{language}</span>
          <button
            onClick={copy}
            aria-label="Copy code"
            className="text-xs text-white/30 hover:text-white/70 transition-colors flex items-center gap-1"
          >
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <rect width="14" height="14" x="8" y="8" rx="2" ry="2" /><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />
            </svg>
            Copy
          </button>
        </div>
      )}
      <pre className="overflow-x-auto bg-black/40 px-4 py-3 text-xs text-white/80 font-mono leading-relaxed m-0">
        <code>{code}</code>
      </pre>
    </div>
  );
}

/* ─── Toast helpers (consistent styling) ─────────────────── */
export const toastStyle = {
  style: {
    background: "rgba(20,20,37,0.95)",
    color: "#f0f0ff",
    border: "1px solid rgba(255,255,255,0.1)",
    borderRadius: "12px",
    backdropFilter: "blur(20px)",
    fontSize: "14px",
  },
};

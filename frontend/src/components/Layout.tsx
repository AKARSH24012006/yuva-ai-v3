/**
 * App shell: sidebar nav + top bar.
 * Every authenticated page is rendered inside this.
 */
import { useState, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  LayoutDashboard, MessageSquare, Map, FileText, User, LogOut,
  Sparkles, Bell, Search, ChevronRight, Menu, X, Zap, Trophy, Wand2,
} from "lucide-react";
import clsx from "clsx";
import { logout } from "@/hooks/useAuth";

const NAV = [
  { href: "/dashboard",  icon: LayoutDashboard, label: "Dashboard",     badge: null },
  { href: "/chat",       icon: MessageSquare,   label: "AI Chat",       badge: null },
  { href: "/ai-roadmap", icon: Wand2,           label: "AI Career Plan", badge: "New" },
  { href: "/roadmap",    icon: Map,             label: "Roadmap",       badge: null },
  { href: "/resume",     icon: FileText,        label: "Resume",        badge: null },
  { href: "/profile",    icon: User,            label: "Profile",       badge: null },
];

export function AppLayout({ children }: { children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = () => { logout(); navigate("/login"); };

  const SidebarInner = () => (
    <>
      {/* Logo */}
      <div className={clsx("flex items-center gap-2 px-4 py-5 border-b border-white/8", collapsed && "justify-center")}>
        <div className="w-8 h-8 rounded-xl bg-gradient-brand flex items-center justify-center flex-shrink-0">
          <Sparkles size={16} className="text-white" />
        </div>
        {!collapsed && (
          <motion.span initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="font-bold text-white tracking-tight">
            YUVA AI
          </motion.span>
        )}
      </div>

      {/* XP bar mini */}
      {!collapsed && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mx-3 mt-3 p-3 glass rounded-xl">
          <div className="flex items-center justify-between text-xs text-white/50 mb-1.5">
            <span className="flex items-center gap-1"><Zap size={11} />Level 4</span>
            <span>2,400 / 3,000 XP</span>
          </div>
          <div className="h-1.5 rounded-full bg-white/10 overflow-hidden">
            <div className="h-full rounded-full bg-gradient-to-r from-brand-500 to-pink-500" style={{ width: "80%" }} />
          </div>
        </motion.div>
      )}

      {/* Nav items */}
      <nav className="flex-1 px-2 mt-3 space-y-0.5 overflow-y-auto">
        {NAV.map(({ href, icon: Icon, label, badge }) => {
          const active = location.pathname === href || (href !== "/dashboard" && location.pathname.startsWith(href));
          return (
            <Link key={href} to={href} aria-current={active ? "page" : undefined}>
              <motion.div
                whileHover={{ x: 2 }}
                className={clsx(
                  "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all",
                  collapsed ? "justify-center" : "",
                  active
                    ? "bg-brand-500/20 text-brand-400 shadow-glow-sm"
                    : "text-white/50 hover:text-white hover:bg-white/5"
                )}
              >
                <Icon size={17} className="flex-shrink-0" aria-hidden />
                {!collapsed && (
                  <>
                    <span className="flex-1">{label}</span>
                    {badge && !active && (
                      <span className="px-1.5 py-0.5 text-[10px] font-semibold bg-brand-500/30 text-brand-400 rounded-full leading-none">
                        {badge}
                      </span>
                    )}
                    {active && <ChevronRight size={13} className="text-brand-400" aria-hidden />}
                  </>
                )}
              </motion.div>
            </Link>
          );
        })}
      </nav>

      {/* Bottom: logout */}
      <div className={clsx("p-3 border-t border-white/8", collapsed ? "flex justify-center" : "")}>
        <button
          onClick={handleLogout}
          className={clsx(
            "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-white/40 hover:text-red-400 hover:bg-red-400/10 transition-all w-full",
            collapsed && "justify-center"
          )}
        >
          <LogOut size={16} />
          {!collapsed && <span>Sign out</span>}
        </button>
      </div>
    </>
  );

  return (
    <div className="flex h-screen bg-surface overflow-hidden">
      {/* Desktop sidebar */}
      <motion.aside
        animate={{ width: collapsed ? 64 : 220 }}
        transition={{ duration: 0.25, ease: "easeInOut" }}
        className="hidden md:flex flex-col bg-surface-1 border-r border-white/8 flex-shrink-0 overflow-hidden relative"
      >
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="absolute top-4 -right-3 z-10 w-6 h-6 rounded-full glass border border-white/10 flex items-center justify-center text-white/40 hover:text-white transition-colors"
        >
          <motion.div animate={{ rotate: collapsed ? 0 : 180 }}>
            <ChevronRight size={12} />
          </motion.div>
        </button>
        <SidebarInner />
      </motion.aside>

      {/* Mobile sidebar */}
      <AnimatePresence>
        {mobileOpen && (
          <>
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="fixed inset-0 bg-black/60 z-40 md:hidden" onClick={() => setMobileOpen(false)} />
            <motion.aside initial={{ x: -280 }} animate={{ x: 0 }} exit={{ x: -280 }} transition={{ type: "spring", damping: 30 }} className="fixed left-0 top-0 bottom-0 w-64 bg-surface-1 border-r border-white/8 z-50 md:hidden flex flex-col">
              <button onClick={() => setMobileOpen(false)} className="absolute top-4 right-4 text-white/40 hover:text-white">
                <X size={18} />
              </button>
              <SidebarInner />
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Main area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top bar */}
        <header className="h-14 flex items-center gap-3 px-4 md:px-6 border-b border-white/8 flex-shrink-0">
          <button onClick={() => setMobileOpen(true)} className="md:hidden text-white/50 hover:text-white">
            <Menu size={20} />
          </button>
          {/* Search */}
          <div className="hidden md:flex items-center gap-2 flex-1 max-w-sm glass rounded-xl px-3 py-2">
            <Search size={14} className="text-white/30" />
            <input placeholder="Search anything…" className="bg-transparent text-sm text-white placeholder-white/30 flex-1 outline-none" />
            <kbd className="text-white/20 text-xs border border-white/10 rounded px-1">⌘K</kbd>
          </div>
          <div className="flex-1" />
          {/* Streak badge */}
          <div className="flex items-center gap-1.5 px-3 py-1.5 glass rounded-xl">
            <Trophy size={14} className="text-yellow-400" />
            <span className="text-sm font-semibold text-white">7</span>
            <span className="text-xs text-white/40 hidden sm:block">day streak</span>
          </div>
          {/* Bell */}
          <button className="relative p-2 glass rounded-xl hover:bg-white/10 transition-colors">
            <Bell size={16} className="text-white/60" />
            <span className="absolute top-1.5 right-1.5 w-1.5 h-1.5 rounded-full bg-brand-500" />
          </button>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto">
          <AnimatePresence mode="wait">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.18 }}
              className="h-full"
            >
              {children}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
}

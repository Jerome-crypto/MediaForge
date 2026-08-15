import { ReactNode, useState } from "react";
import {
  Home, FolderOpen, Plus, LayoutTemplate, User as UserIcon,
  Mic, Bell, LogOut, Settings, Cpu, Video, Share2,
  MoreHorizontal, X, ChevronRight
} from "lucide-react";
import { NavigateFn } from "../App";
import type { User } from "../../lib/types";

interface LayoutProps {
  children: ReactNode;
  navigate: NavigateFn;
  activeTab: string;
  user?: User | null;
  onLogout?: () => void;
}

const sidebarItems = [
  { id: "dashboard",   label: "Dashboard",    icon: Home },
  { id: "library",     label: "Projects",     icon: FolderOpen },
  { id: "social-hub",  label: "Social Hub",   icon: Share2 },
  { id: "video-studio",label: "Video Studio", icon: Video },
  { id: "templates",   label: "Templates",    icon: LayoutTemplate },
  { id: "voices",      label: "Voice Studio", icon: Mic },
  { id: "ai-settings", label: "AI Settings",  icon: Cpu },
  { id: "notifications","label": "Notifications", icon: Bell },
  { id: "profile",     label: "Profile",      icon: UserIcon },
];

// Primary 5 tabs visible in mobile bottom nav
const mobileMainItems = [
  { id: "dashboard",    label: "Home",     icon: Home },
  { id: "library",      label: "Projects", icon: FolderOpen },
  { id: "create",       label: "Create",   icon: Plus, emphasis: true },
  { id: "social-hub",   label: "Social",   icon: Share2 },
  { id: "video-studio", label: "Video",    icon: Video },
];

// Items that appear in the mobile "More" drawer
const moreDrawerItems = [
  { id: "templates",    label: "Templates",      icon: LayoutTemplate },
  { id: "voices",       label: "Voice Studio",   icon: Mic },
  { id: "ai-settings",  label: "AI Settings",    icon: Cpu },
  { id: "notifications","label": "Notifications", icon: Bell },
  { id: "profile",      label: "Profile",        icon: UserIcon },
];

export function Layout({ children, navigate, activeTab, user, onLogout }: LayoutProps) {
  const [showMore, setShowMore] = useState(false);
  const displayName = user?.name || "Guest User";
  const initials = displayName.split(" ").map(w => w[0]).join("").slice(0, 2).toUpperCase();

  const handleNav = (id: string) => {
    setShowMore(false);
    navigate(id as any);
  };

  return (
    <div className="size-full flex bg-background" style={{ fontFamily: "'Inter', sans-serif" }}>

      {/* ── Desktop Sidebar ─────────────────────────────────── */}
      <aside className="hidden md:flex flex-col w-64 border-r border-border bg-card shrink-0 h-full">
        {/* Logo */}
        <div className="p-6 border-b border-border shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ background: "#15803D" }}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                <path d="M4 4h6v6H4V4zm10 0h6v6h-6V4zM4 14h6v6H4v-6zm10 4h2v-4h-2v4zm4-4v2h-2v2h4v-4h-2z" fill="white"/>
              </svg>
            </div>
            <div className="min-w-0">
              <div className="font-bold text-foreground truncate" style={{ fontWeight: 700, fontSize: "15px" }}>MediaForge</div>
              <div className="truncate" style={{ fontSize: "11px", color: "#64748B" }}>Upload Once. Create Everywhere.</div>
            </div>
          </div>
        </div>

        {/* New Project CTA */}
        <button
          onClick={() => navigate("create")}
          className="mx-4 mt-4 rounded-xl py-3 flex items-center justify-center gap-2 text-white transition-all hover:opacity-90 shrink-0"
          style={{ background: "#15803D", fontWeight: 600, fontSize: "14px" }}
        >
          <Plus size={16} />
          <span className="truncate">New Project</span>
        </button>

        {/* Nav Items */}
        <nav className="flex-1 p-3 mt-2 overflow-y-auto">
          {sidebarItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => navigate(item.id as any)}
                className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg mb-0.5 transition-all text-left"
                style={{
                  background: isActive ? "#F0FDF4" : "transparent",
                  color: isActive ? "#15803D" : "#334155",
                  fontWeight: isActive ? 600 : 400,
                  fontSize: "14px",
                }}
              >
                <Icon size={18} style={{ color: isActive ? "#15803D" : "#64748B", flexShrink: 0 }} />
                {/* Key fix: truncate long labels */}
                <span className="truncate overflow-hidden whitespace-nowrap">{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* User Footer */}
        <div className="p-4 border-t border-border shrink-0">
          <div className="flex items-center gap-3 px-3 py-2">
            <div className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-semibold shrink-0" style={{ background: "#15803D" }}>
              {initials}
            </div>
            <div className="flex-1 min-w-0">
              <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }} className="truncate">{displayName}</div>
              <div style={{ fontSize: "11px", color: "#64748B" }} className="truncate">{user?.email || "MediaForge Account"}</div>
            </div>
            {onLogout && (
              <button onClick={onLogout} className="p-1 rounded hover:bg-muted transition-colors text-slate-400 hover:text-slate-600 shrink-0" title="Sign Out">
                <LogOut size={14} />
              </button>
            )}
          </div>
        </div>
      </aside>

      {/* ── Main Content ────────────────────────────────────── */}
      <main className="flex-1 flex flex-col min-h-0 overflow-hidden">
        <div className="flex-1 overflow-y-auto pb-20 md:pb-0">
          {children}
        </div>
      </main>

      {/* ── Mobile Bottom Nav ────────────────────────────────── */}
      <nav
        className="md:hidden fixed bottom-0 left-0 right-0 bg-card border-t border-border z-50 flex items-center px-1"
        style={{ height: "64px" }}
      >
        {mobileMainItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;

          if (item.emphasis) {
            return (
              <button
                key={item.id}
                onClick={() => handleNav("create")}
                className="flex-1 flex items-center justify-center"
              >
                <div className="w-12 h-12 rounded-2xl flex items-center justify-center shadow-lg" style={{ background: "#15803D" }}>
                  <Plus size={22} color="white" strokeWidth={2.5} />
                </div>
              </button>
            );
          }

          return (
            <button
              key={item.id}
              onClick={() => handleNav(item.id)}
              className="flex-1 flex flex-col items-center justify-center gap-0.5 py-2 min-w-0"
            >
              <Icon size={20} style={{ color: isActive ? "#15803D" : "#94A3B8", strokeWidth: isActive ? 2.5 : 1.75, flexShrink: 0 }} />
              {/* Clip label so it never overflows its cell */}
              <span
                className="truncate w-full text-center px-0.5"
                style={{ fontSize: "10px", color: isActive ? "#15803D" : "#94A3B8", fontWeight: isActive ? 600 : 400 }}
              >
                {item.label}
              </span>
            </button>
          );
        })}

        {/* "More" button */}
        <button
          onClick={() => setShowMore(true)}
          className="flex-1 flex flex-col items-center justify-center gap-0.5 py-2 min-w-0"
        >
          <MoreHorizontal
            size={20}
            style={{
              color: ["templates", "voices", "ai-settings", "notifications", "profile"].includes(activeTab)
                ? "#15803D" : "#94A3B8",
              flexShrink: 0,
            }}
          />
          <span
            className="truncate w-full text-center"
            style={{
              fontSize: "10px",
              color: ["templates", "voices", "ai-settings", "notifications", "profile"].includes(activeTab)
                ? "#15803D" : "#94A3B8",
              fontWeight: 400,
            }}
          >
            More
          </span>
        </button>
      </nav>

      {/* ── Mobile "More" Slide-up Drawer ───────────────────── */}
      {showMore && (
        <>
          {/* Backdrop */}
          <div
            className="md:hidden fixed inset-0 bg-slate-900/40 z-[60]"
            onClick={() => setShowMore(false)}
          />
          {/* Drawer */}
          <div
            className="md:hidden fixed bottom-0 left-0 right-0 z-[70] rounded-t-3xl bg-white shadow-2xl"
            style={{ paddingBottom: "env(safe-area-inset-bottom, 0px)" }}
          >
            {/* Handle bar */}
            <div className="flex justify-center pt-3 pb-1">
              <div className="w-10 h-1 rounded-full bg-slate-200" />
            </div>

            {/* Header */}
            <div className="flex items-center justify-between px-5 py-3 border-b border-slate-100">
              <span style={{ fontWeight: 700, fontSize: "15px", color: "#0F172A" }}>More</span>
              <button
                onClick={() => setShowMore(false)}
                className="w-7 h-7 rounded-full bg-slate-100 flex items-center justify-center"
              >
                <X size={14} style={{ color: "#64748B" }} />
              </button>
            </div>

            {/* Drawer Items */}
            <div className="p-3 space-y-1">
              {moreDrawerItems.map((item) => {
                const Icon = item.icon;
                const isActive = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => handleNav(item.id)}
                    className="w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all text-left"
                    style={{
                      background: isActive ? "#F0FDF4" : "transparent",
                    }}
                  >
                    <div
                      className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0"
                      style={{ background: isActive ? "#DCFCE7" : "#F1F5F9" }}
                    >
                      <Icon size={18} style={{ color: isActive ? "#15803D" : "#475569" }} />
                    </div>
                    {/* Clipped label */}
                    <span
                      className="flex-1 truncate overflow-hidden whitespace-nowrap"
                      style={{ fontSize: "14px", fontWeight: isActive ? 600 : 500, color: isActive ? "#15803D" : "#0F172A" }}
                    >
                      {item.label}
                    </span>
                    <ChevronRight size={16} style={{ color: "#CBD5E1", flexShrink: 0 }} />
                  </button>
                );
              })}
            </div>

            {/* User info + Logout at bottom of drawer */}
            <div className="mx-3 mb-3 p-4 rounded-2xl flex items-center gap-3" style={{ background: "#F8FAFC", border: "1.5px solid #E2E8F0" }}>
              <div className="w-10 h-10 rounded-full flex items-center justify-center text-white text-sm font-semibold shrink-0" style={{ background: "#15803D" }}>
                {initials}
              </div>
              <div className="flex-1 min-w-0">
                <div style={{ fontSize: "13px", fontWeight: 600, color: "#0F172A" }} className="truncate">{displayName}</div>
                <div style={{ fontSize: "11px", color: "#64748B" }} className="truncate">{user?.email || "MediaForge Account"}</div>
              </div>
              {onLogout && (
                <button
                  onClick={onLogout}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition-all shrink-0"
                  style={{ background: "#FEF2F2", color: "#DC2626", fontSize: "12px", fontWeight: 600 }}
                >
                  <LogOut size={13} />
                  Sign Out
                </button>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

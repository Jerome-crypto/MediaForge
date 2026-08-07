import { ReactNode } from "react";
import {
  Home, FolderOpen, Plus, LayoutTemplate, User as UserIcon,
  Mic, Bell, LogOut, Settings, Cpu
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

const bottomItems = [
  { id: "dashboard", label: "Home", icon: Home },
  { id: "library", label: "Projects", icon: FolderOpen },
  { id: "create", label: "Create", icon: Plus, emphasis: true },
  { id: "templates", label: "Templates", icon: LayoutTemplate },
  { id: "profile", label: "Profile", icon: UserIcon },
];

const sidebarItems = [
  { id: "dashboard", label: "Dashboard", icon: Home },
  { id: "library", label: "Projects", icon: FolderOpen },
  { id: "templates", label: "Templates", icon: LayoutTemplate },
  { id: "voices", label: "Voice Studio", icon: Mic },
  { id: "ai-settings", label: "AI Settings", icon: Cpu },
  { id: "notifications", label: "Notifications", icon: Bell },
  { id: "profile", label: "Profile", icon: UserIcon },
];

export function Layout({ children, navigate, activeTab, user, onLogout }: LayoutProps) {
  const displayName = user?.name || "Guest User";
  const initials = displayName.split(" ").map(w => w[0]).join("").slice(0, 2).toUpperCase();

  return (
    <div className="size-full flex bg-background" style={{ fontFamily: "'Inter', sans-serif" }}>
      {/* Desktop Sidebar */}
      <aside className="hidden md:flex flex-col w-64 border-r border-border bg-card shrink-0 h-full">
        <div className="p-6 border-b border-border">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: "#15803D" }}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                <path d="M4 4h6v6H4V4zm10 0h6v6h-6V4zM4 14h6v6H4v-6zm10 4h2v-4h-2v4zm4-4v2h-2v2h4v-4h-2z" fill="white"/>
              </svg>
            </div>
            <div>
              <div className="font-700 text-foreground" style={{ fontWeight: 700, fontSize: "15px" }}>MediaForge</div>
              <div style={{ fontSize: "11px", color: "#64748B" }}>Upload Once. Create Everywhere.</div>
            </div>
          </div>
        </div>

        <button
          onClick={() => navigate("create")}
          className="mx-4 mt-4 rounded-xl py-3 flex items-center justify-center gap-2 text-white transition-all hover:opacity-90"
          style={{ background: "#15803D", fontWeight: 600, fontSize: "14px" }}
        >
          <Plus size={16} />
          New Project
        </button>

        <nav className="flex-1 p-3 mt-2">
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
                  fontSize: "14px"
                }}
              >
                <Icon size={18} style={{ color: isActive ? "#15803D" : "#64748B" }} />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-border">
          <div className="flex items-center gap-3 px-3 py-2">
            <div className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-semibold shrink-0" style={{ background: "#15803D" }}>
              {initials}
            </div>
            <div className="flex-1 min-w-0">
              <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }} className="truncate">{displayName}</div>
              <div style={{ fontSize: "11px", color: "#64748B" }} className="truncate">{user?.email || "MediaForge Account"}</div>
            </div>
            {onLogout && (
              <button onClick={onLogout} className="p-1 rounded hover:bg-muted transition-colors text-slate-400 hover:text-slate-600" title="Sign Out">
                <LogOut size={14} />
              </button>
            )}
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col min-h-0 overflow-hidden">
        <div className="flex-1 overflow-y-auto pb-20 md:pb-0">
          {children}
        </div>
      </main>

      {/* Mobile Bottom Nav */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-card border-t border-border z-50 flex items-center px-2" style={{ height: "64px" }}>
        {bottomItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          if (item.emphasis) {
            return (
              <button
                key={item.id}
                onClick={() => navigate("create")}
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
              onClick={() => navigate(item.id as any)}
              className="flex-1 flex flex-col items-center justify-center gap-0.5 py-2"
            >
              <Icon
                size={20}
                style={{ color: isActive ? "#15803D" : "#94A3B8", strokeWidth: isActive ? 2.5 : 1.75 }}
              />
              <span style={{ fontSize: "10px", color: isActive ? "#15803D" : "#94A3B8", fontWeight: isActive ? 600 : 400 }}>
                {item.label}
              </span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}

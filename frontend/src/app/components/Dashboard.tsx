import { useEffect, useState } from "react";
import { NavigateFn } from "../App";
import {
  Mic, Video, FileVideo, Share2, Star, Film,
  CheckCircle2, Bell, ChevronRight, Loader2
} from "lucide-react";
import { api, formatBytes, formatProjectDate, projectStatusLabel } from "../../lib/api";
import type { Project, User } from "../../lib/types";

interface Props { navigate: NavigateFn; user: User | null; }

const quickActions = [
  { id: "podcast", title: "Create Podcast", desc: "Turn recordings into episodes", icon: Mic, color: "#15803D", bg: "#F0FDF4" },
  { id: "story", title: "Story Video", desc: "Compelling visual narratives", icon: Film, color: "#10B981", bg: "#ECFDF5" },
  { id: "documentary", title: "Documentary", desc: "In-depth feature content", icon: FileVideo, color: "#D97706", bg: "#FFFBEB" },
  { id: "social", title: "Social Content", desc: "Multi-platform posts & clips", icon: Share2, color: "#334155", bg: "#F8FAFC" },
  { id: "highlights", title: "Event Highlights", desc: "Capture key moments", icon: Star, color: "#8B5CF6", bg: "#F5F3FF" },
  { id: "marketing", title: "Marketing Video", desc: "Drive awareness & action", icon: Video, color: "#EF4444", bg: "#FEF2F2" },
];

const statusColors: Record<string, { bg: string; text: string; label: string }> = {
  completed: { bg: "#F0FDF4", text: "#15803D", label: "Completed" },
  in_progress: { bg: "#FFFBEB", text: "#D97706", label: "In Progress" },
  draft: { bg: "#F8FAFC", text: "#64748B", label: "Draft" },
  active: { bg: "#F0FDF4", text: "#15803D", label: "Active" },
  archived: { bg: "#F8FAFC", text: "#64748B", label: "Archived" },
};

function projectThumb(_project: Project): string {
  return "📁";
}

export function Dashboard({ navigate, user }: Props) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [totalStorage, setTotalStorage] = useState(0);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [projRes, statsRes] = await Promise.all([
          api.listProjects(8).catch(() => ({ items: [], total: 0 })),
          api.getUserStorageStats().catch(() => ({ used_bytes: 0, used_gb: 0, total_gb: 10, file_count: 0 })),
        ]);
        if (!cancelled) {
          setProjects(projRes.items);
          setTotalStorage(statsRes.used_bytes);
        }
      } catch {
        if (!cancelled) setProjects([]);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, []);

  const firstName = user?.name?.split(" ")[0] || "there";
  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good Morning" : hour < 18 ? "Good Afternoon" : "Good Evening";

  return (
    <div className="px-4 py-6 max-w-2xl mx-auto" style={{ fontFamily: "'Inter', sans-serif" }}>
      {/* Header */}
      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 style={{ fontWeight: 700, fontSize: "22px", color: "#0F172A", lineHeight: 1.2 }}>
            {greeting}, {firstName} 👋
          </h1>
          <p style={{ color: "#64748B", fontSize: "14px", marginTop: "4px" }}>
            What would you like to create today?
          </p>
        </div>
        <button
          onClick={() => navigate("notifications")}
          className="relative w-10 h-10 rounded-xl flex items-center justify-center"
          style={{ background: "white", border: "1.5px solid #E2E8F0" }}
        >
          <Bell size={18} style={{ color: "#64748B" }} />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full" style={{ background: "#EF4444" }} />
        </button>
      </div>

      {/* Stats Strip */}
      <div className="flex gap-3 mb-6">
        {[
          { value: String(projects.length || "0"), label: "Projects", color: "#15803D" },
          { value: String(projects.filter(p => p.status === "active").length), label: "Active", color: "#10B981" },
          { value: formatBytes(totalStorage), label: "Storage", color: "#D97706" },
        ].map(stat => (
          <div key={stat.label} className="flex-1 rounded-2xl p-3 text-center" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
            <div style={{ fontWeight: 700, fontSize: "18px", color: stat.color }}>{stat.value}</div>
            <div style={{ fontSize: "11px", color: "#64748B", marginTop: "2px" }}>{stat.label}</div>
          </div>
        ))}
      </div>

      {/* Quick Actions */}
      <div className="mb-6">
        <div className="flex items-center justify-between mb-3">
          <h2 style={{ fontWeight: 600, fontSize: "15px", color: "#0F172A" }}>Quick Actions</h2>
        </div>
        <div className="grid grid-cols-2 gap-3">
          {quickActions.map((action) => {
            const Icon = action.icon;
            return (
              <button
                key={action.id}
                onClick={() => navigate("create", {
                  template: {
                    category: action.id,
                    suggested_content_type: action.id,
                    title: action.title,
                    description: action.desc,
                  },
                })}
                className="flex flex-col items-start p-4 rounded-2xl text-left transition-all hover:shadow-md active:scale-98"
                style={{ background: "white", border: "1.5px solid #E2E8F0" }}
              >
                <div className="w-10 h-10 rounded-xl flex items-center justify-center mb-3" style={{ background: action.bg }}>
                  <Icon size={20} style={{ color: action.color }} />
                </div>
                <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>{action.title}</div>
                <div style={{ fontSize: "11px", color: "#64748B", marginTop: "2px", lineHeight: 1.4 }}>{action.desc}</div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Continue Working */}
      {!loading && projects.filter(p => p.status === "active").length > 0 && (
        <div className="mb-6">
          <h2 style={{ fontWeight: 600, fontSize: "15px", color: "#0F172A", marginBottom: "12px" }}>Continue Working</h2>
          <div className="flex flex-col gap-2">
            {projects.filter(p => p.status === "active").slice(0, 3).map(project => {
              const s = statusColors[project.status] || statusColors.active;
              return (
                <button
                  key={project.id}
                  onClick={() => navigate("workspace", { projectId: project.id, projectName: project.title, project })}
                  className="flex items-center gap-3 p-3 rounded-2xl text-left transition-all hover:shadow-sm"
                  style={{ background: "white", border: "1.5px solid #E2E8F0" }}
                >
                  <div className="w-10 h-10 rounded-xl flex items-center justify-center text-xl shrink-0" style={{ background: "#F8FAFC" }}>
                    {projectThumb(project)}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div style={{ fontWeight: 500, fontSize: "13px", color: "#0F172A" }} className="truncate">{project.title}</div>
                    <div style={{ fontSize: "11px", color: "#64748B", marginTop: "2px" }}>{formatProjectDate(project.updated_at)}</div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded-full" style={{ background: s.bg, color: s.text, fontSize: "10px", fontWeight: 600 }}>
                      {s.label}
                    </span>
                    <ChevronRight size={14} style={{ color: "#94A3B8" }} />
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* Recent Projects */}
      <div className="mb-6">
        <div className="flex items-center justify-between mb-3">
          <h2 style={{ fontWeight: 600, fontSize: "15px", color: "#0F172A" }}>Recent Projects</h2>
          <button
            onClick={() => navigate("library")}
            style={{ fontSize: "13px", color: "#15803D", fontWeight: 600 }}
          >
            View all
          </button>
        </div>
        {loading ? (
          <div className="flex justify-center py-8"><Loader2 className="animate-spin" style={{ color: "#15803D" }} /></div>
        ) : projects.length === 0 ? (
          <div className="p-6 rounded-2xl text-center" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
            <p style={{ fontSize: "14px", color: "#64748B", marginBottom: "12px" }}>No projects yet. Create your first one!</p>
            <button onClick={() => navigate("create")} style={{ color: "#15803D", fontWeight: 600, fontSize: "14px" }}>+ New Project</button>
          </div>
        ) : (
        <div className="flex flex-col gap-2">
          {projects.map(project => {
            const s = statusColors[project.status] || statusColors.active;
            return (
              <button
                key={project.id}
                onClick={() => navigate("workspace", { projectId: project.id, projectName: project.title, project })}
                className="flex items-center gap-3 p-3 rounded-2xl text-left transition-all hover:shadow-sm"
                style={{ background: "white", border: "1.5px solid #E2E8F0" }}
              >
                <div className="w-10 h-10 rounded-xl flex items-center justify-center text-xl shrink-0" style={{ background: "#F8FAFC" }}>
                  {projectThumb(project)}
                </div>
                <div className="flex-1 min-w-0">
                  <div style={{ fontWeight: 500, fontSize: "13px", color: "#0F172A" }} className="truncate">{project.title}</div>
                  <div className="flex items-center gap-2 mt-1">
                    <span style={{ fontSize: "11px", color: "#64748B" }}>{projectStatusLabel(project.status)}</span>
                    <span style={{ color: "#E2E8F0" }}>·</span>
                    <span style={{ fontSize: "11px", color: "#64748B" }}>{formatProjectDate(project.created_at)}</span>
                  </div>
                </div>
                <span className="px-2 py-0.5 rounded-full shrink-0" style={{ background: s.bg, color: s.text, fontSize: "10px", fontWeight: 600 }}>
                  {s.label}
                </span>
              </button>
            );
          })}
        </div>
        )}
      </div>

      {/* Activity Feed */}
      <div>
        <h2 style={{ fontWeight: 600, fontSize: "15px", color: "#0F172A", marginBottom: "12px" }}>Recent Activity</h2>
        <div className="flex flex-col gap-2">
          {projects.slice(0, 3).map((project) => (
              <div key={project.id} className="flex items-center gap-3 p-3 rounded-2xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                <div className="w-8 h-8 rounded-xl flex items-center justify-center shrink-0" style={{ background: "#22C55E18" }}>
                  <CheckCircle2 size={16} style={{ color: "#22C55E" }} />
                </div>
                <div className="flex-1 min-w-0">
                  <div style={{ fontSize: "13px", color: "#0F172A", lineHeight: 1.4 }} className="truncate">Project &quot;{project.title}&quot; updated</div>
                  <div style={{ fontSize: "11px", color: "#94A3B8", marginTop: "2px" }}>{formatProjectDate(project.updated_at)}</div>
                </div>
              </div>
            ))}
          {projects.length === 0 && !loading && (
            <p style={{ fontSize: "13px", color: "#94A3B8", textAlign: "center", padding: "12px" }}>Activity will appear here once you create projects.</p>
          )}
        </div>
      </div>
    </div>
  );
}

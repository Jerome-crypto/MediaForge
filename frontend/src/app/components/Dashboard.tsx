import { NavigateFn } from "../App";
import {
  Mic, Video, FileVideo, Share2, Star, Film,
  Clock, CheckCircle2, Bell, ChevronRight, Play, TrendingUp
} from "lucide-react";

interface Props { navigate: NavigateFn; }

const quickActions = [
  { id: "podcast", title: "Create Podcast", desc: "Turn recordings into episodes", icon: Mic, color: "#15803D", bg: "#F0FDF4" },
  { id: "story", title: "Story Video", desc: "Compelling visual narratives", icon: Film, color: "#10B981", bg: "#ECFDF5" },
  { id: "documentary", title: "Documentary", desc: "In-depth feature content", icon: FileVideo, color: "#D97706", bg: "#FFFBEB" },
  { id: "social", title: "Social Content", desc: "Multi-platform posts & clips", icon: Share2, color: "#334155", bg: "#F8FAFC" },
  { id: "highlights", title: "Event Highlights", desc: "Capture key moments", icon: Star, color: "#8B5CF6", bg: "#F5F3FF" },
  { id: "marketing", title: "Marketing Video", desc: "Drive awareness & action", icon: Video, color: "#EF4444", bg: "#FEF2F2" },
];

const recentProjects = [
  { id: 1, name: "Hope Foundation Annual Report 2024", status: "completed", date: "Jun 12, 2025", type: "Documentary", thumb: "🎬" },
  { id: 2, name: "Community Voices Podcast — Ep. 14", status: "completed", date: "Jun 10, 2025", type: "Podcast", thumb: "🎙️" },
  { id: 3, name: "Refugee Youth Stories", status: "in_progress", date: "Jun 9, 2025", type: "Story Video", thumb: "📽️" },
  { id: 4, name: "World Refugee Day Highlights", status: "draft", date: "Jun 7, 2025", type: "Event Highlights", thumb: "✨" },
];

const activity = [
  { label: "Hope Foundation Report exported as MP4", time: "2 hours ago", icon: CheckCircle2, color: "#22C55E" },
  { label: "Community Voices Ep.14 podcast generated", time: "Yesterday", icon: CheckCircle2, color: "#22C55E" },
  { label: "3 social posts created for June campaign", time: "2 days ago", icon: TrendingUp, color: "#D97706" },
];

const statusColors: Record<string, { bg: string; text: string; label: string }> = {
  completed: { bg: "#F0FDF4", text: "#15803D", label: "Completed" },
  in_progress: { bg: "#FFFBEB", text: "#D97706", label: "In Progress" },
  draft: { bg: "#F8FAFC", text: "#64748B", label: "Draft" },
};

export function Dashboard({ navigate }: Props) {
  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good Morning" : hour < 18 ? "Good Afternoon" : "Good Evening";

  return (
    <div className="px-4 py-6 max-w-2xl mx-auto" style={{ fontFamily: "'Inter', sans-serif" }}>
      {/* Header */}
      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 style={{ fontWeight: 700, fontSize: "22px", color: "#0F172A", lineHeight: 1.2 }}>
            {greeting}, Jerome 👋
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
          { value: "12", label: "Projects", color: "#15803D" },
          { value: "8", label: "Completed", color: "#10B981" },
          { value: "4.2 GB", label: "Storage", color: "#D97706" },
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
                onClick={() => navigate("create")}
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
      {recentProjects.filter(p => p.status === "in_progress" || p.status === "draft").length > 0 && (
        <div className="mb-6">
          <h2 style={{ fontWeight: 600, fontSize: "15px", color: "#0F172A", marginBottom: "12px" }}>Continue Working</h2>
          <div className="flex flex-col gap-2">
            {recentProjects.filter(p => p.status !== "completed").map(project => {
              const s = statusColors[project.status];
              return (
                <button
                  key={project.id}
                  onClick={() => navigate("workspace", { project })}
                  className="flex items-center gap-3 p-3 rounded-2xl text-left transition-all hover:shadow-sm"
                  style={{ background: "white", border: "1.5px solid #E2E8F0" }}
                >
                  <div className="w-10 h-10 rounded-xl flex items-center justify-center text-xl shrink-0" style={{ background: "#F8FAFC" }}>
                    {project.thumb}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div style={{ fontWeight: 500, fontSize: "13px", color: "#0F172A" }} className="truncate">{project.name}</div>
                    <div style={{ fontSize: "11px", color: "#64748B", marginTop: "2px" }}>{project.type} · {project.date}</div>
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
        <div className="flex flex-col gap-2">
          {recentProjects.map(project => {
            const s = statusColors[project.status];
            return (
              <button
                key={project.id}
                onClick={() => navigate("workspace", { project })}
                className="flex items-center gap-3 p-3 rounded-2xl text-left transition-all hover:shadow-sm"
                style={{ background: "white", border: "1.5px solid #E2E8F0" }}
              >
                <div className="w-10 h-10 rounded-xl flex items-center justify-center text-xl shrink-0" style={{ background: "#F8FAFC" }}>
                  {project.thumb}
                </div>
                <div className="flex-1 min-w-0">
                  <div style={{ fontWeight: 500, fontSize: "13px", color: "#0F172A" }} className="truncate">{project.name}</div>
                  <div className="flex items-center gap-2 mt-1">
                    <span style={{ fontSize: "11px", color: "#64748B" }}>{project.type}</span>
                    <span style={{ color: "#E2E8F0" }}>·</span>
                    <span style={{ fontSize: "11px", color: "#64748B" }}>{project.date}</span>
                  </div>
                </div>
                <span className="px-2 py-0.5 rounded-full shrink-0" style={{ background: s.bg, color: s.text, fontSize: "10px", fontWeight: 600 }}>
                  {s.label}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Activity Feed */}
      <div>
        <h2 style={{ fontWeight: 600, fontSize: "15px", color: "#0F172A", marginBottom: "12px" }}>Recent Activity</h2>
        <div className="flex flex-col gap-2">
          {activity.map((item, i) => {
            const Icon = item.icon;
            return (
              <div key={i} className="flex items-center gap-3 p-3 rounded-2xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                <div className="w-8 h-8 rounded-xl flex items-center justify-center shrink-0" style={{ background: item.color + "18" }}>
                  <Icon size={16} style={{ color: item.color }} />
                </div>
                <div className="flex-1 min-w-0">
                  <div style={{ fontSize: "13px", color: "#0F172A", lineHeight: 1.4 }} className="truncate">{item.label}</div>
                  <div style={{ fontSize: "11px", color: "#94A3B8", marginTop: "2px" }}>{item.time}</div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

import { useEffect, useState } from "react";
import { NavigateFn } from "../App";
import { CheckCircle2, RefreshCw, Bell, Folder, Cpu, Share2, Trash2 } from "lucide-react";
import { api, formatProjectDate } from "../../lib/api";

interface Props { navigate: NavigateFn; }

interface Notification {
  id: string;
  type: string;
  icon: any;
  color: string;
  bg: string;
  title: string;
  body: string;
  time: string;
  read: boolean;
  action?: () => void;
}

export function NotificationsScreen({ navigate }: Props) {
  const [items, setItems] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadNotifications = async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    try {
      const res = await api.listNotifications();
      const dynamicNotes: Notification[] = (res.items || []).map((n: any) => ({
        id: n.id,
        type: n.type || "info",
        icon: n.type === "project" ? Folder : n.type === "social" ? Share2 : n.type === "ai" ? Cpu : Bell,
        color: n.type === "project" ? "#22C55E" : n.type === "social" ? "#D97706" : n.type === "ai" ? "#8B5CF6" : "#0EA5E9",
        bg: n.type === "project" ? "#F0FDF4" : n.type === "social" ? "#FFFBEB" : n.type === "ai" ? "#F5F3FF" : "#EFF6FF",
        title: n.title,
        body: n.body,
        time: n.timestamp ? formatProjectDate(n.timestamp) : "Recent",
        read: n.read ?? false,
      }));

      // Always prepend system notifications
      const systemNotes: Notification[] = [
        {
          id: "sys-ai",
          type: "ai",
          icon: Cpu,
          color: "#8B5CF6",
          bg: "#F5F3FF",
          title: "AI Engine Active",
          body: "Your configured AI provider is connected and ready to generate content.",
          time: "Just now",
          read: false,
        },
        {
          id: "sys-social",
          type: "social",
          icon: Share2,
          color: "#D97706",
          bg: "#FFFBEB",
          title: "Social Publishing Available",
          body: "Connect your social handles to publish content directly from MediaForge.",
          time: "Today",
          read: false,
        },
      ];

      setItems([...systemNotes, ...dynamicNotes]);
    } catch {
      setItems([
        {
          id: "fallback",
          type: "info",
          icon: Bell,
          color: "#64748B",
          bg: "#F1F5F9",
          title: "Welcome to MediaForge",
          body: "Create your first project to get started.",
          time: "Now",
          read: false,
        },
      ]);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadNotifications();
  }, []);

  const unreadCount = items.filter(n => !n.read).length;

  const markAllRead = () => setItems(prev => prev.map(item => ({ ...item, read: true })));
  const markRead = (id: string) => setItems(prev => prev.map(item => item.id === id ? { ...item, read: true } : item));
  const deleteNotification = (id: string) => setItems(prev => prev.filter(item => item.id !== id));

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Header */}
      <div className="bg-white border-b border-border px-4 pt-5 pb-4 sticky top-0 z-10">
        <div className="flex items-center justify-between">
          <div>
            <h1 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A" }}>Notifications</h1>
            {unreadCount > 0 && (
              <p style={{ fontSize: "13px", color: "#64748B", marginTop: "2px" }}>
                {unreadCount} unread
              </p>
            )}
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => loadNotifications(true)}
              className="p-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-500"
              title="Refresh"
            >
              <RefreshCw size={15} className={refreshing ? "animate-spin" : ""} />
            </button>
            {unreadCount > 0 && (
              <button
                onClick={markAllRead}
                style={{ fontSize: "13px", color: "#15803D", fontWeight: 600 }}
                className="hover:underline"
              >
                Mark all read
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-5">
        {loading ? (
          <div className="flex flex-col items-center justify-center py-20 gap-3">
            <RefreshCw size={22} className="animate-spin" style={{ color: "#15803D" }} />
            <span style={{ fontSize: "13px", color: "#64748B" }}>Loading notifications…</span>
          </div>
        ) : items.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-20">
            <Bell size={36} style={{ color: "#CBD5E1", marginBottom: "12px" }} />
            <div style={{ fontSize: "15px", fontWeight: 600, color: "#334155" }}>All caught up</div>
            <div style={{ fontSize: "13px", color: "#94A3B8", marginTop: "6px" }}>No new notifications</div>
          </div>
        ) : (
          <div className="flex flex-col gap-2.5">
            {items.map(n => {
              const Icon = n.icon;
              return (
                <div
                  key={n.id}
                  className="flex items-start gap-3 p-4 rounded-2xl transition-all cursor-pointer hover:shadow-sm"
                  style={{
                    background: n.read ? "white" : "#FAFFFE",
                    border: n.read ? "1.5px solid #E2E8F0" : "1.5px solid #BBF7D0",
                  }}
                  onClick={() => {
                    markRead(n.id);
                    if (n.id.startsWith("proj-")) {
                      navigate("workspace", { projectId: n.id.replace("proj-", "") });
                    } else if (n.type === "social") {
                      navigate("social-hub");
                    } else if (n.type === "ai") {
                      navigate("ai-settings");
                    }
                  }}
                >
                  <div className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0 mt-0.5"
                    style={{ background: n.bg }}>
                    <Icon size={17} style={{ color: n.color }} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <span style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>{n.title}</span>
                      <div className="flex items-center gap-1.5 shrink-0">
                        {!n.read && <span className="w-2 h-2 rounded-full mt-1" style={{ background: "#15803D" }} />}
                        <button
                          onClick={e => { e.stopPropagation(); deleteNotification(n.id); }}
                          className="p-1 rounded-lg hover:bg-slate-100 text-slate-300 hover:text-slate-500 transition-all"
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                    </div>
                    <p style={{ fontSize: "12px", color: "#64748B", marginTop: "3px", lineHeight: 1.5 }}>{n.body}</p>
                    <span style={{ fontSize: "11px", color: "#94A3B8", marginTop: "6px", display: "block" }}>{n.time}</span>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

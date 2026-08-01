import { useEffect, useState } from "react";
import { NavigateFn } from "../App";
import { CheckCircle2, Download, RefreshCw, Info, Bell } from "lucide-react";
import { api, formatProjectDate } from "../../lib/api";

interface Props { navigate: NavigateFn; }

export function NotificationsScreen({ navigate }: Props) {
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const res = await api.listProjects(10);
        const dynamicNotes = res.items.map((p, i) => ({
          id: p.id,
          type: "success",
          icon: CheckCircle2,
          color: "#22C55E",
          bg: "#F0FDF4",
          title: `Project ${p.status === "active" ? "Active" : "Created"}`,
          body: `"${p.title}" is ${p.status}. Content intelligence & output generation ready.`,
          time: formatProjectDate(p.created_at),
          read: i > 1,
        }));
        setItems(dynamicNotes);
      } catch {
        setItems([]);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const unreadCount = items.filter(n => !n.read).length;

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
          <button
            onClick={() => setItems(prev => prev.map(item => ({ ...item, read: true })))}
            style={{ fontSize: "13px", color: "#15803D", fontWeight: 600 }}
          >
            Mark all read
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-5">
        {items.length === 0 ? (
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
                  className="flex items-start gap-3 p-4 rounded-2xl transition-all"
                  style={{
                    background: n.read ? "white" : "#FAFFFE",
                    border: n.read ? "1.5px solid #E2E8F0" : "1.5px solid #BBF7D0",
                  }}
                >
                  <div className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0 mt-0.5" style={{ background: n.bg }}>
                    <Icon size={17} style={{ color: n.color }} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <span style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>{n.title}</span>
                      {!n.read && <span className="w-2 h-2 rounded-full shrink-0 mt-1" style={{ background: "#15803D" }} />}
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

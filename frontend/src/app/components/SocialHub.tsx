import React, { useEffect, useState } from "react";
import {
  Share2, Plus, Loader2, X, CheckCircle2, AlertCircle, ExternalLink,
  Trash2, Send, Calendar, Clock, ChevronRight, Globe, Zap,
  Linkedin, Twitter, Facebook, Instagram, Youtube, RefreshCw,
  Layers, Edit3, BarChart3, Image, Video, Link2, AtSign, Hash
} from "lucide-react";
import { toast } from "sonner";
import { NavigateFn } from "../App";
import { api } from "../../lib/api";
import type { SocialAccount, SocialPublication } from "../../lib/types";

interface Props { navigate: NavigateFn; }

type Tab = "channels" | "compose" | "queue";

const PLATFORMS = [
  { id: "linkedin",  label: "LinkedIn",    icon: Linkedin,  color: "#0077B5", bg: "#E8F4FB", charLimit: 3000 },
  { id: "twitter",   label: "X / Twitter", icon: Twitter,   color: "#1DA1F2", bg: "#E8F5FD", charLimit: 280  },
  { id: "facebook",  label: "Facebook",    icon: Facebook,  color: "#1877F2", bg: "#E8F0FE", charLimit: 63206 },
  { id: "instagram", label: "Instagram",   icon: Instagram, color: "#E1306C", bg: "#FDE8F0", charLimit: 2200 },
  { id: "youtube",   label: "YouTube",     icon: Youtube,   color: "#FF0000", bg: "#FFE8E8", charLimit: 5000 },
  { id: "tiktok",    label: "TikTok",      icon: Video,     color: "#010101", bg: "#F0F0F0", charLimit: 2200 },
];

function getPlatform(id: string) {
  return PLATFORMS.find(p => p.id === id) || { id, label: id, icon: Globe, color: "#64748B", bg: "#F1F5F9", charLimit: 2200 };
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { label: string; bg: string; color: string }> = {
    connected:    { label: "Connected",    bg: "#F0FDF4", color: "#15803D" },
    disconnected: { label: "Disconnected", bg: "#FEF2F2", color: "#DC2626" },
    published:    { label: "Published",    bg: "#F0FDF4", color: "#15803D" },
    scheduled:    { label: "Scheduled",    bg: "#FFFBEB", color: "#D97706" },
    failed:       { label: "Failed",       bg: "#FEF2F2", color: "#DC2626" },
    pending:      { label: "Pending",      bg: "#F0F9FF", color: "#0284C7" },
    queued:       { label: "Queued",       bg: "#F0F9FF", color: "#0284C7" },
  };
  const s = map[status] || { label: status, bg: "#F8FAFC", color: "#64748B" };
  return (
    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold"
      style={{ background: s.bg, color: s.color }}>{s.label}</span>
  );
}

// ═══════════════════════════════════════════════════════════════
// CHANNELS TAB
// ═══════════════════════════════════════════════════════════════
function ChannelsTab() {
  const [accounts, setAccounts] = useState<SocialAccount[]>([]);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState<string | null>(null);
  const [disconnecting, setDisconnecting] = useState<string | null>(null);

  useEffect(() => {
    api.listSocialAccounts()
      .then(r => setAccounts(r.items || []))
      .catch(() => setAccounts([]))
      .finally(() => setLoading(false));
  }, []);

  const connectedIds = new Set(accounts.map(a => a.platform));

  const handleConnect = async (platId: string) => {
    setConnecting(platId);
    try {
      const res = await api.getSocialOAuthUrl(platId);

      const isReal = res.url && !res.url.includes("demo_") &&
        !res.client_id?.includes("demo_");

      if (isReal) {
        const popup = window.open(res.url, `${platId}-oauth`, "width=620,height=720,left=100,top=80");
        if (!popup) {
          toast.error("Popup blocked", { description: "Please allow popups for this site and try again." });
          setConnecting(null);
          return;
        }
        const handler = (ev: MessageEvent) => {
          if (ev.data?.type === "SOCIAL_CONNECTED") {
            api.listSocialAccounts()
              .then(r => setAccounts(r.items || []))
              .catch(() => {});
            window.removeEventListener("message", handler);
            popup.close();
            toast.success(`${getPlatform(platId).label} connected!`);
          }
        };
        window.addEventListener("message", handler);
        setTimeout(() => window.removeEventListener("message", handler), 300_000);
      } else {
        // Direct Sandbox / Dev Mode account connection
        const newAcc = await api.connectSocialAccount(platId, `@${platId}_creator`);
        setAccounts(prev => [newAcc, ...prev.filter(a => a.id !== newAcc.id)]);
        toast.success(`${getPlatform(platId).label} account connected (Sandbox mode)`, {
          description: "Add live OAuth Client ID & Secret in Settings → Integrations for production OAuth.",
          duration: 5000,
        });
      }
    } catch (e: any) {
      toast.error(`Failed to connect ${getPlatform(platId).label}`, {
        description: e.message || "Please check your network and try again.",
      });
    } finally {
      setConnecting(null);
    }
  };

  const handleDisconnect = async (accId: string, platform: string) => {
    setDisconnecting(accId);
    try {
      await api.disconnectSocialAccount(accId);
      setAccounts(prev => prev.filter(a => a.id !== accId));
      toast.success(`${getPlatform(platform).label} disconnected`);
    } catch (e: any) {
      toast.error("Failed to disconnect", { description: e.message });
    } finally {
      setDisconnecting(null);
    }
  };

  const handleReconnect = async (platform: string) => {
    await handleConnect(platform);
  };

  if (loading) return (
    <div className="flex justify-center py-20">
      <Loader2 size={28} className="animate-spin" style={{ color: "#15803D" }} />
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Connected accounts */}
      {accounts.length > 0 && (
        <div>
          <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider mb-3">
            Connected Channels ({accounts.length})
          </h2>
          <div className="space-y-3">
            {accounts.map(acc => {
              const plat = getPlatform(acc.platform);
              const Icon = plat.icon;
              return (
                <div key={acc.id}
                  className="flex items-center gap-4 p-4 rounded-2xl border transition-all hover:shadow-sm"
                  style={{ background: "white", borderColor: "#E2E8F0" }}
                >
                  <div className="w-12 h-12 rounded-2xl flex items-center justify-center shrink-0"
                    style={{ background: plat.bg }}>
                    <Icon size={22} style={{ color: plat.color }} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-bold text-sm text-slate-900 truncate">{plat.label}</span>
                      <StatusBadge status="connected" />
                    </div>
                    <div className="text-xs text-slate-500 truncate mt-0.5">{acc.handle || acc.account_name}</div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      onClick={() => handleReconnect(acc.platform)}
                      disabled={connecting === acc.platform}
                      className="p-2 rounded-xl hover:bg-slate-100 transition-all text-slate-400 hover:text-slate-600"
                      title="Reconnect"
                    >
                      {connecting === acc.platform
                        ? <Loader2 size={15} className="animate-spin" />
                        : <RefreshCw size={15} />}
                    </button>
                    <button
                      onClick={() => handleDisconnect(acc.id, acc.platform)}
                      disabled={disconnecting === acc.id}
                      className="p-2 rounded-xl hover:bg-red-50 transition-all text-slate-400 hover:text-red-500"
                      title="Disconnect"
                    >
                      {disconnecting === acc.id
                        ? <Loader2 size={15} className="animate-spin" />
                        : <Trash2 size={15} />}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Connect platforms */}
      <div>
        <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider mb-2">
          {accounts.length > 0 ? "Add More Channels" : "Connect Your Channels"}
        </h2>
        <p className="text-xs text-slate-500 mb-4">
          Connect your social media accounts to publish and schedule posts directly from MediaForge.
          OAuth credentials must be configured in Settings for each platform.
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {PLATFORMS.map(plat => {
            const isConnected = connectedIds.has(plat.id);
            const isConnecting = connecting === plat.id;
            const Icon = plat.icon;
            return (
              <div key={plat.id}
                className="flex items-center gap-3 p-4 rounded-2xl border transition-all"
                style={{
                  background: isConnected ? plat.bg : "white",
                  borderColor: isConnected ? plat.color + "40" : "#E2E8F0",
                }}
              >
                <div className="w-11 h-11 rounded-2xl flex items-center justify-center shrink-0"
                  style={{ background: isConnected ? "white" : plat.bg }}>
                  <Icon size={20} style={{ color: plat.color }} />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-semibold text-sm text-slate-900 truncate">{plat.label}</div>
                  <div className="text-[11px] text-slate-400 truncate">
                    {isConnected ? "Account linked" : "Click to connect"}
                  </div>
                </div>
                {isConnected ? (
                  <CheckCircle2 size={18} style={{ color: "#15803D" }} className="shrink-0" />
                ) : (
                  <button
                    onClick={() => handleConnect(plat.id)}
                    disabled={isConnecting}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold text-white transition-all hover:opacity-90 shrink-0 disabled:opacity-60"
                    style={{ background: plat.color }}
                  >
                    {isConnecting
                      ? <Loader2 size={12} className="animate-spin" />
                      : <Plus size={12} />}
                    Connect
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Info */}
      <div className="p-4 rounded-2xl" style={{ background: "#F0FDF4", border: "1px solid #BBF7D0" }}>
        <div className="flex items-start gap-3">
          <div className="w-8 h-8 rounded-xl bg-emerald-200 flex items-center justify-center shrink-0">
            <Zap size={16} style={{ color: "#15803D" }} />
          </div>
          <div>
            <div className="text-sm font-bold text-emerald-900 mb-1">Publishing pipeline</div>
            <div className="text-xs text-emerald-800 leading-relaxed">
              Each platform requires OAuth app credentials configured in <strong>Settings → Integrations</strong>.
              Once connected, MediaForge queues your post and publishes through the platform's official API.
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════
// COMPOSE & SCHEDULE TAB
// ═══════════════════════════════════════════════════════════════
function ComposeTab() {
  const [accounts, setAccounts] = useState<SocialAccount[]>([]);
  const [loadingAccounts, setLoadingAccounts] = useState(true);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [postText, setPostText] = useState("");
  const [mode, setMode] = useState<"now" | "schedule">("now");
  const [scheduledDate, setScheduledDate] = useState(() => {
    const d = new Date();
    d.setHours(d.getHours() + 2);
    return d.toISOString().slice(0, 16);
  });
  const [publishing, setPublishing] = useState(false);
  const [publications, setPublications] = useState<SocialPublication[]>([]);
  const [activePreview, setActivePreview] = useState<string | null>(null);

  useEffect(() => {
    api.listSocialAccounts()
      .then(r => {
        const items = r.items || [];
        setAccounts(items);
        if (items.length > 0) setSelectedIds([items[0].id]);
      })
      .catch(() => setAccounts([]))
      .finally(() => setLoadingAccounts(false));
  }, []);

  const toggleAcc = (id: string) =>
    setSelectedIds(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]);

  const selectedAccounts = accounts.filter(a => selectedIds.includes(a.id));
  const smallestLimit = selectedAccounts.length > 0
    ? Math.min(...selectedAccounts.map(a => getPlatform(a.platform).charLimit))
    : 2200;

  const handlePublish = async () => {
    if (!postText.trim()) { toast.error("Post content is empty", { description: "Write something before publishing." }); return; }
    if (selectedIds.length === 0) { toast.error("No channel selected", { description: "Select at least one channel to publish to." }); return; }
    if (postText.length > smallestLimit) { toast.error("Post too long", { description: `Shorten to ${smallestLimit} characters for the selected channels.` }); return; }

    setPublishing(true);
    try {
      const scheduledIso = mode === "schedule" ? new Date(scheduledDate).toISOString() : undefined;
      const res = await api.publishSocialContent("", postText, selectedIds, undefined, undefined, scheduledIso);
      setPublications(res.publications);
      if (mode === "schedule") {
        toast.success("Post scheduled!", { description: `Queued for ${res.publications.length} channel(s).` });
      } else {
        toast.success("Post submitted!", { description: `Published to ${res.publications.length} channel(s) — processing in background.` });
      }
    } catch (e: any) {
      toast.error("Publishing failed", { description: e.message || "Please try again." });
    } finally {
      setPublishing(false);
    }
  };

  // Success screen
  if (publications.length > 0) return (
    <div className="flex flex-col items-center py-12 text-center gap-5 max-w-sm mx-auto">
      <div className="w-20 h-20 rounded-full bg-emerald-100 flex items-center justify-center">
        <CheckCircle2 size={40} style={{ color: "#15803D" }} />
      </div>
      <div>
        <h2 className="text-xl font-bold text-slate-900 mb-2">
          {mode === "schedule" ? "Scheduled!" : "Submitted!"}
        </h2>
        <p className="text-sm text-slate-500">
          {mode === "schedule"
            ? `Your post is queued for ${publications.length} channel(s).`
            : `Your post is being published to ${publications.length} channel(s).`}
        </p>
      </div>
      <div className="w-full space-y-2">
        {publications.map(pub => {
          const plat = getPlatform(pub.platform);
          const Icon = plat.icon;
          return (
            <div key={pub.id} className="flex items-center justify-between p-3 rounded-xl border bg-white"
              style={{ borderColor: "#E2E8F0" }}>
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: plat.bg }}>
                  <Icon size={15} style={{ color: plat.color }} />
                </div>
                <span className="text-sm font-semibold text-slate-900 capitalize">{plat.label}</span>
              </div>
              <StatusBadge status={pub.status || (mode === "schedule" ? "scheduled" : "queued")} />
            </div>
          );
        })}
      </div>
      <button
        onClick={() => { setPublications([]); setPostText(""); setSelectedIds(accounts[0] ? [accounts[0].id] : []); }}
        className="px-6 py-2.5 rounded-xl text-sm font-semibold text-white"
        style={{ background: "#15803D" }}
      >
        Compose Another Post
      </button>
    </div>
  );

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Left — Composer */}
      <div className="space-y-5">
        {/* Channel selector */}
        <div>
          <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">Post To</label>
          {loadingAccounts ? (
            <div className="flex gap-2">
              {[1,2,3].map(i => <div key={i} className="w-10 h-10 rounded-xl bg-slate-100 animate-pulse" />)}
            </div>
          ) : accounts.length === 0 ? (
            <div className="p-4 rounded-2xl border border-dashed border-slate-300 text-center">
              <p className="text-sm text-slate-500 mb-2">No channels connected yet.</p>
              <p className="text-xs text-slate-400">Go to the <strong>Channels</strong> tab to connect your accounts.</p>
            </div>
          ) : (
            <div className="flex flex-wrap gap-2">
              {accounts.map(acc => {
                const plat = getPlatform(acc.platform);
                const Icon = plat.icon;
                const isSelected = selectedIds.includes(acc.id);
                return (
                  <button
                    key={acc.id}
                    onClick={() => toggleAcc(acc.id)}
                    className="flex items-center gap-2 px-3 py-2 rounded-xl border transition-all"
                    style={{
                      background: isSelected ? plat.bg : "white",
                      borderColor: isSelected ? plat.color : "#E2E8F0",
                      boxShadow: isSelected ? `0 0 0 2px ${plat.color}30` : "none",
                    }}
                  >
                    <Icon size={15} style={{ color: plat.color }} />
                    <span className="text-xs font-semibold truncate max-w-[80px]"
                      style={{ color: isSelected ? plat.color : "#334155" }}>
                      {plat.label}
                    </span>
                    {isSelected && <CheckCircle2 size={12} style={{ color: plat.color }} />}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Text editor */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Post Content</label>
            <span className="text-xs font-mono"
              style={{ color: postText.length > smallestLimit ? "#DC2626" : "#94A3B8" }}>
              {postText.length} / {smallestLimit}
            </span>
          </div>
          <textarea
            value={postText}
            onChange={e => setPostText(e.target.value)}
            placeholder="Write your post here…"
            rows={6}
            className="w-full px-4 py-3 rounded-2xl border text-sm text-slate-900 resize-none focus:outline-none focus:ring-2 focus:ring-emerald-500 transition-all"
            style={{ borderColor: "#E2E8F0", background: "white", lineHeight: 1.6 }}
          />
          <div className="flex items-center gap-2 mt-2">
            {[
              { icon: Image, title: "Add image" },
              { icon: Video, title: "Add video" },
              { icon: Link2, title: "Add link" },
              { icon: AtSign, title: "Mention" },
              { icon: Hash, title: "Hashtag" },
            ].map(({ icon: Icon, title }) => (
              <button key={title} title={title}
                className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-600 transition-all">
                <Icon size={15} />
              </button>
            ))}
          </div>
        </div>

        {/* Publish mode */}
        <div>
          <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">When to Post</label>
          <div className="grid grid-cols-2 gap-2 p-1 rounded-xl" style={{ background: "#F1F5F9" }}>
            {[{ id: "now", label: "⚡ Publish Now" }, { id: "schedule", label: "📅 Schedule" }].map(m => (
              <button
                key={m.id}
                onClick={() => setMode(m.id as any)}
                className="py-2 px-3 rounded-lg text-xs font-semibold transition-all"
                style={{
                  background: mode === m.id ? "white" : "transparent",
                  color: mode === m.id ? "#15803D" : "#64748B",
                  boxShadow: mode === m.id ? "0 1px 4px rgba(0,0,0,0.08)" : "none",
                }}
              >
                {m.label}
              </button>
            ))}
          </div>
          {mode === "schedule" && (
            <div className="mt-3 p-4 rounded-2xl" style={{ background: "#FFFBEB", border: "1px solid #FDE68A" }}>
              <label className="block text-xs font-bold text-amber-800 mb-2">
                <Clock size={12} className="inline mr-1" />
                Schedule Date & Time
              </label>
              <input
                type="datetime-local"
                value={scheduledDate}
                onChange={e => setScheduledDate(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-amber-400"
                style={{ borderColor: "#FDE68A", background: "white" }}
              />
              <p className="text-[11px] text-amber-700 mt-2">
                ⏰ MediaForge will automatically publish at this time.
              </p>
            </div>
          )}
        </div>

        {/* Publish button */}
        <button
          onClick={handlePublish}
          disabled={publishing || !postText.trim() || selectedIds.length === 0}
          className="w-full flex items-center justify-center gap-2 py-3.5 rounded-2xl text-sm font-bold text-white transition-all hover:opacity-90 disabled:opacity-50"
          style={{ background: "linear-gradient(135deg, #15803D 0%, #059669 100%)" }}
        >
          {publishing
            ? <><Loader2 size={16} className="animate-spin" />{mode === "schedule" ? "Scheduling…" : "Publishing…"}</>
            : mode === "schedule"
              ? <><Calendar size={16} /> Schedule Post</>
              : <><Send size={16} /> Publish Now</>}
        </button>
      </div>

      {/* Right — Preview */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Post Preview</label>
          {selectedAccounts.length > 1 && (
            <div className="flex gap-1">
              {selectedAccounts.map(acc => {
                const plat = getPlatform(acc.platform);
                const Icon = plat.icon;
                return (
                  <button key={acc.id} onClick={() => setActivePreview(acc.id)}
                    className="w-7 h-7 rounded-lg flex items-center justify-center transition-all"
                    style={{
                      background: activePreview === acc.id ? plat.bg : "#F1F5F9",
                      border: activePreview === acc.id ? `1.5px solid ${plat.color}` : "1.5px solid transparent",
                    }}>
                    <Icon size={13} style={{ color: plat.color }} />
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {selectedAccounts.length === 0 ? (
          <div className="h-64 rounded-2xl border-2 border-dashed border-slate-200 flex flex-col items-center justify-center text-slate-400 gap-2">
            <Layers size={28} />
            <span className="text-sm">Select a channel to preview</span>
          </div>
        ) : (() => {
          const previewAcc = selectedAccounts.find(a => a.id === activePreview) || selectedAccounts[0];
          const plat = getPlatform(previewAcc.platform);
          const Icon = plat.icon;
          const overLimit = postText.length > plat.charLimit;
          return (
            <div className="rounded-2xl border overflow-hidden" style={{ borderColor: "#E2E8F0", background: "white" }}>
              <div className="flex items-center gap-2 px-4 py-3 border-b" style={{ borderColor: "#E2E8F0", background: plat.bg }}>
                <Icon size={16} style={{ color: plat.color }} />
                <span className="text-sm font-bold" style={{ color: plat.color }}>{plat.label}</span>
                <span className="text-xs text-slate-400 ml-auto">{previewAcc.handle || previewAcc.account_name}</span>
              </div>
              <div className="p-4">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-9 h-9 rounded-full flex items-center justify-center text-white text-xs font-bold"
                    style={{ background: plat.color }}>MF</div>
                  <div>
                    <div className="text-sm font-bold text-slate-900">MediaForge Creator</div>
                    <div className="text-xs text-slate-400">Just now</div>
                  </div>
                </div>
                <p className="text-sm text-slate-900 whitespace-pre-wrap leading-relaxed min-h-[80px]">
                  {postText || <span className="text-slate-300 italic">Your post will appear here…</span>}
                </p>
                <div className="mt-3 flex items-center justify-between pt-3 border-t" style={{ borderColor: "#F1F5F9" }}>
                  <span className="text-[11px]" style={{ color: overLimit ? "#DC2626" : "#94A3B8" }}>
                    {postText.length}/{plat.charLimit}
                  </span>
                  {overLimit && (
                    <span className="text-[11px] font-semibold text-red-600">
                      ⚠ Over by {postText.length - plat.charLimit}
                    </span>
                  )}
                </div>
              </div>
            </div>
          );
        })()}

        <div className="mt-4 p-3 rounded-2xl" style={{ background: "#F8FAFC", border: "1.5px solid #E2E8F0" }}>
          <div className="flex items-center gap-2 mb-1">
            <BarChart3 size={14} style={{ color: "#15803D" }} />
            <span className="text-xs font-bold text-slate-700">Best times to post</span>
          </div>
          <div className="grid grid-cols-3 gap-2 text-center">
            {["9:00 AM", "12:00 PM", "6:00 PM"].map(t => (
              <div key={t} className="px-2 py-1 rounded-lg text-[11px] font-semibold text-emerald-800"
                style={{ background: "#F0FDF4" }}>{t}</div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════
// QUEUE TAB — real data from /social/queue
// ═══════════════════════════════════════════════════════════════
function QueueTab() {
  const [queue, setQueue] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [retrying, setRetrying] = useState<string | null>(null);
  const [cancelling, setCancelling] = useState<string | null>(null);

  const loadQueue = async () => {
    setLoading(true);
    try {
      const items = await api.listSocialQueue();
      setQueue(Array.isArray(items) ? items : []);
    } catch {
      setQueue([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadQueue(); }, []);

  const handleRetry = async (pubId: string, platform: string) => {
    setRetrying(pubId);
    try {
      const updated = await api.retryPublication(pubId);
      setQueue(prev => prev.map(p => p.id === pubId ? { ...p, ...updated } : p));
      toast.success(`Retrying ${getPlatform(platform).label} post…`);
    } catch (e: any) {
      toast.error("Retry failed", { description: e.message });
    } finally {
      setRetrying(null);
    }
  };

  const handleCancel = async (pubId: string, platform: string) => {
    setCancelling(pubId);
    try {
      await api.deletePublication(pubId);
      setQueue(prev => prev.filter(p => p.id !== pubId));
      toast.success(`${getPlatform(platform).label} post cancelled`);
    } catch (e: any) {
      toast.error("Cancel failed", { description: e.message });
    } finally {
      setCancelling(null);
    }
  };

  if (loading) return (
    <div className="flex justify-center py-20">
      <Loader2 size={28} className="animate-spin" style={{ color: "#15803D" }} />
    </div>
  );

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider">
          Posts ({queue.length})
        </h2>
        <button
          onClick={loadQueue}
          className="text-xs font-semibold text-emerald-700 hover:underline flex items-center gap-1"
        >
          <RefreshCw size={12} /> Refresh
        </button>
      </div>

      {queue.length === 0 ? (
        <div className="py-16 text-center">
          <Calendar size={36} className="mx-auto mb-3" style={{ color: "#CBD5E1" }} />
          <p className="text-slate-500 text-sm">No posts in the queue yet.</p>
          <p className="text-slate-400 text-xs mt-1">Go to Compose & Schedule to create your first post.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {queue.map((item: any) => {
            const plat = getPlatform(item.platform);
            const Icon = plat.icon;
            const dateStr = item.scheduled_at || item.published_at
              ? new Date(item.scheduled_at || item.published_at).toLocaleString("en-US", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })
              : "—";
            return (
              <div key={item.id}
                className="p-4 rounded-2xl border bg-white transition-all hover:shadow-sm"
                style={{ borderColor: "#E2E8F0" }}
              >
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
                    style={{ background: plat.bg }}>
                    <Icon size={18} style={{ color: plat.color }} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap mb-1">
                      <span className="text-sm font-semibold text-slate-900">{plat.label}</span>
                      <StatusBadge status={item.status} />
                    </div>
                    {item.post_text && (
                      <p className="text-xs text-slate-500 leading-relaxed line-clamp-2 mb-2">
                        {item.post_text}
                      </p>
                    )}
                    <div className="flex items-center gap-3 flex-wrap">
                      <span className="text-[11px] text-slate-400 flex items-center gap-1">
                        <Clock size={11} /> {dateStr}
                      </span>
                      {item.post_url && item.post_url !== "#" && (
                        <a href={item.post_url} target="_blank" rel="noreferrer"
                          className="text-[11px] font-semibold text-emerald-700 hover:underline flex items-center gap-1">
                          View <ExternalLink size={10} />
                        </a>
                      )}
                      {item.status === "failed" && (
                        <button
                          onClick={() => handleRetry(item.id, item.platform)}
                          disabled={retrying === item.id}
                          className="text-[11px] font-semibold text-red-600 hover:underline flex items-center gap-1 disabled:opacity-50"
                        >
                          {retrying === item.id ? <Loader2 size={10} className="animate-spin" /> : <RefreshCw size={10} />}
                          Retry
                        </button>
                      )}
                      {item.status === "scheduled" && (
                        <button
                          onClick={() => handleCancel(item.id, item.platform)}
                          disabled={cancelling === item.id}
                          className="text-[11px] font-semibold text-slate-500 hover:text-red-500 flex items-center gap-1 disabled:opacity-50"
                        >
                          {cancelling === item.id ? <Loader2 size={10} className="animate-spin" /> : <X size={10} />}
                          Cancel
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════
// MAIN SOCIAL HUB SCREEN
// ═══════════════════════════════════════════════════════════════
export function SocialHub({ navigate }: Props) {
  const [tab, setTab] = useState<Tab>("channels");

  const tabs: { id: Tab; label: string; icon: typeof Share2 }[] = [
    { id: "channels", label: "Channels",          icon: Layers },
    { id: "compose",  label: "Compose & Schedule", icon: Edit3 },
    { id: "queue",    label: "Queue",              icon: Calendar },
  ];

  return (
    <div className="min-h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Header */}
      <div className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-4xl mx-auto px-4">
          <div className="flex items-center gap-3 py-4">
            <div className="w-10 h-10 rounded-2xl flex items-center justify-center"
              style={{ background: "linear-gradient(135deg, #0077B5, #E1306C)" }}>
              <Share2 size={20} color="white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">Social Hub</h1>
              <p className="text-xs text-slate-500">Connect, compose, and schedule across all platforms</p>
            </div>
          </div>
          <div className="flex gap-0 -mb-px">
            {tabs.map(t => {
              const Icon = t.icon;
              const isActive = tab === t.id;
              return (
                <button
                  key={t.id}
                  onClick={() => setTab(t.id)}
                  className="flex items-center gap-2 px-4 py-3 text-sm font-semibold border-b-2 transition-all whitespace-nowrap"
                  style={{
                    borderColor: isActive ? "#15803D" : "transparent",
                    color: isActive ? "#15803D" : "#64748B",
                  }}
                >
                  <Icon size={15} />
                  <span className="hidden sm:inline">{t.label}</span>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-4xl mx-auto px-4 py-6">
        {tab === "channels" && <ChannelsTab />}
        {tab === "compose"  && <ComposeTab />}
        {tab === "queue"    && <QueueTab />}
      </div>
    </div>
  );
}

import { useEffect, useState } from "react";
import {
  Send, CheckCircle2, AlertCircle, X, Loader2, Share2, Globe, Plus,
  ExternalLink, Trash2, Linkedin, Twitter, Facebook, Instagram, Youtube
} from "lucide-react";
import { api } from "../../lib/api";
import type { SocialAccount, SocialPublication } from "../../lib/types";

interface Props {
  projectId: string;
  postText: string;
  contentId?: string;
  mediaUrl?: string;
  onClose: () => void;
  onPublished?: (pubs: SocialPublication[]) => void;
}

const PLATFORM_COLORS: Record<string, string> = {
  linkedin: "#0077B5",
  twitter: "#1DA1F2",
  facebook: "#1877F2",
  instagram: "#E1306C",
  youtube: "#FF0000",
};

const PLATFORM_ICONS: Record<string, React.ReactNode> = {
  linkedin: <Linkedin size={14} />,
  twitter: <Twitter size={14} />,
  facebook: <Facebook size={14} />,
  instagram: <Instagram size={14} />,
  youtube: <Youtube size={14} />,
};

export function PublishPostModal({ projectId, postText, contentId, mediaUrl, onClose, onPublished }: Props) {
  const [accounts, setAccounts] = useState<SocialAccount[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [publishing, setPublishing] = useState(false);
  const [error, setError] = useState("");
  const [publications, setPublications] = useState<SocialPublication[]>([]);

  // Connect new account
  const [showConnect, setShowConnect] = useState(false);
  const [platform, setPlatform] = useState("linkedin");
  const [handle, setHandle] = useState("");
  const [connecting, setConnecting] = useState(false);

  // Disconnect
  const [disconnecting, setDisconnecting] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await api.listSocialAccounts();
        if (!cancelled) {
          setAccounts(res.items || []);
          if (res.items && res.items.length > 0) {
            setSelectedIds([res.items[0].id]);
          }
        }
      } catch {
        if (!cancelled) setAccounts([]);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, []);

  const toggleSelect = (id: string) => {
    setSelectedIds(prev => prev.includes(id) ? prev.filter(item => item !== id) : [...prev, id]);
  };

  const handleConnectAccount = async () => {
    if (!handle.trim()) return;
    setConnecting(true);
    setError("");
    try {
      const normalizedHandle = handle.trim().startsWith("@") ? handle.trim() : `@${handle.trim()}`;
      const newAcc = await api.connectSocialAccount(platform, normalizedHandle);
      setAccounts(prev => [newAcc, ...prev]);
      setSelectedIds(prev => [...prev, newAcc.id]);
      setHandle("");
      setShowConnect(false);
    } catch (e: any) {
      setError(e.message || "Failed to connect handle");
    } finally {
      setConnecting(false);
    }
  };

  const handleDisconnect = async (accountId: string) => {
    setDisconnecting(accountId);
    try {
      await api.disconnectSocialAccount(accountId);
      setAccounts(prev => prev.filter(a => a.id !== accountId));
      setSelectedIds(prev => prev.filter(id => id !== accountId));
    } catch (e: any) {
      setError(e.message || "Failed to disconnect account");
    } finally {
      setDisconnecting(null);
    }
  };

  const [mode, setMode] = useState<"now" | "schedule">("now");
  const [scheduledDate, setScheduledDate] = useState(() => {
    const d = new Date();
    d.setHours(d.getHours() + 2);
    return d.toISOString().slice(0, 16);
  });

  const handlePublish = async () => {
    if (selectedIds.length === 0) {
      setError("Please select at least one connected handle to publish to.");
      return;
    }
    setPublishing(true);
    setError("");
    try {
      const scheduledIso = mode === "schedule" ? new Date(scheduledDate).toISOString() : undefined;
      const res = await api.publishSocialContent(projectId, postText, selectedIds, contentId, mediaUrl, scheduledIso);
      setPublications(res.publications);
      if (onPublished) onPublished(res.publications);
    } catch (e: any) {
      setError(e.message || "Publishing failed. Please check your connection.");
    } finally {
      setPublishing(false);
    }
  };

  const handleOAuthLogin = async (plat: string) => {
    setError("");
    try {
      const res = await api.getSocialOAuthUrl(plat);
      if (res.url) {
        const popup = window.open(res.url, `${plat}-oauth`, "width=600,height=700,left=100,top=100");

        // Listen for postMessage from the SocialCallbackScreen popup
        const messageHandler = (event: MessageEvent) => {
          if (event.data?.type === "SOCIAL_CONNECTED") {
            // Refresh accounts list after successful OAuth
            api.listSocialAccounts().then(r => {
              setAccounts(r.items || []);
            }).catch(() => {});
            window.removeEventListener("message", messageHandler);
            if (popup && !popup.closed) popup.close();
          }
        };
        window.addEventListener("message", messageHandler);

        // Poll in case postMessage fails (popup closed without message)
        const pollInterval = setInterval(() => {
          if (popup?.closed) {
            clearInterval(pollInterval);
            window.removeEventListener("message", messageHandler);
            // Refresh accounts silently
            api.listSocialAccounts().then(r => {
              setAccounts(r.items || []);
            }).catch(() => {});
          }
        }, 1000);
      }
    } catch {
      setError(`Failed to initiate ${plat} OAuth login.`);
    }
  };

  return (
    <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl p-6 max-w-lg w-full shadow-2xl border border-slate-200 flex flex-col max-h-[90vh]" style={{ fontFamily: "'Inter', sans-serif" }}>

        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-100">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center text-emerald-700 bg-emerald-50">
              <Send size={18} />
            </div>
            <div>
              <h3 className="font-bold text-base text-slate-900">Publish Post Directly</h3>
              <p className="text-xs text-slate-500">Post directly to your social handles without downloading</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">
            <X size={18} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto py-4 space-y-4">

          {/* Post Preview Box */}
          <div className="rounded-xl p-3.5 bg-slate-50 border border-slate-200">
            <div className="text-xs font-semibold text-slate-500 mb-1 flex items-center gap-1.5">
              <Share2 size={12} /> Post Body Preview
            </div>
            <p className="text-xs text-slate-800 leading-relaxed whitespace-pre-wrap font-sans line-clamp-4">
              {postText}
            </p>
            {mediaUrl && (
              <div className="mt-2 text-xs text-emerald-700 font-medium flex items-center gap-1">
                <Globe size={12} /> Media Attachment Linked
              </div>
            )}
          </div>

          {/* Success Screen */}
          {publications.length > 0 ? (
            <div className="rounded-xl p-4 bg-emerald-50 border border-emerald-200 space-y-3">
              <div className="flex items-center gap-2 text-emerald-800 font-bold text-sm">
                <CheckCircle2 size={18} /> {mode === "schedule" ? "Post Successfully Scheduled!" : "Post Successfully Published!"}
              </div>
              <p className="text-xs text-emerald-700">
                {mode === "schedule"
                  ? `Your post is queued for automatic background release to ${publications.length} handle(s).`
                  : `Your post is live on ${publications.length} connected social handle(s).`}
              </p>
              <div className="space-y-2 pt-1">
                {publications.map((pub) => (
                  <div key={pub.id} className="flex items-center justify-between p-2.5 bg-white rounded-lg border border-emerald-200 text-xs">
                    <span className="font-semibold capitalize text-slate-900 flex items-center gap-1.5">
                      <span style={{ color: PLATFORM_COLORS[pub.platform] || "#64748B" }}>
                        {PLATFORM_ICONS[pub.platform] || <Share2 size={13} />}
                      </span>
                      {pub.platform}
                    </span>
                    {pub.post_url ? (
                      <a href={pub.post_url} target="_blank" rel="noreferrer"
                        className="inline-flex items-center gap-1 text-emerald-700 hover:underline font-semibold">
                        View Post <ExternalLink size={12} />
                      </a>
                    ) : (
                      <span className="text-emerald-700 font-semibold">Scheduled ⏰</span>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <>
              {/* Account Selection */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                    Select Social Handles
                  </span>
                  <button
                    onClick={() => setShowConnect(p => !p)}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:text-emerald-800"
                  >
                    <Plus size={13} /> Connect Handle
                  </button>
                </div>

                {/* Connect Inline Drawer */}
                {showConnect && (
                  <div className="mb-3 p-3.5 bg-emerald-50/70 border border-emerald-200 rounded-xl space-y-3">
                    <div className="text-xs font-bold text-slate-900">Add New Connection</div>

                    {/* Official OAuth Buttons Grid */}
                    <div className="grid grid-cols-3 gap-1.5">
                      <button
                        type="button"
                        onClick={() => handleOAuthLogin("linkedin")}
                        className="py-1.5 px-2 bg-[#0077B5] text-white rounded-lg text-[10px] font-bold flex items-center justify-center gap-1 hover:opacity-90 transition-opacity"
                      >
                        <Linkedin size={10} /> LinkedIn
                      </button>
                      <button
                        type="button"
                        onClick={() => handleOAuthLogin("twitter")}
                        className="py-1.5 px-2 bg-[#1DA1F2] text-white rounded-lg text-[10px] font-bold flex items-center justify-center gap-1 hover:opacity-90 transition-opacity"
                      >
                        <Twitter size={10} /> X / Twitter
                      </button>
                      <button
                        type="button"
                        onClick={() => handleOAuthLogin("facebook")}
                        className="py-1.5 px-2 bg-[#1877F2] text-white rounded-lg text-[10px] font-bold flex items-center justify-center gap-1 hover:opacity-90 transition-opacity"
                      >
                        <Facebook size={10} /> Facebook
                      </button>
                      <button
                        type="button"
                        onClick={() => handleOAuthLogin("instagram")}
                        className="py-1.5 px-2 bg-gradient-to-br from-[#E1306C] to-[#833AB4] text-white rounded-lg text-[10px] font-bold flex items-center justify-center gap-1 hover:opacity-90 transition-opacity"
                      >
                        <Instagram size={10} /> Instagram
                      </button>
                      <button
                        type="button"
                        onClick={() => handleOAuthLogin("youtube")}
                        className="py-1.5 px-2 bg-[#FF0000] text-white rounded-lg text-[10px] font-bold flex items-center justify-center gap-1 hover:opacity-90 transition-opacity col-span-2"
                      >
                        <Youtube size={10} /> YouTube
                      </button>
                    </div>

                    <div className="text-[10px] text-slate-500 px-0.5 flex items-start gap-1">
                      <span>🔐</span>
                      <span>Click a platform button to authorize via official OAuth. You'll be redirected to login and grant MediaForge posting permissions.</span>
                    </div>

                    <div className="flex items-center gap-2">
                      <div className="flex-1 h-px bg-slate-200" />
                      <span className="text-[10px] text-slate-400 font-medium">or add handle manually</span>
                      <div className="flex-1 h-px bg-slate-200" />
                    </div>

                    <div className="grid grid-cols-2 gap-2">
                      <select
                        value={platform}
                        onChange={(e) => setPlatform(e.target.value)}
                        className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-lg text-xs font-medium focus:ring-2 focus:ring-emerald-600"
                      >
                        <option value="linkedin">LinkedIn</option>
                        <option value="twitter">X / Twitter</option>
                        <option value="facebook">Facebook</option>
                        <option value="instagram">Instagram</option>
                        <option value="youtube">YouTube</option>
                      </select>
                      <input
                        type="text"
                        placeholder="handle_name (without @)"
                        value={handle}
                        onChange={(e) => setHandle(e.target.value)}
                        onKeyDown={e => e.key === "Enter" && handleConnectAccount()}
                        className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-lg text-xs focus:ring-2 focus:ring-emerald-600"
                      />
                    </div>
                    <div className="text-xs text-slate-500 px-0.5">
                      ℹ️ Connect via Official OAuth button or enter handle to save for automatic publishing.
                    </div>
                    <div className="flex justify-end gap-2 pt-1">
                      <button
                        onClick={() => setShowConnect(false)}
                        className="px-3 py-1 text-xs font-semibold text-slate-600 hover:bg-slate-200 rounded-lg"
                      >
                        Cancel
                      </button>
                      <button
                        onClick={handleConnectAccount}
                        disabled={connecting || !handle.trim()}
                        className="px-3 py-1 text-xs font-semibold bg-emerald-700 text-white rounded-lg hover:bg-emerald-800 disabled:opacity-50 flex items-center gap-1"
                      >
                        {connecting ? <><Loader2 size={11} className="animate-spin" />Connecting…</> : "Save Connection"}
                      </button>
                    </div>
                  </div>
                )}

                {loading ? (
                  <div className="flex justify-center py-6">
                    <Loader2 size={20} className="animate-spin text-emerald-700" />
                  </div>
                ) : accounts.length === 0 ? (
                  <div className="p-4 rounded-xl text-center bg-slate-50 border border-slate-200 space-y-2">
                    <p className="text-xs text-slate-600">No social media accounts connected yet.</p>
                    <button
                      onClick={() => setShowConnect(true)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-emerald-700 text-white rounded-lg hover:bg-emerald-800"
                    >
                      <Plus size={13} /> Connect Your First Account
                    </button>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {accounts.map(acc => {
                      const isSelected = selectedIds.includes(acc.id);
                      const platformColor = PLATFORM_COLORS[acc.platform] || "#64748B";
                      return (
                        <div
                          key={acc.id}
                          className={`flex items-center justify-between p-3 rounded-xl border transition-all ${isSelected ? "bg-emerald-50/70 border-emerald-600" : "bg-white border-slate-200 hover:bg-slate-50"}`}
                        >
                          <div className="flex items-center gap-3 flex-1 cursor-pointer" onClick={() => toggleSelect(acc.id)}>
                            <div className="w-8 h-8 rounded-lg flex items-center justify-center font-bold text-xs text-white"
                              style={{ background: platformColor }}>
                              {PLATFORM_ICONS[acc.platform] || acc.platform.slice(0, 2).toUpperCase()}
                            </div>
                            <div>
                              <div className="text-xs font-bold text-slate-900 capitalize">{acc.platform}</div>
                              <div className="text-[11px] text-slate-500">{acc.handle}</div>
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            <div className={`w-5 h-5 rounded-md flex items-center justify-center border cursor-pointer ${isSelected ? "bg-emerald-600 border-emerald-600 text-white" : "border-slate-300"}`}
                              onClick={() => toggleSelect(acc.id)}>
                              {isSelected && <CheckCircle2 size={14} />}
                            </div>
                            <button
                              onClick={() => handleDisconnect(acc.id)}
                              disabled={disconnecting === acc.id}
                              className="p-1.5 rounded-lg hover:bg-red-50 text-slate-400 hover:text-red-500 transition-all"
                              title="Disconnect account"
                            >
                              {disconnecting === acc.id
                                ? <Loader2 size={13} className="animate-spin" />
                                : <Trash2 size={13} />
                              }
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* Publishing Mode Toggle */}
              <div>
                <div className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                  Publishing Mode
                </div>
                <div className="grid grid-cols-2 gap-2 p-1 bg-slate-100 rounded-xl">
                  <button
                    type="button"
                    onClick={() => setMode("now")}
                    className={`py-2 px-3 rounded-lg text-xs font-semibold transition-all ${mode === "now" ? "bg-white text-emerald-800 shadow-sm" : "text-slate-600 hover:text-slate-900"}`}
                  >
                    ⚡ Publish Immediately
                  </button>
                  <button
                    type="button"
                    onClick={() => setMode("schedule")}
                    className={`py-2 px-3 rounded-lg text-xs font-semibold transition-all ${mode === "schedule" ? "bg-white text-emerald-800 shadow-sm" : "text-slate-600 hover:text-slate-900"}`}
                  >
                    📅 Schedule for Later
                  </button>
                </div>
              </div>

              {/* Date Time Picker for Scheduling */}
              {mode === "schedule" && (
                <div className="p-3 bg-emerald-50/60 border border-emerald-200 rounded-xl space-y-2">
                  <label className="block text-xs font-bold text-slate-800">
                    Select Date & Time (Buffer-style Queue)
                  </label>
                  <input
                    type="datetime-local"
                    value={scheduledDate}
                    onChange={(e) => setScheduledDate(e.target.value)}
                    className="w-full px-3 py-2 bg-white border border-slate-300 rounded-lg text-xs font-medium text-slate-900 focus:ring-2 focus:ring-emerald-600"
                  />
                  <div className="text-[11px] text-slate-600">
                    ⏰ Post will be automatically published by MediaForge background worker at the selected time.
                  </div>
                </div>
              )}

              {selectedIds.length > 0 && (
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-600">
                  📢 Will {mode === "schedule" ? "schedule for" : "publish to"} <strong>{selectedIds.length}</strong> handle{selectedIds.length > 1 ? "s" : ""}.
                  {mode === "schedule"
                    ? ` Post is queued for background release on ${new Date(scheduledDate).toLocaleString("en-US", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })}.`
                    : " Post content will be sent to each selected platform immediately."}
                </div>
              )}
            </>
          )}

          {error && (
            <div className="p-3 rounded-xl bg-red-50 border border-red-200 flex items-center gap-2 text-xs text-red-700">
              <AlertCircle size={14} /> {error}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="pt-3 border-t border-slate-100 flex justify-end gap-2">
          <button
            onClick={onClose}
            className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl"
          >
            {publications.length > 0 ? "Done" : "Cancel"}
          </button>
          {publications.length === 0 && (
            <button
              onClick={handlePublish}
              disabled={publishing || selectedIds.length === 0}
              className="inline-flex items-center gap-2 px-5 py-2 text-xs font-semibold bg-emerald-700 text-white rounded-xl hover:bg-emerald-800 disabled:opacity-50"
            >
              {publishing ? (
                <><Loader2 size={14} className="animate-spin" /> {mode === "schedule" ? "Scheduling…" : "Publishing…"}</>
              ) : mode === "schedule" ? (
                <><Send size={14} /> Schedule Post</>
              ) : (
                <><Send size={14} /> Publish Post Now</>
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

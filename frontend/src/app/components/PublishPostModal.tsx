import { useEffect, useState } from "react";
import { Send, CheckCircle2, AlertCircle, X, Loader2, Share2, Globe, Plus, ExternalLink } from "lucide-react";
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

export function PublishPostModal({ projectId, postText, contentId, mediaUrl, onClose, onPublished }: Props) {
  const [accounts, setAccounts] = useState<SocialAccount[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [publishing, setPublishing] = useState(false);
  const [error, setError] = useState("");
  const [publications, setPublications] = useState<SocialPublication[]>([]);

  // Connect new account drawer inline
  const [showConnect, setShowConnect] = useState(false);
  const [platform, setPlatform] = useState("linkedin");
  const [handle, setHandle] = useState("");
  const [connecting, setConnecting] = useState(false);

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
      const newAcc = await api.connectSocialAccount(platform, handle.trim());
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

  const handlePublish = async () => {
    if (selectedIds.length === 0) {
      setError("Please select at least one connected handle to publish to.");
      return;
    }
    setPublishing(true);
    setError("");
    try {
      const res = await api.publishSocialContent(projectId, postText, selectedIds, contentId, mediaUrl);
      setPublications(res.publications);
      if (onPublished) onPublished(res.publications);
    } catch (e: any) {
      setError(e.message || "Publishing failed. Please check connection.");
    } finally {
      setPublishing(false);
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
            <p className="text-xs text-slate-800 leading-relaxed whitespace-pre-wrap font-sans">
              {postText}
            </p>
            {mediaUrl && (
              <div className="mt-2 text-xs text-emerald-700 font-medium flex items-center gap-1">
                <Globe size={12} /> Media Attachment Attached
              </div>
            )}
          </div>

          {/* Success Screen */}
          {publications.length > 0 ? (
            <div className="rounded-xl p-4 bg-emerald-50 border border-emerald-200 space-y-3">
              <div className="flex items-center gap-2 text-emerald-800 font-bold text-sm">
                <CheckCircle2 size={18} /> Post Successfully Published!
              </div>
              <p className="text-xs text-emerald-700">
                Your post is now live on your connected social handles.
              </p>
              <div className="space-y-2 pt-1">
                {publications.map((pub) => (
                  <div key={pub.id} className="flex items-center justify-between p-2.5 bg-white rounded-lg border border-emerald-200 text-xs">
                    <span className="font-semibold capitalize text-slate-900 flex items-center gap-1.5">
                      <Share2 size={13} className="text-emerald-600" />
                      {pub.platform}
                    </span>
                    {pub.post_url && (
                      <a
                        href={pub.post_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-emerald-700 hover:underline font-semibold"
                      >
                        View Post <ExternalLink size={12} />
                      </a>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <>
              {/* Account Selection List */}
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
                  <div className="mb-3 p-3 bg-emerald-50/50 border border-emerald-200 rounded-xl space-y-2">
                    <div className="text-xs font-bold text-slate-800">Add New Handle</div>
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
                        placeholder="@handle_name"
                        value={handle}
                        onChange={(e) => setHandle(e.target.value)}
                        className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-lg text-xs focus:ring-2 focus:ring-emerald-600"
                      />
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
                        className="px-3 py-1 text-xs font-semibold bg-emerald-700 text-white rounded-lg hover:bg-emerald-800 disabled:opacity-50"
                      >
                        {connecting ? "Connecting..." : "Save Connection"}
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
                      return (
                        <div
                          key={acc.id}
                          onClick={() => toggleSelect(acc.id)}
                          className={`flex items-center justify-between p-3 rounded-xl cursor-pointer border transition-all ${
                            isSelected ? "bg-emerald-50/70 border-emerald-600" : "bg-white border-slate-200 hover:bg-slate-50"
                          }`}
                        >
                          <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center font-bold text-xs text-slate-700 uppercase">
                              {acc.platform.slice(0, 2)}
                            </div>
                            <div>
                              <div className="text-xs font-bold text-slate-900 capitalize">{acc.platform}</div>
                              <div className="text-[11px] text-slate-500">{acc.handle}</div>
                            </div>
                          </div>
                          <div className={`w-5 h-5 rounded-md flex items-center justify-center border ${
                            isSelected ? "bg-emerald-600 border-emerald-600 text-white" : "border-slate-300"
                          }`}>
                            {isSelected && <CheckCircle2 size={14} />}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </>
          )}

          {error && (
            <div className="p-3 rounded-xl bg-red-50 border border-red-200 flex items-center gap-2 text-xs text-red-700">
              <AlertCircle size={14} /> {error}
            </div>
          )}

        </div>

        {/* Footer actions */}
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
                <><Loader2 size={14} className="animate-spin" /> Publishing...</>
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

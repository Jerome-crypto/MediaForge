import { useState, useEffect } from "react";
import { NavigateFn } from "../App";
import type { User } from "../../lib/types";
import {
  User as UserIcon, Building2, Globe, Moon, Sun, LogOut,
  ChevronRight, Shield, HardDrive, Bell, Edit2, X, Check, Loader2, AlertCircle
} from "lucide-react";
import { api } from "../../lib/api";

// Extend window to include Google Translate programmatic API
declare global {
  interface Window {
    doGTranslate?: (combo: string) => void;
    restoreEnglish?: () => void;
  }
}

/** Maps display label → Google Translate language code */
const GT_LANGUAGES: { label: string; code: string; flag: string }[] = [
  { label: "English",    code: "en", flag: "🇬🇧" },
  { label: "Swahili",    code: "sw", flag: "🇰🇪" },
  { label: "French",     code: "fr", flag: "🇫🇷" },
  { label: "Arabic",     code: "ar", flag: "🇸🇦" },
  { label: "Spanish",    code: "es", flag: "🇪🇸" },
  { label: "Portuguese", code: "pt", flag: "🇵🇹" },
  { label: "German",     code: "de", flag: "🇩🇪" },
  { label: "Chinese",    code: "zh-CN", flag: "🇨🇳" },
];

interface Props {
  navigate: NavigateFn;
  user: User | null;
  onLogout: () => void;
}

export function ProfileScreen({ navigate, user, onLogout }: Props) {
  const [darkMode, setDarkMode] = useState(() => {
    return localStorage.getItem("mediaforge_dark") === "true";
  });
  const [lang, setLang] = useState(localStorage.getItem("mediaforge_lang") || "English");

  // Apply Google Translate whenever the selected language changes
  const handleLanguageChange = (label: string, code: string) => {
    setLang(label);
    localStorage.setItem("mediaforge_lang", label);
    localStorage.setItem("mediaforge_lang_code", code);
    if (code === "en") {
      window.restoreEnglish?.();
    } else {
      window.doGTranslate?.(`en|${code}`);
    }
  };

  // Storage stats
  const [storageUsed, setStorageUsed] = useState(0);
  const storageTotal = 10;
  const storagePct = Math.min(100, (storageUsed / storageTotal) * 100);

  // Edit profile modal
  const [showEditProfile, setShowEditProfile] = useState(false);
  const [editName, setEditName] = useState(user?.name || "");
  const [editEmail, setEditEmail] = useState(user?.email || "");
  const [saving, setSaving] = useState(false);
  const [saveMsg, setSaveMsg] = useState<{ ok: boolean; text: string } | null>(null);

  // Security modal
  const [showSecurityModal, setShowSecurityModal] = useState(false);
  const [securitySending, setSecuritySending] = useState(false);
  const [securityMsg, setSecurityMsg] = useState<{ ok: boolean; text: string } | null>(null);

  const displayName = user?.name || "Guest User";
  const displayEmail = user?.email || "";
  const initials = displayName.split(" ").map((w: string) => w[0]).join("").slice(0, 2).toUpperCase();

  // Apply dark mode to document root
  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
    localStorage.setItem("mediaforge_dark", String(darkMode));
  }, [darkMode]);

  // Load real storage stats
  useEffect(() => {
    api.getUserStorageStats().then((stats) => {
      setStorageUsed(stats.used_gb);
    }).catch(() => {});
  }, []);

  const handleSaveProfile = async () => {
    setSaving(true);
    setSaveMsg(null);
    try {
      await api.updateProfile(editName.trim(), editEmail.trim());
      setSaveMsg({ ok: true, text: "Profile updated successfully!" });
      setTimeout(() => { setShowEditProfile(false); setSaveMsg(null); }, 1200);
    } catch (err: any) {
      setSaveMsg({ ok: false, text: err.message || "Failed to save profile." });
    } finally {
      setSaving(false);
    }
  };

  const handleSendPasswordReset = async () => {
    if (!user?.email) return;
    setSecuritySending(true);
    setSecurityMsg(null);
    try {
      const res = await api.forgotPassword(user.email);
      setSecurityMsg({ ok: true, text: res.message || "Password reset instructions sent to your email." });
    } catch (err: any) {
      setSecurityMsg({ ok: false, text: err.message || "Failed to dispatch reset instructions." });
    } finally {
      setSecuritySending(false);
    }
  };

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>

      {/* Edit Profile Modal */}
      {showEditProfile && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 max-w-sm w-full shadow-2xl border border-slate-200">
            <div className="flex items-center justify-between mb-5">
              <h3 className="font-bold text-base text-slate-900">Edit Profile</h3>
              <button onClick={() => setShowEditProfile(false)} className="p-1.5 rounded-lg hover:bg-slate-100">
                <X size={16} className="text-slate-500" />
              </button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Full Name</label>
                <input
                  value={editName}
                  onChange={e => setEditName(e.target.value)}
                  placeholder="Your full name"
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Email</label>
                <input
                  value={editEmail}
                  onChange={e => setEditEmail(e.target.value)}
                  type="email"
                  placeholder="your@email.com"
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600"
                />
              </div>
              {saveMsg && (
                <div className={`flex items-center gap-2 p-2.5 rounded-xl text-xs font-medium border ${saveMsg.ok ? "bg-emerald-50 border-emerald-200 text-emerald-700" : "bg-red-50 border-red-200 text-red-700"}`}>
                  {saveMsg.ok ? <Check size={13} /> : <AlertCircle size={13} />}
                  {saveMsg.text}
                </div>
              )}
              <div className="flex gap-2 pt-1">
                <button onClick={() => setShowEditProfile(false)}
                  className="flex-1 py-2.5 rounded-xl text-sm font-semibold text-slate-600 border border-slate-200 hover:bg-slate-50">
                  Cancel
                </button>
                <button onClick={handleSaveProfile} disabled={saving || (!editName.trim() && !editEmail.trim())}
                  className="flex-1 py-2.5 rounded-xl text-sm font-semibold bg-emerald-700 text-white hover:bg-emerald-800 disabled:opacity-50 flex items-center justify-center gap-2">
                  {saving ? <><Loader2 size={14} className="animate-spin" />Saving…</> : "Save Changes"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Security & Password Modal */}
      {showSecurityModal && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 max-w-sm w-full shadow-2xl border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-lg bg-emerald-50 flex items-center justify-center text-emerald-700">
                  <Shield size={16} />
                </div>
                <h3 className="font-bold text-base text-slate-900">Security & Access</h3>
              </div>
              <button onClick={() => setShowSecurityModal(false)} className="p-1.5 rounded-lg hover:bg-slate-100">
                <X size={16} className="text-slate-500" />
              </button>
            </div>

            <div className="space-y-4">
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-600 space-y-1.5">
                <div className="font-semibold text-slate-900 flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-emerald-500" />
                  Account Protected (JWT Session)
                </div>
                <p>Email: <span className="font-medium text-slate-800">{user?.email || "Unknown"}</span></p>
                <p>Role: <span className="font-medium text-slate-800">{user?.role || "Creator"}</span></p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Reset Password</label>
                <p className="text-xs text-slate-500 mb-2">Send a secure one-time password reset link to your email address.</p>
                <button
                  onClick={handleSendPasswordReset}
                  disabled={securitySending}
                  className="w-full py-2.5 px-4 rounded-xl text-xs font-semibold bg-slate-900 hover:bg-slate-800 text-white flex items-center justify-center gap-2 transition-all disabled:opacity-50"
                >
                  {securitySending ? <Loader2 size={13} className="animate-spin" /> : "Send Reset Email"}
                </button>
              </div>

              {securityMsg && (
                <div className={`flex items-center gap-2 p-2.5 rounded-xl text-xs font-medium border ${securityMsg.ok ? "bg-emerald-50 border-emerald-200 text-emerald-700" : "bg-red-50 border-red-200 text-red-700"}`}>
                  {securityMsg.ok ? <Check size={13} /> : <AlertCircle size={13} />}
                  <span>{securityMsg.text}</span>
                </div>
              )}

              <div className="pt-2 border-t border-slate-100">
                <button
                  onClick={() => setShowSecurityModal(false)}
                  className="w-full py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-50 border border-slate-200"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Header */}
      <div className="bg-white border-b border-border px-4 pt-5 pb-5">
        <h1 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "16px" }}>Profile</h1>

        {/* Avatar + info */}
        <div className="flex items-center gap-4">
          <div className="w-16 h-16 rounded-2xl flex items-center justify-center text-white shrink-0"
            style={{ background: "#15803D", fontSize: "22px", fontWeight: 700 }}>
            {initials}
          </div>
          <div className="flex-1 min-w-0">
            <div style={{ fontWeight: 700, fontSize: "17px", color: "#0F172A" }}>{displayName}</div>
            <div style={{ fontSize: "13px", color: "#64748B", marginTop: "2px" }}>{displayEmail}</div>
            <div className="flex items-center gap-2 mt-2">
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full"
                style={{ background: "#F0FDF4", color: "#15803D", fontSize: "11px", fontWeight: 600 }}>
                MediaForge Account
              </span>
            </div>
          </div>
          <button onClick={() => { setEditName(user?.name || ""); setEditEmail(user?.email || ""); setShowEditProfile(true); }}
            className="p-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-500 shrink-0">
            <Edit2 size={15} />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-5">

        {/* Storage */}
        <div className="rounded-2xl p-4 mb-5" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
          <div className="flex items-center gap-2 mb-3">
            <HardDrive size={16} style={{ color: "#64748B" }} />
            <span style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>Storage</span>
            <span className="ml-auto" style={{ fontSize: "12px", color: "#64748B" }}>
              {storageUsed.toFixed(2)} GB / {storageTotal} GB
            </span>
          </div>
          <div className="w-full h-2.5 rounded-full" style={{ background: "#F1F5F9" }}>
            <div className="h-2.5 rounded-full transition-all"
              style={{ width: `${storagePct}%`, background: storagePct > 80 ? "#EF4444" : "#15803D" }} />
          </div>
          <div className="flex justify-between mt-2">
            <span style={{ fontSize: "11px", color: "#94A3B8" }}>{storageUsed.toFixed(2)} GB used</span>
            <span style={{ fontSize: "11px", color: "#94A3B8" }}>{(storageTotal - storageUsed).toFixed(2)} GB free</span>
          </div>
        </div>

        {/* Theme Toggle */}
        <div className="rounded-2xl p-4 mb-5 flex items-center justify-between" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
          <div className="flex items-center gap-3">
            {darkMode ? <Moon size={18} style={{ color: "#334155" }} /> : <Sun size={18} style={{ color: "#D97706" }} />}
            <div>
              <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>Appearance</div>
              <div style={{ fontSize: "11px", color: "#64748B" }}>{darkMode ? "Dark mode" : "Light mode"}</div>
            </div>
          </div>
          <button
            onClick={() => setDarkMode(d => !d)}
            className="w-12 h-6 rounded-full relative transition-all"
            style={{ background: darkMode ? "#15803D" : "#CBD5E1" }}
          >
            <div
              className="absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transition-all"
              style={{ left: darkMode ? "calc(100% - 22px)" : "2px" }}
            />
          </button>
        </div>

        {/* Quick Actions */}
        <div className="mb-5">
          <div style={{ fontSize: "11px", fontWeight: 600, color: "#94A3B8", marginBottom: "8px", letterSpacing: "0.05em" }}>ACCOUNT</div>
          <div className="rounded-2xl overflow-hidden" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
            {[
              { icon: UserIcon, label: "Edit Profile", sub: displayName, action: () => { setEditName(user?.name || ""); setEditEmail(user?.email || ""); setShowEditProfile(true); } },
              { icon: Shield, label: "Security", sub: "Password & 2FA", action: () => setShowSecurityModal(true) },
              { icon: Bell, label: "Notifications", sub: "All alerts enabled", action: () => navigate("notifications") },
            ].map((item, i) => {
              const Icon = item.icon;
              return (
                <button key={item.label} onClick={item.action}
                  className="w-full flex items-center gap-3 px-4 py-3.5 text-left transition-all hover:bg-muted"
                  style={{ borderBottom: i < 2 ? "1px solid #F1F5F9" : "none" }}>
                  <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ background: "#F8FAFC" }}>
                    <Icon size={15} style={{ color: "#64748B" }} />
                  </div>
                  <div className="flex-1">
                    <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }}>{item.label}</div>
                    <div style={{ fontSize: "11px", color: "#94A3B8" }}>{item.sub}</div>
                  </div>
                  <ChevronRight size={15} style={{ color: "#CBD5E1" }} />
                </button>
              );
            })}
          </div>
        </div>

        {/* AI Settings */}
        <div className="mb-5">
          <div style={{ fontSize: "11px", fontWeight: 600, color: "#94A3B8", marginBottom: "8px", letterSpacing: "0.05em" }}>CONFIGURATION</div>
          <button onClick={() => navigate("ai-settings")}
            className="w-full flex items-center gap-3 px-4 py-3.5 text-left rounded-2xl transition-all hover:bg-slate-50"
            style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
            <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ background: "#F0FDF4" }}>
              <Building2 size={15} style={{ color: "#15803D" }} />
            </div>
            <div className="flex-1">
              <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }}>AI Engine Settings</div>
              <div style={{ fontSize: "11px", color: "#94A3B8" }}>Configure AI provider & API keys</div>
            </div>
            <ChevronRight size={15} style={{ color: "#CBD5E1" }} />
          </button>
        </div>

        {/* Language */}
        <div className="mb-5">
          <div style={{ fontSize: "11px", fontWeight: 600, color: "#94A3B8", marginBottom: "8px", letterSpacing: "0.05em" }}
            className="flex items-center gap-2">
            <Globe size={12} />
            LANGUAGE &amp; TRANSLATION
          </div>
          <div className="rounded-2xl p-4" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
            <p style={{ fontSize: "11px", color: "#94A3B8", marginBottom: "12px" }}>
              The entire app interface will be translated via Google Translate.
            </p>
            <div className="grid grid-cols-2 gap-2">
              {GT_LANGUAGES.map(({ label, code, flag }) => (
                <button
                  key={label}
                  onClick={() => handleLanguageChange(label, code)}
                  className="flex items-center gap-2 px-3 py-2.5 rounded-xl transition-all text-left"
                  style={{
                    background: lang === label ? "#15803D" : "#F8FAFC",
                    color: lang === label ? "white" : "#374151",
                    border: lang === label ? "2px solid #15803D" : "1.5px solid #E2E8F0",
                    fontSize: "12px",
                    fontWeight: lang === label ? 600 : 400,
                  }}
                >
                  <span style={{ fontSize: "16px" }}>{flag}</span>
                  <span>{label}</span>
                  {lang === label && (
                    <Check size={12} className="ml-auto" />
                  )}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Sign Out */}
        <button
          onClick={onLogout}
          className="w-full flex items-center justify-center gap-2 py-4 rounded-2xl transition-all hover:bg-red-50"
          style={{ background: "white", border: "1.5px solid #FCA5A5", color: "#EF4444", fontSize: "14px", fontWeight: 600 }}
        >
          <LogOut size={16} />
          Sign Out
        </button>

        <p className="text-center mt-6" style={{ fontSize: "11px", color: "#CBD5E1" }}>
          MediaForge v1.0.0 · Upload Once. Create Everywhere.
        </p>
      </div>
    </div>
  );
}

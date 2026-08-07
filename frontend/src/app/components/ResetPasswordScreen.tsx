import { useState, useEffect } from "react";
import { NavigateFn } from "../App";
import { Lock, Eye, EyeOff, CheckCircle2, AlertCircle, Loader2, FolderOpen } from "lucide-react";
import { api, ApiError } from "../../lib/api";

interface Props {
  navigate: NavigateFn;
  params?: { token?: string };
}

export function ResetPasswordScreen({ navigate, params }: Props) {
  const [token, setToken] = useState(params?.token || "");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState<{ ok: boolean; msg: string } | null>(null);

  // Parse token from URL search params on mount
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const urlToken = params.get("token");
    if (urlToken) setToken(urlToken);
  }, []);

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) {
      setStatus({ ok: false, msg: "Reset token is missing. Please use the link from your email." });
      return;
    }
    if (password.length < 8) {
      setStatus({ ok: false, msg: "Password must be at least 8 characters." });
      return;
    }
    if (password !== confirm) {
      setStatus({ ok: false, msg: "Passwords do not match." });
      return;
    }
    setLoading(true);
    setStatus(null);
    try {
      const res = await api.resetPassword(token, password);
      setStatus({ ok: true, msg: res.message || "Password reset successfully!" });
      setTimeout(() => navigate("signin"), 2500);
    } catch (err) {
      if (err instanceof ApiError) {
        setStatus({ ok: false, msg: err.message || "Reset failed. The link may have expired." });
      } else {
        setStatus({ ok: false, msg: "Reset failed. Please request a new link." });
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center p-6" style={{ fontFamily: "'Inter', sans-serif" }}>
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="flex items-center justify-center gap-2 mb-8">
          <div className="w-8 h-8 rounded-lg bg-emerald-700 flex items-center justify-center text-white">
            <FolderOpen className="w-4 h-4" />
          </div>
          <span className="font-bold text-lg text-white">MediaForge</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-2xl">
          <h1 className="text-xl font-bold text-white mb-2">Set New Password</h1>
          <p className="text-slate-400 text-sm mb-6">
            Enter your new password below. Make sure it's at least 8 characters.
          </p>

          <form onSubmit={handleReset} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                New Password <span className="text-emerald-500">*</span>
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
                <input
                  type={showPw ? "text" : "password"}
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder="At least 8 characters"
                  className="w-full pl-10 pr-12 py-3 rounded-xl bg-slate-950 border border-slate-800 text-white placeholder-slate-500 text-sm focus:outline-none focus:border-emerald-600"
                  required
                />
                <button type="button" onClick={() => setShowPw(v => !v)}
                  className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300">
                  {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                Confirm Password <span className="text-emerald-500">*</span>
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
                <input
                  type={showPw ? "text" : "password"}
                  value={confirm}
                  onChange={e => setConfirm(e.target.value)}
                  placeholder="Repeat your new password"
                  className="w-full pl-10 pr-4 py-3 rounded-xl bg-slate-950 border border-slate-800 text-white placeholder-slate-500 text-sm focus:outline-none focus:border-emerald-600"
                  required
                />
              </div>
            </div>

            {status && (
              <div className={`p-3 rounded-xl text-xs flex items-center gap-2 border ${status.ok ? "bg-emerald-950/60 text-emerald-300 border-emerald-800" : "bg-red-950/60 text-red-300 border-red-800"}`}>
                {status.ok ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
                <span>{status.msg}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading || !password || !confirm}
              className="w-full py-3.5 rounded-xl text-sm font-semibold text-white bg-emerald-700 hover:bg-emerald-600 transition-colors disabled:opacity-50 flex items-center justify-center gap-2 mt-2"
            >
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              {loading ? "Resetting…" : "Reset Password"}
            </button>
          </form>

          <button
            onClick={() => navigate("signin")}
            className="w-full mt-4 text-xs text-slate-500 hover:text-slate-300 text-center"
          >
            Back to Sign In
          </button>
        </div>
      </div>
    </div>
  );
}

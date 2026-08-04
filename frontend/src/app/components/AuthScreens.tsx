import { useState } from "react";
import { NavigateFn } from "../App";
import {
  Eye,
  EyeOff,
  ArrowLeft,
  Loader2,
  Sparkles,
  Mail,
  Lock,
  User as UserIcon,
  Building2,
  CheckCircle2,
  ShieldCheck,
  Zap,
  Star,
  Radio,
  Video,
  Mic
} from "lucide-react";
import { api, ApiError } from "../../lib/api";
import type { User } from "../../lib/types";

interface Props {
  mode: "signin" | "signup";
  navigate: NavigateFn;
  onAuthSuccess: (user: User) => void;
}

const accountTypes = ["NGO", "Business", "School", "Church", "Creator", "Other"];

export function AuthScreens({ mode, navigate, onAuthSuccess }: Props) {
  const [showPassword, setShowPassword] = useState(false);
  const [selectedType, setSelectedType] = useState("NGO");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [org, setOrg] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setError(null);
    if (!email || !password || (mode === "signup" && !name)) {
      setError("Please fill in all required fields.");
      return;
    }
    setLoading(true);
    try {
      if (mode === "signup") {
        await api.register(name, email, password);
        await api.login(email, password);
      } else {
        await api.login(email, password);
      }
      const me = await api.getMe();
      onAuthSuccess(me);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message || "Authentication error.");
      } else {
        setError("Authentication failed. Please check your credentials.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans flex flex-col lg:flex-row">
      {/* ── Left Column: Auth Form Container ───────────────────────────────── */}
      <div className="w-full lg:w-1/2 flex flex-col justify-between p-6 sm:p-12 lg:p-16 max-w-2xl mx-auto lg:mx-0">
        <div>
          {/* Top navigation */}
          <div className="flex items-center justify-between mb-10">
            <button
              onClick={() => navigate("welcome")}
              className="inline-flex items-center gap-2 text-sm font-semibold text-slate-400 hover:text-white transition-colors group"
            >
              <ArrowLeft className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
              <span>Back to Home</span>
            </button>

            <div className="flex items-center gap-2.5 cursor-pointer" onClick={() => navigate("welcome")}>
              <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-emerald-600 to-teal-500 flex items-center justify-center shadow-md">
                <Sparkles className="w-4 h-4 text-white" />
              </div>
              <span className="font-extrabold text-lg tracking-tight text-white">MediaForge</span>
            </div>
          </div>

          {/* Mode Switcher Pill */}
          <div className="inline-flex p-1 rounded-xl bg-slate-900 border border-slate-800 mb-8 w-full sm:w-auto">
            <button
              onClick={() => navigate("signin")}
              className={`flex-1 sm:flex-none px-6 py-2 rounded-lg text-sm font-semibold transition-all ${
                mode === "signin"
                  ? "bg-emerald-500 text-slate-950 shadow-md"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Sign In
            </button>
            <button
              onClick={() => navigate("signup")}
              className={`flex-1 sm:flex-none px-6 py-2 rounded-lg text-sm font-semibold transition-all ${
                mode === "signup"
                  ? "bg-emerald-500 text-slate-950 shadow-md"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Create Account
            </button>
          </div>

          {/* Header titles */}
          <h1 className="text-3xl font-extrabold text-white tracking-tight mb-2">
            {mode === "signin" ? "Welcome Back to MediaForge" : "Create Your AI Studio Account"}
          </h1>
          <p className="text-slate-400 text-sm mb-8">
            {mode === "signin"
              ? "Access your AI workspace, project library, and voice studio."
              : "Start converting raw media into podcasts, videos, and social content."}
          </p>

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "signup" && (
              <>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                    Full Name <span className="text-emerald-400">*</span>
                  </label>
                  <div className="relative">
                    <UserIcon className="w-4 h-4 absolute left-4 top-1/2 -translate-y-1/2 text-slate-500" />
                    <input
                      type="text"
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="Jerome Mwangi"
                      className="w-full pl-11 pr-4 py-3.5 rounded-xl bg-slate-900/90 border border-slate-800 text-white placeholder-slate-500 text-sm focus:outline-none focus:border-emerald-500 transition-colors"
                      required
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                    Organization / Project Name
                  </label>
                  <div className="relative">
                    <Building2 className="w-4 h-4 absolute left-4 top-1/2 -translate-y-1/2 text-slate-500" />
                    <input
                      type="text"
                      value={org}
                      onChange={(e) => setOrg(e.target.value)}
                      placeholder="Hope Foundation"
                      className="w-full pl-11 pr-4 py-3.5 rounded-xl bg-slate-900/90 border border-slate-800 text-white placeholder-slate-500 text-sm focus:outline-none focus:border-emerald-500 transition-colors"
                    />
                  </div>
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                Email Address <span className="text-emerald-400">*</span>
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 absolute left-4 top-1/2 -translate-y-1/2 text-slate-500" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="jerome@hopefoundation.org"
                  className="w-full pl-11 pr-4 py-3.5 rounded-xl bg-slate-900/90 border border-slate-800 text-white placeholder-slate-500 text-sm focus:outline-none focus:border-emerald-500 transition-colors"
                  required
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between items-center mb-2">
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Password <span className="text-emerald-400">*</span>
                </label>
                {mode === "signin" && (
                  <a href="#" onClick={(e) => { e.preventDefault(); alert("Please contact your workspace administrator to reset password."); }} className="text-xs font-semibold text-emerald-400 hover:underline">
                    Forgot password?
                  </a>
                )}
              </div>
              <div className="relative">
                <Lock className="w-4 h-4 absolute left-4 top-1/2 -translate-y-1/2 text-slate-500" />
                <input
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-11 pr-12 py-3.5 rounded-xl bg-slate-900/90 border border-slate-800 text-white placeholder-slate-500 text-sm focus:outline-none focus:border-emerald-500 transition-colors"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {mode === "signup" && (
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                  Select Account Type
                </label>
                <div className="grid grid-cols-3 gap-2">
                  {accountTypes.map((type) => (
                    <button
                      type="button"
                      key={type}
                      onClick={() => setSelectedType(type)}
                      className={`py-2.5 px-3 rounded-xl text-xs font-semibold transition-all border ${
                        selectedType === type
                          ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/50"
                          : "bg-slate-900 text-slate-400 border-slate-800 hover:bg-slate-800"
                      }`}
                    >
                      {type}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {error && (
              <div className="p-3.5 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-xs font-medium flex items-center gap-2">
                <span>⚠️ {error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-4 rounded-xl text-sm font-bold text-slate-950 bg-emerald-400 hover:bg-emerald-300 transition-all shadow-lg shadow-emerald-950 flex items-center justify-center gap-2 mt-4"
            >
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              <span>{mode === "signin" ? "Sign In to Workspace" : "Create Free Account"}</span>
            </button>
          </form>

          {/* Social Divider */}
          <div className="flex items-center gap-4 my-6">
            <div className="flex-1 h-px bg-slate-800" />
            <span className="text-xs text-slate-500 uppercase tracking-wider font-semibold">or</span>
            <div className="flex-1 h-px bg-slate-800" />
          </div>

          {/* Google Sign In Button */}
          <button
            type="button"
            onClick={() => alert("Google OAuth integration is enabled in production mode via backend settings.")}
            className="w-full py-3.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-200 text-sm font-semibold transition-all flex items-center justify-center gap-3"
          >
            <svg className="w-4 h-4" viewBox="0 0 24 24">
              <path
                fill="#EA4335"
                d="M12 5c1.6 0 3 .6 4.1 1.6l3.1-3.1C17.3 1.7 14.8 1 12 1 7.5 1 3.7 3.6 1.9 7.3l3.7 2.9C6.5 7.3 9 5 12 5z"
              />
              <path
                fill="#4285F4"
                d="M23.5 12.3c0-.8-.1-1.6-.2-2.3H12v4.5h6.5c-.3 1.5-1.1 2.8-2.4 3.7l3.7 2.9c2.2-2 3.7-5 3.7-8.8z"
              />
              <path
                fill="#FBBC05"
                d="M5.6 14.8c-.2-.7-.4-1.5-.4-2.3s.2-1.6.4-2.3L1.9 7.3C.7 9.7 0 10.8 0 12s.7 2.3 1.9 4.7l3.7-2.9z"
              />
              <path
                fill="#34A853"
                d="M12 23c3.2 0 6-1.1 8-3l-3.7-2.9c-1.1.7-2.5 1.2-4.3 1.2-3 0-5.5-2.3-6.4-5.2L1.9 16C3.7 19.7 7.5 23 12 23z"
              />
            </svg>
            <span>Continue with Google</span>
          </button>
        </div>

        <p className="text-xs text-slate-500 text-center mt-8">
          By continuing, you agree to MediaForge Terms of Service and Privacy Policy.
        </p>
      </div>

      {/* ── Right Column: Visual Showcase Panel ───────────────────────────── */}
      <div className="hidden lg:flex w-1/2 bg-gradient-to-br from-slate-900 via-emerald-950 to-slate-950 border-l border-slate-800 p-12 flex-col justify-between relative overflow-hidden">
        {/* Glow lights */}
        <div className="absolute top-10 right-10 w-96 h-96 bg-emerald-500/10 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute bottom-10 left-10 w-96 h-96 bg-teal-500/10 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 text-xs font-semibold mb-6">
            <Zap className="w-3.5 h-3.5 text-emerald-400" />
            <span>AI Production Suite</span>
          </div>

          <h2 className="text-3xl font-extrabold text-white tracking-tight leading-tight mb-4">
            Turn Any Content Into <br />
            <span className="text-emerald-400">High-Impact Media</span>
          </h2>
          <p className="text-slate-300 text-sm leading-relaxed max-w-md">
            Join thousands of storytellers using MediaForge to automate transcription, voice cloning, video trimming, and social publishing.
          </p>
        </div>

        {/* Floating Glass Showcase Cards */}
        <div className="relative z-10 space-y-4 my-8">
          <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800/80 backdrop-blur-xl shadow-xl flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
                <Radio className="w-4 h-4" />
              </div>
              <div>
                <span className="font-bold text-white text-xs block">Podcast Episode Generated</span>
                <span className="text-[11px] text-slate-400">12m 30s • 2 Hosts Synthesized</span>
              </div>
            </div>
            <span className="text-[10px] font-semibold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded">Ready</span>
          </div>

          <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800/80 backdrop-blur-xl shadow-xl flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-teal-500/10 border border-teal-500/30 flex items-center justify-center text-teal-400">
                <Mic className="w-4 h-4" />
              </div>
              <div>
                <span className="font-bold text-white text-xs block">Studio Voice TTS</span>
                <span className="text-[11px] text-slate-400">Kokoro AI • Human Quality</span>
              </div>
            </div>
            <span className="text-[10px] font-semibold text-teal-400 bg-teal-500/10 px-2 py-0.5 rounded">Active</span>
          </div>

          <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800/80 backdrop-blur-xl shadow-xl flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-purple-500/10 border border-purple-500/30 flex items-center justify-center text-purple-400">
                <Video className="w-4 h-4" />
              </div>
              <div>
                <span className="font-bold text-white text-xs block">1080p Documentary Render</span>
                <span className="text-[11px] text-slate-400">Auto Subtitles & 16:9 Frame</span>
              </div>
            </div>
            <span className="text-[10px] font-semibold text-purple-400 bg-purple-500/10 px-2 py-0.5 rounded">Rendered</span>
          </div>
        </div>

        {/* Testimonial Quote */}
        <div className="relative z-10 p-6 rounded-2xl bg-slate-900/60 border border-slate-800/60 backdrop-blur-md">
          <div className="flex items-center gap-1 text-emerald-400 mb-2">
            {[...Array(5)].map((_, i) => (
              <Star key={i} className="w-3.5 h-3.5 fill-current" />
            ))}
          </div>
          <p className="text-xs text-slate-300 italic leading-relaxed mb-3">
            "MediaForge transformed our non-profit's content workflow. We turn raw interview recordings into polished documentary reels in under 10 minutes."
          </p>
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-full bg-emerald-600 flex items-center justify-center text-white text-[10px] font-bold">
              SJ
            </div>
            <div>
              <span className="text-xs font-bold text-white block">Sarah Jenkins</span>
              <span className="text-[10px] text-slate-400">Communications Director, Hope Foundation</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

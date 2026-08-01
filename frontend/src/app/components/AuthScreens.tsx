import { useState } from "react";
import { NavigateFn } from "../App";
import { Eye, EyeOff, ArrowLeft, Chrome, Loader2 } from "lucide-react";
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

  const handleSubmit = async () => {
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
        setError(err.status === 0 ? err.message : err.message);
      } else {
        setError("Authentication failed. Check your credentials.");
      }
    } finally {
      setLoading(false);
    }
  };

  const inputStyle = {
    width: "100%", padding: "14px 16px", borderRadius: "12px",
    border: "1.5px solid #E2E8F0", fontSize: "14px", color: "#0F172A",
    background: "white", outline: "none", fontFamily: "'Inter', sans-serif"
  };
  const labelStyle = { fontSize: "13px", fontWeight: 500, color: "#334155", marginBottom: "6px", display: "block" };

  return (
    <div className="min-h-screen flex flex-col px-6 py-8" style={{ background: "#F8FAFC", fontFamily: "'Inter', sans-serif" }}>
      <button
        onClick={() => navigate("welcome")}
        className="flex items-center gap-2 mb-8 w-fit"
        style={{ color: "#64748B", fontSize: "14px", fontWeight: 500 }}
      >
        <ArrowLeft size={16} />
        Back
      </button>

      <div className="flex items-center gap-3 mb-8">
        <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ background: "#15803D" }}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path d="M4 4h6v6H4V4zm10 0h6v6h-6V4zM4 14h6v6H4v-6zm10 4h2v-4h-2v4zm4-4v2h-2v2h4v-4h-2z" fill="white"/>
          </svg>
        </div>
        <div style={{ fontWeight: 800, fontSize: "18px", color: "#0F172A" }}>MediaForge</div>
      </div>

      <h1 style={{ fontWeight: 700, fontSize: "24px", color: "#0F172A", letterSpacing: "-0.3px", marginBottom: "6px" }}>
        {mode === "signin" ? "Welcome back" : "Create your account"}
      </h1>
      <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "28px" }}>
        {mode === "signin" ? "Sign in to your MediaForge workspace" : "Start creating professional content today"}
      </p>

      <div className="flex flex-col gap-4">
        {mode === "signup" && (
          <>
            <div>
              <label style={labelStyle}>Full Name</label>
              <input
                value={name}
                onChange={e => setName(e.target.value)}
                placeholder="Jerome Mwangi"
                style={inputStyle}
              />
            </div>
            <div>
              <label style={labelStyle}>Organization</label>
              <input
                value={org}
                onChange={e => setOrg(e.target.value)}
                placeholder="Hope Foundation"
                style={inputStyle}
              />
            </div>
          </>
        )}

        <div>
          <label style={labelStyle}>Email address</label>
          <input
            type="email"
            value={email}
            onChange={e => setEmail(e.target.value)}
            placeholder="jerome@hopefoundation.org"
            style={inputStyle}
          />
        </div>

        <div>
          <div className="flex justify-between items-center mb-1.5">
            <label style={labelStyle}>Password</label>
            {mode === "signin" && (
              <button style={{ fontSize: "13px", color: "#15803D", fontWeight: 500 }}>Forgot password?</button>
            )}
          </div>
          <div style={{ position: "relative" }}>
            <input
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="••••••••"
              style={{ ...inputStyle, paddingRight: "48px" }}
            />
            <button
              onClick={() => setShowPassword(!showPassword)}
              className="absolute right-3 top-1/2 -translate-y-1/2"
              style={{ color: "#94A3B8" }}
            >
              {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>
        </div>

        {mode === "signup" && (
          <div>
            <label style={labelStyle}>Account Type</label>
            <div className="grid grid-cols-3 gap-2">
              {accountTypes.map(type => (
                <button
                  key={type}
                  onClick={() => setSelectedType(type)}
                  className="py-2.5 px-3 rounded-xl transition-all"
                  style={{
                    fontSize: "13px", fontWeight: 500,
                    background: selectedType === type ? "#F0FDF4" : "white",
                    border: selectedType === type ? "1.5px solid #15803D" : "1.5px solid #E2E8F0",
                    color: selectedType === type ? "#15803D" : "#64748B"
                  }}
                >
                  {type}
                </button>
              ))}
            </div>
          </div>
        )}

        {error && (
          <div className="p-3 rounded-xl" style={{ background: "#FEF2F2", color: "#B91C1C", fontSize: "13px" }}>
            {error}
          </div>
        )}

        <button
          onClick={handleSubmit}
          disabled={loading}
          className="w-full py-4 rounded-2xl text-white transition-all hover:opacity-90 shadow-md mt-2 flex items-center justify-center gap-2"
          style={{ background: loading ? "#86EFAC" : "#15803D", fontWeight: 600, fontSize: "15px" }}
        >
          {loading && <Loader2 size={18} className="animate-spin" />}
          {mode === "signin" ? "Sign In" : "Create Account"}
        </button>

        <div className="flex items-center gap-3 my-1">
          <div className="flex-1 h-px" style={{ background: "#E2E8F0" }} />
          <span style={{ fontSize: "12px", color: "#94A3B8" }}>or</span>
          <div className="flex-1 h-px" style={{ background: "#E2E8F0" }} />
        </div>

        <button
          className="w-full py-4 rounded-2xl flex items-center justify-center gap-3 transition-all hover:bg-muted"
          style={{ background: "white", border: "1.5px solid #E2E8F0", fontWeight: 500, fontSize: "14px", color: "#334155" }}
        >
          <Chrome size={18} />
          Continue with Google
        </button>
      </div>

      <p className="text-center mt-8" style={{ fontSize: "14px", color: "#64748B" }}>
        {mode === "signin" ? "Don't have an account? " : "Already have an account? "}
        <button
          onClick={() => navigate(mode === "signin" ? "signup" : "signin")}
          style={{ color: "#15803D", fontWeight: 600 }}
        >
          {mode === "signin" ? "Create Account" : "Sign In"}
        </button>
      </p>
    </div>
  );
}

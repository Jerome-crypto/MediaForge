import { NavigateFn } from "../App";
import { Play, FileText, Mic, Video, Image, ArrowRight } from "lucide-react";

interface Props { navigate: NavigateFn; }

function TransformIllustration() {
  const inputs = [
    { icon: Video, label: "Video", color: "#15803D" },
    { icon: Mic, label: "Audio", color: "#10B981" },
    { icon: Image, label: "Photos", color: "#D97706" },
    { icon: FileText, label: "Docs", color: "#334155" },
  ];
  const outputs = [
    { label: "Podcast", color: "#15803D" },
    { label: "Documentary", color: "#10B981" },
    { label: "Social Content", color: "#D97706" },
    { label: "Story Video", color: "#334155" },
  ];

  return (
    <div className="relative flex flex-col items-center gap-4 py-6">
      <div className="flex gap-3 justify-center flex-wrap">
        {inputs.map((item) => {
          const Icon = item.icon;
          return (
            <div key={item.label} className="flex flex-col items-center gap-1.5">
              <div className="w-12 h-12 rounded-2xl flex items-center justify-center shadow-sm" style={{ background: item.color + "18", border: `1.5px solid ${item.color}30` }}>
                <Icon size={20} style={{ color: item.color }} />
              </div>
              <span style={{ fontSize: "10px", color: "#64748B", fontWeight: 500 }}>{item.label}</span>
            </div>
          );
        })}
      </div>

      <div className="flex flex-col items-center gap-1">
        <div className="w-0.5 h-4 rounded-full" style={{ background: "#E2E8F0" }} />
        <div className="w-10 h-10 rounded-2xl flex items-center justify-center shadow-md" style={{ background: "#15803D" }}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z" fill="white"/>
          </svg>
        </div>
        <div style={{ fontSize: "11px", color: "#15803D", fontWeight: 600 }}>AI Engine</div>
        <div className="w-0.5 h-4 rounded-full" style={{ background: "#E2E8F0" }} />
      </div>

      <div className="flex gap-2 justify-center flex-wrap">
        {outputs.map((item) => (
          <div key={item.label} className="px-3 py-1.5 rounded-full text-white shadow-sm" style={{ background: item.color, fontSize: "11px", fontWeight: 500 }}>
            {item.label}
          </div>
        ))}
      </div>
    </div>
  );
}

export function WelcomeScreen({ navigate }: Props) {
  return (
    <div className="min-h-screen flex flex-col items-center justify-between px-6 py-8 md:py-16" style={{ background: "#F8FAFC", fontFamily: "'Inter', sans-serif" }}>
      {/* Logo */}
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-2xl flex items-center justify-center shadow-md" style={{ background: "#15803D" }}>
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
            <path d="M4 4h6v6H4V4zm10 0h6v6h-6V4zM4 14h6v6H4v-6zm10 4h2v-4h-2v4zm4-4v2h-2v2h4v-4h-2z" fill="white"/>
          </svg>
        </div>
        <div>
          <div style={{ fontWeight: 800, fontSize: "20px", color: "#0F172A", letterSpacing: "-0.3px" }}>MediaForge</div>
          <div style={{ fontSize: "11px", color: "#64748B", fontWeight: 500 }}>Upload Once. Create Everywhere.</div>
        </div>
      </div>

      {/* Center Content */}
      <div className="flex-1 flex flex-col items-center justify-center max-w-sm w-full">
        <TransformIllustration />

        <div className="text-center mt-6 mb-2">
          <h1 style={{ fontWeight: 800, fontSize: "28px", color: "#0F172A", lineHeight: 1.2, letterSpacing: "-0.5px" }}>
            Your AI Content<br />Production Studio
          </h1>
        </div>
        <p className="text-center mt-3" style={{ color: "#64748B", fontSize: "14px", lineHeight: 1.6, maxWidth: "300px" }}>
          Transform videos, photos, audio and reports into podcasts, stories, documentaries and social content.
        </p>

        <div className="w-full mt-8 flex flex-col gap-3">
          <button
            onClick={() => navigate("signup")}
            className="w-full py-4 rounded-2xl text-white transition-all hover:opacity-90 active:scale-98 flex items-center justify-center gap-2 shadow-md"
            style={{ background: "#15803D", fontWeight: 600, fontSize: "15px" }}
          >
            Get Started
            <ArrowRight size={16} />
          </button>
          <button
            onClick={() => navigate("signin")}
            className="w-full py-4 rounded-2xl transition-all hover:bg-muted flex items-center justify-center gap-2"
            style={{ background: "white", border: "1.5px solid #E2E8F0", fontWeight: 600, fontSize: "15px", color: "#334155" }}
          >
            Sign In
          </button>
        </div>

        <div className="mt-8 flex flex-wrap gap-4 justify-center">
          {["NGOs", "Schools", "Creators", "Churches", "Businesses"].map(label => (
            <div key={label} className="px-3 py-1 rounded-full" style={{ background: "#F0FDF4", color: "#15803D", fontSize: "12px", fontWeight: 500 }}>
              {label}
            </div>
          ))}
        </div>
      </div>

      <p style={{ fontSize: "12px", color: "#94A3B8" }}>
        Empowering storytellers everywhere
      </p>
    </div>
  );
}

import { useState } from "react";
import { NavigateFn } from "../App";
import {
  Download, Share2, Copy, Check, Play, Pause,
  ChevronLeft, FileText, Video, Mic, Image, Package, ArrowDownToLine
} from "lucide-react";

interface Props { navigate: NavigateFn; params?: any; }

const tabs = [
  { id: "overview", label: "Overview", icon: Package },
  { id: "video", label: "Video", icon: Video },
  { id: "podcast", label: "Podcast", icon: Mic },
  { id: "content", label: "Content", icon: FileText },
  { id: "assets", label: "Assets", icon: Image },
  { id: "exports", label: "Exports", icon: ArrowDownToLine },
];

const socialPosts = [
  {
    platform: "Facebook",
    emoji: "📘",
    color: "#1877F2",
    text: "We are proud to share our 2024 Annual Impact Report. This year, Hope Foundation reached 1,247 individuals across 3 counties, providing education, healthcare, and livelihood support. Every contribution made this possible. Thank you for believing in people. 💚 #HopeFoundation #Impact2024",
  },
  {
    platform: "LinkedIn",
    emoji: "💼",
    color: "#0A66C2",
    text: "Announcing our 2024 Impact Report: 1,247 lives transformed. Our team worked tirelessly across Nairobi, Mombasa, and Kisumu to deliver integrated support programmes. Read the full report to see how your support created measurable, lasting change.",
  },
  {
    platform: "Twitter / X",
    emoji: "𝕏",
    color: "#0F172A",
    text: "Our 2024 Impact Report is here 🎉\n✅ 1,247 people reached\n✅ 3 counties\n✅ Education + Health + Livelihoods\n\nThank you to every donor, partner, and volunteer. #Impact2024 #NGO",
  },
  {
    platform: "Blog Article",
    emoji: "📝",
    color: "#D97706",
    text: "Hope Foundation 2024: A Year of Transformation\n\nWhat does transformation look like? For Amina, it was her first year of secondary school. For David, it was stable income after joining our livelihood programme. For the Mombasa community, it was a new health clinic serving 400 families...",
  },
];

const assets = [
  { name: "interview-footage.mp4", type: "Video", size: "234 MB", emoji: "🎬" },
  { name: "field-photos.zip", type: "Images", size: "45 MB", emoji: "🖼️" },
  { name: "report-2024.pdf", type: "Document", size: "2.1 MB", emoji: "📄" },
  { name: "generated-narration.mp3", type: "Audio", size: "18 MB", emoji: "🎙️", generated: true },
  { name: "impact-story-video.mp4", type: "Video", size: "312 MB", emoji: "🎬", generated: true },
  { name: "social-posts-bundle.zip", type: "Package", size: "4 MB", emoji: "📦", generated: true },
];

const exportFormats = [
  { label: "Story Video — 1080p MP4", size: "312 MB", icon: "🎬" },
  { label: "Story Video — 720p MP4", size: "145 MB", icon: "🎬" },
  { label: "Short Clips — 9:16 Vertical", size: "78 MB", icon: "📱" },
  { label: "Podcast — MP3 192kbps", size: "18 MB", icon: "🎙️" },
  { label: "Podcast — WAV Lossless", size: "86 MB", icon: "🎙️" },
  { label: "Social Bundle — ZIP", size: "4 MB", icon: "📦" },
];

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      onClick={() => { navigator.clipboard?.writeText(text).catch(() => {}); setCopied(true); setTimeout(() => setCopied(false), 2000); }}
      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition-all"
      style={{ background: copied ? "#F0FDF4" : "#F1F5F9", fontSize: "11px", fontWeight: 600, color: copied ? "#15803D" : "#64748B" }}
    >
      {copied ? <Check size={12} /> : <Copy size={12} />}
      {copied ? "Copied!" : "Copy"}
    </button>
  );
}

export function ProjectWorkspace({ navigate, params }: Props) {
  const [activeTab, setActiveTab] = useState("overview");
  const [isPlaying, setIsPlaying] = useState(false);
  const [audioProgress, setAudioProgress] = useState(34);
  const projectName = params?.projectName || params?.project?.name || "Hope Foundation Annual Report 2024";

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Header */}
      <div className="bg-white border-b border-border px-4 pt-5 pb-0 sticky top-0 z-10">
        <div className="flex items-start gap-3 mb-4">
          <button onClick={() => navigate("library")} className="mt-0.5 p-1 -ml-1">
            <ChevronLeft size={20} style={{ color: "#64748B" }} />
          </button>
          <div className="flex-1 min-w-0">
            <div style={{ fontSize: "11px", color: "#64748B", fontWeight: 500, marginBottom: "2px" }}>Documentary · Jun 12, 2025</div>
            <h1 style={{ fontWeight: 700, fontSize: "16px", color: "#0F172A", lineHeight: 1.3 }} className="truncate">{projectName}</h1>
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full mt-1.5" style={{ background: "#F0FDF4", color: "#15803D", fontSize: "10px", fontWeight: 600 }}>
              <span className="w-1.5 h-1.5 rounded-full bg-green-500 inline-block" />
              Completed
            </span>
          </div>
          <button className="p-2 rounded-xl" style={{ background: "#F1F5F9" }}>
            <Share2 size={16} style={{ color: "#64748B" }} />
          </button>
        </div>

        {/* Tabs */}
        <div className="flex gap-0 overflow-x-auto" style={{ scrollbarWidth: "none" }}>
          {tabs.map(tab => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className="flex items-center gap-1.5 px-3 py-2.5 whitespace-nowrap transition-all shrink-0"
                style={{
                  fontSize: "12px", fontWeight: isActive ? 600 : 400,
                  color: isActive ? "#15803D" : "#64748B",
                  borderBottom: isActive ? "2px solid #15803D" : "2px solid transparent",
                }}
              >
                <Icon size={13} />
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto px-4 py-5">

        {/* Overview */}
        {activeTab === "overview" && (
          <div className="flex flex-col gap-4">
            <div className="rounded-2xl p-5" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
              <h2 style={{ fontWeight: 600, fontSize: "14px", color: "#0F172A", marginBottom: "12px" }}>Generated Outputs</h2>
              <div className="grid grid-cols-2 gap-3">
                {[
                  { label: "Story Video", desc: "5:24 min · 1080p", emoji: "🎬", ready: true },
                  { label: "Podcast Episode", desc: "12:08 min · MP3", emoji: "🎙️", ready: true },
                  { label: "Social Posts", desc: "4 platforms", emoji: "📱", ready: true },
                  { label: "Blog Article", desc: "1,240 words", emoji: "📝", ready: true },
                  { label: "LinkedIn Post", desc: "Ready to publish", emoji: "💼", ready: true },
                  { label: "Transcript", desc: "Full text · PDF", emoji: "📄", ready: true },
                ].map(o => (
                  <div key={o.label} className="flex items-center gap-3 p-3 rounded-xl" style={{ background: "#F8FAFC", border: "1px solid #E2E8F0" }}>
                    <span style={{ fontSize: "20px" }}>{o.emoji}</span>
                    <div>
                      <div style={{ fontSize: "12px", fontWeight: 600, color: "#0F172A" }}>{o.label}</div>
                      <div style={{ fontSize: "10px", color: "#64748B" }}>{o.desc}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="rounded-2xl p-4" style={{ background: "#F0FDF4", border: "1.5px solid #BBF7D0" }}>
              <div style={{ fontSize: "13px", fontWeight: 600, color: "#15803D" }}>✅ All outputs ready</div>
              <div style={{ fontSize: "12px", color: "#064E3B", marginTop: "4px" }}>Generated in 4 minutes 22 seconds</div>
            </div>
          </div>
        )}

        {/* Video Tab */}
        {activeTab === "video" && (
          <div className="flex flex-col gap-4">
            <div className="rounded-2xl overflow-hidden aspect-video flex items-center justify-center relative" style={{ background: "#0F172A" }}>
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="text-6xl">🎬</div>
              </div>
              <button className="absolute inset-0 flex items-center justify-center">
                <div className="w-14 h-14 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center">
                  <Play size={24} color="white" />
                </div>
              </button>
              <div className="absolute bottom-3 left-3 right-3">
                <div className="w-full h-1 rounded-full bg-white/20">
                  <div className="h-1 rounded-full bg-white" style={{ width: "0%" }} />
                </div>
                <div className="flex justify-between mt-1.5" style={{ fontSize: "10px", color: "white" }}>
                  <span>0:00</span><span>5:24</span>
                </div>
              </div>
            </div>
            <div style={{ fontSize: "15px", fontWeight: 600, color: "#0F172A" }}>{projectName}</div>
            <div style={{ fontSize: "12px", color: "#64748B" }}>Documentary · 5 min 24 sec · 1080p · 312 MB</div>
            <div className="flex gap-2">
              {[
                { label: "Export", icon: ArrowDownToLine, primary: true },
                { label: "Download", icon: Download, primary: false },
                { label: "Share", icon: Share2, primary: false },
              ].map(btn => {
                const Icon = btn.icon;
                return (
                  <button
                    key={btn.label}
                    className="flex-1 flex items-center justify-center gap-2 py-3 rounded-xl transition-all"
                    style={{
                      background: btn.primary ? "#15803D" : "white",
                      color: btn.primary ? "white" : "#334155",
                      border: btn.primary ? "none" : "1.5px solid #E2E8F0",
                      fontSize: "13px", fontWeight: 600,
                    }}
                  >
                    <Icon size={14} />
                    {btn.label}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Podcast Tab */}
        {activeTab === "podcast" && (
          <div className="flex flex-col gap-4">
            <div className="rounded-2xl p-5" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
              <div className="flex items-center gap-4 mb-5">
                <div className="w-16 h-16 rounded-2xl flex items-center justify-center text-3xl shrink-0" style={{ background: "#F0FDF4" }}>🎙️</div>
                <div>
                  <div style={{ fontWeight: 700, fontSize: "15px", color: "#0F172A" }}>Ep. 1: A Year of Impact</div>
                  <div style={{ fontSize: "12px", color: "#64748B", marginTop: "2px" }}>Hope Foundation Podcast · 12 min 8 sec</div>
                  <div style={{ fontSize: "11px", color: "#10B981", fontWeight: 600, marginTop: "4px" }}>Professional Narrator · English</div>
                </div>
              </div>
              <div className="mb-4">
                <div className="w-full h-2 rounded-full mb-2" style={{ background: "#F1F5F9" }}>
                  <div className="h-2 rounded-full" style={{ width: `${audioProgress}%`, background: "#15803D" }} />
                </div>
                <div className="flex justify-between" style={{ fontSize: "11px", color: "#94A3B8" }}>
                  <span>4:07</span><span>12:08</span>
                </div>
              </div>
              <div className="flex items-center justify-center gap-6">
                <button style={{ color: "#64748B" }}>⏮</button>
                <button
                  onClick={() => setIsPlaying(p => !p)}
                  className="w-12 h-12 rounded-full flex items-center justify-center text-white shadow-md"
                  style={{ background: "#15803D" }}
                >
                  {isPlaying ? <Pause size={20} /> : <Play size={20} />}
                </button>
                <button style={{ color: "#64748B" }}>⏭</button>
              </div>
            </div>
            <div className="rounded-2xl p-4" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
              <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A", marginBottom: "10px" }}>Transcript</div>
              <p style={{ fontSize: "13px", color: "#334155", lineHeight: 1.7 }}>
                "Welcome to the Hope Foundation's 2024 Annual Impact Report podcast. This year, we journeyed across three counties — Nairobi, Mombasa, and Kisumu — meeting the individuals whose lives were transformed through your support. From Amina's first year of secondary school to David's new livelihood, every story is a testament to what community can achieve together..."
              </p>
              <button className="mt-3" style={{ fontSize: "12px", color: "#15803D", fontWeight: 600 }}>Read full transcript →</button>
            </div>
            <div className="flex gap-2">
              <button className="flex-1 flex items-center justify-center gap-2 py-3 rounded-xl" style={{ background: "#15803D", color: "white", fontSize: "13px", fontWeight: 600 }}>
                <Download size={14} /> Download MP3
              </button>
              <button className="flex-1 flex items-center justify-center gap-2 py-3 rounded-xl" style={{ background: "white", border: "1.5px solid #E2E8F0", color: "#334155", fontSize: "13px", fontWeight: 600 }}>
                <Share2 size={14} /> Share
              </button>
            </div>
          </div>
        )}

        {/* Content Tab */}
        {activeTab === "content" && (
          <div className="flex flex-col gap-4">
            {socialPosts.map(post => (
              <div key={post.platform} className="rounded-2xl p-4" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <span style={{ fontSize: "16px" }}>{post.emoji}</span>
                    <span style={{ fontSize: "13px", fontWeight: 600, color: "#0F172A" }}>{post.platform}</span>
                  </div>
                  <CopyButton text={post.text} />
                </div>
                <p style={{ fontSize: "13px", color: "#334155", lineHeight: 1.6, whiteSpace: "pre-line" }}>
                  {post.text.slice(0, 180)}{post.text.length > 180 ? "…" : ""}
                </p>
              </div>
            ))}
          </div>
        )}

        {/* Assets Tab */}
        {activeTab === "assets" && (
          <div className="flex flex-col gap-3">
            <div style={{ fontSize: "12px", fontWeight: 600, color: "#64748B", marginBottom: "4px" }}>UPLOADED FILES</div>
            {assets.filter(a => !a.generated).map(a => (
              <div key={a.name} className="flex items-center gap-3 p-3 rounded-2xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                <span style={{ fontSize: "22px" }}>{a.emoji}</span>
                <div className="flex-1 min-w-0">
                  <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }} className="truncate">{a.name}</div>
                  <div style={{ fontSize: "11px", color: "#64748B" }}>{a.type} · {a.size}</div>
                </div>
                <button style={{ color: "#94A3B8" }}><Download size={15} /></button>
              </div>
            ))}
            <div style={{ fontSize: "12px", fontWeight: 600, color: "#64748B", marginTop: "8px", marginBottom: "4px" }}>GENERATED FILES</div>
            {assets.filter(a => a.generated).map(a => (
              <div key={a.name} className="flex items-center gap-3 p-3 rounded-2xl" style={{ background: "#F0FDF4", border: "1.5px solid #BBF7D0" }}>
                <span style={{ fontSize: "22px" }}>{a.emoji}</span>
                <div className="flex-1 min-w-0">
                  <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }} className="truncate">{a.name}</div>
                  <div style={{ fontSize: "11px", color: "#15803D" }}>{a.type} · {a.size}</div>
                </div>
                <button style={{ color: "#15803D" }}><Download size={15} /></button>
              </div>
            ))}
          </div>
        )}

        {/* Exports Tab */}
        {activeTab === "exports" && (
          <div className="flex flex-col gap-3">
            <p style={{ fontSize: "13px", color: "#64748B", marginBottom: "4px" }}>Choose a format and resolution to download.</p>
            {exportFormats.map((fmt, i) => (
              <div key={i} className="flex items-center gap-3 p-4 rounded-2xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                <span style={{ fontSize: "20px" }}>{fmt.icon}</span>
                <div className="flex-1">
                  <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }}>{fmt.label}</div>
                  <div style={{ fontSize: "11px", color: "#64748B" }}>{fmt.size}</div>
                </div>
                <button className="flex items-center gap-1.5 px-3 py-2 rounded-xl" style={{ background: "#15803D", color: "white", fontSize: "12px", fontWeight: 600 }}>
                  <Download size={12} /> Get
                </button>
              </div>
            ))}
            <div style={{ fontSize: "12px", fontWeight: 600, color: "#64748B", marginTop: "8px", marginBottom: "4px" }}>EXPORT HISTORY</div>
            {[
              { label: "Story Video 1080p", date: "Jun 12, 2025 · 9:42 AM" },
              { label: "Podcast MP3", date: "Jun 12, 2025 · 9:50 AM" },
            ].map((h, i) => (
              <div key={i} className="flex items-center gap-3 p-3 rounded-xl" style={{ background: "#F8FAFC", border: "1px solid #E2E8F0" }}>
                <Check size={14} style={{ color: "#22C55E" }} />
                <div className="flex-1">
                  <div style={{ fontSize: "12px", fontWeight: 500, color: "#334155" }}>{h.label}</div>
                  <div style={{ fontSize: "10px", color: "#94A3B8" }}>{h.date}</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

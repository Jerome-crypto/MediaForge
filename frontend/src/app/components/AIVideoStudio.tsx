import { useEffect, useRef, useState } from "react";
import {
  Upload, Video, Scissors, Palette, Music, Type, ScanLine,
  CheckCircle2, ChevronRight, ChevronLeft, Loader2, AlertCircle,
  X, Download, Share2, FolderOpen, Sparkles, Play, FileVideo,
  Zap, Clock, Film
} from "lucide-react";
import { NavigateFn } from "../App";
import { api } from "../../lib/api";

interface Props { navigate: NavigateFn; }

type Step = 1 | 2 | 3 | 4;

interface AIFeature {
  id: string;
  icon: typeof Scissors;
  label: string;
  description: string;
  enabled: boolean;
  color: string;
  bg: string;
}

// ── Step indicator ────────────────────────────────────────────
const STEPS = [
  { n: 1 as Step, label: "Upload"    },
  { n: 2 as Step, label: "Configure" },
  { n: 3 as Step, label: "Processing"},
  { n: 4 as Step, label: "Results"   },
];

function StepBar({ current }: { current: Step }) {
  return (
    <div className="flex items-center justify-center gap-0 w-full max-w-md mx-auto">
      {STEPS.map((s, i) => {
        const done    = current > s.n;
        const active  = current === s.n;
        return (
          <div key={s.n} className="flex items-center flex-1">
            <div className="flex flex-col items-center gap-1 flex-1">
              <div
                className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold transition-all"
                style={{
                  background: done ? "#15803D" : active ? "#15803D" : "#E2E8F0",
                  color: done || active ? "white" : "#94A3B8",
                  boxShadow: active ? "0 0 0 4px #BBF7D040" : "none",
                }}
              >
                {done ? <CheckCircle2 size={14} /> : s.n}
              </div>
              <span
                className="text-[10px] font-semibold whitespace-nowrap"
                style={{ color: done || active ? "#15803D" : "#94A3B8" }}
              >
                {s.label}
              </span>
            </div>
            {i < STEPS.length - 1 && (
              <div
                className="h-0.5 flex-1 mt-[-12px] transition-all"
                style={{ background: current > s.n ? "#15803D" : "#E2E8F0" }}
              />
            )}
          </div>
        );
      })}
    </div>
  );
}

// ── Drag & Drop Upload zone ────────────────────────────────────
function UploadStep({
  onFile,
  onPickFromLibrary,
}: {
  onFile: (f: File) => void;
  onPickFromLibrary: () => void;
}) {
  const [dragging, setDragging] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files[0];
    if (f && f.type.startsWith("video/")) onFile(f);
  };

  const handleFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) onFile(f);
  };

  return (
    <div className="space-y-6">
      {/* Main drop zone */}
      <div
        onDragOver={e => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => fileRef.current?.click()}
        className="relative flex flex-col items-center justify-center gap-5 py-16 px-8 rounded-3xl border-2 border-dashed cursor-pointer transition-all"
        style={{
          borderColor: dragging ? "#15803D" : "#CBD5E1",
          background: dragging ? "#F0FDF4" : "white",
        }}
      >
        <div
          className="w-20 h-20 rounded-3xl flex items-center justify-center transition-all"
          style={{ background: dragging ? "#DCFCE7" : "#F1F5F9" }}
        >
          <Upload size={36} style={{ color: dragging ? "#15803D" : "#94A3B8" }} />
        </div>
        <div className="text-center">
          <p className="text-base font-bold text-slate-900 mb-1">
            {dragging ? "Drop your video here" : "Upload Raw Video"}
          </p>
          <p className="text-sm text-slate-400">
            Drag & drop or click to browse · MP4, MOV, AVI, WebM
          </p>
          <p className="text-xs text-slate-400 mt-1">Max 2GB · Min 30 seconds recommended</p>
        </div>
        <button
          className="px-6 py-2.5 rounded-2xl text-sm font-bold text-white transition-all hover:opacity-90"
          style={{ background: "#15803D" }}
        >
          Choose File
        </button>
        <input ref={fileRef} type="file" accept="video/*" className="hidden" onChange={handleFile} />
      </div>

      {/* Divider */}
      <div className="flex items-center gap-3">
        <div className="flex-1 h-px bg-slate-200" />
        <span className="text-xs font-semibold text-slate-400">or</span>
        <div className="flex-1 h-px bg-slate-200" />
      </div>

      {/* Pick from project library */}
      <button
        onClick={onPickFromLibrary}
        className="w-full flex items-center gap-4 p-4 rounded-2xl border transition-all hover:shadow-sm hover:border-emerald-200"
        style={{ background: "white", borderColor: "#E2E8F0" }}
      >
        <div className="w-12 h-12 rounded-2xl flex items-center justify-center" style={{ background: "#F0FDF4" }}>
          <FolderOpen size={22} style={{ color: "#15803D" }} />
        </div>
        <div className="flex-1 text-left min-w-0">
          <div className="text-sm font-bold text-slate-900 truncate">Pick from Project Library</div>
          <div className="text-xs text-slate-400">Select a video from your existing projects</div>
        </div>
        <ChevronRight size={18} style={{ color: "#CBD5E1" }} />
      </button>

      {/* Format tips */}
      <div className="grid grid-cols-3 gap-3">
        {[
          { label: "Raw Footage", desc: "Interviews, vlogs", icon: "🎬" },
          { label: "Recordings", desc: "Zoom, screen caps", icon: "💻" },
          { label: "Events",     desc: "Live footage",     icon: "🎤" },
        ].map(tip => (
          <div key={tip.label} className="p-3 rounded-2xl text-center" style={{ background: "#F8FAFC", border: "1.5px solid #E2E8F0" }}>
            <div className="text-2xl mb-1">{tip.icon}</div>
            <div className="text-xs font-bold text-slate-700">{tip.label}</div>
            <div className="text-[10px] text-slate-400 mt-0.5">{tip.desc}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── Configure Step ────────────────────────────────────────────
const DEFAULT_FEATURES: AIFeature[] = [
  { id: "cuts",     icon: Scissors,  label: "Smart Cuts",         description: "Remove silences, filler words & dead air automatically", enabled: true,  color: "#8B5CF6", bg: "#F5F3FF" },
  { id: "captions", icon: Type,      label: "Auto Captions",      description: "AI generates & burns accurate subtitles onto the video",  enabled: true,  color: "#0EA5E9", bg: "#F0F9FF" },
  { id: "color",    icon: Palette,   label: "Color Grade",        description: "Apply cinematic or vibrant color look to your footage",   enabled: true,  color: "#F59E0B", bg: "#FFFBEB" },
  { id: "music",    icon: Music,     label: "Background Music",   description: "AI picks mood-matching royalty-free background music",    enabled: false, color: "#EC4899", bg: "#FDF2F8" },
  { id: "graphics", icon: Film,      label: "Motion Graphics",    description: "Auto lower thirds, title cards, and name overlays",       enabled: false, color: "#15803D", bg: "#F0FDF4" },
  { id: "crop",     icon: ScanLine,  label: "Smart Crop",         description: "Reframe to 9:16, 1:1 or 16:9 with AI subject tracking",  enabled: true,  color: "#EF4444", bg: "#FEF2F2" },
];

const COLOR_GRADES = [
  { id: "cinematic", label: "🎬 Cinematic Warm" },
  { id: "vibrant",   label: "✨ Vibrant Social" },
  { id: "natural",   label: "🌿 Documentary Natural" },
  { id: "none",      label: "🎨 Original Colors" },
];

const RATIOS = [
  { id: "9:16",  label: "9:16", sub: "TikTok / Reels" },
  { id: "16:9",  label: "16:9", sub: "YouTube / TV" },
  { id: "1:1",   label: "1:1",  sub: "Instagram Feed" },
];

function ConfigureStep({
  file,
  features,
  setFeatures,
  colorGrade,
  setColorGrade,
  aspectRatio,
  setAspectRatio,
  musicMood,
  setMusicMood,
  motionTitle,
  setMotionTitle,
  speakerName,
  setSpeakerName,
  speakerRole,
  setSpeakerRole,
  accentColour,
  setAccentColour,
  onBack,
  onStart,
}: {
  file: File | null;
  features: AIFeature[];
  setFeatures: (f: AIFeature[]) => void;
  colorGrade: string;
  setColorGrade: (v: string) => void;
  aspectRatio: string;
  setAspectRatio: (v: string) => void;
  musicMood: string;
  setMusicMood: (v: string) => void;
  motionTitle: string;
  setMotionTitle: (v: string) => void;
  speakerName: string;
  setSpeakerName: (v: string) => void;
  speakerRole: string;
  setSpeakerRole: (v: string) => void;
  accentColour: string;
  setAccentColour: (v: string) => void;
  onBack: () => void;
  onStart: () => void;
}) {
  const toggleFeature = (id: string) =>
    setFeatures(features.map(f => f.id === id ? { ...f, enabled: !f.enabled } : f));

  const enabledCount = features.filter(f => f.enabled).length;

  return (
    <div className="space-y-6">
      {/* File preview bar */}
      {file && (
        <div className="flex items-center gap-3 p-3 rounded-2xl" style={{ background: "#F0FDF4", border: "1.5px solid #BBF7D0" }}>
          <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: "#DCFCE7" }}>
            <FileVideo size={20} style={{ color: "#15803D" }} />
          </div>
          <div className="flex-1 min-w-0">
            <div className="text-sm font-bold text-slate-900 truncate">{file.name}</div>
            <div className="text-xs text-slate-400">{(file.size / 1024 / 1024).toFixed(1)} MB</div>
          </div>
          <CheckCircle2 size={18} style={{ color: "#15803D" }} />
        </div>
      )}

      {/* AI Features toggles */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider">AI Edit Features</h2>
          <span className="text-xs font-semibold text-emerald-700">{enabledCount} active</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {features.map(feat => {
            const Icon = feat.icon;
            return (
              <button
                key={feat.id}
                onClick={() => toggleFeature(feat.id)}
                className="flex items-start gap-3 p-4 rounded-2xl border text-left transition-all"
                style={{
                  background: feat.enabled ? feat.bg : "white",
                  borderColor: feat.enabled ? feat.color + "50" : "#E2E8F0",
                  boxShadow: feat.enabled ? `0 0 0 1.5px ${feat.color}25` : "none",
                }}
              >
                <div
                  className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
                  style={{ background: feat.enabled ? feat.color + "20" : "#F1F5F9" }}
                >
                  <Icon size={18} style={{ color: feat.enabled ? feat.color : "#94A3B8" }} />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-bold truncate"
                      style={{ color: feat.enabled ? "#0F172A" : "#94A3B8" }}>
                      {feat.label}
                    </span>
                    {/* Toggle pill */}
                    <div
                      className="w-9 h-5 rounded-full flex items-center transition-all shrink-0 relative"
                      style={{ background: feat.enabled ? feat.color : "#E2E8F0" }}
                    >
                      <div
                        className="w-4 h-4 rounded-full bg-white absolute transition-all"
                        style={{ left: feat.enabled ? "20px" : "2px", boxShadow: "0 1px 3px rgba(0,0,0,0.2)" }}
                      />
                    </div>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-0.5 leading-relaxed">{feat.description}</p>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Color Grade */}
      {features.find(f => f.id === "color")?.enabled && (
        <div>
          <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider mb-3">Color Grade Look</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {COLOR_GRADES.map(g => (
              <button
                key={g.id}
                onClick={() => setColorGrade(g.id)}
                className="py-2.5 px-3 rounded-xl text-xs font-semibold border transition-all text-center"
                style={{
                  background: colorGrade === g.id ? "#F0FDF4" : "white",
                  borderColor: colorGrade === g.id ? "#15803D" : "#E2E8F0",
                  color: colorGrade === g.id ? "#15803D" : "#64748B",
                }}
              >
                {g.label}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Aspect Ratio */}
      {features.find(f => f.id === "crop")?.enabled && (
        <div>
          <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider mb-3">Output Aspect Ratio</h2>
          <div className="grid grid-cols-3 gap-3">
            {RATIOS.map(r => (
              <button
                key={r.id}
                onClick={() => setAspectRatio(r.id)}
                className="py-3 px-2 rounded-2xl border flex flex-col items-center gap-1 transition-all"
                style={{
                  background: aspectRatio === r.id ? "#F0FDF4" : "white",
                  borderColor: aspectRatio === r.id ? "#15803D" : "#E2E8F0",
                  boxShadow: aspectRatio === r.id ? "0 0 0 1.5px #15803D" : "none",
                }}
              >
                <div
                  className="rounded"
                  style={{
                    width: r.id === "9:16" ? 18 : r.id === "1:1" ? 26 : 36,
                    height: r.id === "9:16" ? 32 : r.id === "1:1" ? 26 : 20,
                    background: aspectRatio === r.id ? "#15803D" : "#CBD5E1",
                    transition: "all 0.2s",
                  }}
                />
                <span className="text-xs font-bold" style={{ color: aspectRatio === r.id ? "#15803D" : "#334155" }}>
                  {r.label}
                </span>
                <span className="text-[10px] text-slate-400 text-center">{r.sub}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Background Music */}
      {features.find(f => f.id === "music")?.enabled && (
        <div>
          <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider mb-3">Background Music Mood</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {[
              { id: "upbeat",      label: "🚀 Upbeat",      sub: "Tech / Tutorial" },
              { id: "corporate",   label: "💼 Corporate",   sub: "Presentations" },
              { id: "cinematic",   label: "🎬 Cinematic",   sub: "Documentaries" },
              { id: "documentary", label: "🌍 Documentary", sub: "NGO / Awareness" },
              { id: "social_hype", label: "🔥 Social Hype", sub: "TikTok / Reels" },
              { id: "calm",        label: "🌙 Calm",        sub: "Ambient / Demo" },
              { id: "emotional",   label: "🎹 Emotional",   sub: "Human Stories" },
            ].map(m => (
              <button
                key={m.id}
                onClick={() => setMusicMood(m.id)}
                className="py-2.5 px-3 rounded-xl text-xs font-semibold border transition-all text-left"
                style={{
                  background: musicMood === m.id ? "#FDF2F8" : "white",
                  borderColor: musicMood === m.id ? "#EC4899" : "#E2E8F0",
                  color: musicMood === m.id ? "#9D174D" : "#64748B",
                  boxShadow: musicMood === m.id ? "0 0 0 1.5px #EC489930" : "none",
                }}
              >
                <div>{m.label}</div>
                <div className="text-[10px] mt-0.5 opacity-70">{m.sub}</div>
              </button>
            ))}
          </div>
          <p className="text-[11px] text-slate-400 mt-2">Music plays at 12% volume under speech — never distracting.</p>
        </div>
      )}

      {/* Motion Graphics */}
      {features.find(f => f.id === "graphics")?.enabled && (
        <div>
          <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider mb-3">Motion Graphics</h2>
          <div className="space-y-3 p-4 rounded-2xl" style={{ background: "#F0FDF4", border: "1.5px solid #BBF7D0" }}>
            <div>
              <label className="text-xs font-bold text-slate-600 block mb-1">Show / Episode Title</label>
              <input
                type="text"
                value={motionTitle}
                onChange={e => setMotionTitle(e.target.value)}
                placeholder="e.g. The Weekly Podcast, Episode 12"
                className="w-full px-3 py-2.5 rounded-xl border text-sm outline-none transition-all"
                style={{ borderColor: "#BBF7D0", background: "white" }}
              />
              <p className="text-[10px] text-slate-400 mt-1">Fades in + out over the first 3 seconds</p>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-bold text-slate-600 block mb-1">Speaker Name</label>
                <input
                  type="text"
                  value={speakerName}
                  onChange={e => setSpeakerName(e.target.value)}
                  placeholder="e.g. Jane Smith"
                  className="w-full px-3 py-2.5 rounded-xl border text-sm outline-none transition-all"
                  style={{ borderColor: "#BBF7D0", background: "white" }}
                />
              </div>
              <div>
                <label className="text-xs font-bold text-slate-600 block mb-1">Role / Title</label>
                <input
                  type="text"
                  value={speakerRole}
                  onChange={e => setSpeakerRole(e.target.value)}
                  placeholder="e.g. CEO, MediaForge"
                  className="w-full px-3 py-2.5 rounded-xl border text-sm outline-none transition-all"
                  style={{ borderColor: "#BBF7D0", background: "white" }}
                />
              </div>
            </div>
            <div className="flex items-center gap-3">
              <label className="text-xs font-bold text-slate-600">Accent Colour</label>
              <input
                type="color"
                value={accentColour}
                onChange={e => setAccentColour(e.target.value)}
                className="w-10 h-8 rounded-lg border cursor-pointer"
                style={{ borderColor: "#BBF7D0" }}
              />
              <span className="text-xs text-slate-500 font-mono">{accentColour}</span>
            </div>
          </div>
        </div>
      )}

      {/* Estimated time */}
      <div className="p-4 rounded-2xl flex items-center gap-3" style={{ background: "#F8FAFC", border: "1.5px solid #E2E8F0" }}>
        <Clock size={18} style={{ color: "#64748B" }} />
        <div>
          <div className="text-sm font-semibold text-slate-700">Estimated processing time</div>
          <div className="text-xs text-slate-400">~{2 + enabledCount * 1}–{4 + enabledCount * 2} minutes depending on video length</div>
        </div>
      </div>

      {/* Navigation */}
      <div className="flex gap-3">
        <button
          onClick={onBack}
          className="flex-1 flex items-center justify-center gap-2 py-3 rounded-2xl border text-sm font-semibold text-slate-600 hover:bg-slate-50 transition-all"
          style={{ borderColor: "#E2E8F0" }}
        >
          <ChevronLeft size={16} /> Back
        </button>
        <button
          onClick={onStart}
          disabled={enabledCount === 0}
          className="flex-2 flex items-center justify-center gap-2 px-8 py-3 rounded-2xl text-sm font-bold text-white transition-all hover:opacity-90 disabled:opacity-50"
          style={{ background: "linear-gradient(135deg, #15803D 0%, #059669 100%)", flex: 2 }}
        >
          <Sparkles size={16} />
          Start AI Editing
        </button>
      </div>
    </div>
  );
}

// ── Processing Step ────────────────────────────────────────────
function ProcessingStep({
  jobId,
  onDone,
  onError,
}: {
  jobId: string | null;
  onDone: (result: any) => void;
  onError: (err: string) => void;
}) {
  const [progress, setProgress] = useState(10);
  const [statusMsg, setStatusMsg] = useState("Analyzing video frames & audio track…");

  useEffect(() => {
    if (!jobId) return;

    const interval = setInterval(async () => {
      try {
        const res = await api.getAIEditJob(jobId);
        setProgress(Math.max(15, res.progress_percent || 0));

        if (res.status === "processing") {
          setStatusMsg("Applying AI smart cuts, color grading & subtitle rendering…");
        } else if (res.status === "completed") {
          clearInterval(interval);
          setProgress(100);
          setTimeout(() => onDone(res), 600);
        } else if (res.status === "failed") {
          clearInterval(interval);
          onError(res.error_message || "Video editing failed.");
        }
      } catch (err: any) {
        /* continue polling */
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [jobId]);

  return (
    <div className="flex flex-col items-center py-8 gap-8">
      {/* Animated ring */}
      <div className="relative w-36 h-36">
        <svg className="w-full h-full -rotate-90" viewBox="0 0 140 140">
          <circle cx="70" cy="70" r="62" fill="none" stroke="#E2E8F0" strokeWidth="10" />
          <circle
            cx="70" cy="70" r="62"
            fill="none"
            stroke="#15803D"
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={`${2 * Math.PI * 62}`}
            strokeDashoffset={`${2 * Math.PI * 62 * (1 - progress / 100)}`}
            style={{ transition: "stroke-dashoffset 0.5s ease" }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-3xl font-black text-slate-900">{progress}%</span>
          <span className="text-[10px] text-slate-400 mt-0.5">Complete</span>
        </div>
      </div>

      {/* Stage label */}
      <div className="text-center">
        <div className="flex items-center justify-center gap-2 mb-2">
          <Loader2 size={16} className="animate-spin" style={{ color: "#15803D" }} />
          <span className="text-base font-bold text-slate-900">{statusMsg}</span>
        </div>
        <p className="text-sm text-slate-400">Processing on high-performance MediaForge AI render nodes</p>
      </div>
    </div>
  );
}

// ── Results Step ───────────────────────────────────────────────
function ResultsStep({
  fileName,
  jobResult,
  onPublish,
  onAddToProject,
  onNewVideo,
}: {
  fileName: string;
  jobResult: any;
  onPublish: () => void;
  onAddToProject: () => void;
  onNewVideo: () => void;
}) {
  const downloadUrl = jobResult?.download_url || "";

  return (
    <div className="space-y-6">
      {/* Success banner */}
      <div className="p-5 rounded-3xl flex items-center gap-4"
        style={{ background: "linear-gradient(135deg, #F0FDF4 0%, #DCFCE7 100%)", border: "1.5px solid #BBF7D0" }}>
        <div className="w-14 h-14 rounded-2xl bg-emerald-600 flex items-center justify-center shrink-0">
          <Sparkles size={28} color="white" />
        </div>
        <div>
          <h2 className="text-base font-black text-emerald-900 mb-0.5">AI Video Render Complete! 🎉</h2>
          <p className="text-sm text-emerald-700">
            {jobResult?.silences_removed ? `${jobResult.silences_removed} dead-air silences removed · ` : ""}
            {jobResult?.processing_seconds ? `${Math.round(jobResult.processing_seconds)}s processing time` : "Ready for download and publishing"}
          </p>
        </div>
      </div>

      {/* Real Video Player */}
      <div className="rounded-2xl overflow-hidden border bg-black" style={{ borderColor: "#E2E8F0" }}>
        {downloadUrl ? (
          <video
            controls
            autoPlay
            className="w-full max-h-[380px] bg-black aspect-video object-contain"
            src={downloadUrl}
          />
        ) : (
          <div className="bg-slate-900 aspect-video flex flex-col items-center justify-center gap-3">
            <Film size={36} className="text-emerald-500" />
            <span className="text-sm font-medium text-slate-300">Video Rendered Successfully</span>
          </div>
        )}
        <div className="flex items-center gap-3 px-4 py-3 bg-white">
          <FileVideo size={16} style={{ color: "#15803D" }} />
          <div className="flex-1 min-w-0">
            <div className="text-sm font-bold text-slate-900 truncate">{fileName.replace(/\.[^.]+$/, "_ai_edited.mp4")}</div>
            <div className="text-xs text-slate-400">Ready for instant download & multi-platform dispatch</div>
          </div>
        </div>
      </div>

      {/* CTAs */}
      <div className="space-y-3">
        {downloadUrl && (
          <a
            href={downloadUrl}
            download={fileName.replace(/\.[^.]+$/, "_ai_edited.mp4")}
            target="_blank"
            rel="noreferrer"
            className="w-full flex items-center justify-center gap-2 py-3.5 rounded-2xl text-sm font-bold text-white transition-all hover:opacity-90 shadow-md"
            style={{ background: "linear-gradient(135deg, #15803D 0%, #059669 100%)" }}
          >
            <Download size={16} />
            Download Rendered MP4
          </a>
        )}

        <div className="grid grid-cols-2 gap-3">
          <button
            onClick={onPublish}
            className="flex items-center justify-center gap-2 py-3 rounded-2xl text-sm font-bold border transition-all hover:shadow-sm bg-white"
            style={{ borderColor: "#E2E8F0", color: "#334155" }}
          >
            <Share2 size={15} />
            Publish to Social
          </button>
          <button
            onClick={onAddToProject}
            className="flex items-center justify-center gap-2 py-3 rounded-2xl text-sm font-bold border transition-all hover:shadow-sm bg-white"
            style={{ borderColor: "#E2E8F0", color: "#334155" }}
          >
            <FolderOpen size={15} />
            Go to Projects
          </button>
        </div>

        <button
          onClick={onNewVideo}
          className="w-full py-3 rounded-2xl text-sm font-semibold text-emerald-700 hover:bg-emerald-50 transition-all"
        >
          + Edit Another Video
        </button>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════
// MAIN AI VIDEO STUDIO SCREEN
// ═══════════════════════════════════════════════════════════════
export function AIVideoStudio({ navigate }: Props) {
  const [step, setStep] = useState<Step>(1);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [features, setFeatures] = useState<AIFeature[]>(DEFAULT_FEATURES);
  const [colorGrade, setColorGrade] = useState("cinematic");
  const [aspectRatio, setAspectRatio] = useState("9:16");
  const [musicMood, setMusicMood] = useState("calm");
  const [motionTitle, setMotionTitle] = useState("");
  const [speakerName, setSpeakerName] = useState("");
  const [speakerRole, setSpeakerRole] = useState("");
  const [accentColour, setAccentColour] = useState("#15803D");

  const [jobId, setJobId] = useState<string | null>(null);
  const [jobResult, setJobResult] = useState<any>(null);
  const [editError, setEditError] = useState<string | null>(null);

  const handleFile = (f: File) => {
    setUploadedFile(f);
    setStep(2);
  };

  const handlePickFromLibrary = () => {
    navigate("library");
  };

  const handleStart = async () => {
    if (!uploadedFile) return;
    setStep(3);
    setEditError(null);

    try {
      // 1. Create or get active studio project
      const proj = await api.createProject(
        `AI Studio - ${uploadedFile.name.replace(/\.[^.]+$/, "")}`,
        "Automated CapCut-style AI video enhancement project"
      );

      // 2. Upload video asset to backend
      const uploadRes: any = await api.uploadAsset(proj.id, uploadedFile);
      const assetId = uploadRes?.id || uploadRes?.asset?.id;

      if (!assetId) {
        throw new Error("Failed to upload video asset for AI editing.");
      }

      // 3. Extract user-selected toggles and parameters
      const removeSilences = features.find(f => f.id === "cuts")?.enabled ?? true;
      const autoCaptions = features.find(f => f.id === "captions")?.enabled ?? true;
      const colorEnabled = features.find(f => f.id === "color")?.enabled ?? true;
      const cropEnabled = features.find(f => f.id === "crop")?.enabled ?? true;
      const musicEnabled = features.find(f => f.id === "music")?.enabled ?? false;
      const graphicsEnabled = features.find(f => f.id === "graphics")?.enabled ?? false;

      // Map aspect ratio + color look to matching preset
      const look = colorEnabled ? colorGrade : "none";
      let chosenPreset = "social_reel";

      if (aspectRatio === "9:16") {
        if (look === "cinematic") chosenPreset = "social_reel_cinematic";
        else if (look === "natural") chosenPreset = "social_reel_natural";
        else if (look === "none") chosenPreset = "social_reel_none";
        else chosenPreset = "social_reel";
      } else if (aspectRatio === "1:1") {
        if (look === "cinematic") chosenPreset = "square_cinematic";
        else if (look === "vibrant") chosenPreset = "square_vibrant";
        else if (look === "none") chosenPreset = "square_none";
        else chosenPreset = "ngo_awareness";
      } else {
        if (look === "vibrant") chosenPreset = "podcast_vibrant";
        else if (look === "natural") chosenPreset = "podcast";
        else if (look === "none") chosenPreset = "documentary_none";
        else chosenPreset = "documentary";
      }

      const motionGraphicsPayload = graphicsEnabled && (motionTitle || speakerName) ? {
        title: motionTitle,
        speaker_name: speakerName,
        speaker_role: speakerRole,
        accent_colour: accentColour,
        show_intro: Boolean(motionTitle),
        show_lower_third: Boolean(speakerName),
      } : undefined;

      const jobRes = await api.startAIEdit({
        asset_id: assetId,
        preset: chosenPreset,
        target_aspect_ratio: cropEnabled ? (aspectRatio as any) : undefined,
        remove_silences: removeSilences,
        brand_caption_colour: autoCaptions ? undefined : "DISABLED",
        music_mood: musicEnabled ? musicMood : undefined,
        motion_graphics: motionGraphicsPayload,
      });

      setJobId(jobRes.job_id);
    } catch (err: any) {
      setEditError(err.message || "Failed to start AI Video Edit pipeline.");
      setStep(2);
    }
  };

  const handleProcessingDone = (result: any) => {
    setJobResult(result);
    setStep(4);
  };

  const reset = () => {
    setUploadedFile(null);
    setJobId(null);
    setJobResult(null);
    setFeatures(DEFAULT_FEATURES);
    setMotionTitle("");
    setSpeakerName("");
    setSpeakerRole("");
    setMusicMood("calm");
    setStep(1);
  };

  return (
    <div className="min-h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>

      {/* Header */}
      <div className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-2xl mx-auto px-4">
          <div className="flex items-center gap-3 py-4">
            <div className="w-10 h-10 rounded-2xl flex items-center justify-center"
              style={{ background: "linear-gradient(135deg, #7C3AED, #15803D)" }}>
              <Sparkles size={20} color="white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">AI Video Studio</h1>
              <p className="text-xs text-slate-500">CapCut-style AI editing — Upload, configure, and get your video edited in minutes</p>
            </div>
          </div>

          {/* Step bar */}
          <div className="pb-5">
            <StepBar current={step} />
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-2xl mx-auto px-4 py-6">
        {editError && (
          <div className="mb-4 p-4 rounded-2xl bg-red-50 border border-red-200 text-sm text-red-700 flex items-center gap-2">
            <AlertCircle size={18} />
            <span>{editError}</span>
          </div>
        )}

        {step === 1 && (
          <UploadStep
            onFile={handleFile}
            onPickFromLibrary={handlePickFromLibrary}
          />
        )}
        {step === 2 && (
          <ConfigureStep
            file={uploadedFile}
            features={features}
            setFeatures={setFeatures}
            colorGrade={colorGrade}
            setColorGrade={setColorGrade}
            aspectRatio={aspectRatio}
            setAspectRatio={setAspectRatio}
            musicMood={musicMood}
            setMusicMood={setMusicMood}
            motionTitle={motionTitle}
            setMotionTitle={setMotionTitle}
            speakerName={speakerName}
            setSpeakerName={setSpeakerName}
            speakerRole={speakerRole}
            setSpeakerRole={setSpeakerRole}
            accentColour={accentColour}
            setAccentColour={setAccentColour}
            onBack={() => setStep(1)}
            onStart={handleStart}
          />
        )}
        {step === 3 && (
          <ProcessingStep
            jobId={jobId}
            onDone={handleProcessingDone}
            onError={(err) => {
              setEditError(err);
              setStep(2);
            }}
          />
        )}
        {step === 4 && (
          <ResultsStep
            fileName={uploadedFile?.name || "video.mp4"}
            jobResult={jobResult}
            onPublish={() => navigate("social-hub")}
            onAddToProject={() => navigate("library")}
            onNewVideo={reset}
          />
        )}
      </div>
    </div>
  );
}

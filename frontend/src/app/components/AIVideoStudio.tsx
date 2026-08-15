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
const PROCESSING_STAGES = [
  { label: "Analyzing footage",        duration: 12 },
  { label: "Detecting smart cuts",     duration: 15 },
  { label: "Generating captions",      duration: 18 },
  { label: "Applying color grade",     duration: 10 },
  { label: "Adding motion graphics",   duration: 12 },
  { label: "Reframing & cropping",     duration: 10 },
  { label: "Rendering final video",    duration: 23 },
];

function ProcessingStep({ onDone }: { onDone: () => void }) {
  const [stageIndex, setStageIndex] = useState(0);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    const totalDuration = PROCESSING_STAGES.reduce((a, s) => a + s.duration, 0);
    let elapsed = 0;

    const interval = setInterval(() => {
      elapsed += 0.5;
      const pct = Math.min(100, Math.round((elapsed / totalDuration) * 100));
      setProgress(pct);

      // Advance stage
      let cumulative = 0;
      for (let i = 0; i < PROCESSING_STAGES.length; i++) {
        cumulative += PROCESSING_STAGES[i].duration;
        if (elapsed <= cumulative) {
          setStageIndex(i);
          break;
        }
      }

      if (pct >= 100) {
        clearInterval(interval);
        setTimeout(onDone, 800);
      }
    }, 500);

    return () => clearInterval(interval);
  }, []);

  const stage = PROCESSING_STAGES[Math.min(stageIndex, PROCESSING_STAGES.length - 1)];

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
          <span className="text-base font-bold text-slate-900">{stage.label}…</span>
        </div>
        <p className="text-sm text-slate-400">Please keep this window open while AI processes your video</p>
      </div>

      {/* Checklist */}
      <div className="w-full max-w-sm space-y-2">
        {PROCESSING_STAGES.map((s, i) => {
          const done = i < stageIndex;
          const active = i === stageIndex;
          return (
            <div key={s.label}
              className="flex items-center gap-3 px-4 py-2.5 rounded-xl transition-all"
              style={{
                background: done ? "#F0FDF4" : active ? "#FAFAFA" : "transparent",
                border: active ? "1.5px solid #BBF7D0" : "1.5px solid transparent",
              }}
            >
              <div
                className="w-5 h-5 rounded-full flex items-center justify-center shrink-0"
                style={{
                  background: done ? "#15803D" : active ? "#E2E8F0" : "#F1F5F9",
                }}
              >
                {done
                  ? <CheckCircle2 size={12} color="white" />
                  : active
                    ? <Loader2 size={10} className="animate-spin" style={{ color: "#64748B" }} />
                    : <div className="w-1.5 h-1.5 rounded-full bg-slate-300" />}
              </div>
              <span
                className="text-sm truncate"
                style={{
                  color: done ? "#15803D" : active ? "#0F172A" : "#94A3B8",
                  fontWeight: active ? 600 : 400,
                }}
              >
                {s.label}
              </span>
              {done && <CheckCircle2 size={13} style={{ color: "#15803D", marginLeft: "auto", flexShrink: 0 }} />}
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ── Results Step ───────────────────────────────────────────────
function ResultsStep({
  fileName,
  onPublish,
  onAddToProject,
  onNewVideo,
}: {
  fileName: string;
  onPublish: () => void;
  onAddToProject: () => void;
  onNewVideo: () => void;
}) {
  return (
    <div className="space-y-6">
      {/* Success banner */}
      <div className="p-5 rounded-3xl flex items-center gap-4"
        style={{ background: "linear-gradient(135deg, #F0FDF4 0%, #DCFCE7 100%)", border: "1.5px solid #BBF7D0" }}>
        <div className="w-14 h-14 rounded-2xl bg-emerald-600 flex items-center justify-center shrink-0">
          <Sparkles size={28} color="white" />
        </div>
        <div>
          <h2 className="text-base font-black text-emerald-900 mb-0.5">AI Editing Complete! 🎉</h2>
          <p className="text-sm text-emerald-700">Your video has been processed and is ready to use.</p>
        </div>
      </div>

      {/* Video preview mockup */}
      <div className="rounded-2xl overflow-hidden border" style={{ borderColor: "#E2E8F0" }}>
        <div className="bg-slate-900 aspect-video flex flex-col items-center justify-center gap-3 relative">
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="w-16 h-16 rounded-full bg-white/20 flex items-center justify-center cursor-pointer hover:bg-white/30 transition-all">
              <Play size={28} color="white" fill="white" />
            </div>
          </div>
          <div className="absolute bottom-3 left-3 right-3 flex items-center gap-2">
            <div className="flex-1 h-1 rounded-full bg-white/20">
              <div className="h-full w-1/3 rounded-full bg-white/70" />
            </div>
            <span className="text-[11px] text-white/70 shrink-0">AI Edited</span>
          </div>
        </div>
        <div className="flex items-center gap-3 px-4 py-3 bg-white">
          <FileVideo size={16} style={{ color: "#15803D" }} />
          <div className="flex-1 min-w-0">
            <div className="text-sm font-bold text-slate-900 truncate">{fileName.replace(/\.[^.]+$/, "_ai_edited.mp4")}</div>
            <div className="text-xs text-slate-400">AI Edited · Ready to download</div>
          </div>
        </div>
      </div>

      {/* What was done */}
      <div className="grid grid-cols-2 gap-2">
        {[
          { icon: "✂️", label: "Smart cuts applied" },
          { icon: "💬", label: "Captions added" },
          { icon: "🎨", label: "Color graded" },
          { icon: "📐", label: "Reframed & cropped" },
        ].map(item => (
          <div key={item.label} className="flex items-center gap-2 p-3 rounded-xl"
            style={{ background: "#F0FDF4", border: "1px solid #BBF7D0" }}>
            <span className="text-base">{item.icon}</span>
            <span className="text-xs font-semibold text-emerald-800 truncate">{item.label}</span>
          </div>
        ))}
      </div>

      {/* CTAs */}
      <div className="space-y-3">
        <button
          className="w-full flex items-center justify-center gap-2 py-3.5 rounded-2xl text-sm font-bold text-white transition-all hover:opacity-90"
          style={{ background: "linear-gradient(135deg, #15803D 0%, #059669 100%)" }}
          onClick={() => {/* trigger download */}}
        >
          <Download size={16} />
          Download Edited Video
        </button>

        <div className="grid grid-cols-2 gap-3">
          <button
            onClick={onPublish}
            className="flex items-center justify-center gap-2 py-3 rounded-2xl text-sm font-bold border transition-all hover:shadow-sm"
            style={{ borderColor: "#E2E8F0", color: "#334155" }}
          >
            <Share2 size={15} />
            Publish to Social
          </button>
          <button
            onClick={onAddToProject}
            className="flex items-center justify-center gap-2 py-3 rounded-2xl text-sm font-bold border transition-all hover:shadow-sm"
            style={{ borderColor: "#E2E8F0", color: "#334155" }}
          >
            <FolderOpen size={15} />
            Add to Project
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

  const handleFile = (f: File) => {
    setUploadedFile(f);
    setStep(2);
  };

  const handlePickFromLibrary = () => {
    navigate("library");
  };

  const handleStart = async () => {
    setStep(3);
    // In real usage this would call api.startAIEdit(...)
    // Processing step handles its own timer simulation
  };

  const handleProcessingDone = () => {
    setStep(4);
  };

  const reset = () => {
    setUploadedFile(null);
    setFeatures(DEFAULT_FEATURES);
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
            onBack={() => setStep(1)}
            onStart={handleStart}
          />
        )}
        {step === 3 && (
          <ProcessingStep onDone={handleProcessingDone} />
        )}
        {step === 4 && (
          <ResultsStep
            fileName={uploadedFile?.name || "video.mp4"}
            onPublish={() => navigate("social-hub")}
            onAddToProject={() => navigate("library")}
            onNewVideo={reset}
          />
        )}
      </div>
    </div>
  );
}

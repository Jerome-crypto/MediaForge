import { useEffect, useRef, useState } from "react";
import {
  Upload, Scissors, Palette, Music, Type, ScanLine,
  CheckCircle2, ChevronRight, ChevronLeft, Loader2, AlertCircle,
  X, Download, Share2, FolderOpen, Sparkles, FileVideo,
  Film, ArrowUp, ArrowDown, Plus, Trash2, Volume2, Check, Zap
} from "lucide-react";
import { NavigateFn } from "../App";
import { api } from "../../lib/api";

interface Props { navigate: NavigateFn; }

type Step = 1 | 2 | 3 | 4;

interface StudioClip {
  id?: string;
  file?: File;
  name: string;
  size: number;
}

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
  { n: 1 as Step, label: "Footage"    },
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

// ── Caption Styles ────────────────────────────────────────────
const CAPTION_STYLES = [
  {
    id: "viral_pop",
    name: "Viral Pop",
    tag: "Trending",
    description: "Bold sans font with vibrant yellow karaoke highlight & dark outline",
    sampleWords: ["WATCH", "THIS", "NOW"],
    karaokeBg: "#FACC15",
    karaokeText: "#000000",
    previewBorder: "#FACC15",
  },
  {
    id: "clean_box",
    name: "Clean Box",
    tag: "Modern",
    description: "Crisp white subtitles nestled inside a sleek translucent charcoal pill",
    sampleWords: ["DISCOVER", "FUTURE", "TECH"],
    karaokeBg: "#38BDF8",
    karaokeText: "#0F172A",
    previewBorder: "#38BDF8",
  },
  {
    id: "cyber_neon",
    name: "Cyber Neon",
    tag: "High Energy",
    description: "Electric cyan typography bursting with hot pink highlight pulses",
    sampleWords: ["NEXT", "LEVEL", "AI"],
    karaokeBg: "#EC4899",
    karaokeText: "#FFFFFF",
    previewBorder: "#EC4899",
  },
  {
    id: "cinematic_serif",
    name: "Cinematic Serif",
    tag: "Elegance",
    description: "Georgia serif in warm champagne gold with subtle shadow",
    sampleWords: ["A", "TIMELESS", "STORY"],
    karaokeBg: "#FDE047",
    karaokeText: "#78350F",
    previewBorder: "#CA8A04",
  },
  {
    id: "classic_sub",
    name: "Classic Sub",
    tag: "Broadcast",
    description: "Traditional television white subtitles with razor-sharp black outline",
    sampleWords: ["CLEAR", "ACCURATE", "SPEECH"],
    karaokeBg: "#FFFFFF",
    karaokeText: "#0F172A",
    previewBorder: "#94A3B8",
  },
];

// ── Multi-Clip Upload Step ────────────────────────────────────
function UploadStep({
  clips,
  onAddFiles,
  onRemoveClip,
  onMoveClip,
  onPickFromLibrary,
  onProceed,
}: {
  clips: StudioClip[];
  onAddFiles: (files: File[]) => void;
  onRemoveClip: (index: number) => void;
  onMoveClip: (index: number, direction: "up" | "down") => void;
  onPickFromLibrary: () => void;
  onProceed: () => void;
}) {
  const [dragging, setDragging] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const rawFiles = Array.from(e.dataTransfer.files || []);
    const videoFiles = rawFiles.filter(f => f.type.startsWith("video/") || f.name.match(/\.(mp4|mov|avi|webm|mkv)$/i));
    if (videoFiles.length > 0) {
      onAddFiles(videoFiles);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const rawFiles = Array.from(e.target.files || []);
    const videoFiles = rawFiles.filter(f => f.type.startsWith("video/") || f.name.match(/\.(mp4|mov|avi|webm|mkv)$/i));
    if (videoFiles.length > 0) {
      onAddFiles(videoFiles);
    }
    if (fileRef.current) fileRef.current.value = "";
  };

  const totalSizeMB = clips.reduce((acc, c) => acc + (c.size || 0), 0) / 1024 / 1024;

  return (
    <div className="space-y-6">
      {/* Sequence Timeline if clips exist */}
      {clips.length > 0 && (
        <div className="p-4 rounded-3xl bg-white border border-slate-200 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-xl bg-emerald-100 flex items-center justify-center text-emerald-700 font-bold text-xs">
                {clips.length}
              </div>
              <div>
                <h3 className="text-sm font-bold text-slate-900">Footage Sequence Order</h3>
                <p className="text-[11px] text-slate-400">
                  Clips will be seamlessly stitched in this order before AI editing ({totalSizeMB.toFixed(1)} MB total)
                </p>
              </div>
            </div>
            <button
              onClick={() => fileRef.current?.click()}
              className="px-3 py-1.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-xs font-bold text-slate-700 flex items-center gap-1.5 transition-all"
            >
              <Plus size={14} className="text-emerald-600" />
              Add More
            </button>
          </div>

          {/* Clip cards */}
          <div className="space-y-2 max-h-[320px] overflow-y-auto pr-1">
            {clips.map((clip, idx) => (
              <div
                key={`${clip.name}-${idx}`}
                className="flex items-center gap-3 p-3 rounded-2xl border transition-all bg-slate-50/70 border-slate-200 hover:border-emerald-200"
              >
                <span className="w-6 h-6 rounded-lg bg-emerald-600 text-white text-[11px] font-bold flex items-center justify-center shrink-0">
                  {idx + 1}
                </span>
                <div className="w-9 h-9 rounded-xl bg-emerald-100/60 flex items-center justify-center shrink-0">
                  <FileVideo size={18} className="text-emerald-700" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-xs font-bold text-slate-900 truncate">{clip.name}</div>
                  <div className="text-[10px] text-slate-400">{(clip.size / 1024 / 1024).toFixed(1)} MB</div>
                </div>

                {/* Reorder & Delete */}
                <div className="flex items-center gap-1 shrink-0">
                  <button
                    disabled={idx === 0}
                    onClick={() => onMoveClip(idx, "up")}
                    className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-200 disabled:opacity-30 disabled:hover:bg-transparent"
                    title="Move earlier"
                  >
                    <ArrowUp size={14} />
                  </button>
                  <button
                    disabled={idx === clips.length - 1}
                    onClick={() => onMoveClip(idx, "down")}
                    className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-200 disabled:opacity-30 disabled:hover:bg-transparent"
                    title="Move later"
                  >
                    <ArrowDown size={14} />
                  </button>
                  <button
                    onClick={() => onRemoveClip(idx)}
                    className="p-1.5 rounded-lg text-red-500 hover:bg-red-50 ml-1"
                    title="Remove clip"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>

          <button
            onClick={onProceed}
            className="w-full mt-2 py-3 rounded-2xl text-sm font-bold text-white transition-all hover:opacity-95 shadow-md flex items-center justify-center gap-2"
            style={{ background: "linear-gradient(135deg, #15803D 0%, #059669 100%)" }}
          >
            <span>Proceed to Configure ({clips.length} clip{clips.length > 1 ? "s" : ""})</span>
            <ChevronRight size={16} />
          </button>
        </div>
      )}

      {/* Main drop zone */}
      <div
        onDragOver={e => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => fileRef.current?.click()}
        className="relative flex flex-col items-center justify-center gap-4 py-14 px-8 rounded-3xl border-2 border-dashed cursor-pointer transition-all"
        style={{
          borderColor: dragging ? "#15803D" : "#CBD5E1",
          background: dragging ? "#F0FDF4" : "white",
        }}
      >
        <div
          className="w-16 h-16 rounded-2xl flex items-center justify-center transition-all"
          style={{ background: dragging ? "#DCFCE7" : "#F1F5F9" }}
        >
          <Upload size={30} style={{ color: dragging ? "#15803D" : "#94A3B8" }} />
        </div>
        <div className="text-center">
          <p className="text-base font-bold text-slate-900 mb-1">
            {dragging ? "Drop your video clips here" : clips.length > 0 ? "Add More Raw Video Footage" : "Upload Raw Video Clips"}
          </p>
          <p className="text-sm text-slate-400">
            Select 1 or more clips · MP4, MOV, AVI, WebM · Multi-file supported
          </p>
          <p className="text-xs text-slate-400 mt-1">Stitched into a cohesive polished video automatically</p>
        </div>
        <button
          type="button"
          className="px-6 py-2.5 rounded-2xl text-sm font-bold text-white transition-all hover:opacity-90"
          style={{ background: "#15803D" }}
        >
          Choose Video Files
        </button>
        <input
          ref={fileRef}
          type="file"
          accept="video/*,.mp4,.mov,.avi,.webm,.mkv"
          multiple
          className="hidden"
          onChange={handleFileChange}
        />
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
          <div className="text-xs text-slate-400">Select one or multiple clips from your existing project assets</div>
        </div>
        <ChevronRight size={18} style={{ color: "#CBD5E1" }} />
      </button>

      {/* Format tips */}
      <div className="grid grid-cols-3 gap-3">
        {[
          { label: "Multi-Clips", desc: "4+ raw shots stitched", icon: "🎬" },
          { label: "Smart Silence", desc: "Dead air cut out",   icon: "✂️" },
          { label: "Viral Captions", desc: "5 animated styles", icon: "💬" },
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
  { id: "retakes",  icon: Zap,       label: "AI Retake Pruner",   description: "Auto-detects and removes false starts, repeat takes & 'let me restart' flubs", enabled: true, color: "#F59E0B", bg: "#FFFBEB" },
  { id: "cuts",     icon: Scissors,  label: "Smart Cuts",         description: "Remove silences, filler pauses & dead air automatically",                     enabled: true, color: "#8B5CF6", bg: "#F5F3FF" },
  { id: "captions", icon: Type,      label: "Dynamic Captions",   description: "AI transcribes & burns animated karaoke subtitles",                           enabled: true, color: "#0EA5E9", bg: "#F0F9FF" },
  { id: "color",    icon: Palette,   label: "Color Grade",        description: "Apply cinematic, vibrant, or documentary color look",                        enabled: true, color: "#10B981", bg: "#ECFDF5" },
  { id: "music",    icon: Music,     label: "Background Music",   description: "Warm royalty-free music mixed with smart speech ducking",                     enabled: true, color: "#EC4899", bg: "#FDF2F8" },
  { id: "graphics", icon: Film,      label: "Motion Graphics",    description: "Lower thirds, title cards, and speaker overlays",                            enabled: true, color: "#15803D", bg: "#F0FDF4" },
  { id: "crop",     icon: ScanLine,  label: "Smart Crop",         description: "Reframe to 9:16, 1:1 or 16:9 with AI subject centering",                     enabled: true, color: "#EF4444", bg: "#FEF2F2" },
];

const COLOR_GRADES = [
  { id: "cinematic", label: "🎬 Cinematic Warm" },
  { id: "vibrant",   label: "✨ Vibrant Social" },
  { id: "natural",   label: "🌿 Documentary Natural" },
  { id: "none",      label: "🎨 Original Colors" },
];

const RATIOS = [
  { id: "9:16",  label: "9:16", sub: "TikTok / Reels / Shorts" },
  { id: "16:9",  label: "16:9", sub: "YouTube / Widescreen" },
  { id: "1:1",   label: "1:1",  sub: "Instagram Feed" },
];

const MUSIC_VOLUMES = [
  { value: 0.22, label: "Subtle (22%)", desc: "Whisper-quiet behind fast speech" },
  { value: 0.38, label: "Balanced (38%)", desc: "Punchy & warm — recommended" },
  { value: 0.55, label: "Upbeat (55%)", desc: "Driving rhythm for social hype" },
];

function ConfigureStep({
  clips,
  features,
  setFeatures,
  colorGrade,
  setColorGrade,
  aspectRatio,
  setAspectRatio,
  captionStyle,
  setCaptionStyle,
  musicMood,
  setMusicMood,
  musicVolume,
  setMusicVolume,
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
  clips: StudioClip[];
  features: AIFeature[];
  setFeatures: (f: AIFeature[]) => void;
  colorGrade: string;
  setColorGrade: (v: string) => void;
  aspectRatio: string;
  setAspectRatio: (v: string) => void;
  captionStyle: string;
  setCaptionStyle: (v: string) => void;
  musicMood: string;
  setMusicMood: (v: string) => void;
  musicVolume: number;
  setMusicVolume: (v: number) => void;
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
  const totalMB = clips.reduce((acc, c) => acc + (c.size || 0), 0) / 1024 / 1024;

  return (
    <div className="space-y-6">
      {/* Sequence Overview Bar */}
      <div className="flex items-center gap-3 p-3.5 rounded-2xl bg-white border border-emerald-200 shadow-sm">
        <div className="w-10 h-10 rounded-xl bg-emerald-100 flex items-center justify-center text-emerald-700 font-black text-sm">
          {clips.length}
        </div>
        <div className="flex-1 min-w-0">
          <div className="text-sm font-bold text-slate-900 truncate">
            {clips.length === 1 ? clips[0]?.name : `${clips.length} Footage Clips Ready to Stitch`}
          </div>
          <div className="text-xs text-slate-400">
            {clips.length === 1 ? `${(clips[0]?.size / 1024 / 1024).toFixed(1)} MB` : `Sequence timeline · ${totalMB.toFixed(1)} MB total`}
          </div>
        </div>
        <button
          onClick={onBack}
          className="text-xs font-semibold text-emerald-700 hover:underline px-2"
        >
          Edit Sequence
        </button>
      </div>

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

      {/* Caption Style Selector */}
      {features.find(f => f.id === "captions")?.enabled && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider">Dynamic Caption Style</h2>
            <span className="text-xs text-slate-400">Burned with word-by-word karaoke timing</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {CAPTION_STYLES.map(style => {
              const isSelected = captionStyle === style.id;
              return (
                <button
                  key={style.id}
                  onClick={() => setCaptionStyle(style.id)}
                  className="p-3.5 rounded-2xl border text-left transition-all relative overflow-hidden"
                  style={{
                    background: isSelected ? "#F0FDF4" : "white",
                    borderColor: isSelected ? "#15803D" : "#E2E8F0",
                    boxShadow: isSelected ? "0 0 0 2px #15803D" : "none",
                  }}
                >
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="text-sm font-bold text-slate-900">{style.name}</span>
                    <span
                      className="text-[10px] font-bold px-2 py-0.5 rounded-md"
                      style={{ background: isSelected ? "#DCFCE7" : "#F1F5F9", color: isSelected ? "#15803D" : "#64748B" }}
                    >
                      {style.tag}
                    </span>
                  </div>

                  <p className="text-[11px] text-slate-400 mb-3 leading-snug">{style.description}</p>

                  {/* Visual Style Preview pill */}
                  <div className="p-2 rounded-xl bg-slate-900 flex items-center justify-center gap-1.5">
                    <span className="text-[10px] font-black text-slate-400">HELLO</span>
                    <span
                      className="text-[10px] font-black px-2 py-0.5 rounded-md shadow"
                      style={{ background: style.karaokeBg, color: style.karaokeText }}
                    >
                      {style.sampleWords[1]}
                    </span>
                    <span className="text-[10px] font-black text-white">{style.sampleWords[2]}</span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      )}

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
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider">Background Music Mood</h2>
            <span className="text-xs text-pink-600 font-semibold">Royalty-Free Bundled Tracks</span>
          </div>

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

          {/* Music Volume Selection */}
          <div className="pt-2">
            <div className="flex items-center gap-2 mb-2">
              <Volume2 size={16} className="text-pink-600" />
              <span className="text-xs font-bold text-slate-700">Music Mix Level Under Speech</span>
            </div>
            <div className="grid grid-cols-3 gap-2">
              {MUSIC_VOLUMES.map(v => (
                <button
                  key={v.value}
                  onClick={() => setMusicVolume(v.value)}
                  className="p-2.5 rounded-xl border text-left transition-all"
                  style={{
                    background: musicVolume === v.value ? "#FDF2F8" : "white",
                    borderColor: musicVolume === v.value ? "#EC4899" : "#E2E8F0",
                    color: musicVolume === v.value ? "#9D174D" : "#334155",
                  }}
                >
                  <div className="text-xs font-bold">{v.label}</div>
                  <div className="text-[10px] text-slate-400 mt-0.5 leading-snug">{v.desc}</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Motion Graphics */}
      {features.find(f => f.id === "graphics")?.enabled && (
        <div>
          <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider mb-3">Motion Graphics Overlays</h2>
          <div className="space-y-3 p-4 rounded-2xl" style={{ background: "#F0FDF4", border: "1.5px solid #BBF7D0" }}>
            <div>
              <label className="text-xs font-bold text-slate-600 block mb-1">Show / Episode Intro Title</label>
              <input
                type="text"
                value={motionTitle}
                onChange={e => setMotionTitle(e.target.value)}
                placeholder="e.g. MediaForge Spotlight · Episode 01"
                className="w-full px-3 py-2.5 rounded-xl border text-sm outline-none transition-all"
                style={{ borderColor: "#BBF7D0", background: "white" }}
              />
              <p className="text-[10px] text-slate-400 mt-1">Rendered dynamically at the start with cinematic fade</p>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-bold text-slate-600 block mb-1">Speaker Lower Third Name</label>
                <input
                  type="text"
                  value={speakerName}
                  onChange={e => setSpeakerName(e.target.value)}
                  placeholder="e.g. Jerome Niyik"
                  className="w-full px-3 py-2.5 rounded-xl border text-sm outline-none transition-all"
                  style={{ borderColor: "#BBF7D0", background: "white" }}
                />
              </div>
              <div>
                <label className="text-xs font-bold text-slate-600 block mb-1">Role / Subtitle</label>
                <input
                  type="text"
                  value={speakerRole}
                  onChange={e => setSpeakerRole(e.target.value)}
                  placeholder="e.g. Founder & Creative Director"
                  className="w-full px-3 py-2.5 rounded-xl border text-sm outline-none transition-all"
                  style={{ borderColor: "#BBF7D0", background: "white" }}
                />
              </div>
            </div>
            <div className="flex items-center gap-3">
              <label className="text-xs font-bold text-slate-600">Graphics Accent Colour</label>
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

      {/* Buttons */}
      <div className="flex items-center gap-3 pt-2">
        <button
          onClick={onBack}
          className="flex-1 py-3.5 rounded-2xl text-sm font-bold border transition-all hover:bg-slate-50"
          style={{ borderColor: "#E2E8F0", color: "#64748B" }}
        >
          Back
        </button>
        <button
          onClick={onStart}
          className="flex-[2] py-3.5 rounded-2xl text-sm font-bold text-white transition-all hover:opacity-95 shadow-md flex items-center justify-center gap-2"
          style={{ background: "linear-gradient(135deg, #15803D 0%, #059669 100%)" }}
        >
          <Sparkles size={16} />
          Start AI Video Generation
        </button>
      </div>
    </div>
  );
}

// ── Processing Step ───────────────────────────────────────────
function ProcessingStep({
  jobId,
  isMultiClip,
  onDone,
  onError,
}: {
  jobId: string | null;
  isMultiClip: boolean;
  onDone: (res: any) => void;
  onError: (err: string) => void;
}) {
  const [progress, setProgress] = useState(12);
  const [statusMsg, setStatusMsg] = useState(
    isMultiClip
      ? "Stitching raw footage clips into seamless timeline..."
      : "Analyzing video frames & audio track…"
  );

  useEffect(() => {
    if (!jobId) return;

    const interval = setInterval(async () => {
      try {
        const res = await api.getAIEditJob(jobId);
        const p = Math.max(12, res.progress_percent || 0);
        setProgress(p);

        if (res.status === "processing") {
          if (p < 25) {
            setStatusMsg(
              isMultiClip
                ? "Stitching raw footage clips & preparing audio timeline..."
                : "Transcribing audio track and detecting speech pauses..."
            );
          } else if (p < 50) {
            setStatusMsg("AI Retake Pruner: Scanning transcript to remove false starts & repeat takes...");
          } else if (p < 75) {
            setStatusMsg("Applying smart cuts, reframing & audio silence removal...");
          } else if (p < 90) {
            setStatusMsg("Burning styled karaoke subtitles & color grading...");
          } else {
            setStatusMsg("Mastering background music mix with smart audio ducking...");
          }
        } else if (res.status === "completed") {
          clearInterval(interval);
          setProgress(100);
          setStatusMsg("Video rendering completed!");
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
  }, [jobId, isMultiClip]);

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
  const downloadUrl = api.resolveMediaUrl(jobResult?.download_url);
  const [videoError, setVideoError] = useState(false);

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
            {jobResult?.retakes_pruned ? `${jobResult.retakes_pruned} false starts & repeat takes pruned · ` : ""}
            {jobResult?.silences_removed ? `${jobResult.silences_removed} dead-air silences removed · ` : ""}
            {jobResult?.processing_seconds ? `${Math.round(jobResult.processing_seconds)}s processing time` : "Ready for download and publishing"}
          </p>
        </div>
      </div>

      {/* Real Video Player */}
      <div className="rounded-2xl overflow-hidden border bg-black shadow-lg" style={{ borderColor: "#E2E8F0" }}>
        {downloadUrl && !videoError ? (
          <video
            controls
            autoPlay
            playsInline
            preload="auto"
            className="w-full max-h-[420px] bg-black aspect-video object-contain"
            src={downloadUrl}
            onError={() => setVideoError(true)}
          />
        ) : (
          <div className="bg-slate-900 aspect-video flex flex-col items-center justify-center gap-3 p-6 text-center">
            <Film size={36} className="text-emerald-500" />
            <span className="text-sm font-semibold text-slate-200">Video Rendered Successfully</span>
            {downloadUrl && (
              <a
                href={downloadUrl}
                download={fileName.replace(/\.[^.]+$/, "_ai_edited.mp4")}
                className="mt-1 px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white text-xs font-bold rounded-xl transition-all"
              >
                Click to Download or Open Video
              </a>
            )}
          </div>
        )}
        <div className="flex items-center gap-3 px-4 py-3 bg-white">
          <FileVideo size={16} style={{ color: "#15803D" }} />
          <div className="flex-1 min-w-0">
            <div className="text-sm font-bold text-slate-900 truncate">{fileName.replace(/\.[^.]+$/, "_ai_edited.mp4")}</div>
            <div className="text-xs text-slate-400">Mastered with dynamic captions, audio ducking & motion graphics</div>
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
  const [clips, setClips] = useState<StudioClip[]>([]);
  const [features, setFeatures] = useState<AIFeature[]>(DEFAULT_FEATURES);
  const [captionStyle, setCaptionStyle] = useState("viral_pop");
  const [colorGrade, setColorGrade] = useState("cinematic");
  const [aspectRatio, setAspectRatio] = useState("9:16");
  const [musicMood, setMusicMood] = useState("upbeat");
  const [musicVolume, setMusicVolume] = useState(0.38);
  const [motionTitle, setMotionTitle] = useState("");
  const [speakerName, setSpeakerName] = useState("");
  const [speakerRole, setSpeakerRole] = useState("");
  const [accentColour, setAccentColour] = useState("#15803D");

  const [jobId, setJobId] = useState<string | null>(null);
  const [jobResult, setJobResult] = useState<any>(null);
  const [editError, setEditError] = useState<string | null>(null);

  // Asset picker modal state
  const [showAssetPicker, setShowAssetPicker] = useState(false);
  const [pickerProjects, setPickerProjects] = useState<any[]>([]);
  const [pickerAssets, setPickerAssets] = useState<any[]>([]);
  const [pickerLoading, setPickerLoading] = useState(false);
  const [pickerProjectId, setPickerProjectId] = useState<string | null>(null);
  const [selectedAssetIds, setSelectedAssetIds] = useState<string[]>([]);

  const handleAddFiles = (newFiles: File[]) => {
    const newClips: StudioClip[] = newFiles.map(f => ({
      file: f,
      name: f.name,
      size: f.size,
    }));
    setClips(prev => [...prev, ...newClips]);
  };

  const handleRemoveClip = (idx: number) => {
    setClips(prev => prev.filter((_, i) => i !== idx));
  };

  const handleMoveClip = (idx: number, direction: "up" | "down") => {
    setClips(prev => {
      const next = [...prev];
      const target = direction === "up" ? idx - 1 : idx + 1;
      if (target < 0 || target >= next.length) return prev;
      const tmp = next[idx];
      next[idx] = next[target];
      next[target] = tmp;
      return next;
    });
  };

  const handlePickFromLibrary = async () => {
    setShowAssetPicker(true);
    setPickerLoading(true);
    setSelectedAssetIds([]);
    try {
      const res = await api.listProjects(20);
      setPickerProjects(res.items || []);
      if (res.items?.length) {
        setPickerProjectId(res.items[0].id);
        const assets = await api.listProjectAssets(res.items[0].id);
        setPickerAssets((assets.items || []).filter((a: any) =>
          a.file_type === "video" || a.mime_type?.startsWith("video/")
        ));
      }
    } catch { /* non-fatal */ } finally {
      setPickerLoading(false);
    }
  };

  const handlePickerSelectProject = async (projectId: string) => {
    setPickerProjectId(projectId);
    setPickerLoading(true);
    try {
      const assets = await api.listProjectAssets(projectId);
      setPickerAssets((assets.items || []).filter((a: any) =>
        a.file_type === "video" || a.mime_type?.startsWith("video/")
      ));
    } catch { /* non-fatal */ } finally {
      setPickerLoading(false);
    }
  };

  const togglePickerAsset = (assetId: string) => {
    setSelectedAssetIds(prev =>
      prev.includes(assetId) ? prev.filter(id => id !== assetId) : [...prev, assetId]
    );
  };

  const handleImportSelectedAssets = () => {
    const selectedAssets = pickerAssets.filter(a => selectedAssetIds.includes(a.id));
    const importedClips: StudioClip[] = selectedAssets.map(a => ({
      id: a.id,
      name: a.file_name,
      size: a.size,
    }));
    setClips(prev => [...prev, ...importedClips]);
    setShowAssetPicker(false);
  };

  const handleProceedToConfigure = () => {
    if (clips.length === 0) return;
    // Auto-prefill motion graphics title if empty
    if (!motionTitle && clips[0]?.name) {
      setMotionTitle(clips[0].name.replace(/\.[^.]+$/, ""));
    }
    if (!speakerName) {
      setSpeakerName("Presenter");
    }
    setStep(2);
  };

  const handleStart = async () => {
    if (clips.length === 0) return;
    setStep(3);
    setEditError(null);

    try {
      // 1. Create or get active studio project
      const projName = clips.length > 1
        ? `AI Multi-Clip Edit (${clips.length} clips)`
        : `AI Studio - ${clips[0].name.replace(/\.[^.]+$/, "")}`;

      const proj = await api.createProject(
        projName,
        "Automated CapCut-style AI video enhancement project"
      );

      // 2. Upload any local raw video files that don't have an asset ID yet
      const finalAssetIds: string[] = [];
      for (const clip of clips) {
        if (clip.id) {
          finalAssetIds.push(clip.id);
        } else if (clip.file) {
          const uploadRes: any = await api.uploadAsset(proj.id, clip.file);
          const aid = uploadRes?.id || uploadRes?.asset?.id;
          if (!aid) {
            throw new Error(`Failed to upload video clip: ${clip.name}`);
          }
          finalAssetIds.push(aid);
        }
      }

      if (finalAssetIds.length === 0) {
        throw new Error("No valid video footage clips available for editing.");
      }

      // 3. Extract user-selected toggles and parameters
      const pruneRetakes = features.find(f => f.id === "retakes")?.enabled ?? true;
      const removeSilences = features.find(f => f.id === "cuts")?.enabled ?? true;
      const autoCaptions = features.find(f => f.id === "captions")?.enabled ?? true;
      const colorEnabled = features.find(f => f.id === "color")?.enabled ?? true;
      const cropEnabled = features.find(f => f.id === "crop")?.enabled ?? true;
      const musicEnabled = features.find(f => f.id === "music")?.enabled ?? true;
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

      const motionGraphicsPayload = graphicsEnabled ? {
        title: motionTitle || clips[0]?.name?.replace(/\.[^.]+$/, "") || "MediaForge Production",
        speaker_name: speakerName || "Creator",
        speaker_role: speakerRole || "",
        accent_colour: accentColour,
        show_intro: Boolean(motionTitle || clips[0]?.name),
        show_lower_third: Boolean(speakerName),
      } : undefined;

      const jobRes = await api.startAIEdit({
        asset_id: finalAssetIds[0],
        asset_ids: finalAssetIds,
        preset: chosenPreset,
        target_aspect_ratio: cropEnabled ? (aspectRatio as any) : undefined,
        remove_silences: removeSilences,
        prune_retakes: pruneRetakes,
        brand_caption_colour: autoCaptions ? undefined : "DISABLED",
        caption_style: autoCaptions ? captionStyle : undefined,
        music_mood: musicEnabled ? musicMood : undefined,
        music_volume: musicEnabled ? musicVolume : undefined,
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
    setClips([]);
    setJobId(null);
    setJobResult(null);
    setFeatures(DEFAULT_FEATURES);
    setCaptionStyle("viral_pop");
    setMotionTitle("");
    setSpeakerName("");
    setSpeakerRole("");
    setMusicMood("upbeat");
    setMusicVolume(0.38);
    setStep(1);
  };

  return (
    <div className="min-h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Asset Picker Modal */}
      {showAssetPicker && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl shadow-2xl border border-slate-200 w-full max-w-lg max-h-[85vh] flex flex-col overflow-hidden">
            {/* Header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100">
              <div>
                <h3 className="font-bold text-slate-900">Select Videos from Library</h3>
                <p className="text-xs text-slate-400">Choose multiple clips to stitch into a sequence</p>
              </div>
              <button onClick={() => setShowAssetPicker(false)} className="p-1.5 rounded-lg hover:bg-slate-100">
                <X size={18} className="text-slate-500" />
              </button>
            </div>

            {/* Project selector */}
            <div className="px-6 pt-4 pb-2">
              <label className="text-xs font-semibold text-slate-500 block mb-1.5">Project</label>
              <select
                value={pickerProjectId || ""}
                onChange={e => handlePickerSelectProject(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white outline-none"
              >
                {pickerProjects.map(p => <option key={p.id} value={p.id}>{p.title}</option>)}
              </select>
            </div>

            {/* Asset list */}
            <div className="flex-1 overflow-y-auto px-6 pb-4 pt-2 space-y-2">
              {pickerLoading ? (
                <div className="flex items-center justify-center py-10 gap-2">
                  <Loader2 size={18} className="animate-spin text-emerald-600" />
                  <span className="text-sm text-slate-500">Loading videos…</span>
                </div>
              ) : pickerAssets.length === 0 ? (
                <div className="text-center py-10 text-sm text-slate-400">
                  No video assets in this project.
                </div>
              ) : pickerAssets.map((a: any) => {
                const isChecked = selectedAssetIds.includes(a.id);
                return (
                  <div
                    key={a.id}
                    onClick={() => togglePickerAsset(a.id)}
                    className="w-full flex items-center gap-3 p-3 rounded-2xl border cursor-pointer transition-all"
                    style={{
                      background: isChecked ? "#F0FDF4" : "white",
                      borderColor: isChecked ? "#15803D" : "#E2E8F0",
                    }}
                  >
                    <div
                      className="w-6 h-6 rounded-lg border flex items-center justify-center shrink-0 transition-all"
                      style={{
                        background: isChecked ? "#15803D" : "white",
                        borderColor: isChecked ? "#15803D" : "#CBD5E1",
                      }}
                    >
                      {isChecked && <Check size={14} className="text-white" />}
                    </div>
                    <div className="w-10 h-10 rounded-xl bg-slate-100 flex items-center justify-center shrink-0">
                      <FileVideo size={18} className="text-emerald-600" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-semibold text-slate-900 truncate">{a.file_name}</div>
                      <div className="text-xs text-slate-400">{(a.size / 1024 / 1024).toFixed(1)} MB</div>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Modal Footer */}
            <div className="px-6 py-4 bg-slate-50 border-t border-slate-100 flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500">
                {selectedAssetIds.length} clip{selectedAssetIds.length === 1 ? "" : "s"} selected
              </span>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setShowAssetPicker(false)}
                  className="px-4 py-2 rounded-xl text-xs font-bold text-slate-600 hover:bg-slate-200"
                >
                  Cancel
                </button>
                <button
                  disabled={selectedAssetIds.length === 0}
                  onClick={handleImportSelectedAssets}
                  className="px-4 py-2 rounded-xl text-xs font-bold text-white bg-emerald-700 hover:bg-emerald-600 disabled:opacity-40 transition-all"
                >
                  Import {selectedAssetIds.length} Clip{selectedAssetIds.length === 1 ? "" : "s"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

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
              <p className="text-xs text-slate-500">CapCut-style AI editing — Multi-clip stitching, viral captions & royalty-free music</p>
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
            clips={clips}
            onAddFiles={handleAddFiles}
            onRemoveClip={handleRemoveClip}
            onMoveClip={handleMoveClip}
            onPickFromLibrary={handlePickFromLibrary}
            onProceed={handleProceedToConfigure}
          />
        )}
        {step === 2 && (
          <ConfigureStep
            clips={clips}
            features={features}
            setFeatures={setFeatures}
            colorGrade={colorGrade}
            setColorGrade={setColorGrade}
            aspectRatio={aspectRatio}
            setAspectRatio={setAspectRatio}
            captionStyle={captionStyle}
            setCaptionStyle={setCaptionStyle}
            musicMood={musicMood}
            setMusicMood={setMusicMood}
            musicVolume={musicVolume}
            setMusicVolume={setMusicVolume}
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
            isMultiClip={clips.length > 1}
            onDone={handleProcessingDone}
            onError={(err) => {
              setEditError(err);
              setStep(2);
            }}
          />
        )}
        {step === 4 && (
          <ResultsStep
            fileName={clips[0]?.name || "video.mp4"}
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

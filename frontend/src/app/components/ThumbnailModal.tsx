import { useState } from "react";
import { X, Sparkles, Image as ImageIcon, Loader2, Download, Check, Film } from "lucide-react";
import { toast } from "sonner";
import { api } from "../../lib/api";
import type { Asset } from "../../lib/types";

interface Props {
  projectId: string;
  defaultTitle: string;
  videoAsset?: Asset | null;
  onDone: () => void;
  onCancel: () => void;
}

const STYLES = [
  { id: "bold_yellow", label: "Bold Yellow", desc: "Vibrant yellow headline with punchy red badge (YouTube favorite)", color: "#FACC15" },
  { id: "clean_white", label: "Clean White", desc: "Crisp white headline with emerald green badge", color: "#FFFFFF" },
  { id: "neon_cyber", label: "Neon Cyber", desc: "Cyan & hot pink high-tech punch with purple badge", color: "#06B6D4" },
  { id: "minimal_dark", label: "Minimal Dark", desc: "Refined monochrome styling for documentary & news", color: "#94A3B8" },
];

const RATIOS = [
  { id: "16:9", label: "16:9 YouTube", dims: "1280 × 720" },
  { id: "9:16", label: "9:16 Shorts / Reels", dims: "1080 × 1920" },
  { id: "1:1", label: "1:1 Square", dims: "1080 × 1080" },
];

export function ThumbnailModal({ projectId, defaultTitle, videoAsset, onDone, onCancel }: Props) {
  const [title, setTitle] = useState(defaultTitle || "BREAKING DISCOVERY");
  const [subtitle, setSubtitle] = useState("");
  const [badgeText, setBadgeText] = useState("WATCH NOW");
  const [aspectRatio, setAspectRatio] = useState<"16:9" | "9:16" | "1:1">("16:9");
  const [style, setStyle] = useState<"bold_yellow" | "clean_white" | "neon_cyber" | "minimal_dark">("bold_yellow");
  const [timestamp, setTimestamp] = useState<number>(3.5);
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState<any | null>(null);

  const handleGenerate = async () => {
    if (!title.trim()) {
      toast.error("Please enter a title for the thumbnail.");
      return;
    }
    setGenerating(true);
    const tid = toast.loading("Generating high-impact thumbnail...", {
      description: "Extracting video keyframe, applying dark gradient vignette & typography.",
    });
    try {
      const res = await api.generateThumbnail(projectId, {
        asset_id: videoAsset?.id || null,
        title: title.trim(),
        subtitle: subtitle.trim() || null,
        badge_text: badgeText.trim() || null,
        aspect_ratio: aspectRatio,
        style: style,
        timestamp_seconds: videoAsset ? timestamp : null,
      });
      setResult(res);
      toast.success("Thumbnail generated successfully!", { id: tid });
    } catch (err: any) {
      toast.error("Thumbnail generation failed", {
        id: tid,
        description: err.message || "Failed to generate thumbnail.",
      });
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-xl w-full max-h-[92vh] overflow-y-auto shadow-2xl border border-slate-200 flex flex-col">
        {/* Header */}
        <div className="p-5 border-b border-slate-100 flex items-center justify-between sticky top-0 bg-white/95 backdrop-blur-sm z-10">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
              <ImageIcon size={18} />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">AI Thumbnail Generator</h2>
              <p className="text-xs text-slate-500">Design high-CTR cover graphics with auto keyframe extraction</p>
            </div>
          </div>
          <button
            onClick={onCancel}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        {/* Content */}
        <div className="p-5 space-y-4 flex-1">
          {result ? (
            <div className="space-y-4">
              <div className="rounded-xl overflow-hidden border border-slate-200 bg-slate-950 flex items-center justify-center shadow-inner">
                <img
                  src={result.download_url}
                  alt="Generated Thumbnail"
                  className="max-h-72 w-full object-contain"
                />
              </div>

              <div className="flex items-center justify-between text-xs text-slate-500 px-1">
                <span>Resolution: {result.width} × {result.height} ({result.aspect_ratio})</span>
                <span>Size: {Math.round(result.file_size / 1024)} KB</span>
              </div>

              <div className="flex gap-2">
                <a
                  href={result.download_url}
                  download={result.file_name || "thumbnail.jpg"}
                  target="_blank"
                  rel="noreferrer"
                  className="flex-1 py-2.5 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800 flex items-center justify-center gap-2 transition-all shadow-sm"
                >
                  <Download size={14} /> Download Thumbnail
                </a>
                <button
                  onClick={() => setResult(null)}
                  className="px-4 py-2.5 rounded-xl text-xs font-semibold text-slate-700 border border-slate-300 hover:bg-slate-50 transition-all"
                >
                  Adjust & Regenerate
                </button>
                <button
                  onClick={onDone}
                  className="px-4 py-2.5 rounded-xl text-xs font-semibold bg-slate-900 text-white hover:bg-slate-800 transition-all"
                >
                  Done
                </button>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              {/* Title input */}
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Headline Text *</label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. THE REAL TRUTH BEHIND..."
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs text-slate-900 font-semibold focus:outline-none focus:border-amber-500"
                />
              </div>

              {/* Subtitle & Badge Grid */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Subtitle (Optional)</label>
                  <input
                    type="text"
                    value={subtitle}
                    onChange={(e) => setSubtitle(e.target.value)}
                    placeholder="e.g. Full Interview & Breakdown"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs text-slate-900 focus:outline-none focus:border-amber-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Callout Badge</label>
                  <input
                    type="text"
                    value={badgeText}
                    onChange={(e) => setBadgeText(e.target.value)}
                    placeholder="e.g. WATCH NOW, NEW, EP 04"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs text-slate-900 focus:outline-none focus:border-amber-500"
                  />
                </div>
              </div>

              {/* Aspect Ratio Selector */}
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">Aspect Ratio</label>
                <div className="grid grid-cols-3 gap-2">
                  {RATIOS.map((r) => (
                    <button
                      key={r.id}
                      type="button"
                      onClick={() => setAspectRatio(r.id as any)}
                      className={`p-2.5 rounded-xl border text-left transition-all ${
                        aspectRatio === r.id
                          ? "border-amber-500 bg-amber-50/50 text-slate-900 ring-1 ring-amber-500"
                          : "border-slate-200 hover:border-slate-300 text-slate-600"
                      }`}
                    >
                      <div className="text-xs font-bold">{r.label}</div>
                      <div className="text-[10px] text-slate-400 mt-0.5">{r.dims}</div>
                    </button>
                  ))}
                </div>
              </div>

              {/* Theme / Style Selector */}
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">Color & Aesthetic Style</label>
                <div className="grid grid-cols-2 gap-2">
                  {STYLES.map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => setStyle(s.id as any)}
                      className={`p-2.5 rounded-xl border text-left transition-all ${
                        style === s.id
                          ? "border-amber-500 bg-amber-50/40 text-slate-900 ring-1 ring-amber-500"
                          : "border-slate-200 hover:border-slate-300 text-slate-600"
                      }`}
                    >
                      <div className="flex items-center gap-1.5">
                        <span className="w-2.5 h-2.5 rounded-full border border-slate-300" style={{ background: s.color }} />
                        <span className="text-xs font-bold">{s.label}</span>
                      </div>
                      <div className="text-[10px] text-slate-400 mt-0.5 line-clamp-1">{s.desc}</div>
                    </button>
                  ))}
                </div>
              </div>

              {/* Video frame timestamp if video asset exists */}
              {videoAsset && (
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="text-xs font-semibold text-slate-600 flex items-center gap-1">
                      <Film size={12} /> Video Frame Timestamp
                    </label>
                    <span className="text-xs font-mono text-slate-500">{timestamp.toFixed(1)}s</span>
                  </div>
                  <input
                    type="range"
                    min="0.5"
                    max="60"
                    step="0.5"
                    value={timestamp}
                    onChange={(e) => setTimestamp(parseFloat(e.target.value))}
                    className="w-full accent-amber-500"
                  />
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        {!result && (
          <div className="p-4 border-t border-slate-100 flex items-center justify-end gap-2 bg-slate-50/50">
            <button
              onClick={onCancel}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100 transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleGenerate}
              disabled={generating}
              className="px-5 py-2 rounded-xl text-xs font-semibold bg-amber-500 hover:bg-amber-600 text-white flex items-center gap-2 transition-all shadow-sm disabled:opacity-50"
            >
              {generating ? (
                <>
                  <Loader2 size={13} className="animate-spin" /> Rendering Thumbnail…
                </>
              ) : (
                <>
                  <Sparkles size={13} /> Render Thumbnail
                </>
              )}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

import { useEffect, useState } from "react";
import {
  Sparkles, X, Check, Loader2, AlertCircle, Film,
  Scissors, Download, Clock, Zap,
} from "lucide-react";
import { toast } from "sonner";
import { api } from "../../lib/api";
import type { Asset } from "../../lib/types";

interface Props {
  asset: Asset;
  onDone: () => void;
  onCancel: () => void;
}

interface JobResult {
  job_id: string;
  status: string;
  progress_percent: number;
  edited_asset_id?: string;
  download_url?: string;
  processing_seconds?: number;
  silences_removed?: number;
  captions_generated?: number;
  error_message?: string;
}

export function VideoEditModal({ asset, onDone, onCancel }: Props) {
  const [presets, setPresets] = useState<any[]>([]);
  const [selectedPreset, setSelectedPreset] = useState("documentary");
  const [aspectRatio, setAspectRatio] = useState("9:16");
  const [removeSilence, setRemoveSilence] = useState(true);
  const [colorGrade, setColorGrade] = useState("cinematic");
  const [loadingPresets, setLoadingPresets] = useState(true);

  // Job execution state
  const [jobId, setJobId] = useState<string | null>(null);
  const [jobResult, setJobResult] = useState<JobResult | null>(null);
  const [progress, setProgress] = useState(0);
  const [statusMsg, setStatusMsg] = useState("");
  const [starting, setStarting] = useState(false);

  // Load presets on mount
  useEffect(() => {
    api.listVideoEditPresets()
      .then(res => setPresets(res.presets || []))
      .catch(() => {
        // Fallback presets if backend unavailable
        setPresets([
          { name: "documentary", display_name: "Documentary Impact", description: "Paced for narrative storytelling with natural colour grade", default_aspect_ratio: "16:9" },
          { name: "social_reel", display_name: "Social Reel (9:16)", description: "Vertical smart crop for TikTok / Reels with auto silence removal", default_aspect_ratio: "9:16" },
          { name: "podcast", display_name: "Podcast Studio", description: "Enhanced voice clarity and balanced audio normalisation", default_aspect_ratio: "16:9" },
          { name: "corporate", display_name: "Corporate Clean", description: "Professional, clean visual presentation", default_aspect_ratio: "16:9" },
          { name: "ngo_awareness", display_name: "NGO Awareness", description: "High-impact emotional storytelling preset", default_aspect_ratio: "16:9" },
        ]);
      })
      .finally(() => setLoadingPresets(false));
  }, []);

  // Poll job status
  useEffect(() => {
    if (!jobId || jobResult?.status === "completed" || jobResult?.status === "failed") return;

    const interval = setInterval(async () => {
      try {
        const res = await api.getAIEditJob(jobId);
        setJobResult(res as JobResult);
        setProgress(res.progress_percent || 0);

        if (res.status === "processing") {
          setStatusMsg("Applying edits — silence removal, colour grading, smart crop…");
        } else if (res.status === "queued") {
          setStatusMsg("Job queued, starting shortly…");
        }

        if (res.status === "completed") {
          clearInterval(interval);
          toast.success("Video editing complete!", {
            description: `${res.silences_removed ? `${res.silences_removed} silent segments removed · ` : ""}${res.processing_seconds ? `${Math.round(res.processing_seconds)}s processing time` : ""}`,
          });
        } else if (res.status === "failed") {
          clearInterval(interval);
          toast.error("Video editing failed", { description: res.error_message || "An unexpected error occurred." });
        }
      } catch {
        /* keep polling */
      }
    }, 2500);

    return () => clearInterval(interval);
  }, [jobId, jobResult?.status]);

  const handleStartEdit = async () => {
    setStarting(true);
    try {
      const res = await api.startAIEdit({
        asset_id: asset.id,
        preset: selectedPreset,
        target_aspect_ratio: aspectRatio,
        remove_silences: removeSilence,
        brand_caption_colour: colorGrade === "none" ? undefined : colorGrade,
      });
      setJobId(res.job_id);
      setJobResult({ ...res, status: res.status });
      setProgress(res.progress_percent || 0);
      setStatusMsg("Job queued, starting shortly…");
    } catch (err: any) {
      toast.error("Failed to start editing job", { description: err.message || "Please try again." });
    } finally {
      setStarting(false);
    }
  };

  const handleDownload = () => {
    if (!jobResult?.download_url) return;
    const a = document.createElement("a");
    a.href = api.resolveMediaUrl(jobResult.download_url);
    a.download = `edited_${selectedPreset}_${asset.original_filename || asset.file_name}`;
    a.click();
  };

  const isCompleted = jobResult?.status === "completed";
  const isFailed = jobResult?.status === "failed";
  const isProcessing = !!jobId && !isCompleted && !isFailed;

  return (
    <div className="fixed inset-0 bg-slate-900/70 backdrop-blur-sm z-50 flex items-center justify-center p-4" style={{ fontFamily: "'Inter', sans-serif" }}>
      <div className="bg-white rounded-2xl p-6 max-w-md w-full shadow-2xl border border-slate-200">

        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-100 mb-5">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-emerald-50 flex items-center justify-center">
              <Sparkles size={18} className="text-emerald-700" />
            </div>
            <div>
              <h3 className="font-bold text-sm text-slate-900">AI Video Editing Studio</h3>
              <p className="text-xs text-slate-400 truncate max-w-[220px]">{asset.original_filename || asset.file_name}</p>
            </div>
          </div>
          {!isProcessing && (
            <button onClick={onCancel} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500 transition-colors">
              <X size={16} />
            </button>
          )}
        </div>

        {/* ── SETTINGS FORM ── */}
        {!jobId && (
          <div className="space-y-4">
            {/* Preset selector */}
            <div>
              <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mb-2">
                <Film size={13} /> Editing Preset
              </label>
              {loadingPresets ? (
                <div className="flex items-center gap-2 p-3 text-xs text-slate-400">
                  <Loader2 size={13} className="animate-spin" /> Loading presets…
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-2">
                  {presets.map(p => {
                    const isSelected = selectedPreset === p.name;
                    return (
                      <button
                        key={p.name}
                        type="button"
                        onClick={() => {
                          setSelectedPreset(p.name);
                          if (p.default_aspect_ratio) setAspectRatio(p.default_aspect_ratio);
                        }}
                        className={`p-3 rounded-xl text-left border transition-all ${isSelected ? "bg-emerald-50 border-emerald-500" : "bg-white border-slate-200 hover:bg-slate-50"}`}
                      >
                        <div className="flex items-center justify-between">
                          <span className={`text-xs font-semibold ${isSelected ? "text-emerald-900" : "text-slate-800"}`}>{p.display_name || p.name}</span>
                          {isSelected && <Check size={13} className="text-emerald-600 shrink-0" />}
                        </div>
                        <p className="text-[11px] text-slate-500 mt-0.5">{p.description}</p>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Aspect ratio & colour grade */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Aspect Ratio</label>
                <select
                  value={aspectRatio}
                  onChange={e => setAspectRatio(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
                >
                  <option value="9:16">9:16 Vertical (TikTok / Reels)</option>
                  <option value="16:9">16:9 Widescreen (YouTube / TV)</option>
                  <option value="1:1">1:1 Square (Instagram Feed)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Colour Grade</label>
                <select
                  value={colorGrade}
                  onChange={e => setColorGrade(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
                >
                  <option value="cinematic">Cinematic Warm</option>
                  <option value="vibrant">Vibrant Social</option>
                  <option value="documentary">Documentary Natural</option>
                  <option value="none">Original Colours</option>
                </select>
              </div>
            </div>

            {/* Silence removal toggle */}
            <div className="flex items-center justify-between p-3 rounded-xl bg-slate-50 border border-slate-200">
              <div className="flex items-center gap-2">
                <Scissors size={14} className="text-emerald-600" />
                <div>
                  <div className="text-xs font-semibold text-slate-800">Auto Silence Removal</div>
                  <div className="text-[10px] text-slate-500">Trim dead pauses & silent gaps</div>
                </div>
              </div>
              <input
                type="checkbox"
                checked={removeSilence}
                onChange={e => setRemoveSilence(e.target.checked)}
                className="w-4 h-4 accent-emerald-600 rounded cursor-pointer"
              />
            </div>

            {/* Actions */}
            <div className="flex gap-2 pt-1">
              <button
                onClick={onCancel}
                className="flex-1 py-2.5 rounded-xl text-xs font-semibold border border-slate-200 text-slate-600 hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleStartEdit}
                disabled={starting || loadingPresets}
                className="flex-1 py-2.5 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800 disabled:opacity-50 flex items-center justify-center gap-1.5 transition-colors"
              >
                {starting ? <Loader2 size={13} className="animate-spin" /> : <Sparkles size={13} />}
                Start AI Edit
              </button>
            </div>
          </div>
        )}

        {/* ── PROCESSING ── */}
        {isProcessing && (
          <div className="py-6 flex flex-col items-center justify-center text-center space-y-4">
            <div className="relative w-20 h-20 flex items-center justify-center">
              <Loader2 className="w-16 h-16 text-emerald-600 animate-spin" />
              <span className="absolute text-sm font-bold text-slate-800">{progress}%</span>
            </div>
            <div>
              <h4 className="font-bold text-base text-slate-900">Processing with AI…</h4>
              <p className="text-xs text-slate-500 mt-1 max-w-xs">{statusMsg}</p>
            </div>
            <div className="w-full bg-slate-100 rounded-full h-2">
              <div className="bg-emerald-600 h-2 rounded-full transition-all duration-700" style={{ width: `${progress}%` }} />
            </div>
            <p className="text-[11px] text-slate-400">This may take a minute. You can close this window and check back in Assets.</p>
          </div>
        )}

        {/* ── COMPLETED ── */}
        {isCompleted && (
          <div className="py-4 flex flex-col items-center justify-center text-center space-y-4">
            <div className="w-16 h-16 rounded-full bg-emerald-100 flex items-center justify-center">
              <Check size={32} className="text-emerald-700" />
            </div>
            <div>
              <h4 className="font-bold text-lg text-slate-900">Editing Complete 🎉</h4>
              <p className="text-xs text-slate-500 mt-1">Your edited video has been saved to this project's assets.</p>
            </div>

            {/* Stats */}
            <div className="flex items-center gap-4 text-xs text-slate-600">
              {jobResult?.silences_removed != null && jobResult.silences_removed > 0 && (
                <div className="flex items-center gap-1">
                  <Scissors size={12} className="text-emerald-600" />
                  {jobResult.silences_removed} silence{jobResult.silences_removed !== 1 ? "s" : ""} removed
                </div>
              )}
              {jobResult?.processing_seconds != null && (
                <div className="flex items-center gap-1">
                  <Clock size={12} className="text-slate-400" />
                  {Math.round(jobResult.processing_seconds)}s
                </div>
              )}
              {jobResult?.captions_generated != null && jobResult.captions_generated > 0 && (
                <div className="flex items-center gap-1">
                  <Zap size={12} className="text-amber-500" />
                  {jobResult.captions_generated} captions
                </div>
              )}
            </div>

            <div className="flex gap-2 w-full pt-1">
              <button
                onClick={onDone}
                className="flex-1 py-2.5 rounded-xl text-xs font-semibold border border-slate-200 text-slate-600 hover:bg-slate-50 transition-colors"
              >
                Close
              </button>
              {jobResult?.download_url ? (
                <button
                  onClick={handleDownload}
                  className="flex-1 py-2.5 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800 flex items-center justify-center gap-1.5 transition-colors"
                >
                  <Download size={13} /> Download Edited Video
                </button>
              ) : (
                <button
                  onClick={onDone}
                  className="flex-1 py-2.5 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800 flex items-center justify-center gap-1.5 transition-colors"
                >
                  <Check size={13} /> View in Assets
                </button>
              )}
            </div>
          </div>
        )}

        {/* ── FAILED ── */}
        {isFailed && (
          <div className="py-4 flex flex-col items-center justify-center text-center space-y-4">
            <div className="w-16 h-16 rounded-full bg-red-100 flex items-center justify-center">
              <AlertCircle size={28} className="text-red-600" />
            </div>
            <div>
              <h4 className="font-bold text-base text-slate-900">Editing Failed</h4>
              <p className="text-xs text-red-600 mt-1">{jobResult?.error_message || "An unexpected error occurred."}</p>
            </div>
            <div className="flex gap-2 w-full">
              <button
                onClick={onCancel}
                className="flex-1 py-2.5 rounded-xl text-xs font-semibold border border-slate-200 text-slate-600 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                onClick={() => { setJobId(null); setJobResult(null); setProgress(0); }}
                className="flex-1 py-2.5 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800"
              >
                Try Again
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

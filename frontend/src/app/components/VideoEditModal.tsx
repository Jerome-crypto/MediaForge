import { useEffect, useState } from "react";
import { Sparkles, X, Check, Loader2, AlertCircle, Film, Scissors, Sliders } from "lucide-react";
import { api } from "../../lib/api";
import type { Asset } from "../../lib/types";

interface Props {
  asset: Asset;
  onDone: () => void;
  onCancel: () => void;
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
  const [jobStatus, setJobStatus] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [jobMsg, setJobMsg] = useState("");
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api.listVideoEditPresets()
      .then(res => {
        setPresets(res.presets || []);
      })
      .catch(() => {
        setPresets([
          { name: "documentary", display_name: "Documentary Impact", description: "Paced for narrative storytelling with natural color grade", default_aspect_ratio: "16:9" },
          { name: "social_reel", display_name: "Social Reel (9:16)", description: "Vertical smart crop for TikTok/Reels with auto silence removal", default_aspect_ratio: "9:16" },
          { name: "podcast", display_name: "Podcast Studio", description: "Enhanced voice clarity and balanced audio normalization", default_aspect_ratio: "16:9" },
          { name: "corporate", display_name: "Corporate Clean", description: "Professional, clean visual presentation", default_aspect_ratio: "16:9" },
          { name: "ngo_awareness", display_name: "NGO Awareness", description: "High-impact emotional storytelling preset", default_aspect_ratio: "16:9" },
        ]);
      })
      .finally(() => setLoadingPresets(false));
  }, []);

  // Poll job status if jobId is set
  useEffect(() => {
    if (!jobId || jobStatus === "completed" || jobStatus === "failed") return;

    const interval = setInterval(async () => {
      try {
        const res = await api.getAIEditJob(jobId);
        setJobStatus(res.status);
        setProgress(res.progress_percent || 0);
        setJobMsg(res.status === "processing" ? "Editing video in background..." : res.status);
        if (res.status === "completed") {
          clearInterval(interval);
          setTimeout(() => onDone(), 1500);
        } else if (res.status === "failed") {
          clearInterval(interval);
          setError(res.error_message || "AI editing job failed.");
        }
      } catch (err: any) {
        /* continue polling */
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [jobId, jobStatus]);

  const handleStartEdit = async () => {
    setStarting(true);
    setError("");
    try {
      const res = await api.startAIEdit({
        asset_id: asset.id,
        preset: selectedPreset,
        target_aspect_ratio: aspectRatio,
        remove_silences: removeSilence,
      });
      setJobId(res.job_id);
      setJobStatus(res.status);
      setProgress(res.progress_percent || 0);
      setJobMsg("Job queued...");
    } catch (err: any) {
      setError(err.message || "Failed to start AI editing job.");
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4" style={{ fontFamily: "'Inter', sans-serif" }}>
      <div className="bg-white rounded-2xl p-6 max-w-md w-full shadow-2xl border border-slate-200">
        
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-100 mb-4">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-700 flex items-center justify-center font-bold">
              ✨
            </div>
            <div>
              <h3 className="font-bold text-base text-slate-900">AI Video Editing Studio</h3>
              <p className="text-xs text-slate-500 truncate max-w-[240px]">{asset.original_filename || asset.file_name}</p>
            </div>
          </div>
          <button onClick={onCancel} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">
            <X size={18} />
          </button>
        </div>

        {jobId ? (
          /* Job Progress View */
          <div className="py-6 flex flex-col items-center justify-center text-center space-y-4">
            {jobStatus === "completed" ? (
              <>
                <div className="w-16 h-16 rounded-full bg-emerald-100 text-emerald-700 flex items-center justify-center">
                  <Check size={32} />
                </div>
                <h4 className="font-bold text-lg text-slate-900">Editing Completed! 🎉</h4>
                <p className="text-xs text-slate-600">New edited video asset created and added to your project.</p>
              </>
            ) : jobStatus === "failed" ? (
              <>
                <div className="w-16 h-16 rounded-full bg-red-100 text-red-600 flex items-center justify-center">
                  <AlertCircle size={32} />
                </div>
                <h4 className="font-bold text-lg text-slate-900">Editing Failed</h4>
                <p className="text-xs text-red-600">{error || jobMsg}</p>
                <button onClick={() => setJobId(null)} className="px-4 py-2 bg-emerald-700 text-white rounded-xl text-xs font-semibold">
                  Try Again
                </button>
              </>
            ) : (
              <>
                <div className="relative w-20 h-20 flex items-center justify-center">
                  <Loader2 className="w-16 h-16 text-emerald-600 animate-spin" />
                  <span className="absolute text-xs font-bold text-slate-800">{progress}%</span>
                </div>
                <h4 className="font-bold text-base text-slate-900">Processing Video with AI…</h4>
                <p className="text-xs text-slate-500">{jobMsg || "Applying smart crop, silence removal, and color grading..."}</p>
                <div className="w-full bg-slate-100 rounded-full h-2">
                  <div className="bg-emerald-600 h-2 rounded-full transition-all duration-500" style={{ width: `${progress}%` }} />
                </div>
              </>
            )}
          </div>
        ) : (
          /* Settings Form View */
          <div className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5 flex items-center gap-1">
                <Film size={13} /> Editing Preset
              </label>
              {loadingPresets ? (
                <div className="p-3 text-xs text-slate-500 flex items-center gap-2">
                  <Loader2 size={13} className="animate-spin" /> Loading presets…
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-2">
                  {presets.map(p => {
                    const presetKey = p.name;
                    const isSelected = selectedPreset === presetKey;
                    return (
                      <button
                        key={presetKey}
                        type="button"
                        onClick={() => {
                          setSelectedPreset(presetKey);
                          if (p.default_aspect_ratio) setAspectRatio(p.default_aspect_ratio);
                        }}
                        className={`p-3 rounded-xl text-left border transition-all ${isSelected ? "bg-emerald-50 border-emerald-600 text-emerald-950" : "bg-white border-slate-200 hover:bg-slate-50 text-slate-800"}`}
                      >
                        <div className="font-semibold text-xs flex items-center justify-between">
                          <span>{p.display_name || p.name}</span>
                          {isSelected && <Check size={14} className="text-emerald-700" />}
                        </div>
                        <p className="text-[11px] text-slate-500 mt-1">{p.description}</p>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Target Aspect Ratio</label>
                <select
                  value={aspectRatio}
                  onChange={e => setAspectRatio(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs focus:outline-none bg-white"
                >
                  <option value="9:16">9:16 Vertical (TikTok/Reels)</option>
                  <option value="16:9">16:9 Widescreen (YouTube/TV)</option>
                  <option value="1:1">1:1 Square (Instagram/Feed)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Color Grade Look</label>
                <select
                  value={colorGrade}
                  onChange={e => setColorGrade(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs focus:outline-none bg-white"
                >
                  <option value="cinematic">Cinematic Warm</option>
                  <option value="vibrant">Vibrant Social</option>
                  <option value="documentary">Documentary Natural</option>
                  <option value="none">Original Colors</option>
                </select>
              </div>
            </div>

            <div className="flex items-center justify-between p-3 rounded-xl bg-slate-50 border border-slate-200">
              <div className="flex items-center gap-2">
                <Scissors size={14} className="text-emerald-700" />
                <div>
                  <div className="text-xs font-semibold text-slate-800">Auto Silence Removal</div>
                  <div className="text-[10px] text-slate-500">Trim dead pauses & silent gaps</div>
                </div>
              </div>
              <input
                type="checkbox"
                checked={removeSilence}
                onChange={e => setRemoveSilence(e.target.checked)}
                className="w-4 h-4 accent-emerald-700 rounded cursor-pointer"
              />
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700 flex items-center gap-2">
                <AlertCircle size={14} />{error}
              </div>
            )}

            <div className="flex gap-2 pt-2">
              <button
                onClick={onCancel}
                className="flex-1 py-2.5 rounded-xl text-xs font-semibold border border-slate-200 text-slate-600 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                onClick={handleStartEdit}
                disabled={starting}
                className="flex-1 py-2.5 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800 disabled:opacity-50 flex items-center justify-center gap-1.5"
              >
                {starting ? <Loader2 size={13} className="animate-spin" /> : <Sparkles size={13} />}
                Start AI Edit
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

import { useRef, useState } from "react";
import { Play, Pause, Check, X, Scissors, Loader2, AlertCircle, Download } from "lucide-react";
import { toast } from "sonner";
import { api, formatBytes } from "../../lib/api";
import type { Asset } from "../../lib/types";

interface Props {
  asset: Asset;
  onDone: (clippedAssetId: string) => void;
  onCancel: () => void;
}

interface ClipResult {
  clipped_asset_id: string;
  download_url: string;
  duration_seconds: number;
  file_size: number;
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 10);
  return `${m}:${s.toString().padStart(2, "0")}.${ms}`;
}

export function ClipTrimmer({ asset, onDone, onCancel }: Props) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const timelineRef = useRef<HTMLDivElement>(null);

  const [duration, setDuration] = useState(0);
  const [currentTime, setCurrentTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [start, setStart] = useState(0);
  const [end, setEnd] = useState(0);
  const [saving, setSaving] = useState(false);
  const [previewMode, setPreviewMode] = useState(false);
  const [clipResult, setClipResult] = useState<ClipResult | null>(null);
  const [videoLoadError, setVideoLoadError] = useState(false);

  const handleMetadata = () => {
    const v = videoRef.current;
    if (!v) return;
    const d = v.duration;
    setDuration(d);
    setEnd(d);
  };

  const handleTimeUpdate = () => {
    const v = videoRef.current;
    if (!v) return;
    setCurrentTime(v.currentTime);
    if (previewMode && v.currentTime >= end) {
      v.pause();
      setPlaying(false);
    }
  };

  const handleEnded = () => setPlaying(false);

  const toggle = () => {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused) {
      if (previewMode) v.currentTime = start;
      v.play();
      setPlaying(true);
    } else {
      v.pause();
      setPlaying(false);
    }
  };

  const handleTimelineClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const v = videoRef.current;
    const bar = timelineRef.current;
    if (!v || !bar || !duration) return;
    const rect = bar.getBoundingClientRect();
    const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const t = ratio * duration;
    v.currentTime = t;
    setCurrentTime(t);
  };

  const handleStartDrag = (e: React.MouseEvent) => {
    e.preventDefault();
    const bar = timelineRef.current;
    if (!bar || !duration) return;
    const onMove = (ev: MouseEvent) => {
      const rect = bar.getBoundingClientRect();
      const ratio = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      const t = ratio * duration;
      if (t < end - 0.5) {
        setStart(parseFloat(t.toFixed(2)));
        if (videoRef.current) { videoRef.current.currentTime = t; setCurrentTime(t); }
      }
    };
    const onUp = () => { document.removeEventListener("mousemove", onMove); document.removeEventListener("mouseup", onUp); };
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  };

  const handleEndDrag = (e: React.MouseEvent) => {
    e.preventDefault();
    const bar = timelineRef.current;
    if (!bar || !duration) return;
    const onMove = (ev: MouseEvent) => {
      const rect = bar.getBoundingClientRect();
      const ratio = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      const t = ratio * duration;
      if (t > start + 0.5) {
        setEnd(parseFloat(t.toFixed(2)));
        if (videoRef.current) { videoRef.current.currentTime = t; setCurrentTime(t); }
      }
    };
    const onUp = () => { document.removeEventListener("mousemove", onMove); document.removeEventListener("mouseup", onUp); };
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  };

  const clipDuration = end - start;

  const handleSave = async () => {
    setSaving(true);
    try {
      const result = await api.trimAssetClip(asset.id, start, end);
      setClipResult(result);
      toast.success("Clip saved!", { description: `${formatTime(result.duration_seconds)} · ${formatBytes(result.file_size)}` });
    } catch (e: any) {
      toast.error("Trim failed", { description: e.message || "Please try again." });
    } finally {
      setSaving(false);
    }
  };

  const handleDownload = () => {
    if (!clipResult?.download_url) return;
    const a = document.createElement("a");
    a.href = clipResult.download_url;
    a.download = `clip_${asset.original_filename || asset.file_name}`;
    a.click();
  };

  const startPct = duration > 0 ? (start / duration) * 100 : 0;
  const endPct = duration > 0 ? (end / duration) * 100 : 100;
  const currentPct = duration > 0 ? (currentTime / duration) * 100 : 0;
  const hasVideoUrl = !!(asset.download_url);

  // ── SUCCESS STATE ──
  if (clipResult) {
    return (
      <div className="flex flex-col gap-4 rounded-2xl p-6" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
        <div className="flex flex-col items-center text-center gap-4 py-4">
          <div className="w-16 h-16 rounded-full bg-emerald-100 flex items-center justify-center">
            <Check size={32} className="text-emerald-700" />
          </div>
          <div>
            <h3 style={{ fontWeight: 700, fontSize: "16px", color: "#0F172A" }}>Clip Ready!</h3>
            <p style={{ fontSize: "12px", color: "#64748B", marginTop: "4px" }}>
              Duration: {formatTime(clipResult.duration_seconds)} · Size: {formatBytes(clipResult.file_size)}
            </p>
          </div>
          <div className="flex gap-2 w-full">
            <button
              onClick={onCancel}
              className="flex-1 py-3 rounded-xl transition-all"
              style={{ background: "#F1F5F9", color: "#64748B", fontSize: "13px", fontWeight: 600 }}
            >
              Close
            </button>
            <button
              onClick={handleDownload}
              className="flex-1 flex items-center justify-center gap-2 py-3 rounded-xl transition-all"
              style={{ background: "#15803D", color: "white", fontSize: "13px", fontWeight: 600 }}
            >
              <Download size={14} /> Download Clip
            </button>
          </div>
          <button
            onClick={() => onDone(clipResult.clipped_asset_id)}
            style={{ fontSize: "12px", color: "#15803D", fontWeight: 600, textDecoration: "underline" }}
          >
            View in Assets
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4 rounded-2xl p-4" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Scissors size={16} style={{ color: "#15803D" }} />
          <span style={{ fontSize: "14px", fontWeight: 700, color: "#0F172A" }}>Trim Clip</span>
        </div>
        <button onClick={onCancel} className="p-1.5 rounded-lg" style={{ background: "#F1F5F9", color: "#64748B" }}>
          <X size={14} />
        </button>
      </div>

      {/* Asset info */}
      <div style={{ fontSize: "12px", color: "#64748B" }}>
        {asset.original_filename || asset.file_name} · {formatBytes(asset.size || 0)}
      </div>

      {/* Video preview or no-URL fallback */}
      <div className="rounded-xl overflow-hidden relative" style={{ background: "#0F172A", aspectRatio: "16/9" }}>
        {hasVideoUrl && !videoLoadError ? (
          <video
            ref={videoRef}
            src={asset.download_url || ""}
            className="w-full h-full object-contain"
            onLoadedMetadata={handleMetadata}
            onTimeUpdate={handleTimeUpdate}
            onEnded={handleEnded}
            onError={() => setVideoLoadError(true)}
            preload="metadata"
          />
        ) : (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-2">
            <AlertCircle size={24} className="text-slate-500" />
            <p style={{ fontSize: "12px", color: "#94A3B8", textAlign: "center", maxWidth: "200px" }}>
              {videoLoadError
                ? "Could not load video preview. Trimming will still work."
                : "No preview URL available. You can still set trim points and save."}
            </p>
          </div>
        )}
      </div>

      {/* Controls */}
      {hasVideoUrl && !videoLoadError && (
        <div className="flex items-center gap-3">
          <button
            onClick={toggle}
            className="w-9 h-9 rounded-full flex items-center justify-center shrink-0"
            style={{ background: "#15803D", color: "white" }}
          >
            {playing ? <Pause size={14} /> : <Play size={14} fill="white" />}
          </button>
          <div style={{ fontSize: "12px", color: "#64748B", minWidth: "80px" }}>
            {formatTime(currentTime)} / {formatTime(duration)}
          </div>
          <button
            onClick={() => setPreviewMode(p => !p)}
            className="ml-auto px-3 py-1 rounded-lg transition-all"
            style={{
              fontSize: "11px", fontWeight: 600,
              background: previewMode ? "#F0FDF4" : "#F1F5F9",
              color: previewMode ? "#15803D" : "#64748B",
              border: previewMode ? "1px solid #BBF7D0" : "1px solid transparent",
            }}
          >
            {previewMode ? "✂️ Preview: ON" : "Preview clip"}
          </button>
        </div>
      )}

      {/* Timeline */}
      <div className="flex flex-col gap-2">
        <div style={{ fontSize: "11px", fontWeight: 600, color: "#64748B" }}>TRIM REGION — drag the handles</div>
        <div
          ref={timelineRef}
          className="relative w-full rounded-full cursor-pointer select-none"
          style={{ height: "36px", background: "#F1F5F9" }}
          onClick={handleTimelineClick}
        >
          <div className="absolute inset-0 rounded-full" style={{ background: "#E2E8F0" }} />
          <div
            className="absolute top-0 bottom-0 rounded-full"
            style={{ left: `${startPct}%`, width: `${endPct - startPct}%`, background: "rgba(21, 128, 61, 0.18)", border: "2px solid #15803D" }}
          />
          <div
            className="absolute top-0 bottom-0 w-0.5 rounded-full pointer-events-none"
            style={{ left: `${currentPct}%`, background: "#F59E0B", zIndex: 10 }}
          />
          {/* Start handle */}
          <div
            className="absolute flex items-center justify-center rounded-full cursor-ew-resize z-20"
            style={{ left: `calc(${startPct}% - 10px)`, top: "3px", width: "20px", height: "30px", background: "#15803D", boxShadow: "0 2px 6px rgba(0,0,0,0.2)" }}
            onMouseDown={handleStartDrag}
          >
            <div className="flex flex-col gap-0.5">
              {[0, 1, 2].map(i => <div key={i} style={{ width: "2px", height: "2px", borderRadius: "1px", background: "white" }} />)}
            </div>
          </div>
          {/* End handle */}
          <div
            className="absolute flex items-center justify-center rounded-full cursor-ew-resize z-20"
            style={{ left: `calc(${endPct}% - 10px)`, top: "3px", width: "20px", height: "30px", background: "#15803D", boxShadow: "0 2px 6px rgba(0,0,0,0.2)" }}
            onMouseDown={handleEndDrag}
          >
            <div className="flex flex-col gap-0.5">
              {[0, 1, 2].map(i => <div key={i} style={{ width: "2px", height: "2px", borderRadius: "1px", background: "white" }} />)}
            </div>
          </div>
        </div>
        <div className="flex justify-between" style={{ fontSize: "11px", color: "#94A3B8" }}>
          <span>0:00</span>
          <span>{formatTime(duration)}</span>
        </div>
      </div>

      {/* Range info */}
      <div className="flex items-center gap-3 rounded-xl p-3" style={{ background: "#F0FDF4", border: "1px solid #BBF7D0" }}>
        <div className="flex-1">
          <div style={{ fontSize: "11px", color: "#64748B", marginBottom: "2px" }}>Selected range</div>
          <div style={{ fontSize: "13px", fontWeight: 700, color: "#0F172A" }}>{formatTime(start)} → {formatTime(end)}</div>
        </div>
        <div>
          <div style={{ fontSize: "11px", color: "#64748B", marginBottom: "2px" }}>Duration</div>
          <div style={{ fontSize: "13px", fontWeight: 700, color: "#15803D" }}>{formatTime(clipDuration)}</div>
        </div>
      </div>

      {/* Actions */}
      <div className="flex gap-2">
        <button
          onClick={onCancel}
          className="flex-1 py-3 rounded-xl transition-all"
          style={{ background: "#F1F5F9", color: "#64748B", fontSize: "13px", fontWeight: 600 }}
        >
          Cancel
        </button>
        <button
          onClick={handleSave}
          disabled={saving || clipDuration < 0.5}
          className="flex-1 flex items-center justify-center gap-2 py-3 rounded-xl transition-all"
          style={{
            background: "#15803D", color: "white", fontSize: "13px", fontWeight: 600,
            opacity: (saving || clipDuration < 0.5) ? 0.6 : 1,
          }}
        >
          {saving
            ? <><Loader2 size={14} className="animate-spin" /> Saving…</>
            : <><Check size={14} /> Save Clip</>}
        </button>
      </div>
    </div>
  );
}

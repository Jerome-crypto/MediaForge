import { useEffect, useRef, useState } from "react";
import { Play, Pause, Check, X, Scissors, Loader2, AlertCircle } from "lucide-react";
import { api, formatBytes } from "../../lib/api";
import type { Asset } from "../../lib/types";

interface Props {
  asset: Asset;
  onDone: (clippedAssetId: string) => void;
  onCancel: () => void;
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
  const [error, setError] = useState("");
  const [previewMode, setPreviewMode] = useState(false); // preview only the trimmed region

  // Once video metadata loads, set duration and default end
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
    // Stop at end handle when in preview mode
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
      // If preview mode, jump to start handle before playing
      if (previewMode) v.currentTime = start;
      v.play();
      setPlaying(true);
    } else {
      v.pause();
      setPlaying(false);
    }
  };

  // Seek by clicking timeline bar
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

  // Drag start handle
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
        if (videoRef.current) {
          videoRef.current.currentTime = t;
          setCurrentTime(t);
        }
      }
    };
    const onUp = () => {
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup", onUp);
    };
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  };

  // Drag end handle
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
        if (videoRef.current) {
          videoRef.current.currentTime = t;
          setCurrentTime(t);
        }
      }
    };
    const onUp = () => {
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup", onUp);
    };
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  };

  const clipDuration = end - start;

  const handleSave = async () => {
    setSaving(true);
    setError("");
    try {
      const result = await api.trimAssetClip(asset.id, start, end);
      onDone(result.clipped_asset_id);
    } catch (e: any) {
      setError(e.message || "Trim failed. Please try again.");
    } finally {
      setSaving(false);
    }
  };

  const startPct = duration > 0 ? (start / duration) * 100 : 0;
  const endPct = duration > 0 ? (end / duration) * 100 : 100;
  const currentPct = duration > 0 ? (currentTime / duration) * 100 : 0;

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
        {asset.original_filename} · {formatBytes(asset.size)}
      </div>

      {/* Video preview */}
      <div className="rounded-xl overflow-hidden" style={{ background: "#0F172A", aspectRatio: "16/9" }}>
        <video
          ref={videoRef}
          src={asset.download_url || ""}
          className="w-full h-full object-contain"
          onLoadedMetadata={handleMetadata}
          onTimeUpdate={handleTimeUpdate}
          onEnded={handleEnded}
          preload="metadata"
        />
      </div>

      {/* Controls */}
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
        {/* Preview mode toggle */}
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

      {/* Timeline with trim handles */}
      <div className="flex flex-col gap-2">
        <div style={{ fontSize: "11px", fontWeight: 600, color: "#64748B" }}>TRIM REGION — drag the handles</div>
        <div
          ref={timelineRef}
          className="relative w-full rounded-full cursor-pointer select-none"
          style={{ height: "36px", background: "#F1F5F9" }}
          onClick={handleTimelineClick}
        >
          {/* Full track background */}
          <div className="absolute inset-0 rounded-full" style={{ background: "#E2E8F0" }} />

          {/* Selected region (green) */}
          <div
            className="absolute top-0 bottom-0 rounded-full"
            style={{
              left: `${startPct}%`,
              width: `${endPct - startPct}%`,
              background: "rgba(21, 128, 61, 0.18)",
              border: "2px solid #15803D",
            }}
          />

          {/* Playhead */}
          <div
            className="absolute top-0 bottom-0 w-0.5 rounded-full"
            style={{
              left: `${currentPct}%`,
              background: "#F59E0B",
              zIndex: 10,
              pointerEvents: "none",
            }}
          />

          {/* Start handle */}
          <div
            className="absolute flex items-center justify-center rounded-full cursor-ew-resize z-20"
            style={{
              left: `calc(${startPct}% - 10px)`,
              top: "3px",
              width: "20px",
              height: "30px",
              background: "#15803D",
              boxShadow: "0 2px 6px rgba(0,0,0,0.2)",
            }}
            onMouseDown={handleStartDrag}
          >
            <div className="flex flex-col gap-0.5">
              {[0,1,2].map(i => (
                <div key={i} style={{ width: "2px", height: "2px", borderRadius: "1px", background: "white" }} />
              ))}
            </div>
          </div>

          {/* End handle */}
          <div
            className="absolute flex items-center justify-center rounded-full cursor-ew-resize z-20"
            style={{
              left: `calc(${endPct}% - 10px)`,
              top: "3px",
              width: "20px",
              height: "30px",
              background: "#15803D",
              boxShadow: "0 2px 6px rgba(0,0,0,0.2)",
            }}
            onMouseDown={handleEndDrag}
          >
            <div className="flex flex-col gap-0.5">
              {[0,1,2].map(i => (
                <div key={i} style={{ width: "2px", height: "2px", borderRadius: "1px", background: "white" }} />
              ))}
            </div>
          </div>
        </div>

        {/* Time labels */}
        <div className="flex justify-between" style={{ fontSize: "11px", color: "#94A3B8" }}>
          <span>0:00</span>
          <span>{formatTime(duration)}</span>
        </div>
      </div>

      {/* Selected range info */}
      <div className="flex items-center gap-3 rounded-xl p-3" style={{ background: "#F0FDF4", border: "1px solid #BBF7D0" }}>
        <div className="flex-1">
          <div style={{ fontSize: "11px", color: "#64748B", marginBottom: "2px" }}>Selected range</div>
          <div style={{ fontSize: "13px", fontWeight: 700, color: "#0F172A" }}>
            {formatTime(start)} → {formatTime(end)}
          </div>
        </div>
        <div>
          <div style={{ fontSize: "11px", color: "#64748B", marginBottom: "2px" }}>Duration</div>
          <div style={{ fontSize: "13px", fontWeight: 700, color: "#15803D" }}>{formatTime(clipDuration)}</div>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="rounded-xl p-3 flex items-center gap-2" style={{ background: "#FEF2F2", border: "1px solid #FECACA" }}>
          <AlertCircle size={14} style={{ color: "#DC2626" }} />
          <span style={{ fontSize: "12px", color: "#7F1D1D" }}>{error}</span>
        </div>
      )}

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
          disabled={saving || clipDuration < 0.5 || !duration}
          className="flex-1 flex items-center justify-center gap-2 py-3 rounded-xl transition-all"
          style={{
            background: "#15803D",
            color: "white",
            fontSize: "13px",
            fontWeight: 600,
            opacity: (saving || clipDuration < 0.5 || !duration) ? 0.6 : 1,
          }}
        >
          {saving ? (
            <><Loader2 size={14} className="animate-spin" /> Saving clip…</>
          ) : (
            <><Check size={14} /> Use This Clip</>
          )}
        </button>
      </div>
    </div>
  );
}

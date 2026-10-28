import { useEffect, useRef, useState } from "react";
import { NavigateFn } from "../App";
import {
  Download, Share2, Copy, Check, Play, Pause,
  ChevronLeft, FileText, Video, Mic, Image, Package, ArrowDownToLine,
  Loader2, AlertCircle, RefreshCw, Send, Scissors, Trash2, X, Languages
} from "lucide-react";
import { toast } from "sonner";
import { api } from "../../lib/api";
import { ApiError } from "../../lib/api";
import { getAccessToken } from "../../lib/auth";
import type { Asset, Project } from "../../lib/types";
import { ClipTrimmer } from "./ClipTrimmer";
import { VideoEditModal } from "./VideoEditModal";
import { PublishPostModal } from "./PublishPostModal";
import { ThumbnailModal } from "./ThumbnailModal";
import { TranslateModal } from "./TranslateModal";

interface Props { navigate: NavigateFn; params?: any; }

const tabs = [
  { id: "overview", label: "Overview", icon: Package },
  { id: "content", label: "AI Content", icon: FileText },
  { id: "assets", label: "Assets", icon: Image },
  { id: "podcast", label: "Podcast", icon: Mic },
  { id: "video", label: "Video", icon: Video },
  { id: "exports", label: "Exports", icon: ArrowDownToLine },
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

function getAssetEmoji(mimeType: string, fileType: string): string {
  if (fileType === "generated_clip" || fileType?.includes("clip")) return "📱";
  if (mimeType?.startsWith("video/")) return "🎬";
  if (mimeType?.startsWith("audio/")) return "🎙️";
  if (mimeType?.startsWith("image/")) return "🖼️";
  if (mimeType?.includes("pdf")) return "📄";
  if (mimeType?.includes("word") || mimeType?.includes("doc")) return "📝";
  if (fileType === "generated_narration") return "🎙️";
  if (fileType === "generated_video") return "🎬";
  if (fileType === "generated_social") return "📱";
  return "📁";
}

function formatBytes(bytes: number): string {
  if (!bytes) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export function ProjectWorkspace({ navigate, params }: Props) {
  const projectId: string | undefined = params?.projectId || params?.project?.id;
  const paramProjectName: string = params?.projectName || params?.project?.title || "";

  const [project, setProject] = useState<Project | null>(null);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [generatedContent, setGeneratedContent] = useState<any[]>([]);
  const [narrations, setNarrations] = useState<any[]>([]);
  const [videoRenders, setVideoRenders] = useState<any[]>([]);
  const [podcasts, setPodcasts] = useState<any[]>([]);
  const [synthesizingPodcast, setSynthesizingPodcast] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("overview");
  const [isPlaying, setIsPlaying] = useState(false);
  const [showPublish, setShowPublish] = useState(false);
  const [publishContent, setPublishContent] = useState("");
  const [generatingContent, setGeneratingContent] = useState(false);
  const [generateError, setGenerateError] = useState("");
  const [trimmingAsset, setTrimmingAsset] = useState<Asset | null>(null);
  const [aiEditingAsset, setAiEditingAsset] = useState<Asset | null>(null);
  const [showThumbnailModal, setShowThumbnailModal] = useState(false);
  const [translatingItem, setTranslatingItem] = useState<any | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  // Synthesize narration modal & content actions
  const [narrateItem, setNarrateItem] = useState<any | null>(null);
  const [voices, setVoices] = useState<any[]>([]);
  const [selectedVoiceId, setSelectedVoiceId] = useState("");
  const [synthesizing, setSynthesizing] = useState(false);
  const [synthesizeMsg, setSynthesizeMsg] = useState("");
  const [regeneratingId, setRegeneratingId] = useState<string | null>(null);

  // Content regeneration modal state
  const [regenModalItem, setRegenModalItem] = useState<any | null>(null);
  const [regenPrompt, setRegenPrompt] = useState("");
  const [regenTone, setRegenTone] = useState("professional");
  const [regenError, setRegenError] = useState("");

  // Inline content studio state
  const [inlineContentType, setInlineContentType] = useState("social");
  const [inlinePrompt, setInlinePrompt] = useState("");
  const [showInlineCreate, setShowInlineCreate] = useState(false);
  const [generatingClips, setGeneratingClips] = useState(false);

  const handleAutoGenerateClips = async () => {
    if (!projectId) return;
    const targetVideo = assets.find(a => a.mime_type?.startsWith("video/")) || assets[0];
    if (!targetVideo) {
      toast.error("Please upload a video file first to generate vertical short clips.");
      return;
    }
    setGeneratingClips(true);
    const tid = toast.loading("Generating 9:16 vertical short clips...", {
      description: "Detecting viral moments, cropping to 9:16 & burning karaoke captions.",
    });
    try {
      const res = await api.generateClips(projectId, {
        assetId: targetVideo.id,
        preset: "social_reel",
        maxClips: 3,
      });
      await loadAll();
      toast.success(`Generated ${res.clips?.length || 0} vertical short clips!`, {
        id: tid,
        description: "Your clips are ready to preview and download.",
      });
    } catch (err: any) {
      toast.error("Clip generation failed", {
        id: tid,
        description: err.message || "Failed to generate short clips.",
      });
    } finally {
      setGeneratingClips(false);
    }
  };

  const handleSynthesizeMultiVoicePodcast = async () => {
    if (!projectId) return;
    setSynthesizingPodcast(true);
    const tid = toast.loading("Synthesizing multi-speaker podcast audio...", {
      description: "Parsing dialogue turns, synthesizing neural voices and mixing background music.",
    });
    try {
      let podcastId = podcasts[0]?.id;
      if (!podcastId) {
        const genRes = await api.generatePodcast({
          project_id: projectId,
          podcast_format: "interview_podcast",
          audience: "general",
          template_type: "educational",
        });
        podcastId = genRes.podcast_id;
      }
      if (!podcastId) throw new Error("Could not initialize podcast episode.");

      const res = await api.synthesizePodcastAudio(podcastId, {
        include_music: true,
      });
      await loadAll();
      toast.success("Podcast audio synthesized successfully!", {
        id: tid,
        description: `Rendered ${res.segments_rendered} dialogue turns (${Math.round(res.duration_seconds)}s).`,
      });
    } catch (err: any) {
      toast.error("Podcast synthesis failed", {
        id: tid,
        description: err.message || "Failed to synthesize multi-speaker dialogue audio.",
      });
    } finally {
      setSynthesizingPodcast(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [projectId]);

  const loadAll = async () => {
    if (!getAccessToken()) return;  // session expired — unauthorized handler will redirect
    setLoading(true);
    setError("");
    try {
      if (projectId) {
        const [proj, assetRes] = await Promise.all([
          api.getProject(projectId),
          api.listProjectAssets(projectId),
        ]);
        setProject(proj);
        setAssets(assetRes.items || []);

        // Load AI-generated content, narrations, video renders, and podcasts in parallel
        const [contentRes, narrationRes, videoRes, podcastRes] = await Promise.all([
          api.listGeneratedContent(projectId).catch(() => ({ items: [] })),
          api.listProjectNarrations(projectId).catch(() => ({ items: [] })),
          api.listProjectVideoRenders(projectId).catch(() => ({ items: [] })),
          api.listPodcasts(projectId).catch(() => ({ items: [] })),
        ]);
        setGeneratedContent(contentRes.items || []);
        setNarrations(narrationRes.items || []);
        setVideoRenders(videoRes.items || []);
        setPodcasts(podcastRes.items || []);
      }
    } catch (e: any) {
      // If the refresh mechanism also failed (401 after retry), don't show error —
      // the global unauthorized handler will have already navigated to sign-in.
      if (e instanceof ApiError && e.status === 401) return;
      setError(e.message || "Failed to load project");
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateContent = async (outputType: string) => {
    if (!projectId) return;
    setGeneratingContent(true);
    setGenerateError("");
    const toastId = toast.loading(`Generating ${outputType} content…`, { description: "Calling AI provider — this may take a few seconds." });
    try {
      await api.generateContent(
        projectId,
        outputType,
        `Generate professional ${outputType} content for this project titled "${project?.title || ""}"`
      );
      await loadAll();
      // Navigate to AI Content tab so user sees the result immediately
      setActiveTab("content");
      toast.success(`${outputType.charAt(0).toUpperCase() + outputType.slice(1)} content generated!`, {
        id: toastId,
        description: "Your content is ready. You can copy, edit or publish it below.",
      });
    } catch (e: any) {
      const msg = e.message || "Generation failed.";
      setGenerateError(msg);
      toast.error("Content generation failed", {
        id: toastId,
        description: msg.includes("API") || msg.includes("key")
          ? "Check your AI provider settings — a valid API key is required."
          : msg,
        duration: 7000,
      });
    } finally {
      setGeneratingContent(false);
    }
  };

  const handleDownloadAsset = (asset: Asset) => {
    if (asset.download_url) {
      const a = document.createElement("a");
      a.href = asset.download_url;
      a.download = asset.original_filename || asset.file_name;
      a.click();
    }
  };

  const projectTitle = project?.title || paramProjectName || "Project Workspace";
  const projectDate = project?.created_at
    ? new Date(project.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })
    : "";

  const uploadedAssets = assets.filter(a => !a.file_type?.startsWith("generated_") && !a.file_name?.startsWith("clip_"));
  const generatedAssets = assets.filter(a => a.file_type?.startsWith("generated_") || a.file_name?.startsWith("clip_"));

  const socialPost = generatedContent.find(c => c.content_type === "social" || c.content_type === "linkedin");
  const blogPost = generatedContent.find(c => c.content_type === "blog");
  const transcript = generatedContent.find(c => c.content_type === "transcript");

  if (loading) {
    return (
      <div className="flex flex-col h-full items-center justify-center gap-4" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
        <Loader2 size={32} className="animate-spin" style={{ color: "#15803D" }} />
        <div style={{ fontSize: "14px", color: "#64748B" }}>Loading workspace…</div>
      </div>
    );
  }

  if (error && !project) {
    return (
      <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
        <div className="p-4">
          <button onClick={() => navigate("library")} className="flex items-center gap-2 text-slate-500 mb-4">
            <ChevronLeft size={18} /> Back to Library
          </button>
          <div className="p-4 rounded-2xl bg-red-50 border border-red-200 flex items-start gap-3">
            <AlertCircle size={18} className="text-red-600 shrink-0 mt-0.5" />
            <div>
              <div className="font-semibold text-sm text-red-800">Failed to load project</div>
              <div className="text-xs text-red-700 mt-1">{error}</div>
              <button onClick={loadAll} className="mt-2 text-xs font-semibold text-red-700 underline flex items-center gap-1">
                <RefreshCw size={12} /> Retry
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Publish Modal */}
      {showPublish && projectId && (
        <PublishPostModal
          projectId={projectId}
          postText={publishContent || `Check out our new project: ${projectTitle}`}
          onClose={() => setShowPublish(false)}
        />
      )}

      {/* Content Regeneration Modal */}
      {regenModalItem && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 max-w-md w-full shadow-2xl border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <RefreshCw size={18} className="text-emerald-700" />
                <h3 className="font-bold text-base text-slate-900">Regenerate AI Content</h3>
              </div>
              <button onClick={() => setRegenModalItem(null)} className="p-1 rounded-lg hover:bg-slate-100 text-slate-500">
                <X size={16} />
              </button>
            </div>
            <div className="space-y-4">
              <p className="text-xs text-slate-500">
                Re-generate this <strong className="capitalize">{regenModalItem.content_type || "content"}</strong> with fresh narrative structures, new angles, or specific instructions.
              </p>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Tone / Style</label>
                <select
                  value={regenTone}
                  onChange={e => setRegenTone(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none bg-white"
                >
                  <option value="professional">Professional</option>
                  <option value="inspirational">Inspirational</option>
                  <option value="conversational">Conversational</option>
                  <option value="educational">Educational</option>
                  <option value="promotional">Promotional</option>
                  <option value="news">News / Direct</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Custom Prompt / Focus (Optional)</label>
                <textarea
                  value={regenPrompt}
                  onChange={e => setRegenPrompt(e.target.value)}
                  placeholder="e.g. Focus on ROI, make it punchier, add bullet points, target tech audience..."
                  rows={3}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-600"
                />
              </div>

              {regenError && (
                <div className="p-2.5 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700 flex items-center gap-2">
                  <AlertCircle size={14} /> {regenError}
                </div>
              )}

              <div className="flex gap-2 pt-1">
                <button onClick={() => setRegenModalItem(null)} className="flex-1 py-2.5 rounded-xl text-xs font-semibold border border-slate-200 text-slate-600 hover:bg-slate-50">
                  Cancel
                </button>
                <button
                  onClick={async () => {
                    if (!regenModalItem?.id) return;
                    setRegeneratingId(regenModalItem.id);
                    setRegenError("");
                    try {
                      const res = await api.regenerateContent(regenModalItem.id, regenPrompt);
                      // Update local state immediately!
                      setGeneratedContent(prev => prev.map(c => c.id === regenModalItem.id ? { ...c, ...res } : c));
                      setRegenModalItem(null);
                      setRegenPrompt("");
                      await loadAll();
                    } catch (e: any) {
                      setRegenError(e.message || "Regeneration failed.");
                    } finally {
                      setRegeneratingId(null);
                    }
                  }}
                  disabled={regeneratingId === regenModalItem?.id}
                  className="flex-1 py-2.5 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800 disabled:opacity-50 flex items-center justify-center gap-2"
                >
                  {regeneratingId === regenModalItem?.id ? (
                    <><Loader2 size={13} className="animate-spin" /> Regenerating…</>
                  ) : (
                    "✨ Regenerate Now"
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Synthesize Voice Narration Modal */}
      {narrateItem && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 max-w-md w-full shadow-2xl border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Mic size={18} className="text-emerald-700" />
                <h3 className="font-bold text-base text-slate-900">Synthesize Voice Narration</h3>
              </div>
              <button onClick={() => setNarrateItem(null)} className="p-1 rounded-lg hover:bg-slate-100 text-slate-500">
                <X size={16} />
              </button>
            </div>
            <div className="space-y-4">
              <p className="text-xs text-slate-500">
                Convert this AI text into a high-quality audio narration track using neural TTS or cloned voice.
              </p>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Select Voice</label>
                <select
                  value={selectedVoiceId}
                  onChange={e => setSelectedVoiceId(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none bg-white"
                >
                  {voices.map((v: any) => (
                    <option key={v.id} value={v.id}>
                      {v.name || v.voice_name} ({v.gender || "Neural"} · {v.language || "English"})
                    </option>
                  ))}
                  {voices.length === 0 && <option value="">Default English Voice</option>}
                </select>
              </div>
              {synthesizeMsg && (
                <div className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 font-medium">
                  {synthesizeMsg}
                </div>
              )}
              <div className="flex gap-2 pt-1">
                <button onClick={() => setNarrateItem(null)} className="flex-1 py-2.5 rounded-xl text-xs font-semibold border border-slate-200 text-slate-600 hover:bg-slate-50">
                  Cancel
                </button>
                <button
                  onClick={async () => {
                    if (!projectId) return;
                    setSynthesizing(true);
                    setSynthesizeMsg("");
                    try {
                      const targetVoiceId = (selectedVoiceId && selectedVoiceId !== "default") 
                        ? selectedVoiceId 
                        : (voices.length > 0 ? voices[0].id : undefined);

                      if (!targetVoiceId) {
                        const voiceList = await api.listVoices();
                        if (voiceList.items?.length) {
                          setSelectedVoiceId(voiceList.items[0].id);
                        }
                      }

                      await api.generateNarration({
                        project_id: projectId,
                        voice_id: targetVoiceId || voices[0]?.id || "00000000-0000-0000-0000-000000000001",
                        source_type: "custom_text",
                        custom_text: text,
                        narration_style: "normal",
                        output_formats: ["mp3"],
                        background: true,
                      });
                      setSynthesizeMsg("✅ Audio narration synthesized! Available now in Podcast tab.");
                      await loadAll();
                      setTimeout(() => setNarrateItem(null), 1500);
                    } catch (e: any) {
                      setSynthesizeMsg(`❌ Synthesis failed: ${e.message || "Error"}`);
                    } finally {
                      setSynthesizing(false);
                    }
                  }}
                  disabled={synthesizing}
                  className="flex-1 py-2.5 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800 disabled:opacity-50 flex items-center justify-center gap-2"
                >
                  {synthesizing ? <><Loader2 size={13} className="animate-spin" />Synthesizing…</> : "✨ Synthesize Audio"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Clip Trimmer Modal */}
      {trimmingAsset && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-xl w-full max-h-[90vh] overflow-y-auto shadow-2xl border border-slate-200">
            <ClipTrimmer
              asset={trimmingAsset}
              onDone={async (_clippedId) => {
                setTrimmingAsset(null);
                await loadAll();
              }}
              onCancel={() => setTrimmingAsset(null)}
            />
          </div>
        </div>
      )}

      {/* AI Video Edit Modal */}
      {aiEditingAsset && (
        <VideoEditModal
          asset={aiEditingAsset}
          onDone={async () => {
            setAiEditingAsset(null);
            await loadAll();
          }}
          onCancel={() => setAiEditingAsset(null)}
        />
      )}

      {/* AI Thumbnail Modal */}
      {showThumbnailModal && (
        <ThumbnailModal
          projectId={projectId || ""}
          defaultTitle={projectTitle}
          videoAsset={assets.find(a => a.mime_type?.startsWith("video/")) || null}
          onDone={async () => {
            setShowThumbnailModal(false);
            await loadAll();
          }}
          onCancel={() => setShowThumbnailModal(false)}
        />
      )}

      {/* Multilingual Translate Modal */}
      {translatingItem && (
        <TranslateModal
          contentId={translatingItem.id}
          sourceText={translatingItem.content || translatingItem.versions?.[0]?.content || ""}
          title={translatingItem.versions?.[0]?.title || translatingItem.content_type || "Content"}
          onDone={async () => {
            setTranslatingItem(null);
            await loadAll();
          }}
          onCancel={() => setTranslatingItem(null)}
        />
      )}

      {/* Header */}
      <div className="bg-white border-b border-border px-4 pt-5 pb-0 sticky top-0 z-10">
        <div className="flex items-start gap-3 mb-4">
          <button onClick={() => navigate("library")} className="mt-0.5 p-1 -ml-1">
            <ChevronLeft size={20} style={{ color: "#64748B" }} />
          </button>
          <div className="flex-1 min-w-0">
            <div style={{ fontSize: "11px", color: "#64748B", fontWeight: 500, marginBottom: "2px" }}>
              {project?.status || "active"} · {projectDate}
            </div>
            <h1 style={{ fontWeight: 700, fontSize: "16px", color: "#0F172A", lineHeight: 1.3 }} className="truncate">{projectTitle}</h1>
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full mt-1.5"
              style={{ background: "#F0FDF4", color: "#15803D", fontSize: "10px", fontWeight: 600 }}>
              <span className="w-1.5 h-1.5 rounded-full bg-green-500 inline-block" />
              {project?.status === "active" ? "Active" : project?.status === "completed" ? "Completed" : "Processing"}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button onClick={loadAll} className="p-2 rounded-xl border border-slate-200 hover:bg-slate-50" title="Refresh">
              <RefreshCw size={14} style={{ color: "#64748B" }} />
            </button>
            <button
              onClick={() => {
                setPublishContent(socialPost?.content || `Announcing our latest project: ${projectTitle}`);
                setShowPublish(true);
              }}
              className="p-2 rounded-xl"
              style={{ background: "#F1F5F9" }}
              title="Publish to Social"
            >
              <Send size={16} style={{ color: "#15803D" }} />
            </button>
          </div>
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

        {/* OVERVIEW */}
        {activeTab === "overview" && (
          <div className="flex flex-col gap-4">
            {/* Project description */}
            {project?.description && (
              <div className="rounded-2xl p-4" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A", marginBottom: "6px" }}>Description</div>
                <p style={{ fontSize: "13px", color: "#64748B", lineHeight: 1.6 }}>{project.description}</p>
              </div>
            )}

            {/* Stats */}
            <div className="grid grid-cols-3 gap-3">
              {[
                { label: "Uploaded Files", value: String(uploadedAssets.length), emoji: "📁" },
                { label: "Generated", value: String(generatedContent.length), emoji: "✨" },
                { label: "Outputs", value: String(generatedAssets.length), emoji: "📦" },
              ].map(stat => (
                <div key={stat.label} className="rounded-2xl p-4 flex flex-col items-center gap-1" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                  <div style={{ fontSize: "22px" }}>{stat.emoji}</div>
                  <div style={{ fontSize: "20px", fontWeight: 700, color: "#0F172A" }}>{stat.value}</div>
                  <div style={{ fontSize: "10px", color: "#64748B", textAlign: "center" }}>{stat.label}</div>
                </div>
              ))}
            </div>

            {/* Generate Content CTA */}
            <div className="rounded-2xl p-5" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
              <div style={{ fontWeight: 600, fontSize: "14px", color: "#0F172A", marginBottom: "4px" }}>Generate AI Content</div>
              <p style={{ fontSize: "12px", color: "#64748B", marginBottom: "14px" }}>
                Select a content type to generate with the Groq AI engine.
              </p>
              <div className="grid grid-cols-3 gap-2">
                {[
                  { type: "social", emoji: "📱", label: "Social Posts" },
                  { type: "blog", emoji: "📝", label: "Blog Article" },
                  { type: "transcript", emoji: "📄", label: "Transcript" },
                  { type: "podcast", emoji: "🎙️", label: "Podcast Script" },
                  { type: "story", emoji: "🎬", label: "Story Script" },
                  { type: "linkedin", emoji: "💼", label: "LinkedIn Post" },
                ].map(item => (
                  <button
                    key={item.type}
                    onClick={() => handleGenerateContent(item.type)}
                    disabled={generatingContent}
                    className="flex flex-col items-center justify-center p-3 rounded-xl border text-center transition-all hover:bg-emerald-50 hover:border-emerald-300 disabled:opacity-50"
                    style={{ border: "1.5px solid #E2E8F0", fontSize: "12px", fontWeight: 500, color: "#334155" }}
                  >
                    {generatingContent ? <Loader2 size={16} className="animate-spin text-emerald-600 mb-1" /> : <span style={{ fontSize: "18px" }}>{item.emoji}</span>}
                    <span>{item.label}</span>
                  </button>
                ))}
              </div>
              {generateError && (
                <div className="mt-3 flex items-start gap-2 p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
                  <AlertCircle size={13} className="shrink-0 mt-0.5" />
                  <div>{generateError}</div>
                </div>
              )}
            </div>

            {generatedContent.length > 0 && (
              <div className="rounded-2xl p-4" style={{ background: "#F0FDF4", border: "1.5px solid #BBF7D0" }}>
                <div style={{ fontSize: "13px", fontWeight: 600, color: "#15803D" }}>✅ {generatedContent.length} content item{generatedContent.length !== 1 ? "s" : ""} generated</div>
                <div style={{ fontSize: "12px", color: "#064E3B", marginTop: "4px" }}>
                  View them in the AI Content tab
                </div>
              </div>
            )}
          </div>
        )}

        {/* AI CONTENT */}
        {activeTab === "content" && (
          <div className="flex flex-col gap-4">
            {/* Inline AI Content Studio Banner */}
            <div className="rounded-2xl p-4 bg-white border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <span className="text-xl">✨</span>
                  <div>
                    <h3 className="font-bold text-sm text-slate-900">AI Content Studio</h3>
                    <p className="text-xs text-slate-500">Create or generate posts, articles, scripts & transcripts.</p>
                  </div>
                </div>
                <button
                  onClick={() => setShowInlineCreate(!showInlineCreate)}
                  className="px-3 py-1.5 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs transition-all flex items-center gap-1.5"
                >
                  {showInlineCreate ? "Close Studio" : "+ Create AI Content"}
                </button>
              </div>

              {(showInlineCreate || generatedContent.length === 0) && (
                <div className="mt-3 pt-3 border-t border-slate-100 space-y-3">
                  <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
                    {[
                      { id: "social", label: "📱 Social", desc: "Social post" },
                      { id: "blog", label: "📝 Blog", desc: "Article" },
                      { id: "linkedin", label: "💼 LinkedIn", desc: "LinkedIn post" },
                      { id: "podcast", label: "🎙️ Podcast", desc: "Audio script" },
                      { id: "story", label: "🎬 Story", desc: "Narrative" },
                      { id: "transcript", label: "📄 Transcript", desc: "Notes" },
                    ].map(type => (
                      <button
                        key={type.id}
                        onClick={() => setInlineContentType(type.id)}
                        className={`p-2.5 rounded-xl border text-left transition-all ${
                          inlineContentType === type.id
                            ? "bg-emerald-50 border-emerald-500 text-emerald-900 font-semibold"
                            : "bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100"
                        }`}
                      >
                        <div className="text-xs">{type.label}</div>
                      </button>
                    ))}
                  </div>

                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={inlinePrompt}
                      onChange={e => setInlinePrompt(e.target.value)}
                      placeholder={`Custom prompt for ${inlineContentType} (optional)...`}
                      className="flex-1 px-3 py-2 rounded-xl border border-slate-300 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-600"
                    />
                    <button
                      onClick={async () => {
                        if (!projectId) return;
                        setGeneratingContent(true);
                        setGenerateError("");
                        const tid = toast.loading(`Generating ${inlineContentType} content…`);
                        try {
                          await api.generateContent(
                            projectId,
                            inlineContentType,
                            inlinePrompt || `Generate professional ${inlineContentType} content`
                          );
                          setInlinePrompt("");
                          setShowInlineCreate(false);
                          await loadAll();
                          toast.success("Content generated!", {
                            id: tid,
                            description: "Scroll down to view your new content.",
                          });
                        } catch (e: any) {
                          const msg = e.message || "Failed to generate content";
                          setGenerateError(msg);
                          toast.error("Generation failed", { id: tid, description: msg, duration: 7000 });
                        } finally {
                          setGeneratingContent(false);
                        }
                      }}
                      disabled={generatingContent}
                      className="px-4 py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50 flex items-center gap-1.5 shrink-0"
                    >
                      {generatingContent ? (
                        <><Loader2 size={13} className="animate-spin" /> Generating...</>
                      ) : (
                        "✨ Generate"
                      )}
                    </button>
                  </div>

                  {generateError && (
                    <div className="p-2.5 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700 flex items-center gap-2">
                      <AlertCircle size={13} /> {generateError}
                    </div>
                  )}
                </div>
              )}
            </div>

            {generatedContent.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-8">
                <div style={{ fontSize: "36px", marginBottom: "8px" }}>✨</div>
                <div style={{ fontSize: "14px", fontWeight: 600, color: "#334155" }}>No generated content yet</div>
                <div style={{ fontSize: "12px", color: "#94A3B8", marginTop: "4px" }}>
                  Select a content type above and click Generate to create content instantly.
                </div>
              </div>
            ) : (
              generatedContent.map((content, i) => {
                const textContent = content.content || content.versions?.[0]?.content || "";
                const titleText = content.versions?.[0]?.title || content.content_type || "Generated Content";
                const wordCount = content.word_count || textContent.split(/\s+/).filter(Boolean).length;

                const downloadTxt = () => {
                  const blob = new Blob([textContent], { type: "text/plain;charset=utf-8" });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement("a");
                  a.href = url;
                  a.download = `${(content.content_type || "content").toLowerCase()}-${projectTitle.toLowerCase().replace(/\s+/g, "_")}.txt`;
                  a.click();
                  URL.revokeObjectURL(url);
                };

                return (
                  <div key={content.id || i} className="rounded-2xl p-4" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-2">
                        <span style={{ fontSize: "16px" }}>
                          {content.content_type === "social" ? "📱"
                            : content.content_type === "blog" ? "📝"
                            : content.content_type === "transcript" ? "📄"
                            : content.content_type === "podcast" ? "🎙️"
                            : "✨"}
                        </span>
                        <span style={{ fontSize: "13px", fontWeight: 600, color: "#0F172A", textTransform: "capitalize" }}>
                          {titleText}
                        </span>
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold" style={{ background: "#F0FDF4", color: "#15803D" }}>
                          {content.status || "ready"}
                        </span>
                      </div>
                      <div className="flex items-center gap-1.5 flex-wrap">
                        <CopyButton text={textContent} />
                        <button
                          onClick={downloadTxt}
                          className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg"
                          style={{ background: "#F1F5F9", color: "#334155", fontSize: "11px", fontWeight: 600 }}
                          title="Download TXT"
                        >
                          <Download size={11} /> Download
                        </button>
                        <button
                          onClick={() => { setPublishContent(textContent); setShowPublish(true); }}
                          className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg"
                          style={{ background: "#F0FDF4", color: "#15803D", fontSize: "11px", fontWeight: 600 }}
                        >
                          <Send size={11} /> Publish
                        </button>
                        <button
                          onClick={() => setTranslatingItem(content)}
                          className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-blue-50 text-blue-700 hover:bg-blue-100 text-[11px] font-semibold border border-blue-200 transition-all"
                          title="Translate with AI (Swahili, French, Kinyarwanda, Luganda, etc.)"
                        >
                          <Languages size={11} /> Translate
                        </button>
                        <button
                          onClick={() => {
                            setRegenModalItem(content);
                            setRegenPrompt("");
                            setRegenError("");
                            setRegenTone(content.tone || "professional");
                          }}
                          disabled={regeneratingId === content.id}
                          className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-emerald-50 text-emerald-800 hover:bg-emerald-100 text-[11px] font-semibold border border-emerald-200 transition-all disabled:opacity-50"
                          title="Regenerate with AI (custom prompts & options)"
                        >
                          <RefreshCw size={11} className={regeneratingId === content.id ? "animate-spin text-emerald-600" : ""} />
                          {regeneratingId === content.id ? "Working…" : "Regenerate"}
                        </button>
                        <button
                          onClick={async () => {
                            if (!content.id) return;
                            try {
                              await api.deleteContent(content.id);
                              setGeneratedContent(prev => prev.filter(c => c.id !== content.id));
                            } catch {}
                          }}
                          className="p-1.5 rounded-lg text-slate-400 hover:bg-red-50 hover:text-red-600"
                          title="Delete content item"
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                    </div>
                    <p style={{ fontSize: "13px", color: "#334155", lineHeight: 1.6, whiteSpace: "pre-line" }}>
                      {textContent}
                    </p>
                    {wordCount > 0 && (
                      <div className="flex items-center justify-between mt-3 pt-2 border-t border-slate-100">
                        <span style={{ fontSize: "11px", color: "#94A3B8" }}>{wordCount} words</span>
                        <button
                          onClick={async () => {
                            setNarrateItem(content);
                            setSynthesizeMsg("");
                            try {
                              const res = await api.listVoices();
                              setVoices(res.items || []);
                              if (res.items && res.items.length > 0) setSelectedVoiceId(res.items[0].id);
                            } catch {}
                          }}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-semibold bg-emerald-50 text-emerald-700 hover:bg-emerald-100 transition-all"
                        >
                          <Mic size={12} /> Synthesize Audio Narration
                        </button>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        )}

        {/* ASSETS */}
        {activeTab === "assets" && (
          <div className="flex flex-col gap-3">
            {uploadedAssets.length > 0 && (
              <>
                <div style={{ fontSize: "11px", fontWeight: 700, color: "#64748B", marginBottom: "4px", letterSpacing: "0.05em" }}>
                  UPLOADED FILES ({uploadedAssets.length})
                </div>
                {uploadedAssets.map(a => (
                  <div key={a.id} className="flex items-center gap-3 p-3 rounded-2xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                    <span style={{ fontSize: "22px" }}>{getAssetEmoji(a.mime_type, a.file_type)}</span>
                    <div className="flex-1 min-w-0">
                      <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }} className="truncate">
                        {a.original_filename || a.file_name}
                      </div>
                      <div style={{ fontSize: "11px", color: "#64748B" }}>{a.file_type} · {formatBytes(a.size)}</div>
                    </div>
                    {a.mime_type?.startsWith("video/") && (
                      <>
                        <button
                          onClick={() => setAiEditingAsset(a)}
                          className="flex items-center gap-1 px-2.5 py-1.5 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800 transition-all shrink-0"
                          title="Apply AI editing presets, 9:16 smart crop, silence removal, color grading"
                        >
                          <span>✨</span> AI Edit
                        </button>
                        <button
                          onClick={() => setTrimmingAsset(a)}
                          className="flex items-center gap-1 px-2.5 py-1.5 rounded-xl text-xs font-semibold bg-emerald-50 text-emerald-700 hover:bg-emerald-100 transition-all shrink-0"
                          title="Trim & edit video clip"
                        >
                          <Scissors size={12} /> Trim Clip
                        </button>
                      </>
                    )}
                    {a.download_url && (
                      <button onClick={() => handleDownloadAsset(a)} style={{ color: "#94A3B8" }} className="p-1 shrink-0" title="Download">
                        <Download size={15} />
                      </button>
                    )}
                    <button
                      onClick={async () => {
                        try {
                          await api.deleteAsset(a.id);
                          setAssets(prev => prev.filter(item => item.id !== a.id));
                        } catch {}
                      }}
                      className="p-1.5 rounded-lg hover:bg-red-50 text-slate-400 hover:text-red-600 shrink-0"
                      title="Delete asset"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                ))}
              </>
            )}

            {generatedAssets.length > 0 && (
              <>
                <div style={{ fontSize: "11px", fontWeight: 700, color: "#64748B", marginTop: "8px", marginBottom: "4px", letterSpacing: "0.05em" }}>
                  GENERATED FILES ({generatedAssets.length})
                </div>
                {generatedAssets.map(a => (
                  <div key={a.id} className="flex items-center gap-3 p-3 rounded-2xl" style={{ background: "#F0FDF4", border: "1.5px solid #BBF7D0" }}>
                    <span style={{ fontSize: "22px" }}>{getAssetEmoji(a.mime_type, a.file_type)}</span>
                    <div className="flex-1 min-w-0">
                      <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }} className="truncate">
                        {a.original_filename || a.file_name}
                      </div>
                      <div style={{ fontSize: "11px", color: "#15803D" }}>{a.file_type} · {formatBytes(a.size)}</div>
                    </div>
                    {a.download_url && (
                      <button onClick={() => handleDownloadAsset(a)} style={{ color: "#15803D" }}>
                        <Download size={15} />
                      </button>
                    )}
                    <button
                      onClick={async () => {
                        try {
                          await api.deleteAsset(a.id);
                          setAssets(prev => prev.filter(item => item.id !== a.id));
                        } catch {}
                      }}
                      className="p-1 rounded-lg hover:bg-red-100 text-slate-400 hover:text-red-600 shrink-0"
                      title="Delete asset"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                ))}
              </>
            )}

            {assets.length === 0 && (
              <div className="flex flex-col items-center justify-center py-12">
                <div style={{ fontSize: "40px", marginBottom: "12px" }}>📂</div>
                <div style={{ fontSize: "15px", fontWeight: 600, color: "#334155" }}>No files yet</div>
                <div style={{ fontSize: "13px", color: "#94A3B8", marginTop: "6px" }}>
                  Files uploaded during project creation appear here.
                </div>
              </div>
            )}
          </div>
        )}

        {/* PODCAST */}
        {activeTab === "podcast" && (
          <div className="flex flex-col gap-4">
            <div className="rounded-2xl p-5" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
              <div className="flex items-center gap-4 mb-5">
                <div className="w-16 h-16 rounded-2xl flex items-center justify-center text-3xl shrink-0" style={{ background: "#F0FDF4" }}>🎙️</div>
                <div>
                  <div style={{ fontWeight: 700, fontSize: "15px", color: "#0F172A" }}>{projectTitle}</div>
                  <div style={{ fontSize: "12px", color: "#64748B", marginTop: "2px" }}>Podcast Episode</div>
                  <div style={{ fontSize: "11px", color: "#10B981", fontWeight: 600, marginTop: "4px" }}>
                    {narrations.length > 0 ? `${narrations.length} narration(s) available` : "AI-Generated Narration"}
                  </div>
                </div>
              </div>

              {/* List narrations or audio assets */}
              {narrations.length > 0 ? (
                <div className="flex flex-col gap-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-700">Audio Tracks & Episodes</span>
                    <button
                      onClick={handleSynthesizeMultiVoicePodcast}
                      disabled={synthesizingPodcast}
                      className="px-3 py-1.5 rounded-lg text-xs font-semibold text-white bg-emerald-700 hover:bg-emerald-800 flex items-center gap-1.5 transition-all disabled:opacity-50"
                    >
                      {synthesizingPodcast ? <Loader2 size={12} className="animate-spin" /> : <Mic size={12} />}
                      Re-synthesize Multi-Voice Episode
                    </button>
                  </div>
                  {narrations.slice(0, 5).map((n: any) => (
                    <div key={n.id} className="flex items-center gap-3 p-3 rounded-xl" style={{ background: "#F8FAFC", border: "1px solid #E2E8F0" }}>
                      <Mic size={16} style={{ color: "#15803D", flexShrink: 0 }} />
                      <div className="flex-1 min-w-0">
                        <div style={{ fontSize: "12px", fontWeight: 600, color: "#0F172A" }} className="truncate">
                          {n.title || n.voice_name || "Podcast Episode Audio"}
                        </div>
                        {n.duration_seconds && (
                          <div style={{ fontSize: "11px", color: "#64748B" }}>
                            {Math.round(n.duration_seconds)}s • Multi-voice neural audio
                          </div>
                        )}
                      </div>
                      {n.audio_url && (
                        <audio controls src={n.audio_url} className="h-8" style={{ maxWidth: "220px" }} />
                      )}
                      {n.audio_url && (
                        <a
                          href={n.audio_url}
                          download="podcast_episode.mp3"
                          target="_blank"
                          rel="noreferrer"
                          className="p-1.5 text-slate-500 hover:text-emerald-700 hover:bg-emerald-50 rounded-lg transition-colors"
                          title="Download Audio"
                        >
                          <Download size={14} />
                        </a>
                      )}
                    </div>
                  ))}
                </div>
              ) : generatedAssets.some(a => a.mime_type?.startsWith("audio/")) ? (
                <div className="flex flex-col gap-3">
                  <audio
                    ref={audioRef}
                    controls
                    src={generatedAssets.find(a => a.mime_type?.startsWith("audio/"))?.download_url || ""}
                    className="w-full"
                    style={{ height: "40px" }}
                    onPlay={() => setIsPlaying(true)}
                    onPause={() => setIsPlaying(false)}
                  />
                  <div className="flex justify-end">
                    <button
                      onClick={handleSynthesizeMultiVoicePodcast}
                      disabled={synthesizingPodcast}
                      className="px-3 py-1.5 rounded-lg text-xs font-semibold text-white bg-emerald-700 hover:bg-emerald-800 flex items-center gap-1.5 transition-all disabled:opacity-50"
                    >
                      {synthesizingPodcast ? <Loader2 size={12} className="animate-spin" /> : <Mic size={12} />}
                      Synthesize Multi-Voice Episode
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col items-center gap-3 py-6">
                  <div style={{ fontSize: "12px", color: "#94A3B8" }}>
                    {generatedContent.some(c => c.content_type === "podcast")
                      ? "Podcast script ready. Synthesize high-fidelity multi-speaker dialogue audio."
                      : "Generate podcast content to enable audio playback"}
                  </div>
                  <div className="flex flex-wrap items-center justify-center gap-2">
                    <button
                      onClick={handleSynthesizeMultiVoicePodcast}
                      disabled={synthesizingPodcast || generatingContent}
                      className="px-4 py-2 rounded-xl text-sm font-semibold text-white flex items-center gap-2 hover:opacity-90 transition-all shadow-sm disabled:opacity-50"
                      style={{ background: "#15803D" }}
                    >
                      {synthesizingPodcast ? (
                        <><Loader2 size={14} className="animate-spin" /> Synthesizing Dialogue…</>
                      ) : (
                        <><Mic size={14} /> 🎙️ Synthesize Multi-Voice Episode</>
                      )}
                    </button>
                    {!generatedContent.some(c => c.content_type === "podcast") && (
                      <button
                        onClick={() => handleGenerateContent("podcast")}
                        disabled={generatingContent}
                        className="px-4 py-2 rounded-xl text-sm font-semibold text-emerald-800 bg-emerald-50 border border-emerald-200 flex items-center gap-2 hover:bg-emerald-100 disabled:opacity-50"
                      >
                        {generatingContent ? <><Loader2 size={14} className="animate-spin" />Generating…</> : "✨ Generate Script First"}
                      </button>
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Transcript */}
            {transcript && (
              <div className="rounded-2xl p-4" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A", marginBottom: "10px" }}>Transcript</div>
                <p style={{ fontSize: "13px", color: "#334155", lineHeight: 1.7 }}>
                  {(transcript.content || "").slice(0, 400)}
                  {(transcript.content || "").length > 400 ? "…" : ""}
                </p>
                <div className="flex gap-2 mt-3">
                  <CopyButton text={transcript.content || ""} />
                </div>
              </div>
            )}
          </div>
        )}

        {/* VIDEO */}
        {activeTab === "video" && (
          <div className="flex flex-col gap-4">
            {/* Prominent Video Editing & Clipping Control Card */}
            <div className="bg-white rounded-2xl p-4 border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <div className="w-8 h-8 rounded-xl bg-emerald-50 text-emerald-700 font-bold flex items-center justify-center">
                    <Scissors size={16} />
                  </div>
                  <div>
                    <h3 className="font-bold text-sm text-slate-900">Video Editing & Clip Trimming Studio</h3>
                    <p className="text-xs text-slate-500">Trim clips, auto-crop 9:16 vertical shorts, remove silences, and apply color grading.</p>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
                <button
                  onClick={handleAutoGenerateClips}
                  disabled={generatingClips}
                  className="flex items-center justify-center gap-2 p-3 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700 text-white font-bold text-xs shadow-sm transition-all disabled:opacity-50"
                >
                  {generatingClips ? (
                    <><Loader2 size={15} className="animate-spin" /><span>Rendering Clips…</span></>
                  ) : (
                    <><span>⚡</span><span>Auto-Generate 9:16 Shorts</span></>
                  )}
                </button>

                <button
                  onClick={() => {
                    const target = assets.find(a => a.mime_type?.startsWith("video/")) || assets[0];
                    if (target) {
                      setTrimmingAsset(target);
                    } else {
                      alert("Please upload or generate a video first to trim clips.");
                    }
                  }}
                  className="flex items-center justify-center gap-2 p-3 rounded-xl bg-emerald-50 hover:bg-emerald-100 text-emerald-800 font-semibold text-xs border border-emerald-200 transition-all"
                >
                  <Scissors size={15} />
                  <span>✂️ Trim & Cut Clip</span>
                </button>

                <button
                  onClick={() => {
                    const target = assets.find(a => a.mime_type?.startsWith("video/")) || assets[0];
                    if (target) {
                      setAiEditingAsset(target);
                    } else {
                      alert("Please upload or generate a video first to edit.");
                    }
                  }}
                  className="flex items-center justify-center gap-2 p-3 rounded-xl bg-slate-800 hover:bg-slate-900 text-white font-semibold text-xs shadow-sm transition-all"
                >
                  <span>✨</span>
                  <span>AI Video Studio Presets</span>
                </button>

                <button
                  onClick={() => setShowThumbnailModal(true)}
                  className="flex items-center justify-center gap-2 p-3 rounded-xl bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-600 hover:to-orange-600 text-white font-semibold text-xs shadow-sm transition-all"
                >
                  <Image size={15} />
                  <span>🖼️ AI Thumbnail Studio</span>
                </button>
              </div>
            </div>

            <div className="rounded-2xl overflow-hidden aspect-video flex items-center justify-center relative" style={{ background: "#0F172A" }}>
              {videoRenders.length > 0 || generatedAssets.some(a => a.mime_type?.startsWith("video/")) ? (
                <video
                  controls
                  src={
                    videoRenders[0]?.download_url ||
                    generatedAssets.find(a => a.mime_type?.startsWith("video/"))?.download_url ||
                    ""
                  }
                  className="w-full h-full object-contain"
                />
              ) : (
                <div className="absolute inset-0 flex flex-col items-center justify-center gap-3">
                  <div className="text-6xl">🎬</div>
                  <div className="text-white text-sm font-semibold opacity-80">No video generated yet</div>
                  <button
                    onClick={async () => {
                      if (!projectId) return;
                      setGeneratingContent(true);
                      setGenerateError("");
                      const tid = toast.loading("Generating video…", { description: "Creating story script then rendering video." });
                      try {
                        let storyId = generatedContent.find(c => c.content_type === "story" || c.content_type === "transcript")?.id;
                        if (!storyId) {
                          const storyRes = await api.generateContent(projectId, "story", `Story script for video production of ${projectTitle}`);
                          storyId = storyRes?.id;
                        }
                        if (!storyId) throw new Error("Could not create story script for video.");
                        await api.generateVideo(projectId, {
                          story_id: storyId,
                          template_type: "project_showcase",
                          aspect_ratios: ["16_9"],
                          resolution: "1080p",
                        });
                        await loadAll();
                        toast.success("Video render queued!", {
                          id: tid,
                          description: "Your video will appear below when processing is complete.",
                        });
                      } catch (e: any) {
                        const msg = e.message || "Video generation failed.";
                        setGenerateError(msg);
                        toast.error("Video generation failed", { id: tid, description: msg, duration: 7000 });
                      } finally {
                        setGeneratingContent(false);
                      }
                    }}
                    disabled={generatingContent}
                    className="px-4 py-2 rounded-xl text-sm font-semibold text-white flex items-center gap-2 disabled:opacity-50"
                    style={{ background: "#15803D" }}
                  >
                    {generatingContent ? <><Loader2 size={14} className="animate-spin" />Generating Video…</> : "✨ Generate Video"}
                  </button>
                  {generateError && (
                    <div className="px-4 py-2 rounded-xl bg-red-950/60 border border-red-800 text-red-300 text-xs max-w-xs text-center">
                      {generateError}
                    </div>
                  )}
                </div>
              )}
            </div>
            <div style={{ fontSize: "15px", fontWeight: 600, color: "#0F172A" }}>{projectTitle}</div>
            <div style={{ fontSize: "12px", color: "#64748B" }}>
              {videoRenders.length > 0 ? `${videoRenders.length} render(s) available` : "AI-Generated Video"}
            </div>
            {videoRenders.length > 0 && (
              <div className="flex flex-col gap-2">
                {videoRenders.map((r: any) => (
                  <div key={r.id} className="flex items-center gap-3 p-3 rounded-2xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                    <span style={{ fontSize: "18px" }}>🎬</span>
                    <div className="flex-1">
                      <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }}>
                        {r.aspect_ratio} · {r.resolution} · {r.format?.toUpperCase()}
                      </div>
                      <div style={{ fontSize: "11px", color: "#64748B" }}>
                        {r.duration_seconds ? `${Math.round(r.duration_seconds)}s` : ""}
                        {r.file_size ? ` · ${formatBytes(r.file_size)}` : ""}
                      </div>
                    </div>
                    {r.download_url && (
                      <a href={r.download_url} download
                        className="flex items-center gap-1.5 px-3 py-2 rounded-xl"
                        style={{ background: "#15803D", color: "white", fontSize: "12px", fontWeight: 600 }}
                      >
                        <Download size={12} /> Download
                      </a>
                    )}
                  </div>
                ))}
              </div>
            )}
            <div className="flex gap-2">
              <button
                onClick={() => setShowPublish(true)}
                className="flex-1 flex items-center justify-center gap-2 py-3 rounded-xl transition-all"
                style={{ background: "white", color: "#334155", border: "1.5px solid #E2E8F0", fontSize: "13px", fontWeight: 600 }}
              >
                <Share2 size={14} /> Share
              </button>
            </div>
          </div>
        )}

        {/* EXPORTS */}
        {activeTab === "exports" && (
          <div className="flex flex-col gap-3">
            <p style={{ fontSize: "13px", color: "#64748B", marginBottom: "4px" }}>Download your generated content in various formats.</p>

            {generatedAssets.length === 0 && generatedContent.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12">
                <div style={{ fontSize: "40px", marginBottom: "12px" }}>📦</div>
                <div style={{ fontSize: "15px", fontWeight: 600, color: "#334155" }}>No exports yet</div>
                <div style={{ fontSize: "13px", color: "#94A3B8", marginTop: "6px" }}>Generate content first to create downloadable files.</div>
              </div>
            ) : (
              <>
                {generatedAssets.map(a => (
                  <div key={a.id} className="flex items-center gap-3 p-4 rounded-2xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                    <span style={{ fontSize: "20px" }}>{getAssetEmoji(a.mime_type, a.file_type)}</span>
                    <div className="flex-1">
                      <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }}>{a.original_filename || a.file_name}</div>
                      <div style={{ fontSize: "11px", color: "#64748B" }}>{formatBytes(a.size)}</div>
                    </div>
                    {a.download_url ? (
                      <button
                        onClick={() => handleDownloadAsset(a)}
                        className="flex items-center gap-1.5 px-3 py-2 rounded-xl"
                        style={{ background: "#15803D", color: "white", fontSize: "12px", fontWeight: 600 }}
                      >
                        <Download size={12} /> Download
                      </button>
                    ) : (
                      <span style={{ fontSize: "11px", color: "#94A3B8" }}>Unavailable</span>
                    )}
                  </div>
                ))}

                {generatedContent.map((c, i) => {
                  const textContent = c.content || c.versions?.[0]?.content || "";
                  const wordCount = c.word_count || textContent.split(/\s+/).filter(Boolean).length;
                  const downloadTxt = () => {
                    const blob = new Blob([textContent], { type: "text/plain;charset=utf-8" });
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = `${(c.content_type || "content").toLowerCase()}-${projectTitle.toLowerCase().replace(/\s+/g, "_")}.txt`;
                    a.click();
                    URL.revokeObjectURL(url);
                  };

                  return (
                    <div key={c.id || i} className="flex items-center gap-3 p-4 rounded-2xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                      <span style={{ fontSize: "20px" }}>📝</span>
                      <div className="flex-1">
                        <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A", textTransform: "capitalize" }}>
                          {c.content_type || "Generated"} Content
                        </div>
                        <div style={{ fontSize: "11px", color: "#64748B" }}>{wordCount} words</div>
                      </div>
                      <CopyButton text={textContent} />
                      <button
                        onClick={downloadTxt}
                        className="flex items-center gap-1.5 px-3 py-2 rounded-xl"
                        style={{ background: "#15803D", color: "white", fontSize: "12px", fontWeight: 600 }}
                      >
                        <Download size={12} /> Download TXT
                      </button>
                    </div>
                  );
                })}
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

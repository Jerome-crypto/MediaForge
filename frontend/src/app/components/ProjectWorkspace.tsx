import { useEffect, useRef, useState } from "react";
import { NavigateFn } from "../App";
import {
  Download, Share2, Copy, Check, Play, Pause,
  ChevronLeft, FileText, Video, Mic, Image, Package, ArrowDownToLine,
  Loader2, AlertCircle, RefreshCw, Send
} from "lucide-react";
import { api } from "../../lib/api";
import type { Asset, Project } from "../../lib/types";
import { PublishPostModal } from "./PublishPostModal";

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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("overview");
  const [isPlaying, setIsPlaying] = useState(false);
  const [showPublish, setShowPublish] = useState(false);
  const [publishContent, setPublishContent] = useState("");
  const [generatingContent, setGeneratingContent] = useState(false);
  const [generateError, setGenerateError] = useState("");
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    loadAll();
  }, [projectId]);

  const loadAll = async () => {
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

        // Try to load AI-generated content
        try {
          const contentRes = await api.listGeneratedContent(projectId);
          setGeneratedContent(contentRes.items || []);
        } catch {
          setGeneratedContent([]);
        }
      }
    } catch (e: any) {
      setError(e.message || "Failed to load project");
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateContent = async (outputType: string) => {
    if (!projectId) return;
    setGeneratingContent(true);
    setGenerateError("");
    try {
      await api.generateContent(projectId, outputType,
        `Generate professional ${outputType} content for this project titled "${project?.title || ""}"`
      );
      // Reload content after generation
      await loadAll();
    } catch (e: any) {
      setGenerateError(e.message || "Generation failed. Make sure AI provider is configured.");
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

  const uploadedAssets = assets.filter(a => !a.file_type?.startsWith("generated_"));
  const generatedAssets = assets.filter(a => a.file_type?.startsWith("generated_"));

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
                Use the Groq AI engine to generate content from your uploaded files.
              </p>
              <div className="grid grid-cols-2 gap-2">
                {["social", "blog", "transcript", "podcast"].map(type => (
                  <button
                    key={type}
                    onClick={() => handleGenerateContent(type)}
                    disabled={generatingContent}
                    className="flex items-center gap-2 p-3 rounded-xl border text-left transition-all hover:bg-emerald-50 hover:border-emerald-300 disabled:opacity-50"
                    style={{ border: "1.5px solid #E2E8F0", fontSize: "12px", fontWeight: 500, color: "#334155" }}
                  >
                    {generatingContent ? <Loader2 size={14} className="animate-spin text-emerald-600" /> : <span>✨</span>}
                    {type.charAt(0).toUpperCase() + type.slice(1)}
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
            {generatedContent.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12">
                <div style={{ fontSize: "40px", marginBottom: "12px" }}>✨</div>
                <div style={{ fontSize: "15px", fontWeight: 600, color: "#334155" }}>No AI content yet</div>
                <div style={{ fontSize: "13px", color: "#94A3B8", marginTop: "6px", textAlign: "center" }}>
                  Go to Overview and click "Generate AI Content" to create social posts, blog articles, and more.
                </div>
                <button
                  onClick={() => setActiveTab("overview")}
                  className="mt-4 px-4 py-2 rounded-xl text-sm font-semibold text-white"
                  style={{ background: "#15803D" }}
                >
                  Go to Overview
                </button>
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
                      <div className="flex items-center gap-2">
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
                      </div>
                    </div>
                    <p style={{ fontSize: "13px", color: "#334155", lineHeight: 1.6, whiteSpace: "pre-line" }}>
                      {textContent}
                    </p>
                    {wordCount > 0 && (
                      <div style={{ fontSize: "11px", color: "#94A3B8", marginTop: "10px" }}>
                        {wordCount} words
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
                    {a.download_url && (
                      <button onClick={() => handleDownloadAsset(a)} style={{ color: "#94A3B8" }}>
                        <Download size={15} />
                      </button>
                    )}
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
                  <div style={{ fontSize: "11px", color: "#10B981", fontWeight: 600, marginTop: "4px" }}>AI-Generated Narration</div>
                </div>
              </div>

              {/* Audio playback */}
              {generatedAssets.some(a => a.mime_type?.startsWith("audio/")) ? (
                <div>
                  <audio
                    ref={audioRef}
                    controls
                    src={generatedAssets.find(a => a.mime_type?.startsWith("audio/"))?.download_url || ""}
                    className="w-full"
                    style={{ height: "40px" }}
                    onPlay={() => setIsPlaying(true)}
                    onPause={() => setIsPlaying(false)}
                  />
                </div>
              ) : (
                <div className="flex flex-col items-center gap-3 py-6">
                  <div className="flex items-center justify-center gap-6">
                    <button style={{ color: "#64748B", fontSize: "20px" }}>⏮</button>
                    <button
                      onClick={() => setIsPlaying(p => !p)}
                      className="w-12 h-12 rounded-full flex items-center justify-center text-white shadow-md"
                      style={{ background: "#15803D" }}
                    >
                      {isPlaying ? <Pause size={20} /> : <Play size={20} />}
                    </button>
                    <button style={{ color: "#64748B", fontSize: "20px" }}>⏭</button>
                  </div>
                  <div style={{ fontSize: "12px", color: "#94A3B8" }}>
                    Generate podcast content to enable playback
                  </div>
                  <button
                    onClick={() => handleGenerateContent("podcast")}
                    disabled={generatingContent}
                    className="px-4 py-2 rounded-xl text-sm font-semibold text-white flex items-center gap-2 disabled:opacity-50"
                    style={{ background: "#15803D" }}
                  >
                    {generatingContent ? <><Loader2 size={14} className="animate-spin" />Generating…</> : "✨ Generate Podcast"}
                  </button>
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
            <div className="rounded-2xl overflow-hidden aspect-video flex items-center justify-center relative" style={{ background: "#0F172A" }}>
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="text-6xl">🎬</div>
              </div>
              {generatedAssets.some(a => a.mime_type?.startsWith("video/")) ? (
                <video
                  controls
                  src={generatedAssets.find(a => a.mime_type?.startsWith("video/"))?.download_url || ""}
                  className="w-full h-full object-contain"
                />
              ) : (
                <div className="absolute inset-0 flex flex-col items-center justify-center gap-3">
                  <div className="text-white text-sm font-semibold opacity-80">No video generated yet</div>
                  <button
                    onClick={() => handleGenerateContent("story")}
                    disabled={generatingContent}
                    className="px-4 py-2 rounded-xl text-sm font-semibold text-white flex items-center gap-2 disabled:opacity-50"
                    style={{ background: "#15803D" }}
                  >
                    {generatingContent ? <><Loader2 size={14} className="animate-spin" />Generating…</> : "✨ Generate Video"}
                  </button>
                </div>
              )}
            </div>
            <div style={{ fontSize: "15px", fontWeight: 600, color: "#0F172A" }}>{projectTitle}</div>
            <div style={{ fontSize: "12px", color: "#64748B" }}>AI-Generated Video</div>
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
                    onClick={() => btn.label === "Share" ? setShowPublish(true) : undefined}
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

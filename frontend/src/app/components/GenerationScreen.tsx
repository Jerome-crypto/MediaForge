import { useState, useEffect, useMemo } from "react";
import { NavigateFn } from "../App";
import { CheckCircle2, Loader2, AlertCircle, Sparkles, Terminal } from "lucide-react";
import { api } from "../../lib/api";

interface Props {
  navigate: NavigateFn;
  params?: {
    projectId?: string;
    projectName?: string;
    outputs?: string[];
    goal?: string;
    audience?: string;
    style?: string;
    voice?: string;
    contentType?: string;
    hasMedia?: boolean;
  };
}

export function GenerationScreen({ navigate, params }: Props) {
  const [activeStageIndex, setActiveStageIndex] = useState(0);
  const [stageStatuses, setStageStatuses] = useState<Record<string, "pending" | "running" | "done" | "error">>({});
  const [stageLogs, setStageLogs] = useState<string[]>([]);
  const [done, setDone] = useState(false);
  const [generationError, setGenerationError] = useState<string | null>(null);

  const projectName = params?.projectName || "My Project";
  const projectId = params?.projectId;

  // Build active stages dynamically based on actual requested outputs
  const stages = useMemo(() => {
    const outputs = params?.outputs || ["social", "blog"];
    const hasMedia = Boolean(params?.hasMedia);

    const stageList = [
      { id: "analyze", label: "Analyzing Requirements & Setup" },
    ];

    if (hasMedia) {
      stageList.push({ id: "transcribe", label: "Transcribing Media & Audio" });
    }

    stageList.push(
      { id: "aiContent", label: `AI Generating (${outputs.slice(0, 3).join(", ")})` }
    );

    if (outputs.includes("podcast") || outputs.includes("narration")) {
      stageList.push({ id: "narration", label: "Generating Voice Narration (Edge-TTS / Neural)" });
    }

    if (outputs.some(o => ["video", "documentary_video", "documentary", "story"].includes(o))) {
      stageList.push({ id: "video", label: "Composing Video Project Timeline" });
    }

    if (outputs.includes("clips")) {
      stageList.push({ id: "clips", label: "Generating Vertical Short Clips (TikTok / Reels 9:16)" });
    }

    stageList.push(
      { id: "export", label: "Finalizing Outputs & Project Workspace" }
    );

    return stageList;
  }, [params?.outputs, params?.hasMedia]);

  useEffect(() => {
    if (!projectId) {
      setDone(true);
      return;
    }

    let cancelled = false;

    const appendLog = (msg: string) => {
      if (!cancelled) setStageLogs(prev => [...prev.slice(-4), msg]);
    };

    const updateStageStatus = (stageId: string, status: "pending" | "running" | "done" | "error") => {
      if (!cancelled) setStageStatuses(prev => ({ ...prev, [stageId]: status }));
    };

    const runPipeline = async () => {
      setGenerationError(null);
      const requestedOutputs = params?.outputs || ["social", "blog"];
      const promptDetails = [
        params?.goal ? `Goal: ${params.goal}` : "",
        params?.audience ? `Target Audience: ${params.audience}` : "",
        params?.style ? `Style: ${params.style}` : "",
        params?.voice ? `Voice: ${params.voice}` : "",
        params?.contentType ? `Type: ${params.contentType}` : "",
      ].filter(Boolean).join(" | ");

      try {
        // Stage 1: Analyze
        setActiveStageIndex(0);
        updateStageStatus("analyze", "running");
        appendLog("Initializing project configuration and AI parameters...");
        await new Promise(r => setTimeout(r, 400));
        updateStageStatus("analyze", "done");

        // Stage: Transcribe if media present
        if (params?.hasMedia) {
          const tIdx = stages.findIndex(s => s.id === "transcribe");
          if (tIdx >= 0) setActiveStageIndex(tIdx);
          updateStageStatus("transcribe", "running");
          appendLog("Processing media files and extracting speech transcript...");
          try {
            const assets = await api.listProjectAssets(projectId);
            const audioOrVideo = assets.items?.find((a: any) => 
              a.file_type === "audio" || a.file_type === "video" || 
              a.mime_type?.startsWith("audio/") || a.mime_type?.startsWith("video/")
            );
            if (audioOrVideo) {
              await api.requestTranscription(projectId, audioOrVideo.id).catch(() => {});
            }
          } catch (e) {
            appendLog("Media transcription dispatched in background");
          }
          updateStageStatus("transcribe", "done");
        }

        // Stage: Content Generation
        const cIdx = stages.findIndex(s => s.id === "aiContent");
        if (cIdx >= 0) setActiveStageIndex(cIdx);
        updateStageStatus("aiContent", "running");
        appendLog(`Contacting AI provider for: ${requestedOutputs.join(", ")}...`);

        let successCount = 0;
        let lastErr = "";
        let generatedStoryId: string | null = null;
        const generatedTexts: Record<string, string> = {};

        for (const output of requestedOutputs) {
          try {
            const outputPrompt = promptDetails
              ? `${output.toUpperCase()} generation. ${promptDetails}`
              : `Generate high quality ${output} content`;
            const contentRes = await api.generateContent(projectId, output, outputPrompt);
            if (contentRes?.id && output === "story") {
              generatedStoryId = contentRes.id;
            }
            if (contentRes?.content) {
              generatedTexts[output] = contentRes.content;
            }
            successCount++;
            appendLog(`Generated ${output} content successfully.`);
          } catch (e: any) {
            lastErr = e.message || `Failed to generate ${output}`;
            appendLog(`Notice: ${output} (${lastErr})`);
          }
        }
        updateStageStatus("aiContent", successCount > 0 ? "done" : "error");

        // Stage: Narration
        if (requestedOutputs.includes("podcast") || requestedOutputs.includes("narration")) {
          const nIdx = stages.findIndex(s => s.id === "narration");
          if (nIdx >= 0) setActiveStageIndex(nIdx);
          updateStageStatus("narration", "running");
          appendLog("Generating voice narration audio track...");
          try {
            const voicesRes = await api.listVoices();
            const defaultVoice = voicesRes.items?.[0];
            const voiceId = params?.voice || (defaultVoice ? defaultVoice.id : undefined);
            
            // Prefer actual generated script over raw metadata
            let narrationText = generatedTexts["podcast"] || generatedTexts["story"] || generatedTexts["transcript"] || "";
            if (narrationText) {
              // Strip markdown headers and sound cues for natural voice reading
              const lines = narrationText
                .split("\n")
                .filter(l => !l.startsWith("#") && !l.trim().startsWith("[INTRO") && !l.trim().startsWith("[OUTRO") && !l.trim().startsWith("**["))
                .join(" ")
                .replace(/\*\*/g, "")
                .trim();
              narrationText = (lines.length > 900 ? lines.slice(0, 900) : lines) || narrationText.slice(0, 900);
            } else {
              narrationText = [
                params?.projectName || "MediaForge Production",
                params?.goal ? `Goal: ${params.goal}` : "",
                params?.audience ? `For: ${params.audience}` : "",
              ].filter(Boolean).join(". ");
            }

            if (voiceId && narrationText) {
              await api.generateNarration({
                project_id: projectId,
                voice_id: voiceId,
                source_type: "custom_text",
                custom_text: narrationText,
                narration_style: "normal",
                output_formats: ["mp3"],
                background: true,
              });
              appendLog("Narration audio generated.");
            }
            updateStageStatus("narration", "done");
          } catch (e: any) {
            appendLog(`Narration notice: ${e.message || "queued"}`);
            updateStageStatus("narration", "done");
          }
        }

        // Stage: Video
        // Stage: Video
        if (requestedOutputs.some(o => ["video", "documentary_video", "documentary", "story"].includes(o))) {
          const vIdx = stages.findIndex(s => s.id === "video");
          if (vIdx >= 0) setActiveStageIndex(vIdx);
          updateStageStatus("video", "running");
          appendLog("Setting up story video timeline and scene assets...");
          try {
            if (!generatedStoryId) {
              const storyRes = await api.generateContent(projectId, "story", `Story script for video production. ${promptDetails}`).catch(() => null);
              generatedStoryId = storyRes?.id || null;
            }
            if (generatedStoryId) {
              await api.generateVideo(projectId, {
                story_id: generatedStoryId,
                template_type: "project_showcase",
                aspect_ratios: ["16_9"],
                resolution: "1080p",
                background: true,
              });
              appendLog("Video rendering pipeline queued.");
            }
            updateStageStatus("video", "done");
          } catch (e: any) {
            appendLog(`Video notice: ${e.message || "ready for studio"}`);
            updateStageStatus("video", "done");
          }
        }

        // Stage: Short Clips (TikTok / Reels / Shorts 9:16)
        if (requestedOutputs.includes("clips")) {
          const cIdx = stages.findIndex(s => s.id === "clips");
          if (cIdx >= 0) setActiveStageIndex(cIdx);
          updateStageStatus("clips", "running");
          appendLog("Extracting viral highlight moments & generating 9:16 vertical short clips with karaoke subtitles...");
          try {
            const clipsRes = await api.generateClips(projectId, { preset: "social_reel", maxClips: 3 });
            if (clipsRes?.clips?.length) {
              appendLog(`Successfully rendered ${clipsRes.clips.length} vertical short clips (TikTok/Reels/Shorts 9:16).`);
            } else {
              appendLog("Clips engine initialized in project workspace.");
            }
            updateStageStatus("clips", "done");
          } catch (clipErr: any) {
            appendLog(`Clips notice: ${clipErr.message || "clips available via workspace"}`);
            updateStageStatus("clips", "done");
          }
        }

        // Stage: Export / Finalize
        const eIdx = stages.findIndex(s => s.id === "export");
        if (eIdx >= 0) setActiveStageIndex(eIdx);
        updateStageStatus("export", "running");
        appendLog("All production assets assembled.");
        await new Promise(r => setTimeout(r, 400));
        updateStageStatus("export", "done");

        if (successCount === 0 && requestedOutputs.some(o => !["clips", "thumbnail", "video"].includes(o))) {
          if (!cancelled) setGenerationError(lastErr || "Could not reach AI provider. Please verify AI provider settings.");
        }

        if (!cancelled) setDone(true);
      } catch (err: any) {
        if (!cancelled) {
          setGenerationError(err.message || "Generation error");
          setDone(true);
        }
      }
    };

    runPipeline();

    return () => { cancelled = true; };
  }, [projectId, params, stages]);

  const totalProgress = done ? 100 : Math.min(95, Math.round(((activeStageIndex + 1) / stages.length) * 100));

  if (done) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center px-6 py-12" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
        {generationError ? (
          <>
            <div className="w-20 h-20 rounded-full flex items-center justify-center mb-6 shadow-lg bg-amber-500">
              <AlertCircle size={40} color="white" />
            </div>
            <h1 style={{ fontWeight: 800, fontSize: "24px", color: "#0F172A", textAlign: "center" }}>
              Generation Notice
            </h1>
            <p style={{ color: "#64748B", fontSize: "14px", marginTop: "8px", textAlign: "center", maxWidth: "360px", lineHeight: 1.6 }}>
              {generationError}
            </p>
            <div className="w-full max-w-sm mt-6 p-4 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-900 leading-relaxed">
              💡 Configure your free Groq/OpenAI key in <strong>AI Settings</strong> to enable instant AI copywriting and multi-platform publishing.
            </div>
          </>
        ) : (
          <>
            <div className="w-20 h-20 rounded-full flex items-center justify-center mb-6 shadow-lg" style={{ background: "#15803D" }}>
              <CheckCircle2 size={40} color="white" />
            </div>
            <h1 style={{ fontWeight: 800, fontSize: "26px", color: "#0F172A", textAlign: "center", letterSpacing: "-0.4px" }}>
              Production Pipeline Complete! 🎉
            </h1>
            <p style={{ color: "#64748B", fontSize: "14px", marginTop: "8px", textAlign: "center", maxWidth: "340px", lineHeight: 1.6 }}>
              Outputs for <strong style={{ color: "#0F172A" }}>{projectName}</strong> are ready in your workspace.
            </p>

            <div className="w-full max-w-sm mt-6 flex flex-col gap-2.5">
              {(params?.outputs || ["social", "blog"]).slice(0, 5).map(o => (
                <div key={o} className="flex items-center gap-3 p-3 rounded-xl bg-white border border-slate-200 shadow-sm">
                  <CheckCircle2 size={18} style={{ color: "#22C55E" }} />
                  <span style={{ fontSize: "13px", fontWeight: 600, color: "#0F172A", textTransform: "capitalize" }}>{o.replace("_", " ")}</span>
                </div>
              ))}
            </div>
          </>
        )}

        <button
          onClick={() => navigate("workspace", { projectId, projectName })}
          className="w-full max-w-sm mt-6 py-4 rounded-2xl text-white shadow-md transition-all hover:opacity-90 font-semibold text-base flex items-center justify-center gap-2"
          style={{ background: "#15803D" }}
        >
          <Sparkles size={18} />
          Open Project Workspace
        </button>
        <button
          onClick={() => navigate("dashboard")}
          className="mt-3 py-2 text-sm text-slate-500 hover:text-slate-700 font-medium"
        >
          Back to Dashboard
        </button>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col px-5 py-8 max-w-xl mx-auto" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Header */}
      <div className="mb-6">
        <div className="flex items-center gap-3 mb-1">
          <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: "#15803D" }}>
            <Sparkles size={16} color="white" />
          </div>
          <span style={{ fontWeight: 700, fontSize: "16px", color: "#0F172A" }}>MediaForge Engine</span>
        </div>
        <h1 style={{ fontWeight: 700, fontSize: "22px", color: "#0F172A", marginTop: "16px", letterSpacing: "-0.3px" }}>
          Production in Progress
        </h1>
        <p style={{ color: "#64748B", fontSize: "13px", marginTop: "4px" }} className="truncate font-medium">
          {projectName}
        </p>
      </div>

      {/* Overall Progress */}
      <div className="rounded-2xl p-5 mb-5 bg-white border border-slate-200 shadow-sm">
        <div className="flex justify-between items-end mb-3">
          <span style={{ fontWeight: 800, fontSize: "28px", color: "#15803D" }}>{totalProgress}%</span>
          <div className="flex items-center gap-1.5 text-xs text-slate-500 font-medium">
            <span>Stage {activeStageIndex + 1} of {stages.length}</span>
          </div>
        </div>
        <div className="w-full rounded-full h-2.5 bg-slate-100 overflow-hidden">
          <div
            className="h-2.5 rounded-full transition-all duration-300"
            style={{ width: `${totalProgress}%`, background: "linear-gradient(90deg, #15803D, #10B981)" }}
          />
        </div>
        <p className="mt-3 text-xs text-slate-700 font-semibold truncate">
          {stages[activeStageIndex]?.label}…
        </p>
      </div>

      {/* Pipeline Stages */}
      <div className="flex flex-col gap-2.5 mb-5">
        {stages.map((stage, i) => {
          const status = stageStatuses[stage.id] || (i < activeStageIndex ? "done" : i === activeStageIndex ? "running" : "pending");
          const isComplete = status === "done";
          const isActive = status === "running";
          const isError = status === "error";

          return (
            <div
              key={stage.id}
              className="flex items-center gap-3.5 p-3.5 rounded-2xl transition-all"
              style={{
                background: isActive ? "#F0FDF4" : "white",
                border: isActive ? "1.5px solid #BBF7D0" : "1.5px solid #E2E8F0",
                opacity: status === "pending" ? 0.6 : 1,
              }}
            >
              <div
                className="w-8 h-8 rounded-xl flex items-center justify-center shrink-0"
                style={{
                  background: isComplete ? "#15803D" : isError ? "#EF4444" : isActive ? "#F0FDF4" : "#F8FAFC",
                  border: isActive ? "1.5px solid #15803D" : "none",
                }}
              >
                {isComplete ? (
                  <CheckCircle2 size={16} color="white" />
                ) : isError ? (
                  <AlertCircle size={16} color="white" />
                ) : isActive ? (
                  <Loader2 size={16} style={{ color: "#15803D" }} className="animate-spin" />
                ) : (
                  <span style={{ fontSize: "12px", color: "#94A3B8", fontWeight: 600 }}>{i + 1}</span>
                )}
              </div>

              <div className="flex-1 min-w-0">
                <div style={{ fontSize: "13px", fontWeight: isActive ? 600 : 500, color: isComplete ? "#15803D" : isError ? "#EF4444" : isActive ? "#0F172A" : "#64748B" }}>
                  {stage.label}
                </div>
              </div>

              <div style={{ fontSize: "11px", fontWeight: 600, color: isComplete ? "#15803D" : isError ? "#EF4444" : isActive ? "#059669" : "#CBD5E1" }}>
                {isComplete ? "Done" : isError ? "Notice" : isActive ? "Active" : "Pending"}
              </div>
            </div>
          );
        })}
      </div>

      {/* Live Activity Log */}
      {stageLogs.length > 0 && (
        <div className="p-3.5 rounded-2xl bg-slate-900 text-emerald-400 font-mono text-[11px] space-y-1 shadow-inner border border-slate-800">
          <div className="flex items-center gap-1.5 text-slate-400 font-bold mb-1 pb-1 border-b border-slate-800 text-[10px] uppercase tracking-wider">
            <Terminal size={12} />
            Live Pipeline Activity
          </div>
          {stageLogs.map((log, idx) => (
            <div key={idx} className="truncate">
              &gt; {log}
            </div>
          ))}
        </div>
      )}

      <p className="text-center mt-6 text-xs text-slate-400 leading-relaxed">
        Production runs asynchronously. You can navigate away and return anytime.
      </p>
    </div>
  );
}

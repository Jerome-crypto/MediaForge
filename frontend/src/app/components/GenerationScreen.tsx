import { useState, useEffect, useMemo } from "react";
import { NavigateFn } from "../App";
import { CheckCircle2, Clock, Loader2, AlertCircle } from "lucide-react";
import { api } from "../../lib/api";
import { getAccessToken } from "../../lib/auth";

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
  const [currentStage, setCurrentStage] = useState(0);
  const [stageProgress, setStageProgress] = useState(0);
  const [done, setDone] = useState(false);
  const [assetsReady, setAssetsReady] = useState(false);
  const [generationError, setGenerationError] = useState<string | null>(null);

  const projectName = params?.projectName || "My Project";
  const projectId = params?.projectId;

  // Build active stages dynamically based on actual requested outputs
  const stages = useMemo(() => {
    const outputs = params?.outputs || ["social", "blog"];
    const hasMedia = Boolean(params?.hasMedia);

    const stageList = [
      { id: "analyze", label: "Analyzing Requirements", duration: 1500 },
    ];

    if (hasMedia) {
      stageList.push({ id: "transcribe", label: "Transcribing Uploaded Media", duration: 2500 });
    }

    stageList.push(
      { id: "structure", label: "Building Story Structure", duration: 1800 },
      { id: "aiContent", label: "AI Writing Content", duration: 2500 }
    );

    if (outputs.includes("podcast") || outputs.includes("narration")) {
      stageList.push({ id: "narration", label: "AI Voice Narration", duration: 2500 });
    }

    if (outputs.includes("video") || outputs.includes("clips") || outputs.includes("documentary_video")) {
      stageList.push({ id: "video", label: "Producing Video Assets", duration: 3000 });
    }

    stageList.push(
      { id: "social", label: "Formatting Social Outputs", duration: 1500 },
      { id: "export", label: "Preparing Exports", duration: 1200 }
    );

    return stageList;
  }, [params?.outputs, params?.hasMedia]);

  useEffect(() => {
    if (!projectId) return;
    let cancelled = false;
    
    // Trigger real content generation on backend
    const triggerGenerations = async () => {
      setGenerationError(null);
      try {
        const requestedOutputs = params?.outputs || ["social", "blog"];
        const promptDetails = [
          params?.goal ? `Goal: ${params.goal}` : "",
          params?.audience ? `Target Audience: ${params.audience}` : "",
          params?.style ? `Style: ${params.style}` : "",
          params?.voice ? `Voice: ${params.voice}` : "",
          params?.contentType ? `Type: ${params.contentType}` : "",
        ].filter(Boolean).join(" | ");

        let successCount = 0;
        let lastErr = "";

        for (const output of requestedOutputs) {
          if (["clips", "thumbnail", "video", "documentary_video"].includes(output)) continue;
          try {
            const outputPrompt = promptDetails
              ? `${output.toUpperCase()} generation. ${promptDetails}`
              : `Generate professional ${output} content`;
            await api.generateContent(projectId, output, outputPrompt);
            successCount++;
          } catch (e: any) {
            console.warn(`Failed to generate ${output}:`, e);
            lastErr = e.message || "Content generation call failed";
          }
        }

        // Auto-generate narration from first text content if podcast requested
        if (requestedOutputs.includes("podcast") || requestedOutputs.includes("transcript")) {
          try {
            const voicesRes = await api.listVoices();
            const defaultVoice = voicesRes.items?.[0];
            if (defaultVoice) {
              const narrationText = [
                params?.projectName || "MediaForge Project",
                params?.goal ? `Goal: ${params.goal}` : "",
                params?.audience ? `For: ${params.audience}` : "",
              ].filter(Boolean).join(". ");
              await api.generateNarration({
                project_id: projectId,
                voice_id: defaultVoice.id,
                source_type: "custom_text",
                custom_text: narrationText,
                narration_style: "normal",
                output_formats: ["mp3"],
                background: true,
              });
            }
          } catch (e) {
            console.warn("Auto-narration skipped:", e);
          }
        }

        // Auto-generate video render if video or clips requested
        if (requestedOutputs.some(o => ["video", "clips", "documentary", "story"].includes(o))) {
          try {
            // First generate story script if not generated
            const storyRes = await api.generateContent(projectId, "story", `Story script for video. ${promptDetails}`);
            const storyId = storyRes?.id;
            if (storyId) {
              await api.generateVideo(projectId, {
                story_id: storyId,
                template_type: params?.style || "documentary",
                aspect_ratios: ["16:9"],
                resolution: "1080p",
              });
            }
          } catch (e) {
            console.warn("Auto-video render skipped:", e);
          }
        }

        if (successCount === 0 && requestedOutputs.some(o => !["clips", "thumbnail", "video"].includes(o))) {
          if (!cancelled) setGenerationError(lastErr || "Could not reach AI provider. Please check AI provider settings.");
        }
      } catch (err: any) {
        if (!cancelled) setGenerationError(err.message || "Generation error");
      }
    };

    triggerGenerations();

    const poll = async () => {
      if (!getAccessToken()) { clearInterval(interval); return; }
      try {
        const [assets, content] = await Promise.all([
          api.listProjectAssets(projectId).catch(() => ({ total: 0 })),
          api.listGeneratedContent(projectId).catch(() => ({ total: 0 })),
        ]);
        if (!cancelled && ((assets.total && assets.total > 0) || (content.total && content.total > 0))) {
          setAssetsReady(true);
        }
      } catch {
        /* retry on next interval */
      }
    };
    poll();
    const interval = setInterval(poll, 2500);
    return () => { cancelled = true; clearInterval(interval); };
  }, [projectId, params]);

  const totalProgress = Math.round(((currentStage + stageProgress / 100) / stages.length) * 100);
  const remaining = Math.max(0, stages.slice(currentStage).reduce((a, s) => a + s.duration, 0) / 1000);

  useEffect(() => {
    if (done) return;
    const stage = stages[currentStage];
    if (!stage) {
      setDone(true);
      return;
    }

    const interval = 80;
    const steps = stage.duration / interval;
    let tick = 0;

    const timer = setInterval(() => {
      tick++;
      const p = Math.min(100, Math.round((tick / steps) * 100));
      setStageProgress(p);
      if (p >= 100) {
        clearInterval(timer);
        setTimeout(() => {
          const atLastStage = currentStage + 1 >= stages.length;
          const canFinish = atLastStage && (assetsReady || !projectId || generationError);
          if (canFinish) {
            setDone(true);
          } else if (atLastStage) {
            setCurrentStage(currentStage);
            setStageProgress(95);
          } else {
            setCurrentStage(s => s + 1);
            setStageProgress(0);
          }
        }, 300);
      }
    }, interval);

    return () => clearInterval(timer);
  }, [currentStage, done, assetsReady, projectId, stages, generationError]);

  if (done) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center px-6 py-12" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
        {generationError ? (
          <>
            <div className="w-20 h-20 rounded-full flex items-center justify-center mb-6 shadow-lg bg-amber-500">
              <AlertCircle size={40} color="white" />
            </div>
            <h1 style={{ fontWeight: 800, fontSize: "24px", color: "#0F172A", textAlign: "center" }}>
              Generation Attention Required
            </h1>
            <p style={{ color: "#64748B", fontSize: "14px", marginTop: "8px", textAlign: "center", maxWidth: "340px", lineHeight: 1.6 }}>
              {generationError}
            </p>
            <div className="w-full max-w-sm mt-6 p-4 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-900 leading-relaxed">
              💡 You can configure your AI Provider (Groq, OpenAI, Ollama) in <strong>AI Settings</strong> or generate content manually from the project workspace.
            </div>
          </>
        ) : (
          <>
            <div className="w-20 h-20 rounded-full flex items-center justify-center mb-6 shadow-lg" style={{ background: "#15803D" }}>
              <CheckCircle2 size={40} color="white" />
            </div>
            <h1 style={{ fontWeight: 800, fontSize: "26px", color: "#0F172A", textAlign: "center", letterSpacing: "-0.4px" }}>
              Content Production Ready! 🎉
            </h1>
            <p style={{ color: "#64748B", fontSize: "14px", marginTop: "8px", textAlign: "center", maxWidth: "320px", lineHeight: 1.6 }}>
              All requested outputs for <strong style={{ color: "#0F172A" }}>{projectName}</strong> have been processed.
            </p>

            <div className="w-full max-w-sm mt-6 flex flex-col gap-2.5">
              {(params?.outputs || ["social", "blog"]).slice(0, 5).map(o => (
                <div key={o} className="flex items-center gap-3 p-3 rounded-xl bg-white border border-slate-200">
                  <CheckCircle2 size={18} style={{ color: "#22C55E" }} />
                  <span style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A", textTransform: "capitalize" }}>{o.replace("_", " ")}</span>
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
          Open Project Workspace
        </button>
        <button
          onClick={() => navigate("dashboard")}
          className="mt-3 py-2 text-sm text-slate-500 hover:text-slate-700"
        >
          Back to Dashboard
        </button>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col px-5 py-8" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-3 mb-1">
          <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: "#15803D" }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
              <path d="M4 4h6v6H4V4zm10 0h6v6h-6V4zM4 14h6v6H4v-6zm10 4h2v-4h-2v4zm4-4v2h-2v2h4v-4h-2z" fill="white"/>
            </svg>
          </div>
          <span style={{ fontWeight: 700, fontSize: "16px", color: "#0F172A" }}>MediaForge</span>
        </div>
        <h1 style={{ fontWeight: 700, fontSize: "22px", color: "#0F172A", marginTop: "16px", letterSpacing: "-0.3px" }}>
          Production in Progress
        </h1>
        <p style={{ color: "#64748B", fontSize: "13px", marginTop: "4px" }} className="truncate">
          {projectName}
        </p>
      </div>

      {/* Overall Progress */}
      <div className="rounded-2xl p-5 mb-6 bg-white border border-slate-200 shadow-sm">
        <div className="flex justify-between items-end mb-3">
          <span style={{ fontWeight: 700, fontSize: "32px", color: "#15803D" }}>{totalProgress}%</span>
          <div className="flex items-center gap-1.5" style={{ color: "#64748B", fontSize: "12px" }}>
            <Clock size={13} />
            <span>~{Math.ceil(remaining)}s remaining</span>
          </div>
        </div>
        <div className="w-full rounded-full h-3 bg-slate-100">
          <div
            className="h-3 rounded-full transition-all duration-300"
            style={{ width: `${totalProgress}%`, background: "linear-gradient(90deg, #15803D, #10B981)" }}
          />
        </div>
        <p className="mt-3 text-sm text-slate-700 font-semibold">
          {stages[currentStage]?.label}…
        </p>
      </div>

      {/* Pipeline Stages */}
      <div className="flex flex-col gap-2.5">
        {stages.map((stage, i) => {
          const isComplete = i < currentStage;
          const isActive = i === currentStage;
          const isPending = i > currentStage;

          return (
            <div
              key={stage.id}
              className="flex items-center gap-4 p-4 rounded-2xl transition-all"
              style={{
                background: isActive ? "#F0FDF4" : "white",
                border: isActive ? "1.5px solid #BBF7D0" : "1.5px solid #E2E8F0",
                opacity: isPending ? 0.5 : 1,
              }}
            >
              {/* Icon */}
              <div
                className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0"
                style={{
                  background: isComplete ? "#15803D" : isActive ? "#F0FDF4" : "#F8FAFC",
                  border: isActive ? "1.5px solid #15803D" : "none",
                }}
              >
                {isComplete ? (
                  <CheckCircle2 size={18} color="white" />
                ) : isActive ? (
                  <Loader2 size={18} style={{ color: "#15803D" }} className="animate-spin" />
                ) : (
                  <span style={{ fontSize: "13px", color: "#94A3B8", fontWeight: 600 }}>{i + 1}</span>
                )}
              </div>

              {/* Label + Progress */}
              <div className="flex-1 min-w-0">
                <div style={{ fontSize: "13px", fontWeight: isActive ? 600 : 500, color: isComplete ? "#15803D" : isActive ? "#0F172A" : "#94A3B8" }}>
                  {stage.label}
                </div>
                {isActive && (
                  <div className="mt-2 w-full rounded-full h-1.5" style={{ background: "#DCFCE7" }}>
                    <div
                      className="h-1.5 rounded-full transition-all duration-100"
                      style={{ width: `${stageProgress}%`, background: "#15803D" }}
                    />
                  </div>
                )}
              </div>

              {/* Right label */}
              <div style={{ fontSize: "11px", fontWeight: 600, color: isComplete ? "#15803D" : isActive ? "#D97706" : "#CBD5E1", minWidth: "40px", textAlign: "right" }}>
                {isComplete ? "Done" : isActive ? `${stageProgress}%` : "—"}
              </div>
            </div>
          );
        })}
      </div>

      <p className="text-center mt-8 text-xs text-slate-400 leading-relaxed">
        You can leave this screen — your project is processing asynchronously
      </p>
    </div>
  );
}

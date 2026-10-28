import { useEffect, useRef, useState } from "react";
import { NavigateFn } from "../App";
import { Play, Pause, Plus, Upload, Mic, Globe, Clock, Loader2, AlertCircle, CheckCircle2, X, Square, MicOff, ChevronRight, ChevronLeft, Zap, Info, Trash2, MessageSquare, Send } from "lucide-react";
import { api } from "../../lib/api";
import type { Voice } from "../../lib/types";

interface Props { navigate: NavigateFn; }

const LANGUAGES = ["All", "English", "Swahili", "French", "Arabic", "Amharic", "Hausa"];

// Training phrases for voice cloning — ALL phrases are recorded and concatenated
// before upload to give the cloning engine a rich phoneme corpus.
const TRAINING_PHRASES = [
  "Welcome to MediaForge. I'm excited to bring your stories to life with my voice.",
  "The sun rises over the mountain, casting golden light across the valley below.",
  "Our team worked tirelessly to deliver results that exceeded every expectation.",
  "Innovation, creativity, and dedication — these are the values that drive us forward.",
  "Thank you for listening. Together, we can build a better tomorrow for everyone.",
];

type Tab = "library" | "history";

interface Capabilities {
  cloning_available: boolean;
  cloning_provider: string | null;
  cloning_is_free: boolean;
}

interface RecorderState {
  recording: boolean;
  mediaRecorder: MediaRecorder | null;
  chunks: Blob[];
  audioUrl: string | null;
  stream: MediaStream | null;
}

export function VoiceStudio({ navigate }: Props) {
  const [voices, setVoices] = useState<Voice[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState<Tab>("library");
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [previewLoading, setPreviewLoading] = useState<string | null>(null);
  const [langFilter, setLangFilter] = useState("All");
  const [history, setHistory] = useState<{ project: string; voice: string; date: string }[]>([]);
  const [capabilities, setCapabilities] = useState<Capabilities | null>(null);

  // Quick-narrate test panel — keyed by voice ID
  const [testVoiceId, setTestVoiceId] = useState<string | null>(null);
  const [testText, setTestText] = useState("");
  const [testLoading, setTestLoading] = useState(false);
  const [testAudioUrl, setTestAudioUrl] = useState<string | null>(null);
  const testAudioRef = useRef<HTMLAudioElement | null>(null);

  // Delete voice state
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);

  // Custom voice creation modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [customName, setCustomName] = useState("");
  const [customLang, setCustomLang] = useState("English");
  const [customGender, setCustomGender] = useState("Male");
  const [customDesc, setCustomDesc] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState("");

  // Upload voice sample
  const uploadRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<{ ok: boolean; msg: string } | null>(null);

  // Voice recorder — multi-phrase accumulation
  const [showRecorder, setShowRecorder] = useState(false);
  // phraseStep: 0=intro, 1..N=phrase recordings, N+1=confirm/upload
  const [phraseStep, setPhraseStep] = useState(0);
  const [recorder, setRecorder] = useState<RecorderState>({
    recording: false, mediaRecorder: null, chunks: [], audioUrl: null, stream: null,
  });
  // phraseBlobs holds one blob per recorded phrase — accumulated, never discarded on "Next"
  const [phraseBlobs, setPhraseBlobs] = useState<Blob[]>([]);
  const [phraseDurations, setPhraseDurations] = useState<number[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const [recDuration, setRecDuration] = useState(0);
  // Ref mirrors recDuration so MediaRecorder.onstop always reads the current
  // value — state captured in a closure is stale (always 0 at creation time).
  const recDurationRef = useRef(0);
  const [micError, setMicError] = useState("");

  // Session cache for preview URLs — keyed by voice ID
  // We don't mutate voices state with stale signed URLs
  const previewUrlCache = useRef<Map<string, string>>(new Map());
  const audioRefs = useRef<Record<string, HTMLAudioElement>>({});

  useEffect(() => {
    loadVoices();
    loadHistory();
    loadCapabilities();
  }, []);

  const loadCapabilities = async () => {
    try {
      const caps = await api.getVoiceCapabilities();
      setCapabilities(caps);
    } catch {
      // Capabilities endpoint failure is non-fatal
      setCapabilities({ cloning_available: false, cloning_provider: null, cloning_is_free: false });
    }
  };

  const loadVoices = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.listVoices();
      setVoices(res.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to load voices");
    } finally {
      setLoading(false);
    }
  };

  const loadHistory = async () => {
    try {
      const res = await api.listProjects(5);
      const historyList: { project: string; voice: string; date: string }[] = [];
      for (const project of res.items) {
        try {
          const narrRes = await api.listProjectNarrations(project.id);
          for (const n of narrRes.items || []) {
            historyList.push({
              project: project.title,
              voice: n.voice_name || n.title || "Voice Narration",
              date: new Date(n.created_at || project.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }),
            });
          }
        } catch {}
      }
      // Only show real narration history — never fabricate data
      setHistory(historyList);
    } catch {
      setHistory([]);
    }
  };

  // Delete a custom voice
  const handleDeleteVoice = async (voiceId: string) => {
    if (deleteConfirmId !== voiceId) {
      setDeleteConfirmId(voiceId);
      return;
    }
    setDeletingId(voiceId);
    setDeleteConfirmId(null);
    try {
      await api.deleteVoice(voiceId);
      setVoices(prev => prev.filter(v => v.id !== voiceId));
      // Evict stale signed URL so next clone of same ID plays fresh audio
      previewUrlCache.current.delete(voiceId);
      if (testVoiceId === voiceId) setTestVoiceId(null);
    } catch (e: any) {
      setUploadStatus({ ok: false, msg: e.message || "Failed to delete voice" });
    } finally {
      setDeletingId(null);
    }
  };

  // Quick narrate test
  const handleNarrateTest = async (voiceId: string) => {
    if (!testText.trim()) return;
    setTestLoading(true);
    if (testAudioRef.current) { testAudioRef.current.pause(); }
    if (testAudioUrl) URL.revokeObjectURL(testAudioUrl);
    setTestAudioUrl(null);
    try {
      const url = await api.narrateTextQuick(voiceId, testText.trim());
      setTestAudioUrl(url);
      const audio = new Audio(url);
      testAudioRef.current = audio;
      audio.play().catch(() => {});
    } catch (e: any) {
      setUploadStatus({ ok: false, msg: e.message || "Quick narration failed" });
    } finally {
      setTestLoading(false);
    }
  };

  // Play/pause voice preview
  const handlePlayPause = async (voice: Voice) => {
    const existing = audioRefs.current[voice.id];

    if (playingId === voice.id) {
      if (existing) { existing.pause(); existing.currentTime = 0; }
      setPlayingId(null);
      return;
    }

    // Stop any other playing voice
    Object.values(audioRefs.current).forEach(a => { a.pause(); a.currentTime = 0; });
    setPlayingId(null);

    setPreviewLoading(voice.id);
    try {
      // Always fetch a fresh URL (signed URLs expire — never use stale cached ones)
      let url = previewUrlCache.current.get(voice.id) ?? null;
      if (!url) {
        try {
          const res = await api.getVoicePreview(voice.id);
          url = res.preview_url;
        } catch {
          url = api.getVoiceAudioPreviewUrl(voice.id);
        }
        if (url) previewUrlCache.current.set(voice.id, url);
      }

      const audio = new Audio(url!);
      audioRefs.current[voice.id] = audio;
      audio.onended = () => setPlayingId(null);
      audio.onerror = () => {
        // Stale URL — clear cache and fall back to direct stream
        previewUrlCache.current.delete(voice.id);
        const fallback = new Audio(api.getVoiceAudioPreviewUrl(voice.id));
        audioRefs.current[voice.id] = fallback;
        fallback.onended = () => setPlayingId(null);
        fallback.onerror = () => setPlayingId(null);
        fallback.play().catch(() => setPlayingId(null));
      };
      await audio.play();
      setPlayingId(voice.id);
    } catch (e: any) {
      console.warn("Could not play voice preview:", e);
      setPlayingId(null);
    } finally {
      setPreviewLoading(null);
    }
  };

  const filteredVoices = langFilter === "All"
    ? voices
    : voices.filter(v => v.language?.toLowerCase().includes(langFilter.toLowerCase()));

  // -- Create Custom Voice Preset --
  const handleCreateVoice = async () => {
    if (!customName.trim()) { setCreateError("Name is required"); return; }
    setCreating(true);
    setCreateError("");
    try {
      const newVoice = await api.createCustomVoice({
        name: customName.trim(),
        language: customLang,
        gender: customGender,
        description: customDesc || `Voice preset — ${customGender} voice in ${customLang}`,
      });
      setVoices(prev => [newVoice, ...prev]);
      setShowCreateModal(false);
      setCustomName(""); setCustomLang("English"); setCustomGender("Male"); setCustomDesc("");
    } catch (e: any) {
      setCreateError(e.message || "Failed to create voice preset");
    } finally {
      setCreating(false);
    }
  };

  // -- Voice Recording --
  const startRecording = async () => {
    setMicError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      const chunks: Blob[] = [];
      mr.ondataavailable = e => { if (e.data.size > 0) chunks.push(e.data); };
      mr.onstop = () => {
        const blob = new Blob(chunks, { type: "audio/webm" });
        const url = URL.createObjectURL(blob);
        // Accumulate this phrase's blob — do NOT wipe previous phrases
        setPhraseBlobs(prev => [...prev, blob]);
        // Read from ref — closure captures a stale recDuration (always 0)
        setPhraseDurations(prev => [...prev, recDurationRef.current]);
        recDurationRef.current = 0;
        setRecorder(prev => ({ ...prev, recording: false, audioUrl: url, chunks, stream: null }));
        stream.getTracks().forEach(t => t.stop());
      };
      mr.start();
      setRecorder({ recording: true, mediaRecorder: mr, chunks: [], audioUrl: null, stream });
      setRecDuration(0);
      recDurationRef.current = 0;
      timerRef.current = setInterval(() => {
        recDurationRef.current += 1;
        setRecDuration(d => d + 1);
      }, 1000);
    } catch (e: any) {
      setMicError("Microphone access denied. Please allow mic access in your browser settings.");
    }
  };

  const stopRecording = () => {
    if (recorder.mediaRecorder && recorder.recording) {
      recorder.mediaRecorder.stop();
      if (timerRef.current) clearInterval(timerRef.current);
    }
  };

  // Re-record current phrase: pop the last accumulated blob
  const redoCurrentPhrase = () => {
    setPhraseBlobs(prev => prev.slice(0, -1));
    setPhraseDurations(prev => prev.slice(0, -1));
    setRecorder({ recording: false, mediaRecorder: null, chunks: [], audioUrl: null, stream: null });
    setRecDuration(0);
    setMicError("");
  };

  // Full reset (used by close and intro re-start)
  const resetRecorder = () => {
    setRecorder({ recording: false, mediaRecorder: null, chunks: [], audioUrl: null, stream: null });
    setPhraseBlobs([]);
    setPhraseDurations([]);
    setRecDuration(0);
    recDurationRef.current = 0;
    setMicError("");
  };

  const formatDur = (s: number) => `${Math.floor(s / 60)}:${(s % 60).toString().padStart(2, "0")}`;
  const totalDuration = phraseDurations.reduce((a, b) => a + b, 0);

  const openRecorder = () => {
    setPhraseStep(0);
    resetRecorder();
    setShowRecorder(true);
  };

  const closeRecorder = () => {
    resetRecorder();
    setShowRecorder(false);
    setPhraseStep(0);
  };

  const handleUploadRecording = async () => {
    if (phraseBlobs.length === 0) return;
    // Concatenate ALL phrase blobs into one training corpus
    const audioBlob = new Blob(phraseBlobs, { type: "audio/webm" });
    setShowRecorder(false);
    setUploading(true);
    setUploadStatus(null);
    setPhraseStep(0);
    resetRecorder();
    try {
      const voiceName = `My Voice ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
      const form = new FormData();
      form.append("file", audioBlob, "voice_training.webm");
      form.append("name", voiceName);
      form.append("language", "English");
      form.append("gender", "Custom");
      form.append("description", `Voice clone — ${TRAINING_PHRASES.length} training phrases, ${formatDur(totalDuration)} total audio`);
      const newVoice = await api.cloneVoice(form);
      setVoices(prev => [newVoice, ...prev]);
      // Clear any cached preview URL for this voice ID
      previewUrlCache.current.delete(newVoice.id);
      const cloningNote = capabilities?.cloning_available
        ? capabilities.cloning_is_free
          ? " (Zero-shot neural cloning active)"
          : " (ElevenLabs cloning active)"
        : " (saved)";
      setUploadStatus({ ok: true, msg: `✅ "${voiceName}" trained${cloningNote}! Now available in your Voice Library.` });
    } catch (err: any) {
      setUploadStatus({ ok: false, msg: err.message || "Failed to process voice training sample" });
    } finally {
      setUploading(false);
    }
  };

  const MAX_UPLOAD_MB = 25;

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Create Voice Preset Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 max-w-sm w-full shadow-2xl border border-slate-200" style={{ fontFamily: "'Inter', sans-serif" }}>
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-bold text-base text-slate-900">Create Voice Preset</h3>
              <button onClick={() => setShowCreateModal(false)} className="p-1.5 rounded-lg hover:bg-slate-100">
                <X size={16} className="text-slate-500" />
              </button>
            </div>
            {/* Honest disclosure */}
            <div className="flex items-start gap-2 p-3 rounded-xl bg-blue-50 border border-blue-200 mb-4">
              <Info size={13} className="text-blue-600 mt-0.5 shrink-0" />
              <p className="text-xs text-blue-700">
                A preset is a named shortcut to a built-in neural voice. To clone <em>your own</em> voice, use <strong>Record Voice</strong> or <strong>Upload Sample</strong> above.
              </p>
            </div>
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Preset Name *</label>
                <input
                  value={customName}
                  onChange={e => setCustomName(e.target.value)}
                  placeholder="e.g. Community Voice"
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Language</label>
                  <select value={customLang} onChange={e => setCustomLang(e.target.value)}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none bg-white">
                    {["English", "Swahili", "French", "Arabic", "Amharic", "Hausa"].map(l => <option key={l}>{l}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Gender</label>
                  <select value={customGender} onChange={e => setCustomGender(e.target.value)}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none bg-white">
                    <option>Male</option><option>Female</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Description (optional)</label>
                <input
                  value={customDesc}
                  onChange={e => setCustomDesc(e.target.value)}
                  placeholder="e.g. Calm, trustworthy community voice"
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600"
                />
              </div>
              {createError && (
                <div className="flex items-center gap-2 p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
                  <AlertCircle size={13} />{createError}
                </div>
              )}
              <div className="flex gap-2 pt-1">
                <button onClick={() => setShowCreateModal(false)} className="flex-1 py-2.5 rounded-xl text-sm font-semibold text-slate-600 border border-slate-200 hover:bg-slate-50">
                  Cancel
                </button>
                <button onClick={handleCreateVoice} disabled={creating || !customName.trim()}
                  className="flex-1 py-2.5 rounded-xl text-sm font-semibold bg-emerald-700 text-white hover:bg-emerald-800 disabled:opacity-50 flex items-center justify-center gap-2">
                  {creating ? <><Loader2 size={14} className="animate-spin" />Creating…</> : "Create Preset"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Voice Training Modal — Guided Phrase Flow */}
      {showRecorder && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 max-w-sm w-full shadow-2xl border border-slate-200" style={{ fontFamily: "'Inter', sans-serif" }}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-bold text-base text-slate-900">🎙️ Train Your AI Voice</h3>
              <button onClick={closeRecorder} className="p-1.5 rounded-lg hover:bg-slate-100">
                <X size={16} className="text-slate-500" />
              </button>
            </div>

            {/* Phrase progress bar — shows accumulated completion */}
            <div className="flex gap-1 mb-4">
              {TRAINING_PHRASES.map((_, i) => (
                <div key={i} className="flex-1 h-1.5 rounded-full transition-all" style={{
                  background: i < phraseBlobs.length ? "#15803D" : i === phraseStep - 1 ? "#D97706" : "#E2E8F0"
                }} />
              ))}
            </div>

            {micError && (
              <div className="mb-4 flex items-start gap-2 p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
                <MicOff size={14} className="mt-0.5 shrink-0" />{micError}
              </div>
            )}

            {/* Step 0: Introduction */}
            {phraseStep === 0 && (
              <div className="text-center py-3">
                <div className="w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4" style={{ background: "#F0FDF4" }}>
                  <Mic size={28} style={{ color: "#15803D" }} />
                </div>
                <h4 className="font-bold text-slate-900 mb-2">Voice Training Session</h4>
                <p className="text-sm text-slate-500 mb-1">You'll read <strong>{TRAINING_PHRASES.length} short sentences</strong> aloud.</p>
                <p className="text-xs text-slate-400 mb-5">
                  Speak naturally in a quiet space. All phrases are recorded and combined — giving the AI a rich sample for high-quality cloning.
                </p>
                <button
                  onClick={() => setPhraseStep(1)}
                  className="w-full py-3 rounded-xl font-semibold text-sm bg-emerald-700 text-white hover:bg-emerald-800 flex items-center justify-center gap-2"
                >
                  <ChevronRight size={16} /> Start Training
                </button>
              </div>
            )}

            {/* Steps 1..N: Record each phrase */}
            {phraseStep >= 1 && phraseStep <= TRAINING_PHRASES.length && (
              <div>
                <div className="mb-2" style={{ fontSize: "11px", fontWeight: 600, color: "#64748B" }}>
                  PHRASE {phraseStep} OF {TRAINING_PHRASES.length}
                </div>
                {/* Phrase card */}
                <div className="rounded-2xl p-4 mb-4" style={{ background: "#F0FDF4", border: "1.5px solid #BBF7D0" }}>
                  <p className="text-sm font-medium text-slate-800 leading-relaxed italic">
                    &ldquo;{TRAINING_PHRASES[phraseStep - 1]}&rdquo;
                  </p>
                </div>

                {/* Visualizer */}
                <div
                  className="rounded-2xl flex flex-col items-center justify-center py-5 mb-4 gap-3"
                  style={{ background: recorder.recording ? "#FFF7ED" : "#F8FAFC", border: `2px ${recorder.recording ? "solid #D97706" : "dashed #CBD5E1"}` }}
                >
                  <div className={`w-12 h-12 rounded-full flex items-center justify-center ${recorder.recording ? "animate-pulse" : ""}`}
                    style={{ background: recorder.recording ? "#FEF3C7" : "#F1F5F9" }}>
                    <Mic size={22} style={{ color: recorder.recording ? "#D97706" : "#94A3B8" }} />
                  </div>
                  {recorder.recording && (
                    <div style={{ fontSize: "20px", fontWeight: 700, color: "#D97706", fontVariantNumeric: "tabular-nums" }}>
                      {formatDur(recDuration)}
                    </div>
                  )}
                  {recorder.audioUrl && !recorder.recording && (
                    <div className="w-full px-4">
                      <audio controls src={recorder.audioUrl} className="w-full" style={{ height: "32px" }} />
                      <p className="text-center mt-1" style={{ fontSize: "11px", color: "#15803D", fontWeight: 500 }}>✓ Phrase captured!</p>
                    </div>
                  )}
                  {!recorder.recording && !recorder.audioUrl && (
                    <p style={{ fontSize: "12px", color: "#94A3B8" }}>Press record and read the phrase above</p>
                  )}
                </div>

                <div className="flex gap-2">
                  {!recorder.recording && !recorder.audioUrl && (
                    <button onClick={startRecording}
                      className="flex-1 py-2.5 rounded-xl font-semibold text-sm bg-emerald-700 text-white hover:bg-emerald-800 flex items-center justify-center gap-2">
                      <Mic size={14} /> Record
                    </button>
                  )}
                  {recorder.recording && (
                    <button onClick={stopRecording}
                      className="flex-1 py-2.5 rounded-xl font-semibold text-sm bg-red-600 text-white hover:bg-red-700 flex items-center justify-center gap-2">
                      <Square size={13} fill="white" /> Stop
                    </button>
                  )}
                  {recorder.audioUrl && (
                    <>
                      <button onClick={redoCurrentPhrase} className="py-2.5 px-4 rounded-xl font-semibold text-sm border border-slate-200 text-slate-600 hover:bg-slate-50">
                        Re-record
                      </button>
                      {phraseStep < TRAINING_PHRASES.length ? (
                        <button
                          onClick={() => {
                            // Advance to next phrase — blob already accumulated in phraseBlobs via mr.onstop
                            setRecorder(prev => ({ ...prev, audioUrl: null, chunks: [] }));
                            setPhraseStep(s => s + 1);
                          }}
                          className="flex-1 py-2.5 rounded-xl font-semibold text-sm bg-emerald-700 text-white hover:bg-emerald-800 flex items-center justify-center gap-2">
                          Next <ChevronRight size={14} />
                        </button>
                      ) : (
                        <button
                          onClick={() => setPhraseStep(TRAINING_PHRASES.length + 1)}
                          className="flex-1 py-2.5 rounded-xl font-semibold text-sm bg-emerald-700 text-white hover:bg-emerald-800 flex items-center justify-center gap-2">
                          <CheckCircle2 size={14} /> Finish
                        </button>
                      )}
                    </>
                  )}
                </div>
              </div>
            )}

            {/* Final step: Confirm & upload all phrases */}
            {phraseStep > TRAINING_PHRASES.length && (
              <div className="text-center py-3">
                <div className="w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-3" style={{ background: "#F0FDF4" }}>
                  <CheckCircle2 size={28} style={{ color: "#15803D" }} />
                </div>
                <h4 className="font-bold text-slate-900 mb-1">Training Complete! 🎉</h4>
                <p className="text-sm text-slate-500 mb-1">
                  All {TRAINING_PHRASES.length} phrases recorded — {formatDur(totalDuration)} of audio.
                </p>
                <p className="text-xs text-slate-400 mb-4">
                  All phrases will be combined and sent for cloning.
                </p>
                <div className="flex gap-2">
                  <button onClick={() => { setPhraseStep(1); resetRecorder(); }}
                    className="flex-1 py-2.5 rounded-xl font-semibold text-sm border border-slate-200 text-slate-600 hover:bg-slate-50 flex items-center justify-center gap-1">
                    <ChevronLeft size={14} /> Redo All
                  </button>
                  <button
                    onClick={handleUploadRecording}
                    className="flex-1 py-2.5 rounded-xl font-semibold text-sm bg-emerald-700 text-white hover:bg-emerald-800 flex items-center justify-center gap-2">
                    <Mic size={14} /> Train My Voice
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}


      {/* Header */}
      <div className="bg-white border-b border-border px-4 pt-5 pb-4 sticky top-0 z-10">
        <h1 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "4px" }}>Voice Studio</h1>
        <p style={{ fontSize: "13px", color: "#64748B" }}>Manage narrator voices for your content</p>

        <div className="flex gap-1 mt-4">
          {(["library", "history"] as const).map(t => (
            <button
              key={t}
              onClick={() => setActiveTab(t)}
              className="px-4 py-2 rounded-lg capitalize transition-all"
              style={{
                background: activeTab === t ? "#F0FDF4" : "transparent",
                color: activeTab === t ? "#15803D" : "#64748B",
                fontSize: "13px", fontWeight: activeTab === t ? 600 : 400,
                borderBottom: activeTab === t ? "2px solid #15803D" : "2px solid transparent",
              }}
            >
              {t === "library" ? "Voice Library" : "Usage History"}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-5">
        {activeTab === "library" && (
          <>
            {/* Cloning capability banner */}
            {capabilities !== null && (
              <div className={`flex items-start gap-2.5 p-3 rounded-xl mb-4 text-xs font-medium border ${
                capabilities.cloning_available
                  ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                  : "bg-amber-50 text-amber-800 border-amber-200"
              }`}>
                {capabilities.cloning_available
                  ? <Zap size={13} className="mt-0.5 shrink-0" />
                  : <AlertCircle size={13} className="mt-0.5 shrink-0" />
                }
                <span>
                  {capabilities.cloning_available
                    ? capabilities.cloning_is_free
                      ? "✅ Voice cloning active — Studio Zero-Shot Neural Engine (Free, Unlimited)"
                      : "✅ Voice cloning active — ElevenLabs"
                    : "⚠️ Voice cloning is not configured. Your recording will be saved but narration will use a standard voice."
                  }
                </span>
              </div>
            )}

            {/* Upload + Record */}
            <div className="grid grid-cols-2 gap-3 mb-5">
              <button
                onClick={() => uploadRef.current?.click()}
                disabled={uploading}
                className="flex flex-col items-center justify-center p-4 rounded-2xl gap-2 transition-all hover:shadow-sm"
                style={{ background: "white", border: "2px dashed #CBD5E1" }}
              >
                {uploading ? <Loader2 size={20} className="animate-spin" style={{ color: "#15803D" }} /> : <Upload size={20} style={{ color: "#15803D" }} />}
                <span style={{ fontSize: "12px", fontWeight: 500, color: "#334155" }}>
                  {uploading ? "Uploading & Training..." : "Upload Voice Sample"}
                </span>
              </button>
              <button
                onClick={() => openRecorder()}
                className="flex flex-col items-center justify-center p-4 rounded-2xl gap-2 transition-all hover:shadow-sm"
                style={{ background: "white", border: "2px dashed #CBD5E1" }}
              >
                <Mic size={20} style={{ color: "#D97706" }} />
                <span style={{ fontSize: "12px", fontWeight: 500, color: "#334155" }}>Record Voice</span>
              </button>
              <input
                ref={uploadRef}
                type="file"
                accept="audio/*"
                className="hidden"
                onChange={async e => {
                  const file = e.target.files?.[0];
                  if (!file) return;

                  // Client-side size validation
                  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) {
                    setUploadStatus({ ok: false, msg: `File too large. Maximum size is ${MAX_UPLOAD_MB}MB.` });
                    e.target.value = "";
                    return;
                  }

                  setUploading(true);
                  setUploadStatus(null);
                  try {
                    const voiceName = file.name.replace(/\.[^/.]+$/, "").replace(/_/g, " ");
                    const form = new FormData();
                    form.append("file", file);
                    form.append("name", voiceName);
                    form.append("language", "English");
                    form.append("gender", "Custom");
                    form.append("description", "Uploaded voice sample for zero-shot cloning");
                    const newVoice = await api.cloneVoice(form);
                    setVoices(prev => [newVoice, ...prev]);
                    // Evict stale signed URL so the new sample plays on first click
                    previewUrlCache.current.delete(newVoice.id);
                    setUploadStatus({ ok: true, msg: `Voice "${voiceName}" uploaded and cloned successfully!` });
                  } catch (err: any) {
                    setUploadStatus({ ok: false, msg: err.message || "Voice cloning upload failed" });
                  } finally {
                    setUploading(false);
                    e.target.value = "";
                  }
                }}
              />
            </div>

            {uploadStatus && (
              <div className={`flex items-center gap-2 p-3 rounded-xl mb-4 text-xs font-medium border ${uploadStatus.ok ? "bg-emerald-50 text-emerald-800 border-emerald-200" : "bg-red-50 text-red-800 border-red-200"}`}>
                {uploadStatus.ok ? <CheckCircle2 size={13} /> : <AlertCircle size={13} />}
                {uploadStatus.msg}
              </div>
            )}

            {/* Language Filter */}
            <div className="flex gap-2 overflow-x-auto mb-5 pb-1" style={{ scrollbarWidth: "none" }}>
              {LANGUAGES.map(lang => (
                <button
                  key={lang}
                  onClick={() => setLangFilter(lang)}
                  className="px-3 py-1.5 rounded-full whitespace-nowrap shrink-0 flex items-center gap-1.5 transition-all"
                  style={{
                    background: langFilter === lang ? "#15803D" : "#F1F5F9",
                    color: langFilter === lang ? "white" : "#64748B",
                    fontSize: "12px", fontWeight: 500
                  }}
                >
                  <Globe size={11} />{lang}
                </button>
              ))}
            </div>

            {/* Voice Cards */}
            {loading ? (
              <div className="flex items-center justify-center py-12 gap-3">
                <Loader2 size={20} className="animate-spin" style={{ color: "#15803D" }} />
                <span style={{ fontSize: "13px", color: "#64748B" }}>Loading voices…</span>
              </div>
            ) : error ? (
              <div className="flex items-start gap-3 p-4 rounded-2xl bg-red-50 border border-red-200 mb-4">
                <AlertCircle size={16} className="text-red-600 mt-0.5 shrink-0" />
                <div>
                  <div className="text-sm font-semibold text-red-800">Could not load voices</div>
                  <div className="text-xs text-red-600 mt-0.5">{error}</div>
                  <button onClick={loadVoices} className="text-xs font-semibold text-red-700 underline mt-1">Retry</button>
                </div>
              </div>
            ) : (
              <>
                <div style={{ fontSize: "12px", fontWeight: 600, color: "#64748B", marginBottom: "10px" }}>
                  {filteredVoices.length} VOICE{filteredVoices.length !== 1 ? "S" : ""} AVAILABLE
                </div>
                <div className="flex flex-col gap-3">
                  {filteredVoices.map(v => {
                    const initials = v.name.split(" ").map(w => w[0]).join("").slice(0, 2).toUpperCase();
                    const isPlaying = playingId === v.id;
                    const isPreviewLoading = previewLoading === v.id;
                    return (
                      <div key={v.id} className="rounded-2xl overflow-hidden transition-all"
                        style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                        {/* Main voice card row */}
                        <div className="flex items-center gap-3 p-4">
                          <div className="w-11 h-11 rounded-full flex items-center justify-center text-white shrink-0"
                            style={{ background: v.gender === "male" ? "#334155" : "#15803D", fontSize: "12px", fontWeight: 700 }}>
                            {initials}
                          </div>
                          <div className="flex-1 min-w-0">
                            <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>{v.name}</div>
                            <div style={{ fontSize: "11px", color: "#64748B", marginTop: "1px" }}>
                              {v.gender ? (v.gender.charAt(0).toUpperCase() + v.gender.slice(1)) : "—"} · {v.language}
                            </div>
                            <div style={{ fontSize: "11px", color: "#10B981", fontWeight: 500, marginTop: "1px" }}>
                              {v.description || v.profile_type?.replace(/_/g, " ") || "Natural voice"}
                            </div>
                          </div>
                          {/* Test voice toggle */}
                          <button
                            onClick={() => {
                              setTestVoiceId(testVoiceId === v.id ? null : v.id);
                              setTestAudioUrl(null);
                              setTestText("");
                            }}
                            title="Test this voice"
                            className="w-9 h-9 rounded-full flex items-center justify-center shrink-0 transition-all"
                            style={{ background: testVoiceId === v.id ? "#EFF6FF" : "#F8FAFC", border: "1px solid #E2E8F0" }}
                          >
                            <MessageSquare size={14} style={{ color: testVoiceId === v.id ? "#2563EB" : "#94A3B8" }} />
                          </button>
                          {/* Preview play/pause */}
                          <button
                            onClick={() => handlePlayPause(v)}
                            disabled={isPreviewLoading}
                            className="w-9 h-9 rounded-full flex items-center justify-center shrink-0 transition-all"
                            style={{ background: isPlaying ? "#15803D" : "#F0FDF4" }}
                          >
                            {isPreviewLoading
                              ? <Loader2 size={14} className="animate-spin" style={{ color: "#15803D" }} />
                              : isPlaying
                              ? <Pause size={14} color="white" />
                              : <Play size={14} style={{ color: "#15803D" }} />
                            }
                          </button>
                          {/* Delete — only for custom voices */}
                          {(v.profile_type === "custom_voice" || v.engine === "cloning" || v.engine === "chatterbox") && (
                            <button
                              onClick={() => handleDeleteVoice(v.id)}
                              disabled={deletingId === v.id}
                              title={deleteConfirmId === v.id ? "Click again to confirm delete" : "Delete voice"}
                              className="w-9 h-9 rounded-full flex items-center justify-center shrink-0 transition-all"
                              style={{
                                background: deleteConfirmId === v.id ? "#FEF2F2" : "#F8FAFC",
                                border: `1px solid ${deleteConfirmId === v.id ? "#FECACA" : "#E2E8F0"}`,
                              }}
                            >
                              {deletingId === v.id
                                ? <Loader2 size={14} className="animate-spin" style={{ color: "#EF4444" }} />
                                : <Trash2 size={14} style={{ color: deleteConfirmId === v.id ? "#EF4444" : "#CBD5E1" }} />
                              }
                            </button>
                          )}
                        </div>

                        {/* Inline Quick-Narrate panel */}
                        {testVoiceId === v.id && (
                          <div className="px-4 pb-4 pt-0 border-t" style={{ borderColor: "#F1F5F9" }}>
                            <p style={{ fontSize: "11px", color: "#64748B", marginTop: "10px", marginBottom: "6px", fontWeight: 500 }}>
                              🎙️ Type anything and hear it spoken by <strong>{v.name}</strong>
                            </p>
                            <div className="flex gap-2">
                              <textarea
                                value={testText}
                                onChange={e => setTestText(e.target.value)}
                                placeholder="e.g. Hello, welcome to MediaForge!"
                                rows={2}
                                className="flex-1 px-3 py-2 rounded-xl border text-xs outline-none resize-none"
                                style={{ borderColor: "#E2E8F0", background: "#F8FAFC", color: "#0F172A" }}
                                onKeyDown={e => {
                                  if (e.key === "Enter" && !e.shiftKey) {
                                    e.preventDefault();
                                    handleNarrateTest(v.id);
                                  }
                                }}
                              />
                              <button
                                onClick={() => handleNarrateTest(v.id)}
                                disabled={testLoading || !testText.trim()}
                                className="px-3 py-2 rounded-xl flex items-center justify-center gap-1.5 font-semibold text-xs text-white disabled:opacity-50 transition-all"
                                style={{ background: "linear-gradient(135deg, #15803D, #059669)", minWidth: "60px" }}
                              >
                                {testLoading
                                  ? <Loader2 size={13} className="animate-spin" />
                                  : <><Send size={12} /> Go</>}
                              </button>
                            </div>
                            {testAudioUrl && (
                              <audio
                                controls
                                autoPlay
                                src={testAudioUrl}
                                className="w-full mt-2"
                                style={{ height: "32px" }}
                              />
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>

                {filteredVoices.length === 0 && (
                  <div className="flex flex-col items-center justify-center py-12">
                    <Globe size={32} style={{ color: "#CBD5E1", marginBottom: "12px" }} />
                    <div style={{ fontSize: "14px", fontWeight: 600, color: "#334155" }}>No voices in {langFilter}</div>
                    <div style={{ fontSize: "12px", color: "#94A3B8", marginTop: "4px" }}>Try a different language filter</div>
                  </div>
                )}
              </>
            )}

            <button
              onClick={() => setShowCreateModal(true)}
              className="w-full mt-4 py-3 rounded-2xl flex items-center justify-center gap-2 transition-all hover:bg-slate-50"
              style={{ background: "white", border: "1.5px dashed #CBD5E1", color: "#64748B", fontSize: "13px", fontWeight: 500 }}
            >
              <Plus size={15} /> Create Voice Preset
            </button>
          </>
        )}

        {activeTab === "history" && (
          <div className="flex flex-col gap-3">
            <p style={{ fontSize: "13px", color: "#64748B", marginBottom: "4px" }}>Voices used across your recent projects.</p>
            {history.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12">
                <Clock size={32} style={{ color: "#CBD5E1", marginBottom: "12px" }} />
                <div style={{ fontSize: "14px", fontWeight: 600, color: "#334155" }}>No usage history yet</div>
                <div style={{ fontSize: "12px", color: "#94A3B8", marginTop: "4px" }}>Narrate a project to see voice usage here</div>
              </div>
            ) : history.map((h, i) => (
              <div key={i} className="p-4 rounded-2xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>{h.project}</div>
                <div className="flex items-center gap-3 mt-2">
                  <span className="px-2 py-0.5 rounded-full" style={{ background: "#F0FDF4", color: "#15803D", fontSize: "11px", fontWeight: 500 }}>
                    {h.voice}
                  </span>
                  <div className="flex items-center gap-1" style={{ color: "#94A3B8", fontSize: "11px" }}>
                    <Clock size={11} /> {h.date}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

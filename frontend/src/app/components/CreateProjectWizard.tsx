import { useState, useRef, useEffect } from "react";
import { NavigateFn } from "../App";
import {
  Mic, Film, Share2, Star, Video, FileText, BookOpen, Newspaper,
  Upload, X, ChevronRight, ChevronLeft, Check, Loader2, AlertCircle
} from "lucide-react";
import { api } from "../../lib/api";

interface Props { navigate: NavigateFn; params?: any; }

const contentTypes = [
  { id: "podcast", label: "Podcast", icon: Mic, color: "#15803D" },
  { id: "documentary", label: "Documentary", icon: Film, color: "#10B981" },
  { id: "story", label: "Story Video", icon: Video, color: "#D97706" },
  { id: "social", label: "Social Content", icon: Share2, color: "#334155" },
  { id: "highlights", label: "Event Highlights", icon: Star, color: "#8B5CF6" },
  { id: "marketing", label: "Marketing Video", icon: Video, color: "#EF4444" },
  { id: "news", label: "News Report", icon: Newspaper, color: "#0EA5E9" },
  { id: "education", label: "Educational", icon: BookOpen, color: "#F59E0B" },
];

const styles = [
  { id: "professional", label: "Professional" },
  { id: "inspirational", label: "Inspirational" },
  { id: "documentary", label: "Documentary" },
  { id: "educational", label: "Educational" },
  { id: "promotional", label: "Promotional" },
  { id: "news", label: "News" },
  { id: "community", label: "Community Impact" },
  { id: "corporate", label: "Corporate" },
];

const voiceTones = [
  { id: "narrator", name: "Professional Narrator", gender: "Male", lang: "English", tone: "Authoritative" },
  { id: "storyteller", name: "Warm Storyteller", gender: "Female", lang: "English", tone: "Warm & Engaging" },
  { id: "leader", name: "Community Leader", gender: "Male", lang: "Swahili/English", tone: "Trustworthy" },
  { id: "educator", name: "Educator", gender: "Female", lang: "English", tone: "Clear & Calm" },
  { id: "reporter", name: "News Reporter", gender: "Male", lang: "English", tone: "Crisp & Direct" },
  { id: "motivational", name: "Motivational Speaker", gender: "Female", lang: "English", tone: "Energetic" },
];

const outputOptions = [
  { id: "podcast", label: "Podcast", emoji: "🎙️" },
  { id: "clips", label: "Short Clips", emoji: "✂️" },
  { id: "story", label: "Story Video", emoji: "📽️" },
  { id: "documentary", label: "Documentary", emoji: "🎬" },
  { id: "social", label: "Social Posts", emoji: "📱" },
  { id: "blog", label: "Blog Article", emoji: "📝" },
  { id: "linkedin", label: "LinkedIn Post", emoji: "💼" },
  { id: "transcript", label: "Transcript", emoji: "📄" },
  { id: "thumbnail", label: "Thumbnail", emoji: "🖼️" },
];

export function CreateProjectWizard({ navigate, params }: Props) {
  const template = params?.template;
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [step, setStep] = useState(1);
  const [selectedType, setSelectedType] = useState(template?.suggested_content_type || "");
  const [uploadedFiles, setUploadedFiles] = useState<File[]>([]);
  const [projectName, setProjectName] = useState(template ? template.title : "");
  const [description, setDescription] = useState(template ? template.description : "");
  const [goal, setGoal] = useState(template?.default_prompt || "");
  const [audience, setAudience] = useState("");
  const [selectedStyle, setSelectedStyle] = useState(template?.suggested_style || "");
  const [selectedVoice, setSelectedVoice] = useState("");
  const [selectedOutputs, setSelectedOutputs] = useState<string[]>(["podcast", "social"]);
  const [isDragging, setIsDragging] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");

  // Real voices from API
  const [voiceList, setVoiceList] = useState<any[]>([]);
  const [voicesLoading, setVoicesLoading] = useState(false);

  // Load voices when step 5 becomes active
  useEffect(() => {
    if (step === 5 && voiceList.length === 0) {
      setVoicesLoading(true);
      api.listVoices().then(res => {
        setVoiceList(res.items || []);
      }).catch(() => {
        setVoiceList([]);
      }).finally(() => setVoicesLoading(false));
    }
  }, [step]);

  const toggleOutput = (id: string) => {
    setSelectedOutputs(prev =>
      prev.includes(id) ? prev.filter(o => o !== id) : [...prev, id]
    );
  };

  const totalSteps = 7;
  const progress = (step / totalSteps) * 100;

  const stepTitles = [
    "Choose Content Type",
    "Upload Your Content",
    "Project Information",
    "Content Style",
    "Voice Selection",
    "Select Outputs",
    "Review & Generate",
  ];

  const inputStyle = {
    width: "100%", padding: "13px 16px", borderRadius: "12px",
    border: "1.5px solid #E2E8F0", fontSize: "14px", color: "#0F172A",
    background: "white", outline: "none", fontFamily: "'Inter', sans-serif",
    resize: "none" as const
  };

  const canContinue = () => {
    if (step === 1) return selectedType !== "";
    if (step === 2) return true; // Uploading files is optional
    if (step === 3) return projectName !== "";
    if (step === 4) return selectedStyle !== "";
    if (step === 5) return selectedVoice !== "";
    if (step === 6) return selectedOutputs.length > 0;
    return true;
  };

  const handleAddFiles = (files: FileList | File[]) => {
    const arr = Array.from(files);
    setUploadedFiles(prev => {
      const existing = new Set(prev.map(f => f.name));
      return [...prev, ...arr.filter(f => !existing.has(f.name))];
    });
  };

  // REAL submission — creates project, uploads files, navigates to generation
  const handleGenerate = async () => {
    setSubmitting(true);
    setSubmitError("");
    try {
      const fullDescription = [
        description,
        goal ? `Goal: ${goal}` : "",
        audience ? `Target Audience: ${audience}` : "",
        selectedStyle ? `Style: ${selectedStyle}` : "",
        selectedVoice ? `Voice: ${selectedVoice}` : "",
        selectedType ? `Content Type: ${selectedType}` : "",
      ].filter(Boolean).join(" | ");

      // 1. Create project record in backend with full context
      const project = await api.createProject(
        projectName || "Untitled Project",
        fullDescription || `${selectedType || "MediaForge"} project created with MediaForge`
      );

      // 2. Upload files to the project (in parallel)
      if (uploadedFiles.length > 0) {
        await Promise.allSettled(
          uploadedFiles.map(file => api.uploadAsset(project.id, file))
        );
      }

      // 3. Navigate to generation screen WITH real projectId and inputs
      navigate("generating", {
        projectId: project.id,
        projectName: project.title,
        outputs: selectedOutputs,
        contentType: selectedType,
        style: selectedStyle,
        voice: selectedVoice,
        goal,
        audience,
        hasMedia: uploadedFiles.length > 0,
      });
    } catch (err: any) {
      setSubmitError(err.message || "Failed to create project. Check your connection.");
      setSubmitting(false);
    }
  };

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Hidden real file input */}
      <input
        ref={fileInputRef}
        type="file"
        multiple
        accept="video/*,audio/*,image/*,.pdf,.doc,.docx,.txt,.mp4,.mov,.mp3,.wav"
        className="hidden"
        onChange={e => { if (e.target.files) handleAddFiles(e.target.files); e.target.value = ""; }}
      />

      {/* Progress Header */}
      <div className="bg-white border-b border-border px-4 py-4 sticky top-0 z-10">
        <div className="flex items-center gap-3 mb-3">
          <button onClick={() => step > 1 ? setStep(s => s - 1) : navigate("dashboard")} className="p-1.5">
            <ChevronLeft size={20} style={{ color: "#64748B" }} />
          </button>
          <div className="flex-1">
            <div className="flex justify-between items-center mb-1.5">
              <span style={{ fontSize: "13px", fontWeight: 600, color: "#0F172A" }}>
                Step {step} of {totalSteps}
              </span>
              <span style={{ fontSize: "12px", color: "#64748B" }}>{stepTitles[step - 1]}</span>
            </div>
            <div className="w-full rounded-full h-1.5" style={{ background: "#E2E8F0" }}>
              <div className="h-1.5 rounded-full transition-all duration-300" style={{ width: `${progress}%`, background: "#15803D" }} />
            </div>
          </div>
        </div>
        <div className="flex gap-1.5">
          {Array.from({ length: totalSteps }, (_, i) => (
            <div
              key={i}
              className="flex-1 h-1 rounded-full transition-all"
              style={{ background: i + 1 <= step ? "#15803D" : "#E2E8F0" }}
            />
          ))}
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        {/* Template banner */}
        {template && (
          <div className="flex items-center gap-3 p-3 rounded-2xl mb-5" style={{ background: "#F0FDF4", border: "1.5px solid #BBF7D0" }}>
            <span style={{ fontSize: "24px" }}>{template.emoji}</span>
            <div>
              <div style={{ fontSize: "12px", fontWeight: 700, color: "#15803D" }}>Using Template</div>
              <div style={{ fontSize: "13px", fontWeight: 600, color: "#064E3B" }}>{template.title}</div>
            </div>
          </div>
        )}

        {/* Step 1: Content Type */}
        {step === 1 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>What are you creating?</h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>Choose the type of content you want to produce.</p>
            <div className="grid grid-cols-2 gap-3">
              {contentTypes.map((type) => {
                const Icon = type.icon;
                const isSelected = selectedType === type.id;
                return (
                  <button
                    key={type.id}
                    onClick={() => setSelectedType(type.id)}
                    className="flex flex-col items-start p-4 rounded-2xl text-left transition-all"
                    style={{
                      background: isSelected ? "#F0FDF4" : "white",
                      border: isSelected ? `2px solid #15803D` : "1.5px solid #E2E8F0",
                    }}
                  >
                    <div className="w-10 h-10 rounded-xl flex items-center justify-center mb-3" style={{ background: type.color + "18" }}>
                      <Icon size={20} style={{ color: type.color }} />
                    </div>
                    <div style={{ fontWeight: 600, fontSize: "13px", color: isSelected ? "#15803D" : "#0F172A" }}>{type.label}</div>
                    {isSelected && <Check size={14} style={{ color: "#15803D", marginTop: "4px" }} />}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Step 2: Upload — REAL file picker */}
        {step === 2 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>Upload your content <span style={{ fontSize: "14px", fontWeight: 400, color: "#64748B" }}>(Optional)</span></h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>Add videos, photos, audio recordings, documents, or reports, or skip to enter project details.</p>

            <div
              className="rounded-2xl p-8 flex flex-col items-center justify-center text-center mb-4 transition-all cursor-pointer"
              style={{
                border: `2px dashed ${isDragging ? "#15803D" : "#CBD5E1"}`,
                background: isDragging ? "#F0FDF4" : "white",
                minHeight: "160px"
              }}
              onDragOver={e => { e.preventDefault(); setIsDragging(true); }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={e => {
                e.preventDefault();
                setIsDragging(false);
                if (e.dataTransfer.files) handleAddFiles(e.dataTransfer.files);
              }}
              onClick={() => fileInputRef.current?.click()}
            >
              <div className="w-12 h-12 rounded-2xl flex items-center justify-center mb-3" style={{ background: "#F0FDF4" }}>
                <Upload size={22} style={{ color: "#15803D" }} />
              </div>
              <div style={{ fontWeight: 600, fontSize: "14px", color: "#0F172A" }}>Drop files here or tap to browse</div>
              <div style={{ fontSize: "12px", color: "#64748B", marginTop: "6px" }}>
                MP4, MOV, MP3, WAV, JPG, PNG, PDF, DOC · Up to 2GB
              </div>
            </div>

            <div className="flex gap-2 flex-wrap mb-4">
              {["Video", "Photos", "Audio", "Documents", "Reports", "Voice Notes"].map(t => (
                <span key={t} className="px-2.5 py-1 rounded-full" style={{ background: "#F1F5F9", color: "#334155", fontSize: "11px", fontWeight: 500 }}>{t}</span>
              ))}
            </div>

            {uploadedFiles.length > 0 && (
              <div className="flex flex-col gap-2">
                <div style={{ fontSize: "13px", fontWeight: 600, color: "#0F172A", marginBottom: "4px" }}>Selected Files ({uploadedFiles.length})</div>
                {uploadedFiles.map((file, i) => (
                  <div key={i} className="flex items-center gap-3 p-3 rounded-xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                    <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: "#F0FDF4" }}>
                      <FileText size={14} style={{ color: "#15803D" }} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }} className="truncate">{file.name}</div>
                      <div style={{ fontSize: "11px", color: "#64748B" }}>{(file.size / 1024 / 1024).toFixed(1)} MB</div>
                    </div>
                    <button onClick={() => setUploadedFiles(prev => prev.filter((_, j) => j !== i))}>
                      <X size={14} style={{ color: "#94A3B8" }} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Step 3: Project Info */}
        {step === 3 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>Project Information</h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>Tell us about your project so MediaForge can craft the right story.</p>
            <div className="flex flex-col gap-4">
              <div>
                <label style={{ fontSize: "13px", fontWeight: 500, color: "#334155", marginBottom: "6px", display: "block" }}>Project Name *</label>
                <input value={projectName} onChange={e => setProjectName(e.target.value)} placeholder="Hope Foundation Annual Impact Report" style={inputStyle} />
              </div>
              <div>
                <label style={{ fontSize: "13px", fontWeight: 500, color: "#334155", marginBottom: "6px", display: "block" }}>Description</label>
                <textarea value={description} onChange={e => setDescription(e.target.value)} placeholder="A documentary showcasing our work with 1,200 refugees across 3 counties..." rows={3} style={inputStyle} />
              </div>
              <div>
                <label style={{ fontSize: "13px", fontWeight: 500, color: "#334155", marginBottom: "6px", display: "block" }}>Project Goal / Prompt for AI</label>
                <textarea value={goal} onChange={e => setGoal(e.target.value)} placeholder="Generate a 3-minute impact documentary that highlights community transformation..." rows={3} style={inputStyle} />
              </div>
              <div>
                <label style={{ fontSize: "13px", fontWeight: 500, color: "#334155", marginBottom: "6px", display: "block" }}>Target Audience</label>
                <input value={audience} onChange={e => setAudience(e.target.value)} placeholder="Donors, community stakeholders, general public..." style={inputStyle} />
              </div>
            </div>
          </div>
        )}

        {/* Step 4: Style */}
        {step === 4 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>Content Style</h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>Choose the narrative tone for your content.</p>
            <div className="grid grid-cols-2 gap-3">
              {styles.map((style) => {
                const isSelected = selectedStyle === style.id;
                return (
                  <button
                    key={style.id}
                    onClick={() => setSelectedStyle(style.id)}
                    className="p-4 rounded-2xl text-left transition-all"
                    style={{
                      background: isSelected ? "#F0FDF4" : "white",
                      border: isSelected ? `2px solid #15803D` : "1.5px solid #E2E8F0",
                    }}
                  >
                    <div style={{ fontWeight: 600, fontSize: "13px", color: isSelected ? "#15803D" : "#0F172A" }}>{style.label}</div>
                    {isSelected && <Check size={14} style={{ color: "#15803D", marginTop: "6px" }} />}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Step 5: Voice */}
        {step === 5 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>Voice Selection</h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>Choose the narrator voice for your production.</p>
            {voicesLoading ? (
              <div className="flex items-center justify-center py-12 gap-3">
                <Loader2 size={20} className="animate-spin" style={{ color: "#15803D" }} />
                <span style={{ fontSize: "13px", color: "#64748B" }}>Loading voices…</span>
              </div>
            ) : voiceList.length > 0 ? (
              <div className="flex flex-col gap-3">
                {voiceList.map((voice: any) => {
                  const isSelected = selectedVoice === voice.id;
                  const displayName = voice.name || voice.voice_name || "Voice";
                  const initials = displayName.split(" ").map((w: string) => w[0]).join("").slice(0, 2).toUpperCase();
                  return (
                    <button
                      key={voice.id}
                      onClick={() => setSelectedVoice(voice.id)}
                      className="flex items-center gap-4 p-4 rounded-2xl text-left transition-all"
                      style={{
                        background: isSelected ? "#F0FDF4" : "white",
                        border: isSelected ? `2px solid #15803D` : "1.5px solid #E2E8F0",
                      }}
                    >
                      <div className="w-12 h-12 rounded-full flex items-center justify-center text-white shrink-0"
                        style={{ background: isSelected ? "#15803D" : "#334155", fontSize: "14px", fontWeight: 700 }}>
                        {initials}
                      </div>
                      <div className="flex-1">
                        <div style={{ fontWeight: 600, fontSize: "14px", color: "#0F172A" }}>{displayName}</div>
                        <div style={{ fontSize: "12px", color: "#64748B", marginTop: "2px" }}>
                          {[voice.gender, voice.language].filter(Boolean).join(" · ")}
                        </div>
                        {voice.engine && (
                          <div style={{ fontSize: "11px", color: "#10B981", marginTop: "2px" }}>{voice.engine}</div>
                        )}
                      </div>
                      {isSelected && <Check size={18} style={{ color: "#15803D" }} />}
                    </button>
                  );
                })}
              </div>
            ) : (
              // Fallback to static voices if API returns nothing
              <div className="flex flex-col gap-3">
                {voiceTones.map((voice) => {
                  const isSelected = selectedVoice === voice.id;
                  const initials = voice.name.split(" ").map(w => w[0]).join("").slice(0, 2).toUpperCase();
                  return (
                    <button
                      key={voice.id}
                      onClick={() => setSelectedVoice(voice.id)}
                      className="flex items-center gap-4 p-4 rounded-2xl text-left transition-all"
                      style={{
                        background: isSelected ? "#F0FDF4" : "white",
                        border: isSelected ? `2px solid #15803D` : "1.5px solid #E2E8F0",
                      }}
                    >
                      <div className="w-12 h-12 rounded-full flex items-center justify-center text-white shrink-0"
                        style={{ background: isSelected ? "#15803D" : "#334155", fontSize: "14px", fontWeight: 700 }}>
                        {initials}
                      </div>
                      <div className="flex-1">
                        <div style={{ fontWeight: 600, fontSize: "14px", color: "#0F172A" }}>{voice.name}</div>
                        <div style={{ fontSize: "12px", color: "#64748B", marginTop: "2px" }}>{voice.gender} · {voice.lang}</div>
                        <div style={{ fontSize: "11px", color: "#10B981", marginTop: "2px" }}>{voice.tone}</div>
                      </div>
                      {isSelected && <Check size={18} style={{ color: "#15803D" }} />}
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* Step 6: Outputs */}
        {step === 6 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>Select Outputs</h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>Choose which formats you want MediaForge to generate for this project.</p>
            <div className="grid grid-cols-3 gap-3">
              {outputOptions.map((output) => {
                const isSelected = selectedOutputs.includes(output.id);
                return (
                  <button
                    key={output.id}
                    onClick={() => toggleOutput(output.id)}
                    className="flex flex-col items-center p-4 rounded-2xl transition-all"
                    style={{
                      background: isSelected ? "#F0FDF4" : "white",
                      border: isSelected ? `2px solid #15803D` : "1.5px solid #E2E8F0",
                    }}
                  >
                    <div style={{ fontSize: "24px", marginBottom: "6px" }}>{output.emoji}</div>
                    <div style={{ fontSize: "11px", fontWeight: 600, color: isSelected ? "#15803D" : "#334155" }}>{output.label}</div>
                    {isSelected && <Check size={12} style={{ color: "#15803D", marginTop: "4px" }} />}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Step 7: Review */}
        {step === 7 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>Review your project</h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>Everything looks good? Hit Generate to start production.</p>

            <div className="flex flex-col gap-3">
              {[
                { label: "Content Type", value: contentTypes.find(t => t.id === selectedType)?.label || "—" },
                { label: "Project Name", value: projectName || "Untitled Project" },
                { label: "Files Selected", value: `${uploadedFiles.length} file${uploadedFiles.length !== 1 ? "s" : ""}` },
                { label: "Style", value: styles.find(s => s.id === selectedStyle)?.label || "—" },
                { label: "Voice", value: voiceTones.find(v => v.id === selectedVoice)?.name || "—" },
                { label: "Outputs", value: selectedOutputs.length > 0 ? selectedOutputs.join(", ") : "—" },
              ].map(item => (
                <div key={item.label} className="flex justify-between items-center p-4 rounded-xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                  <span style={{ fontSize: "13px", color: "#64748B" }}>{item.label}</span>
                  <span style={{ fontSize: "13px", fontWeight: 600, color: "#0F172A", maxWidth: "55%", textAlign: "right", wordBreak: "break-word" }}>{item.value}</span>
                </div>
              ))}
            </div>

            <div className="mt-4 p-4 rounded-2xl flex items-center gap-3" style={{ background: "#F0FDF4", border: "1.5px solid #BBF7D0" }}>
              <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ background: "#15803D" }}>
                <span style={{ fontSize: "14px" }}>⏱️</span>
              </div>
              <div>
                <div style={{ fontSize: "13px", fontWeight: 600, color: "#15803D" }}>Estimated generation time</div>
                <div style={{ fontSize: "12px", color: "#064E3B" }}>3–8 minutes depending on content length</div>
              </div>
            </div>

            {submitError && (
              <div className="mt-4 flex items-start gap-3 p-4 rounded-2xl bg-red-50 border border-red-200">
                <AlertCircle size={18} className="text-red-600 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold text-sm text-red-800">Failed to create project</div>
                  <div className="text-xs text-red-700 mt-0.5">{submitError}</div>
                  <div className="text-xs text-red-600 mt-1">Make sure the backend server is running at localhost:5000</div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Bottom CTA */}
      <div className="p-4 bg-white border-t border-border">
        <button
          onClick={() => {
            if (step < totalSteps) {
              setStep(s => s + 1);
            } else {
              handleGenerate();
            }
          }}
          disabled={!canContinue() || submitting}
          className="w-full py-4 rounded-2xl text-white transition-all flex items-center justify-center gap-2 shadow-md"
          style={{
            background: (canContinue() && !submitting) ? "#15803D" : "#CBD5E1",
            fontWeight: 600, fontSize: "15px",
            cursor: (canContinue() && !submitting) ? "pointer" : "not-allowed"
          }}
        >
          {submitting ? (
            <><Loader2 size={16} className="animate-spin" /> Creating Project…</>
          ) : step === totalSteps ? (
            "🚀 Generate Content"
          ) : (
            <>Continue <ChevronRight size={16} /></>
          )}
        </button>
      </div>
    </div>
  );
}

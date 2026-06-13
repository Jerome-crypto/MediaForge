import { useState, useRef } from "react";
import { NavigateFn } from "../App";
import {
  Mic, Film, Share2, Star, Video, FileText, BookOpen, Newspaper,
  Upload, X, ChevronRight, ChevronLeft, Check, Play
} from "lucide-react";

interface Props { navigate: NavigateFn; }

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

const voices = [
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

export function CreateProjectWizard({ navigate }: Props) {
  const [step, setStep] = useState(1);
  const [selectedType, setSelectedType] = useState("");
  const [uploadedFiles, setUploadedFiles] = useState<string[]>([]);
  const [projectName, setProjectName] = useState("");
  const [description, setDescription] = useState("");
  const [goal, setGoal] = useState("");
  const [audience, setAudience] = useState("");
  const [selectedStyle, setSelectedStyle] = useState("");
  const [selectedVoice, setSelectedVoice] = useState("");
  const [selectedOutputs, setSelectedOutputs] = useState<string[]>(["podcast", "social"]);
  const [isDragging, setIsDragging] = useState(false);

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
    if (step === 2) return uploadedFiles.length > 0;
    if (step === 3) return projectName !== "";
    if (step === 4) return selectedStyle !== "";
    if (step === 5) return selectedVoice !== "";
    if (step === 6) return selectedOutputs.length > 0;
    return true;
  };

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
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

        {/* Step 2: Upload */}
        {step === 2 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>Upload your content</h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>Add videos, photos, audio recordings, documents, or reports.</p>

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
                const files = Array.from(e.dataTransfer.files).map(f => f.name);
                setUploadedFiles(prev => [...prev, ...files]);
              }}
              onClick={() => {
                const fakeFiles = ["interview-footage.mp4", "field-photos.zip", "report-2024.pdf"];
                const randomFile = fakeFiles[Math.floor(Math.random() * fakeFiles.length)];
                setUploadedFiles(prev => [...prev, randomFile]);
              }}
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
                <div style={{ fontSize: "13px", fontWeight: 600, color: "#0F172A", marginBottom: "4px" }}>Uploaded Files ({uploadedFiles.length})</div>
                {uploadedFiles.map((file, i) => (
                  <div key={i} className="flex items-center gap-3 p-3 rounded-xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                    <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: "#F0FDF4" }}>
                      <FileText size={14} style={{ color: "#15803D" }} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }} className="truncate">{file}</div>
                      <div className="flex items-center gap-2 mt-0.5">
                        <div className="flex-1 h-1 rounded-full" style={{ background: "#E2E8F0" }}>
                          <div className="h-1 rounded-full" style={{ width: "100%", background: "#15803D" }} />
                        </div>
                        <span style={{ fontSize: "10px", color: "#15803D", fontWeight: 600 }}>Ready</span>
                      </div>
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
                <label style={{ fontSize: "13px", fontWeight: 500, color: "#334155", marginBottom: "6px", display: "block" }}>Goal</label>
                <input value={goal} onChange={e => setGoal(e.target.value)} placeholder="Raise $50,000 for education programs" style={inputStyle} />
              </div>
              <div>
                <label style={{ fontSize: "13px", fontWeight: 500, color: "#334155", marginBottom: "6px", display: "block" }}>Target Audience</label>
                <input value={audience} onChange={e => setAudience(e.target.value)} placeholder="Donors, partner organizations, and social media followers" style={inputStyle} />
              </div>
            </div>
          </div>
        )}

        {/* Step 4: Style */}
        {step === 4 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>Choose a style</h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>How should your content feel?</p>
            <div className="grid grid-cols-2 gap-3">
              {styles.map(s => (
                <button
                  key={s.id}
                  onClick={() => setSelectedStyle(s.id)}
                  className="p-4 rounded-2xl text-left transition-all flex items-center justify-between"
                  style={{
                    background: selectedStyle === s.id ? "#F0FDF4" : "white",
                    border: selectedStyle === s.id ? "2px solid #15803D" : "1.5px solid #E2E8F0",
                  }}
                >
                  <span style={{ fontWeight: 500, fontSize: "13px", color: selectedStyle === s.id ? "#15803D" : "#0F172A" }}>{s.label}</span>
                  {selectedStyle === s.id && <Check size={14} style={{ color: "#15803D" }} />}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Step 5: Voice */}
        {step === 5 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>Select a voice</h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>Choose the narrator voice for your content.</p>
            <div className="flex flex-col gap-3">
              {voices.map(voice => {
                const isSelected = selectedVoice === voice.id;
                return (
                  <button
                    key={voice.id}
                    onClick={() => setSelectedVoice(voice.id)}
                    className="flex items-center gap-4 p-4 rounded-2xl text-left transition-all"
                    style={{
                      background: isSelected ? "#F0FDF4" : "white",
                      border: isSelected ? "2px solid #15803D" : "1.5px solid #E2E8F0",
                    }}
                  >
                    <div className="w-10 h-10 rounded-full flex items-center justify-center text-white shrink-0" style={{ background: isSelected ? "#15803D" : "#334155", fontSize: "13px", fontWeight: 600 }}>
                      {voice.gender === "Male" ? "♂" : "♀"}
                    </div>
                    <div className="flex-1">
                      <div style={{ fontWeight: 600, fontSize: "13px", color: isSelected ? "#15803D" : "#0F172A" }}>{voice.name}</div>
                      <div style={{ fontSize: "11px", color: "#64748B", marginTop: "2px" }}>
                        {voice.gender} · {voice.lang} · {voice.tone}
                      </div>
                    </div>
                    <button
                      className="w-8 h-8 rounded-full flex items-center justify-center"
                      style={{ background: isSelected ? "#15803D" : "#F1F5F9" }}
                      onClick={e => { e.stopPropagation(); }}
                    >
                      <Play size={12} style={{ color: isSelected ? "white" : "#64748B" }} />
                    </button>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Step 6: Outputs */}
        {step === 6 && (
          <div>
            <h2 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "6px" }}>What do you want to generate?</h2>
            <p style={{ color: "#64748B", fontSize: "14px", marginBottom: "20px" }}>Select all outputs MediaForge should create.</p>
            <div className="grid grid-cols-3 gap-3">
              {outputOptions.map(opt => {
                const isSelected = selectedOutputs.includes(opt.id);
                return (
                  <button
                    key={opt.id}
                    onClick={() => toggleOutput(opt.id)}
                    className="flex flex-col items-center justify-center p-4 rounded-2xl gap-2 transition-all"
                    style={{
                      background: isSelected ? "#F0FDF4" : "white",
                      border: isSelected ? "2px solid #15803D" : "1.5px solid #E2E8F0",
                    }}
                  >
                    <span style={{ fontSize: "22px" }}>{opt.emoji}</span>
                    <span style={{ fontSize: "11px", fontWeight: 500, color: isSelected ? "#15803D" : "#334155", textAlign: "center", lineHeight: 1.3 }}>
                      {opt.label}
                    </span>
                  </button>
                );
              })}
            </div>
            <p style={{ fontSize: "12px", color: "#64748B", marginTop: "12px" }}>
              {selectedOutputs.length} output{selectedOutputs.length !== 1 ? "s" : ""} selected
            </p>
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
                { label: "Files Uploaded", value: `${uploadedFiles.length} file${uploadedFiles.length !== 1 ? "s" : ""}` },
                { label: "Style", value: styles.find(s => s.id === selectedStyle)?.label || "—" },
                { label: "Voice", value: voices.find(v => v.id === selectedVoice)?.name || "—" },
                { label: "Outputs", value: `${selectedOutputs.length} selected` },
              ].map(item => (
                <div key={item.label} className="flex justify-between items-center p-4 rounded-xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                  <span style={{ fontSize: "13px", color: "#64748B" }}>{item.label}</span>
                  <span style={{ fontSize: "13px", fontWeight: 600, color: "#0F172A" }}>{item.value}</span>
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
              navigate("generating", { projectName: projectName || "My Project", outputs: selectedOutputs });
            }
          }}
          disabled={!canContinue()}
          className="w-full py-4 rounded-2xl text-white transition-all flex items-center justify-center gap-2 shadow-md"
          style={{
            background: canContinue() ? "#15803D" : "#CBD5E1",
            fontWeight: 600, fontSize: "15px",
            cursor: canContinue() ? "pointer" : "not-allowed"
          }}
        >
          {step === totalSteps ? "🚀 Generate Content" : "Continue"}
          {step < totalSteps && <ChevronRight size={16} />}
        </button>
      </div>
    </div>
  );
}

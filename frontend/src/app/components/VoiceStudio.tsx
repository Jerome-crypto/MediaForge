import { useState } from "react";
import { NavigateFn } from "../App";
import { Play, Pause, Plus, Upload, Mic, Globe, Clock } from "lucide-react";

interface Props { navigate: NavigateFn; }

const voices = [
  { id: "narrator", name: "Professional Narrator", gender: "Male", lang: "English", tone: "Authoritative", usages: 8, avatar: "JN" },
  { id: "storyteller", name: "Warm Storyteller", gender: "Female", lang: "English", tone: "Warm & Engaging", usages: 12, avatar: "WS" },
  { id: "leader", name: "Community Leader", gender: "Male", lang: "Swahili / English", tone: "Trustworthy", usages: 5, avatar: "CL" },
  { id: "educator", name: "Educator", gender: "Female", lang: "English", tone: "Clear & Calm", usages: 3, avatar: "ED" },
  { id: "reporter", name: "News Reporter", gender: "Male", lang: "English", tone: "Crisp & Direct", usages: 6, avatar: "NR" },
  { id: "motivational", name: "Motivational Speaker", gender: "Female", lang: "English", tone: "Energetic", usages: 2, avatar: "MS" },
];

const languages = ["English", "Swahili", "French", "Arabic", "Amharic", "Hausa"];

const history = [
  { project: "Hope Foundation Annual Report 2024", voice: "Professional Narrator", date: "Jun 12, 2025" },
  { project: "Community Voices Podcast Ep. 14", voice: "Warm Storyteller", date: "Jun 10, 2025" },
  { project: "Refugee Youth Stories", voice: "Community Leader", date: "Jun 9, 2025" },
];

export function VoiceStudio({ navigate }: Props) {
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"library" | "history">("library");

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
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
            {/* Upload + Create */}
            <div className="grid grid-cols-2 gap-3 mb-5">
              <button className="flex flex-col items-center justify-center p-4 rounded-2xl gap-2 transition-all" style={{ background: "white", border: "2px dashed #CBD5E1" }}>
                <Upload size={20} style={{ color: "#15803D" }} />
                <span style={{ fontSize: "12px", fontWeight: 500, color: "#334155" }}>Upload Voice Sample</span>
              </button>
              <button className="flex flex-col items-center justify-center p-4 rounded-2xl gap-2 transition-all" style={{ background: "white", border: "2px dashed #CBD5E1" }}>
                <Mic size={20} style={{ color: "#D97706" }} />
                <span style={{ fontSize: "12px", fontWeight: 500, color: "#334155" }}>Record Voice</span>
              </button>
            </div>

            {/* Language Filter */}
            <div className="flex gap-2 overflow-x-auto mb-5 pb-1" style={{ scrollbarWidth: "none" }}>
              {languages.map(lang => (
                <button
                  key={lang}
                  className="px-3 py-1.5 rounded-full whitespace-nowrap shrink-0 flex items-center gap-1.5"
                  style={{ background: lang === "English" ? "#15803D" : "#F1F5F9", color: lang === "English" ? "white" : "#64748B", fontSize: "12px", fontWeight: 500 }}
                >
                  <Globe size={11} />
                  {lang}
                </button>
              ))}
            </div>

            {/* Voice Cards */}
            <div style={{ fontSize: "12px", fontWeight: 600, color: "#64748B", marginBottom: "10px" }}>
              {voices.length} VOICES AVAILABLE
            </div>
            <div className="flex flex-col gap-3">
              {voices.map(v => (
                <div key={v.id} className="flex items-center gap-4 p-4 rounded-2xl" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
                  <div className="w-12 h-12 rounded-full flex items-center justify-center text-white shrink-0" style={{ background: v.gender === "Male" ? "#334155" : "#15803D", fontSize: "12px", fontWeight: 700 }}>
                    {v.avatar}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div style={{ fontWeight: 600, fontSize: "14px", color: "#0F172A" }}>{v.name}</div>
                    <div style={{ fontSize: "11px", color: "#64748B", marginTop: "2px" }}>
                      {v.gender} · {v.lang}
                    </div>
                    <div style={{ fontSize: "11px", color: "#10B981", fontWeight: 500, marginTop: "2px" }}>
                      {v.tone}
                    </div>
                    <div style={{ fontSize: "10px", color: "#94A3B8", marginTop: "3px" }}>
                      Used in {v.usages} project{v.usages !== 1 ? "s" : ""}
                    </div>
                  </div>
                  <button
                    onClick={() => setPlayingId(playingId === v.id ? null : v.id)}
                    className="w-10 h-10 rounded-full flex items-center justify-center shrink-0 transition-all"
                    style={{ background: playingId === v.id ? "#15803D" : "#F0FDF4" }}
                  >
                    {playingId === v.id
                      ? <Pause size={16} color="white" />
                      : <Play size={16} style={{ color: "#15803D" }} />
                    }
                  </button>
                </div>
              ))}
            </div>

            <button
              className="w-full mt-4 py-3 rounded-2xl flex items-center justify-center gap-2"
              style={{ background: "white", border: "1.5px dashed #CBD5E1", color: "#64748B", fontSize: "13px", fontWeight: 500 }}
            >
              <Plus size={15} /> Create Custom Voice Profile
            </button>
          </>
        )}

        {activeTab === "history" && (
          <div className="flex flex-col gap-3">
            <p style={{ fontSize: "13px", color: "#64748B", marginBottom: "4px" }}>Voices used across your recent projects.</p>
            {history.map((h, i) => (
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

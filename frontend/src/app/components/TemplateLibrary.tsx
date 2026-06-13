import { useState } from "react";
import { NavigateFn } from "../App";
import { ChevronRight } from "lucide-react";

interface Props { navigate: NavigateFn; }

const categories = ["All", "NGO", "Church", "School", "Business", "Podcast", "Community", "Documentary"];

const templates = [
  { id: 1, title: "NGO Impact Story", category: "NGO", desc: "Showcase your organisation's real-world impact with compelling narration and data.", emoji: "🌍", uses: 284, time: "~5 min" },
  { id: 2, title: "Fundraising Campaign", category: "NGO", desc: "Urgency-driven appeal video with a clear call-to-action for donors.", emoji: "💚", uses: 197, time: "~6 min" },
  { id: 3, title: "Church Announcement", category: "Church", desc: "Warm, inviting announcement for services, events, or community outreach.", emoji: "✝️", uses: 143, time: "~3 min" },
  { id: 4, title: "School Event Highlight", category: "School", desc: "Celebratory recap of graduations, sports days, or school performances.", emoji: "🏫", uses: 89, time: "~4 min" },
  { id: 5, title: "Business Promotion", category: "Business", desc: "Professional product or service showcase for social media and pitches.", emoji: "📈", uses: 321, time: "~4 min" },
  { id: 6, title: "Podcast Episode", category: "Podcast", desc: "Full episode production from raw recording to polished audio with intro/outro.", emoji: "🎙️", uses: 412, time: "~8 min" },
  { id: 7, title: "Community Report", category: "Community", desc: "Document and share community achievements, challenges, and progress.", emoji: "📊", uses: 76, time: "~6 min" },
  { id: 8, title: "Mini Documentary", category: "Documentary", desc: "Intimate, story-driven documentary perfect for advocacy and awareness.", emoji: "🎬", uses: 158, time: "~10 min" },
  { id: 9, title: "Refugee-Led Story", category: "NGO", desc: "Dignified, first-person storytelling format for refugee and displaced communities.", emoji: "🤝", uses: 63, time: "~7 min" },
  { id: 10, title: "Educational Explainer", category: "School", desc: "Clear, engaging explainer video on any topic for students and learners.", emoji: "📚", uses: 201, time: "~5 min" },
];

export function TemplateLibrary({ navigate }: Props) {
  const [activeCategory, setActiveCategory] = useState("All");
  const [search, setSearch] = useState("");

  const filtered = templates.filter(t => {
    const matchCat = activeCategory === "All" || t.category === activeCategory;
    const matchSearch = t.title.toLowerCase().includes(search.toLowerCase()) || t.desc.toLowerCase().includes(search.toLowerCase());
    return matchCat && matchSearch;
  });

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Header */}
      <div className="bg-white border-b border-border px-4 pt-5 pb-4 sticky top-0 z-10">
        <h1 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "4px" }}>Templates</h1>
        <p style={{ fontSize: "13px", color: "#64748B", marginBottom: "12px" }}>Start faster with a pre-built production template</p>
        <input
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Search templates…"
          className="w-full px-4 py-3 rounded-xl mb-3"
          style={{ background: "#F1F5F9", border: "none", outline: "none", fontSize: "13px", color: "#0F172A", fontFamily: "inherit" }}
        />
        <div className="flex gap-2 overflow-x-auto pb-1" style={{ scrollbarWidth: "none" }}>
          {categories.map(c => (
            <button
              key={c}
              onClick={() => setActiveCategory(c)}
              className="px-3 py-1.5 rounded-full whitespace-nowrap shrink-0"
              style={{
                background: activeCategory === c ? "#15803D" : "#F1F5F9",
                color: activeCategory === c ? "white" : "#64748B",
                fontSize: "12px", fontWeight: 500
              }}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-5">
        <div style={{ fontSize: "12px", color: "#94A3B8", marginBottom: "12px" }}>
          {filtered.length} template{filtered.length !== 1 ? "s" : ""}
        </div>

        <div className="flex flex-col gap-3">
          {filtered.map(t => (
            <button
              key={t.id}
              onClick={() => navigate("create")}
              className="flex items-start gap-4 p-4 rounded-2xl text-left w-full transition-all hover:shadow-sm active:scale-99"
              style={{ background: "white", border: "1.5px solid #E2E8F0" }}
            >
              <div className="w-12 h-12 rounded-2xl flex items-center justify-center text-2xl shrink-0" style={{ background: "#F8FAFC" }}>
                {t.emoji}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-2">
                  <div style={{ fontWeight: 600, fontSize: "14px", color: "#0F172A" }}>{t.title}</div>
                  <ChevronRight size={15} style={{ color: "#CBD5E1", shrink: 0 }} className="shrink-0 mt-0.5" />
                </div>
                <p style={{ fontSize: "12px", color: "#64748B", marginTop: "4px", lineHeight: 1.5 }}>{t.desc}</p>
                <div className="flex items-center gap-3 mt-3">
                  <span className="px-2 py-0.5 rounded-full" style={{ background: "#F0FDF4", color: "#15803D", fontSize: "10px", fontWeight: 600 }}>
                    {t.category}
                  </span>
                  <span style={{ fontSize: "10px", color: "#94A3B8" }}>⏱ {t.time}</span>
                  <span style={{ fontSize: "10px", color: "#94A3B8" }}>📦 {t.uses} uses</span>
                </div>
              </div>
            </button>
          ))}
        </div>

        {filtered.length === 0 && (
          <div className="flex flex-col items-center justify-center py-16">
            <div style={{ fontSize: "40px", marginBottom: "12px" }}>📂</div>
            <div style={{ fontSize: "15px", fontWeight: 600, color: "#334155" }}>No templates found</div>
            <div style={{ fontSize: "13px", color: "#94A3B8", marginTop: "6px" }}>Try a different category or search term</div>
          </div>
        )}
      </div>
    </div>
  );
}

import { useEffect, useState } from "react";
import { NavigateFn } from "../App";
import { ChevronRight, Loader2, Search, AlertCircle } from "lucide-react";
import { api } from "../../lib/api";
import type { Template } from "../../lib/types";

interface Props { navigate: NavigateFn; }

const CATEGORIES = ["All", "NGO", "Church", "School", "Business", "Podcast", "Community", "Documentary"];

const FALLBACK_TEMPLATES: Template[] = [
  { id: "ngo-impact-story", title: "NGO Impact Story", category: "NGO", description: "Showcase your organisation's real-world impact with compelling narration and data.", emoji: "🌍", uses: 284, estimated_time: "~5 min", suggested_content_type: "documentary", suggested_style: "community", default_prompt: "Create an inspiring NGO impact story highlighting community transformation, beneficiary voices, and measurable outcome metrics.", default_aspect_ratio: "16:9", default_voice_tone: "Warm & Engaging" },
  { id: "fundraising-campaign", title: "Fundraising Campaign", category: "NGO", description: "Urgency-driven appeal video with a clear call-to-action for donors.", emoji: "💚", uses: 197, estimated_time: "~6 min", suggested_content_type: "story", suggested_style: "inspirational", default_prompt: "Craft a persuasive fundraising campaign video detailing urgent community needs.", default_aspect_ratio: "16:9", default_voice_tone: "Authoritative" },
  { id: "church-announcement", title: "Church Announcement", category: "Church", description: "Warm, inviting announcement for services, events, or community outreach.", emoji: "✝️", uses: 143, estimated_time: "~3 min", suggested_content_type: "social", suggested_style: "inspirational", default_prompt: "Produce a warm church service announcement inviting local members.", default_aspect_ratio: "9:16", default_voice_tone: "Warm & Engaging" },
  { id: "school-event-highlight", title: "School Event Highlight", category: "School", description: "Celebratory recap of graduations, sports days, or school performances.", emoji: "🏫", uses: 89, estimated_time: "~4 min", suggested_content_type: "highlights", suggested_style: "educational", default_prompt: "Summarize key highlights from school graduation day.", default_aspect_ratio: "16:9", default_voice_tone: "Clear & Calm" },
  { id: "business-promotion", title: "Business Promotion", category: "Business", description: "Professional product or service showcase for social media and pitches.", emoji: "📈", uses: 321, estimated_time: "~4 min", suggested_content_type: "marketing", suggested_style: "professional", default_prompt: "High-impact promotional script highlighting key value propositions.", default_aspect_ratio: "16:9", default_voice_tone: "Authoritative" },
  { id: "podcast-episode", title: "Podcast Episode", category: "Podcast", description: "Full episode production from raw recording to polished audio with intro/outro.", emoji: "🎙️", uses: 412, estimated_time: "~8 min", suggested_content_type: "podcast", suggested_style: "documentary", default_prompt: "Structure a multi-speaker podcast script with engaging intro.", default_aspect_ratio: "16:9", default_voice_tone: "Warm & Engaging" },
  { id: "community-report", title: "Community Report", category: "Community", description: "Document and share community achievements, challenges, and progress.", emoji: "📊", uses: 76, estimated_time: "~6 min", suggested_content_type: "news", suggested_style: "community", default_prompt: "Draft a comprehensive community progress report.", default_aspect_ratio: "16:9", default_voice_tone: "Trustworthy" },
  { id: "mini-documentary", title: "Mini Documentary", category: "Documentary", description: "Intimate, story-driven documentary perfect for advocacy and awareness.", emoji: "🎬", uses: 158, estimated_time: "~10 min", suggested_content_type: "documentary", suggested_style: "documentary", default_prompt: "Produce a narrative mini-documentary exploring local history and interviews.", default_aspect_ratio: "16:9", default_voice_tone: "Authoritative" },
  { id: "refugee-led-story", title: "Refugee-Led Story", category: "NGO", description: "Dignified, first-person storytelling format for refugee and displaced communities.", emoji: "🤝", uses: 63, estimated_time: "~7 min", suggested_content_type: "story", suggested_style: "community", default_prompt: "Create an empowering first-person narrative focusing on resilience.", default_aspect_ratio: "16:9", default_voice_tone: "Trustworthy" },
  { id: "educational-explainer", title: "Educational Explainer", category: "School", description: "Clear, engaging explainer video on any topic for students and learners.", emoji: "📚", uses: 201, estimated_time: "~5 min", suggested_content_type: "education", suggested_style: "educational", default_prompt: "Structure a step-by-step educational explainer breaking down core concepts.", default_aspect_ratio: "16:9", default_voice_tone: "Clear & Calm" },
];

export function TemplateLibrary({ navigate }: Props) {
  const [templates, setTemplates] = useState<Template[]>(FALLBACK_TEMPLATES);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeCategory, setActiveCategory] = useState("All");
  const [search, setSearch] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const data = await api.listTemplates();
        if (data && data.length > 0) setTemplates(data);
      } catch {
        // fallback to static templates already set
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const filtered = templates.filter(t => {
    const matchCat = activeCategory === "All" || t.category === activeCategory;
    const matchSearch = !search || t.title.toLowerCase().includes(search.toLowerCase()) || t.description.toLowerCase().includes(search.toLowerCase());
    return matchCat && matchSearch;
  });

  const handleUseTemplate = (t: Template) => {
    navigate("create", { template: t });
  };

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Header */}
      <div className="bg-white border-b border-border px-4 pt-5 pb-4 sticky top-0 z-10">
        <h1 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "4px" }}>Templates</h1>
        <p style={{ fontSize: "13px", color: "#64748B", marginBottom: "12px" }}>Start faster with a pre-built production template</p>

        <div className="relative mb-3">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search templates…"
            className="w-full pl-9 pr-4 py-3 rounded-xl"
            style={{ background: "#F1F5F9", border: "none", outline: "none", fontSize: "13px", color: "#0F172A", fontFamily: "inherit" }}
          />
        </div>

        <div className="flex gap-2 overflow-x-auto pb-1" style={{ scrollbarWidth: "none" }}>
          {CATEGORIES.map(c => (
            <button
              key={c}
              onClick={() => setActiveCategory(c)}
              className="px-3 py-1.5 rounded-full whitespace-nowrap shrink-0 transition-all"
              style={{
                background: activeCategory === c ? "#15803D" : "#F1F5F9",
                color: activeCategory === c ? "white" : "#64748B",
                fontSize: "12px", fontWeight: 500,
              }}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-5">
        {loading ? (
          <div className="flex flex-col items-center justify-center py-20 gap-3">
            <Loader2 size={24} className="animate-spin" style={{ color: "#15803D" }} />
            <span style={{ fontSize: "13px", color: "#64748B" }}>Loading templates…</span>
          </div>
        ) : (
          <>
            <div style={{ fontSize: "12px", color: "#94A3B8", marginBottom: "12px" }}>
              {filtered.length} template{filtered.length !== 1 ? "s" : ""}
            </div>

            <div className="flex flex-col gap-3">
              {filtered.map(t => (
                <button
                  key={t.id}
                  onClick={() => handleUseTemplate(t)}
                  className="flex items-start gap-4 p-4 rounded-2xl text-left w-full transition-all hover:shadow-md active:scale-99"
                  style={{ background: "white", border: "1.5px solid #E2E8F0" }}
                >
                  <div className="w-12 h-12 rounded-2xl flex items-center justify-center text-2xl shrink-0" style={{ background: "#F8FAFC" }}>
                    {t.emoji}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <div style={{ fontWeight: 600, fontSize: "14px", color: "#0F172A" }}>{t.title}</div>
                      <ChevronRight size={15} style={{ color: "#CBD5E1" }} className="shrink-0 mt-0.5" />
                    </div>
                    <p style={{ fontSize: "12px", color: "#64748B", marginTop: "4px", lineHeight: 1.5 }}>{t.description}</p>
                    <div className="flex items-center gap-3 mt-3">
                      <span className="px-2 py-0.5 rounded-full" style={{ background: "#F0FDF4", color: "#15803D", fontSize: "10px", fontWeight: 600 }}>
                        {t.category}
                      </span>
                      <span style={{ fontSize: "10px", color: "#94A3B8" }}>⏱ {t.estimated_time}</span>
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
          </>
        )}
      </div>
    </div>
  );
}

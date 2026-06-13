import { useState } from "react";
import { NavigateFn } from "../App";
import { Search, LayoutGrid, List, Filter, Plus } from "lucide-react";

interface Props { navigate: NavigateFn; }

const allProjects = [
  { id: 1, name: "Hope Foundation Annual Report 2024", type: "Documentary", status: "completed", date: "Jun 12, 2025", emoji: "🎬", outputs: 6 },
  { id: 2, name: "Community Voices Podcast — Ep. 14", type: "Podcast", status: "completed", date: "Jun 10, 2025", emoji: "🎙️", outputs: 3 },
  { id: 3, name: "Refugee Youth Stories", type: "Story Video", status: "in_progress", date: "Jun 9, 2025", emoji: "📽️", outputs: 4 },
  { id: 4, name: "World Refugee Day Highlights", type: "Event Highlights", status: "draft", date: "Jun 7, 2025", emoji: "✨", outputs: 0 },
  { id: 5, name: "Education for All Campaign", type: "Marketing Video", status: "completed", date: "May 30, 2025", emoji: "🏫", outputs: 5 },
  { id: 6, name: "June Fundraising Appeal", type: "Social Content", status: "completed", date: "May 28, 2025", emoji: "📱", outputs: 7 },
  { id: 7, name: "Quarterly Community Report Q1", type: "Documentary", status: "completed", date: "Apr 15, 2025", emoji: "📊", outputs: 4 },
  { id: 8, name: "Church Easter Announcement", type: "Event Highlights", status: "completed", date: "Mar 30, 2025", emoji: "✝️", outputs: 3 },
];

const statusConfig: Record<string, { bg: string; text: string; label: string }> = {
  completed: { bg: "#F0FDF4", text: "#15803D", label: "Completed" },
  in_progress: { bg: "#FFFBEB", text: "#D97706", label: "In Progress" },
  draft: { bg: "#F8FAFC", text: "#64748B", label: "Draft" },
};

const sortOptions = ["Newest", "Oldest", "Completed", "In Progress", "Draft"];
const filterOptions = ["All", "Podcast", "Documentary", "Story Video", "Social Content", "Event Highlights", "Marketing Video"];

export function ProjectLibrary({ navigate }: Props) {
  const [search, setSearch] = useState("");
  const [viewMode, setViewMode] = useState<"grid" | "list">("list");
  const [activeSort, setActiveSort] = useState("Newest");
  const [activeFilter, setActiveFilter] = useState("All");
  const [showFilters, setShowFilters] = useState(false);

  const filtered = allProjects.filter(p => {
    const matchSearch = p.name.toLowerCase().includes(search.toLowerCase());
    const matchFilter = activeFilter === "All" || p.type === activeFilter;
    const matchSort = activeSort === "Newest" || activeSort === "Oldest"
      ? true
      : p.status === activeSort.toLowerCase().replace(" ", "_");
    return matchSearch && matchFilter && matchSort;
  }).sort((a, b) => activeSort === "Oldest" ? a.id - b.id : b.id - a.id);

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Header */}
      <div className="bg-white border-b border-border px-4 pt-5 pb-4 sticky top-0 z-10">
        <div className="flex items-center justify-between mb-4">
          <h1 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A" }}>Projects</h1>
          <button
            onClick={() => navigate("create")}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl"
            style={{ background: "#15803D", color: "white", fontSize: "13px", fontWeight: 600 }}
          >
            <Plus size={14} /> New
          </button>
        </div>

        {/* Search */}
        <div className="relative mb-3">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2" style={{ color: "#94A3B8" }} />
          <input
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search projects…"
            className="w-full pl-9 pr-4 py-3 rounded-xl"
            style={{ background: "#F1F5F9", border: "none", outline: "none", fontSize: "13px", color: "#0F172A", fontFamily: "inherit" }}
          />
        </div>

        {/* Controls row */}
        <div className="flex items-center justify-between gap-2">
          <button
            onClick={() => setShowFilters(f => !f)}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg"
            style={{ background: showFilters ? "#F0FDF4" : "#F1F5F9", color: showFilters ? "#15803D" : "#64748B", fontSize: "12px", fontWeight: 500 }}
          >
            <Filter size={13} /> Filters
          </button>
          <div className="flex gap-1 ml-auto">
            <button onClick={() => setViewMode("list")} className="p-2 rounded-lg" style={{ background: viewMode === "list" ? "#F0FDF4" : "#F1F5F9" }}>
              <List size={15} style={{ color: viewMode === "list" ? "#15803D" : "#94A3B8" }} />
            </button>
            <button onClick={() => setViewMode("grid")} className="p-2 rounded-lg" style={{ background: viewMode === "grid" ? "#F0FDF4" : "#F1F5F9" }}>
              <LayoutGrid size={15} style={{ color: viewMode === "grid" ? "#15803D" : "#94A3B8" }} />
            </button>
          </div>
        </div>

        {/* Filters panel */}
        {showFilters && (
          <div className="mt-3 flex flex-col gap-2">
            <div className="flex gap-1.5 overflow-x-auto pb-1" style={{ scrollbarWidth: "none" }}>
              {sortOptions.map(s => (
                <button
                  key={s}
                  onClick={() => setActiveSort(s)}
                  className="px-3 py-1.5 rounded-full whitespace-nowrap shrink-0"
                  style={{ background: activeSort === s ? "#15803D" : "#F1F5F9", color: activeSort === s ? "white" : "#64748B", fontSize: "12px", fontWeight: 500 }}
                >
                  {s}
                </button>
              ))}
            </div>
            <div className="flex gap-1.5 overflow-x-auto pb-1" style={{ scrollbarWidth: "none" }}>
              {filterOptions.map(f => (
                <button
                  key={f}
                  onClick={() => setActiveFilter(f)}
                  className="px-3 py-1.5 rounded-full whitespace-nowrap shrink-0"
                  style={{ background: activeFilter === f ? "#334155" : "#F1F5F9", color: activeFilter === f ? "white" : "#64748B", fontSize: "12px", fontWeight: 500 }}
                >
                  {f}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Project list */}
      <div className="flex-1 overflow-y-auto px-4 py-4">
        <div style={{ fontSize: "12px", color: "#94A3B8", marginBottom: "10px" }}>
          {filtered.length} project{filtered.length !== 1 ? "s" : ""}
        </div>

        {viewMode === "list" ? (
          <div className="flex flex-col gap-2.5">
            {filtered.map(p => {
              const s = statusConfig[p.status];
              return (
                <button
                  key={p.id}
                  onClick={() => navigate("workspace", { project: p })}
                  className="flex items-center gap-3 p-4 rounded-2xl text-left w-full transition-all hover:shadow-sm"
                  style={{ background: "white", border: "1.5px solid #E2E8F0" }}
                >
                  <div className="w-11 h-11 rounded-xl flex items-center justify-center text-2xl shrink-0" style={{ background: "#F8FAFC" }}>
                    {p.emoji}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }} className="truncate">{p.name}</div>
                    <div style={{ fontSize: "11px", color: "#64748B", marginTop: "3px" }}>{p.type} · {p.date}</div>
                    {p.outputs > 0 && (
                      <div style={{ fontSize: "10px", color: "#10B981", fontWeight: 500, marginTop: "2px" }}>
                        {p.outputs} outputs generated
                      </div>
                    )}
                  </div>
                  <span className="px-2 py-0.5 rounded-full shrink-0" style={{ background: s.bg, color: s.text, fontSize: "10px", fontWeight: 600 }}>
                    {s.label}
                  </span>
                </button>
              );
            })}
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-3">
            {filtered.map(p => {
              const s = statusConfig[p.status];
              return (
                <button
                  key={p.id}
                  onClick={() => navigate("workspace", { project: p })}
                  className="flex flex-col p-4 rounded-2xl text-left transition-all hover:shadow-sm"
                  style={{ background: "white", border: "1.5px solid #E2E8F0" }}
                >
                  <div className="w-10 h-10 rounded-xl flex items-center justify-center text-2xl mb-3" style={{ background: "#F8FAFC" }}>
                    {p.emoji}
                  </div>
                  <div style={{ fontWeight: 600, fontSize: "12px", color: "#0F172A", lineHeight: 1.4 }} className="line-clamp-2">{p.name}</div>
                  <div style={{ fontSize: "10px", color: "#64748B", marginTop: "4px" }}>{p.type}</div>
                  <span className="mt-3 self-start px-2 py-0.5 rounded-full" style={{ background: s.bg, color: s.text, fontSize: "9px", fontWeight: 600 }}>
                    {s.label}
                  </span>
                </button>
              );
            })}
          </div>
        )}

        {filtered.length === 0 && (
          <div className="flex flex-col items-center justify-center py-16">
            <div style={{ fontSize: "40px", marginBottom: "12px" }}>🔍</div>
            <div style={{ fontSize: "15px", fontWeight: 600, color: "#334155" }}>No projects found</div>
            <div style={{ fontSize: "13px", color: "#94A3B8", marginTop: "6px" }}>Try adjusting your search or filters</div>
          </div>
        )}
      </div>
    </div>
  );
}

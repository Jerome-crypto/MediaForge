import { useEffect, useState } from "react";
import { NavigateFn } from "../App";
import { Search, LayoutGrid, List, Filter, Plus, Loader2, Edit2, Archive, Trash2, X, Check, AlertCircle } from "lucide-react";
import { api, formatProjectDate, projectStatusLabel } from "../../lib/api";
import type { Project } from "../../lib/types";

interface Props { navigate: NavigateFn; }

const statusConfig: Record<string, { bg: string; text: string; label: string }> = {
  completed: { bg: "#F0FDF4", text: "#15803D", label: "Completed" },
  in_progress: { bg: "#FFFBEB", text: "#D97706", label: "In Progress" },
  draft: { bg: "#F8FAFC", text: "#64748B", label: "Draft" },
  active: { bg: "#F0FDF4", text: "#15803D", label: "Active" },
  archived: { bg: "#F8FAFC", text: "#64748B", label: "Archived" },
};

const sortOptions = ["Newest", "Oldest", "Active", "Archived"];
const filterOptions = ["All", "Active", "Archived"];

export function ProjectLibrary({ navigate }: Props) {
  const [search, setSearch] = useState("");
  const [viewMode, setViewMode] = useState<"grid" | "list">("list");
  const [activeSort, setActiveSort] = useState("Newest");
  const [activeFilter, setActiveFilter] = useState("All");
  const [showFilters, setShowFilters] = useState(false);
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);

  // Edit Modal State
  const [editingProject, setEditingProject] = useState<Project | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editDesc, setEditDesc] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);
  const [editError, setEditError] = useState("");

  // Delete Confirmation State
  const [deletingProject, setDeletingProject] = useState<Project | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadProjects = async () => {
    setLoading(true);
    try {
      const data = await api.listProjects(100);
      setProjects(data.items);
    } catch {
      setProjects([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProjects();
  }, []);

  const handleToggleArchive = async (e: React.MouseEvent, p: Project) => {
    e.stopPropagation();
    const newStatus = p.status === "archived" ? "active" : "archived";
    try {
      const updated = await api.updateProject(p.id, { status: newStatus });
      setProjects(prev => prev.map(item => item.id === p.id ? updated : item));
    } catch {
      /* ignore toggle error */
    }
  };

  const handleSaveEdit = async () => {
    if (!editingProject || !editTitle.trim()) return;
    setSavingEdit(true);
    setEditError("");
    try {
      const updated = await api.updateProject(editingProject.id, {
        title: editTitle.trim(),
        description: editDesc.trim(),
      });
      setProjects(prev => prev.map(item => item.id === editingProject.id ? updated : item));
      setEditingProject(null);
    } catch (err: any) {
      setEditError(err.message || "Failed to update project.");
    } finally {
      setSavingEdit(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!deletingProject) return;
    setDeleting(true);
    try {
      await api.deleteProject(deletingProject.id);
      setProjects(prev => prev.filter(item => item.id !== deletingProject.id));
      setDeletingProject(null);
    } catch {
      /* skip delete error */
    } finally {
      setDeleting(false);
    }
  };

  const filtered = projects.filter(p => {
    const matchSearch = p.title.toLowerCase().includes(search.toLowerCase());
    const matchFilter = activeFilter === "All" || projectStatusLabel(p.status) === activeFilter;
    const matchSort = activeSort === "Newest" || activeSort === "Oldest"
      ? true
      : projectStatusLabel(p.status) === activeSort;
    return matchSearch && matchFilter && matchSort;
  }).sort((a, b) => {
    const da = new Date(a.created_at).getTime();
    const db = new Date(b.created_at).getTime();
    return activeSort === "Oldest" ? da - db : db - da;
  });

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Edit Modal */}
      {editingProject && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 max-w-sm w-full shadow-2xl border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-bold text-base text-slate-900">Edit Project</h3>
              <button onClick={() => setEditingProject(null)} className="p-1 rounded-lg hover:bg-slate-100">
                <X size={16} className="text-slate-500" />
              </button>
            </div>
            <div className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Title *</label>
                <input
                  value={editTitle}
                  onChange={e => setEditTitle(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Description</label>
                <textarea
                  value={editDesc}
                  onChange={e => setEditDesc(e.target.value)}
                  rows={3}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600"
                />
              </div>
              {editError && (
                <div className="p-2.5 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700 flex items-center gap-2">
                  <AlertCircle size={13} />{editError}
                </div>
              )}
              <div className="flex gap-2 pt-2">
                <button onClick={() => setEditingProject(null)} className="flex-1 py-2.5 rounded-xl text-xs font-semibold border border-slate-200 text-slate-600 hover:bg-slate-50">
                  Cancel
                </button>
                <button onClick={handleSaveEdit} disabled={savingEdit || !editTitle.trim()} className="flex-1 py-2.5 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800 disabled:opacity-50 flex items-center justify-center gap-1.5">
                  {savingEdit ? <Loader2 size={13} className="animate-spin" /> : <Check size={13} />}
                  Save
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deletingProject && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 max-w-sm w-full shadow-2xl border border-slate-200 text-center">
            <div className="w-12 h-12 rounded-full bg-red-100 text-red-600 flex items-center justify-center mx-auto mb-3">
              <Trash2 size={20} />
            </div>
            <h3 className="font-bold text-base text-slate-900 mb-1">Archive / Delete Project?</h3>
            <p className="text-xs text-slate-500 mb-5">
              Are you sure you want to remove <strong className="text-slate-800">"{deletingProject.title}"</strong>?
            </p>
            <div className="flex gap-2">
              <button onClick={() => setDeletingProject(null)} className="flex-1 py-2.5 rounded-xl text-xs font-semibold border border-slate-200 text-slate-600 hover:bg-slate-50">
                Cancel
              </button>
              <button onClick={handleDeleteConfirm} disabled={deleting} className="flex-1 py-2.5 rounded-xl text-xs font-semibold bg-red-600 text-white hover:bg-red-700 disabled:opacity-50 flex items-center justify-center gap-1.5">
                {deleting ? <Loader2 size={13} className="animate-spin" /> : "Delete"}
              </button>
            </div>
          </div>
        </div>
      )}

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
          {loading ? "Loading…" : `${filtered.length} project${filtered.length !== 1 ? "s" : ""}`}
        </div>

        {loading ? (
          <div className="flex justify-center py-12"><Loader2 className="animate-spin" style={{ color: "#15803D" }} /></div>
        ) : viewMode === "list" ? (
          <div className="flex flex-col gap-2.5">
            {filtered.map(p => {
              const s = statusConfig[p.status] || statusConfig.active;
              return (
                <div
                  key={p.id}
                  onClick={() => navigate("workspace", { projectId: p.id, projectName: p.title, project: p })}
                  className="flex items-center gap-3 p-4 rounded-2xl text-left w-full transition-all hover:shadow-sm cursor-pointer group"
                  style={{ background: "white", border: "1.5px solid #E2E8F0" }}
                >
                  <div className="w-11 h-11 rounded-xl flex items-center justify-center text-2xl shrink-0" style={{ background: "#F8FAFC" }}>
                    📁
                  </div>
                  <div className="flex-1 min-w-0">
                    <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }} className="truncate">{p.title}</div>
                    <div style={{ fontSize: "11px", color: "#64748B", marginTop: "3px" }}>{formatProjectDate(p.created_at)}</div>
                  </div>
                  <span className="px-2 py-0.5 rounded-full shrink-0" style={{ background: s.bg, color: s.text, fontSize: "10px", fontWeight: 600 }}>
                    {s.label}
                  </span>
                  <div className="flex items-center gap-1 opacity-80 group-hover:opacity-100" onClick={e => e.stopPropagation()}>
                    <button
                      onClick={e => { e.stopPropagation(); setEditTitle(p.title); setEditDesc(p.description || ""); setEditingProject(p); }}
                      className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-700"
                      title="Edit Project"
                    >
                      <Edit2 size={13} />
                    </button>
                    <button
                      onClick={e => handleToggleArchive(e, p)}
                      className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-700"
                      title={p.status === "archived" ? "Unarchive Project" : "Archive Project"}
                    >
                      <Archive size={13} />
                    </button>
                    <button
                      onClick={e => { e.stopPropagation(); setDeletingProject(p); }}
                      className="p-1.5 rounded-lg hover:bg-red-50 text-slate-400 hover:text-red-600"
                      title="Delete Project"
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-3">
            {filtered.map(p => {
              const s = statusConfig[p.status] || statusConfig.active;
              return (
                <div
                  key={p.id}
                  onClick={() => navigate("workspace", { projectId: p.id, projectName: p.title, project: p })}
                  className="flex flex-col p-4 rounded-2xl text-left transition-all hover:shadow-sm cursor-pointer group"
                  style={{ background: "white", border: "1.5px solid #E2E8F0" }}
                >
                  <div className="flex items-start justify-between mb-3">
                    <div className="w-10 h-10 rounded-xl flex items-center justify-center text-2xl" style={{ background: "#F8FAFC" }}>
                      📁
                    </div>
                    <div className="flex items-center gap-1" onClick={e => e.stopPropagation()}>
                      <button
                        onClick={e => { e.stopPropagation(); setEditTitle(p.title); setEditDesc(p.description || ""); setEditingProject(p); }}
                        className="p-1 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-700"
                        title="Edit Project"
                      >
                        <Edit2 size={12} />
                      </button>
                      <button
                        onClick={e => { e.stopPropagation(); setDeletingProject(p); }}
                        className="p-1 rounded-lg hover:bg-red-50 text-slate-400 hover:text-red-600"
                        title="Delete Project"
                      >
                        <Trash2 size={12} />
                      </button>
                    </div>
                  </div>
                  <div style={{ fontWeight: 600, fontSize: "12px", color: "#0F172A", lineHeight: 1.4 }} className="line-clamp-2">{p.title}</div>
                  <div style={{ fontSize: "10px", color: "#64748B", marginTop: "4px" }}>{formatProjectDate(p.created_at)}</div>
                  <span className="mt-3 self-start px-2 py-0.5 rounded-full" style={{ background: s.bg, color: s.text, fontSize: "9px", fontWeight: 600 }}>
                    {s.label}
                  </span>
                </div>
              );
            })}
          </div>
        )}

        {!loading && filtered.length === 0 && (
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

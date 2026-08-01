import { useEffect, useState } from "react";
import { NavigateFn } from "../App";
import {
  Cpu, Key, Server, CheckCircle2, AlertCircle, RefreshCw, Zap, Sparkles, HelpCircle, ShieldCheck
} from "lucide-react";
import { api } from "../../lib/api";

interface Props {
  navigate: NavigateFn;
}

export function AISettingsScreen({ navigate }: Props) {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);

  const [providerType, setProviderType] = useState("groq");
  const [apiKey, setApiKey] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [baseUrl, setBaseUrl] = useState("https://api.groq.com/openai/v1");
  const [model, setModel] = useState("llama-3.3-70b-versatile");
  const [whisperProvider, setWhisperProvider] = useState("groq");
  const [hasApiKey, setHasApiKey] = useState(false);

  const [availableProviders, setAvailableProviders] = useState<{ id: string; name: string; badge: string }[]>([]);
  const [presetModels, setPresetModels] = useState<Record<string, string[]>>({});

  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    setLoading(true);
    try {
      const data = await api.getAISettings();
      setProviderType(data.llm_provider_type || "groq");
      setBaseUrl(data.llm_base_url || "https://api.groq.com/openai/v1");
      setModel(data.llm_model || "llama-3.3-70b-versatile");
      setWhisperProvider(data.whisper_provider || "groq");
      setHasApiKey(data.has_api_key);
      setAvailableProviders(data.available_providers || []);
      setPresetModels(data.preset_models || {});
    } catch (err: any) {
      console.error("Failed to load AI settings:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleProviderChange = (newProvider: string) => {
    setProviderType(newProvider);
    setTestResult(null);
    setSaveMessage(null);

    if (newProvider === "groq") {
      setBaseUrl("https://api.groq.com/openai/v1");
      setModel("llama-3.3-70b-versatile");
    } else if (newProvider === "huggingface") {
      setBaseUrl("https://api-inference.huggingface.co/v1");
      setModel("Qwen/Qwen2.5-72B-Instruct");
    } else if (newProvider === "ollama") {
      setBaseUrl("http://localhost:11434");
      setModel("qwen3");
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setSaveMessage(null);
    setTestResult(null);
    try {
      const updateData: any = {
        llm_provider_type: providerType,
        llm_base_url: baseUrl,
        llm_model: model,
        whisper_provider: whisperProvider,
      };
      if (apiKey.trim()) {
        updateData.llm_api_key = apiKey.trim();
      }

      await api.updateAISettings(updateData);
      setSaveMessage("AI Configuration saved successfully!");
      setHasApiKey(hasApiKey || Boolean(apiKey.trim()));
      setApiKey(""); // clear plain text input
    } catch (err: any) {
      setSaveMessage(`Failed to save settings: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleTestConnection = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await api.testAIConnection();
      setTestResult(res);
    } catch (err: any) {
      setTestResult({ success: false, message: err.message || "Connection test failed" });
    } finally {
      setTesting(false);
    }
  };

  const currentModels = presetModels[providerType] || [];

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Header */}
      <div className="bg-white border-b border-border px-6 py-5 flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <Cpu size={22} style={{ color: "#15803D" }} />
            <h1 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A" }}>AI Engine Settings</h1>
          </div>
          <p style={{ fontSize: "13px", color: "#64748B", marginTop: "2px" }}>
            Configure open-source cloud AI providers (Groq, Hugging Face, OpenRouter) with zero local GPU hardware requirements.
          </p>
        </div>
        <button
          onClick={loadSettings}
          className="p-2 rounded-xl border border-border hover:bg-slate-50 transition-all text-slate-600"
          title="Refresh Settings"
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-6 py-6 max-w-4xl">

        {/* Free Tier Info Banner */}
        <div className="rounded-2xl p-4 mb-6 border" style={{ background: "#F0FDF4", borderColor: "#BBF7D0" }}>
          <div className="flex items-start gap-3">
            <div className="w-8 h-8 rounded-xl flex items-center justify-center shrink-0" style={{ background: "#DCFCE7" }}>
              <Zap size={18} style={{ color: "#15803D" }} />
            </div>
            <div className="flex-1">
              <div style={{ fontWeight: 600, fontSize: "14px", color: "#166534" }}>
                Development-Free & Zero-Compute Setup
              </div>
              <div style={{ fontSize: "12px", color: "#15803D", marginTop: "2px", lineHeight: "1.5" }}>
                We recommend <strong>Groq Cloud API</strong>: Get a free API key at <a href="https://console.groq.com" target="_blank" rel="noreferrer" className="underline font-semibold">console.groq.com</a> to get up to 14,400 free requests/day with Llama 3.3 70B & Qwen 2.5 72B, plus free Whisper speech-to-text.
              </div>
            </div>
          </div>
        </div>

        {/* Provider Selection */}
        <div className="bg-white rounded-2xl p-5 mb-6 border border-slate-200 shadow-sm">
          <label style={{ fontSize: "12px", fontWeight: 700, color: "#475569", letterSpacing: "0.05em" }} className="block mb-3">
            1. SELECT OPEN-SOURCE AI PROVIDER
          </label>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {availableProviders.map((p) => {
              const selected = providerType === p.id;
              return (
                <button
                  key={p.id}
                  onClick={() => handleProviderChange(p.id)}
                  className="flex items-center justify-between p-4 rounded-xl text-left border transition-all"
                  style={{
                    background: selected ? "#F0FDF4" : "white",
                    borderColor: selected ? "#15803D" : "#E2E8F0",
                    borderWidth: selected ? "2px" : "1px",
                  }}
                >
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-lg flex items-center justify-center" style={{ background: selected ? "#DCFCE7" : "#F8FAFC" }}>
                      <Server size={18} style={{ color: selected ? "#15803D" : "#64748B" }} />
                    </div>
                    <div>
                      <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>{p.name}</div>
                      <div style={{ fontSize: "11px", color: "#64748B" }}>{p.id === "ollama" ? "Local Docker / GPU" : "Cloud Hosted Open Source API"}</div>
                    </div>
                  </div>
                  <span className="px-2.5 py-1 rounded-full text-xs font-semibold" style={{ background: selected ? "#15803D" : "#F1F5F9", color: selected ? "white" : "#475569" }}>
                    {p.badge}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Credentials & Endpoint */}
        <div className="bg-white rounded-2xl p-5 mb-6 border border-slate-200 shadow-sm">
          <label style={{ fontSize: "12px", fontWeight: 700, color: "#475569", letterSpacing: "0.05em" }} className="block mb-3">
            2. API CREDENTIALS & ENDPOINT
          </label>

          {providerType !== "ollama" && (
            <div className="mb-4">
              <div className="flex items-center justify-between mb-1.5">
                <label style={{ fontSize: "13px", fontWeight: 600, color: "#1E293B" }} className="flex items-center gap-1.5">
                  <Key size={15} className="text-slate-500" /> API Key
                </label>
                {hasApiKey && (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-md border border-emerald-200">
                    <ShieldCheck size={12} /> Active API Key Configured
                  </span>
                )}
              </div>
              <div className="relative">
                <input
                  type={showKey ? "text" : "password"}
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder={hasApiKey ? "•••••••••••••••••••••••• (Leave blank to keep current key)" : "Enter API key (e.g. gsk_...)"}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 pr-20"
                />
                <button
                  type="button"
                  onClick={() => setShowKey(!showKey)}
                  className="absolute right-2 top-2 px-2.5 py-1 text-xs text-slate-500 hover:text-slate-700 bg-slate-100 rounded-lg"
                >
                  {showKey ? "Hide" : "Show"}
                </button>
              </div>
            </div>
          )}

          <div className="mb-4">
            <label style={{ fontSize: "13px", fontWeight: 600, color: "#1E293B" }} className="block mb-1.5">
              API Base Endpoint URL
            </label>
            <input
              type="text"
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm font-mono text-slate-700 focus:outline-none focus:ring-2 focus:ring-emerald-600"
            />
          </div>

          <div>
            <label style={{ fontSize: "13px", fontWeight: 600, color: "#1E293B" }} className="block mb-1.5 flex items-center justify-between">
              <span>Target Open-Source Model</span>
              <Sparkles size={14} className="text-amber-500" />
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                value={model}
                onChange={(e) => setModel(e.target.value)}
                className="flex-1 px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm font-mono text-slate-800 focus:outline-none focus:ring-2 focus:ring-emerald-600"
              />
              {currentModels.length > 0 && (
                <select
                  value={model}
                  onChange={(e) => setModel(e.target.value)}
                  className="px-3 py-2.5 rounded-xl border border-slate-300 text-xs font-semibold bg-slate-50 text-slate-700 focus:outline-none"
                >
                  <option value="" disabled>Preset Models...</option>
                  {currentModels.map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                </select>
              )}
            </div>
          </div>
        </div>

        {/* Speech-To-Text Option */}
        <div className="bg-white rounded-2xl p-5 mb-6 border border-slate-200 shadow-sm">
          <label style={{ fontSize: "12px", fontWeight: 700, color: "#475569", letterSpacing: "0.05em" }} className="block mb-3">
            3. SPEECH-TO-TEXT TRANSCRIPTION ENGINE
          </label>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <button
              onClick={() => setWhisperProvider("groq")}
              className="p-4 rounded-xl border text-left flex items-start gap-3 transition-all"
              style={{
                background: whisperProvider === "groq" ? "#F0FDF4" : "white",
                borderColor: whisperProvider === "groq" ? "#15803D" : "#E2E8F0",
                borderWidth: whisperProvider === "groq" ? "2px" : "1px",
              }}
            >
              <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ background: whisperProvider === "groq" ? "#DCFCE7" : "#F8FAFC" }}>
                <Zap size={16} style={{ color: whisperProvider === "groq" ? "#15803D" : "#64748B" }} />
              </div>
              <div>
                <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>Groq Cloud Whisper API (Fast & Free)</div>
                <div style={{ fontSize: "11px", color: "#64748B", marginTop: "2px" }}>Transcribes 10-minute audio files in 2 seconds. Zero RAM usage.</div>
              </div>
            </button>

            <button
              onClick={() => setWhisperProvider("local")}
              className="p-4 rounded-xl border text-left flex items-start gap-3 transition-all"
              style={{
                background: whisperProvider === "local" ? "#F0FDF4" : "white",
                borderColor: whisperProvider === "local" ? "#15803D" : "#E2E8F0",
                borderWidth: whisperProvider === "local" ? "2px" : "1px",
              }}
            >
              <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ background: whisperProvider === "local" ? "#DCFCE7" : "#F8FAFC" }}>
                <Server size={16} style={{ color: whisperProvider === "local" ? "#15803D" : "#64748B" }} />
              </div>
              <div>
                <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>Local faster-whisper</div>
                <div style={{ fontSize: "11px", color: "#64748B", marginTop: "2px" }}>Runs C++ model locally on host machine. Requires CPU/GPU power.</div>
              </div>
            </button>
          </div>
        </div>

        {/* Action Controls & Notifications */}
        {saveMessage && (
          <div className={`p-4 rounded-2xl mb-4 text-sm font-medium border ${saveMessage.includes("Failed") ? "bg-red-50 text-red-800 border-red-200" : "bg-emerald-50 text-emerald-800 border-emerald-200"}`}>
            {saveMessage}
          </div>
        )}

        {testResult && (
          <div className={`p-4 rounded-2xl mb-4 border flex items-start gap-3 ${testResult.success ? "bg-emerald-50 text-emerald-900 border-emerald-200" : "bg-red-50 text-red-900 border-red-200"}`}>
            {testResult.success ? <CheckCircle2 size={20} className="text-emerald-600 shrink-0 mt-0.5" /> : <AlertCircle size={20} className="text-red-600 shrink-0 mt-0.5" />}
            <div>
              <div className="font-semibold text-sm">{testResult.success ? "Connection Verified!" : "Connection Failed"}</div>
              <div className="text-xs mt-0.5 opacity-90">{testResult.message}</div>
            </div>
          </div>
        )}

        <div className="flex items-center gap-3">
          <button
            onClick={handleSave}
            disabled={saving}
            className="px-6 py-3 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-sm transition-all shadow-sm disabled:opacity-50"
          >
            {saving ? "Saving Configuration..." : "Save AI Settings"}
          </button>

          <button
            onClick={handleTestConnection}
            disabled={testing}
            className="px-5 py-3 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 font-semibold text-sm transition-all shadow-sm flex items-center gap-2 disabled:opacity-50"
          >
            {testing ? (
              <>
                <RefreshCw size={16} className="animate-spin text-slate-500" /> Testing Connection...
              </>
            ) : (
              <>
                <CheckCircle2 size={16} className="text-emerald-600" /> Test AI Connection
              </>
            )}
          </button>
        </div>

      </div>
    </div>
  );
}

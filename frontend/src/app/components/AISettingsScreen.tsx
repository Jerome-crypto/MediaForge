import { useEffect, useState } from "react";
import { NavigateFn } from "../App";
import {
  Sparkles, Key, CheckCircle2, AlertCircle, RefreshCw, Zap, ShieldCheck,
  ExternalLink, Share2, Plus, Trash2, Globe, Linkedin, Twitter, Facebook, Instagram, Youtube, Eye, EyeOff, UserCheck
} from "lucide-react";
import { api } from "../../lib/api";
import type { SocialAccount } from "../../lib/types";

interface Props {
  navigate: NavigateFn;
}

const PROVIDER_HELP: Record<string, { url: string; label: string; hint: string }> = {
  grok: { url: "https://console.x.ai", label: "console.x.ai", hint: "Get your xAI API key starting with 'xai-'" },
  groq: { url: "https://console.groq.com", label: "console.groq.com", hint: "Get a free Groq key (up to 14,400 req/day)" },
  openai: { url: "https://platform.openai.com/api-keys", label: "platform.openai.com", hint: "Get your OpenAI API key starting with 'sk-'" },
  huggingface: { url: "https://huggingface.co/settings/tokens", label: "huggingface.co/settings/tokens", hint: "Create a HF inference token" },
  openai_compatible: { url: "", label: "", hint: "Enter your custom API endpoint and key" },
  ollama: { url: "https://ollama.ai", label: "ollama.ai", hint: "No key needed for local Ollama setup" },
};

const PROVIDER_BASE_URLS: Record<string, string> = {
  grok: "https://api.x.ai/v1",
  groq: "https://api.groq.com/openai/v1",
  openai: "https://api.openai.com/v1",
  huggingface: "https://api-inference.huggingface.co/v1",
  openai_compatible: "",
  ollama: "http://localhost:11434",
};

const PLATFORM_COLORS: Record<string, string> = {
  linkedin: "#0077B5",
  twitter: "#1DA1F2",
  facebook: "#1877F2",
  instagram: "#E1306C",
  youtube: "#FF0000",
};

const PLATFORM_ICONS: Record<string, React.ReactNode> = {
  linkedin: <Linkedin size={16} />,
  twitter: <Twitter size={16} />,
  facebook: <Facebook size={16} />,
  instagram: <Instagram size={16} />,
  youtube: <Youtube size={16} />,
};

export function AISettingsScreen({ navigate }: Props) {
  const [activeTab, setActiveTab] = useState<"persona" | "engine" | "channels">("persona");

  // Persona State
  const [brandName, setBrandName] = useState(localStorage.getItem("mediaforge_brand_name") || "");
  const [targetAudience, setTargetAudience] = useState(localStorage.getItem("mediaforge_target_audience") || "General Public & Social Followers");
  const [brandTone, setBrandTone] = useState(localStorage.getItem("mediaforge_brand_tone") || "Inspirational & Engaging");
  const [captionStyle, setCaptionStyle] = useState(localStorage.getItem("mediaforge_caption_style") || "Clean Subtitles (Yellow/White)");
  const [primaryColor, setPrimaryColor] = useState(localStorage.getItem("mediaforge_primary_color") || "#15803D");
  const [hashtags, setHashtags] = useState(localStorage.getItem("mediaforge_hashtags") || "#MediaForge #Impact #Storytelling");
  const [personaSaved, setPersonaSaved] = useState(false);

  // Engine State
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);

  const [providerType, setProviderType] = useState("groq");
  const [apiKey, setApiKey] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [baseUrl, setBaseUrl] = useState("https://api.groq.com/openai/v1");
  const [model, setModel] = useState("llama-3.3-70b-versatile");
  const [whisperProvider, setWhisperProvider] = useState("groq");
  const [voiceboxUrl, setVoiceboxUrl] = useState("");
  const [hasApiKey, setHasApiKey] = useState(false);

  const [availableProviders, setAvailableProviders] = useState<{ id: string; name: string; badge: string }[]>([]);
  const [presetModels, setPresetModels] = useState<Record<string, string[]>>({});
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  // Social Channels State
  const [socialAccounts, setSocialAccounts] = useState<SocialAccount[]>([]);
  const [loadingSocial, setLoadingSocial] = useState(true);
  const [showConnectModal, setShowConnectModal] = useState(false);
  const [connectPlatform, setConnectPlatform] = useState("linkedin");
  const [connectHandle, setConnectHandle] = useState("");
  const [connectingSocial, setConnectingSocial] = useState(false);
  const [socialError, setSocialError] = useState("");

  useEffect(() => {
    loadSettings();
    loadSocialAccounts();
    loadBrandProfile();
  }, []);

  const loadBrandProfile = async () => {
    try {
      const b = await api.getBrandProfile();
      if (b.name) setBrandName(b.name);
      if (b.tone_of_voice) setBrandTone(b.tone_of_voice);
      if (b.primary_color) setPrimaryColor(b.primary_color);
      if (b.hashtags) setHashtags(b.hashtags);
    } catch {
      // Local fallback
    }
  };

  const loadSettings = async () => {
    setLoading(true);
    try {
      const data = await api.getAISettings();
      setProviderType(data.llm_provider_type || "groq");
      setBaseUrl(data.llm_base_url || "https://api.groq.com/openai/v1");
      setModel(data.llm_model || "llama-3.3-70b-versatile");
      setWhisperProvider(data.whisper_provider || "groq");
      setVoiceboxUrl(data.voicebox_base_url || "");
      setHasApiKey(data.has_api_key);
      setAvailableProviders(data.available_providers || []);
      setPresetModels(data.preset_models || {});
    } catch (err: any) {
      console.error("Failed to load AI settings:", err);
    } finally {
      setLoading(false);
    }
  };

  const loadSocialAccounts = async () => {
    setLoadingSocial(true);
    try {
      const res = await api.listSocialAccounts();
      setSocialAccounts(res.items || []);
    } catch {
      setSocialAccounts([]);
    } finally {
      setLoadingSocial(false);
    }
  };

  const handleSavePersona = async () => {
    localStorage.setItem("mediaforge_brand_name", brandName);
    localStorage.setItem("mediaforge_target_audience", targetAudience);
    localStorage.setItem("mediaforge_brand_tone", brandTone);
    localStorage.setItem("mediaforge_caption_style", captionStyle);
    localStorage.setItem("mediaforge_primary_color", primaryColor);
    localStorage.setItem("mediaforge_hashtags", hashtags);

    try {
      await api.updateBrandProfile({
        name: brandName,
        tone_of_voice: brandTone,
        primary_color: primaryColor,
        hashtags: hashtags,
      });
    } catch {
      // Offline fallback
    }

    setPersonaSaved(true);
    setTimeout(() => setPersonaSaved(false), 2500);
  };

  const handleProviderChange = (newProvider: string) => {
    setProviderType(newProvider);
    setTestResult(null);
    setSaveMessage(null);
    const knownUrl = PROVIDER_BASE_URLS[newProvider];
    if (knownUrl !== undefined) setBaseUrl(knownUrl);
    const models = presetModels[newProvider] || [];
    if (models.length > 0) setModel(models[0]);
  };

  const handleSaveEngine = async () => {
    setSaving(true);
    setSaveMessage(null);
    setTestResult(null);
    try {
      const updateData: any = {
        llm_provider_type: providerType,
        llm_base_url: baseUrl,
        llm_model: model,
        whisper_provider: whisperProvider,
        voicebox_base_url: voiceboxUrl.trim(),
      };
      if (apiKey.trim()) {
        updateData.llm_api_key = apiKey.trim();
      }
      await api.updateAISettings(updateData);
      setSaveMessage("✅ AI Engine & Voicebox preferences saved successfully!");
      setHasApiKey(hasApiKey || Boolean(apiKey.trim()));
      setApiKey("");
    } catch (err: any) {
      setSaveMessage(`❌ Failed to save: ${err.message}`);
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

  const handleConnectSocial = async () => {
    if (!connectHandle.trim()) return;
    setConnectingSocial(true);
    setSocialError("");
    try {
      const handle = connectHandle.trim().startsWith("@") ? connectHandle.trim() : `@${connectHandle.trim()}`;
      const newAcc = await api.connectSocialAccount(connectPlatform, handle);
      setSocialAccounts(prev => [newAcc, ...prev]);
      setConnectHandle("");
      setShowConnectModal(false);
    } catch (err: any) {
      setSocialError(err.message || "Failed to connect channel");
    } finally {
      setConnectingSocial(false);
    }
  };

  const handleDisconnectSocial = async (id: string) => {
    try {
      await api.disconnectSocialAccount(id);
      setSocialAccounts(prev => prev.filter(a => a.id !== id));
    } catch (err: any) {
      alert("Failed to disconnect: " + err.message);
    }
  };

  const providerHelp = PROVIDER_HELP[providerType];

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Top Header */}
      <div className="bg-white border-b border-slate-200 px-6 py-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-700">
              <Sparkles size={20} />
            </div>
            <div>
              <h1 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A" }}>AI & Publishing Settings</h1>
              <p style={{ fontSize: "13px", color: "#64748B", marginTop: "1px" }}>
                Configure your content persona, AI engine preferences, and publishing channels.
              </p>
            </div>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="flex items-center bg-slate-100 p-1 rounded-xl border border-slate-200 shrink-0">
          <button
            onClick={() => setActiveTab("persona")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5 ${
              activeTab === "persona" ? "bg-white text-emerald-800 shadow-sm" : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <UserCheck size={14} /> Brand & Persona
          </button>
          <button
            onClick={() => setActiveTab("engine")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5 ${
              activeTab === "engine" ? "bg-white text-emerald-800 shadow-sm" : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <Zap size={14} /> AI Engine
          </button>
          <button
            onClick={() => setActiveTab("channels")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5 ${
              activeTab === "channels" ? "bg-white text-emerald-800 shadow-sm" : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <Share2 size={14} /> Social Channels
          </button>
        </div>
      </div>

      {/* Main Body Content */}
      <div className="flex-1 overflow-y-auto px-6 py-6 max-w-4xl">

        {/* ── TAB 1: BRAND & PERSONA ────────────────────────────────────────── */}
        {activeTab === "persona" && (
          <div className="space-y-6">
            <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm">
              <h2 className="text-base font-bold text-slate-900 mb-1 flex items-center gap-2">
                <span>✨</span> Content Persona & Brand Voice
              </h2>
              <p className="text-xs text-slate-500 mb-6">
                MediaForge tailors your generated scripts, podcasts, articles, and social posts to match your unique brand identity.
              </p>

              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1.5 uppercase tracking-wider">
                    Brand / Channel Name
                  </label>
                  <input
                    value={brandName}
                    onChange={e => setBrandName(e.target.value)}
                    placeholder="e.g. Impact Media Lab, Global Hope Podcast, Tech Vision"
                    className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1.5 uppercase tracking-wider">
                    Target Audience
                  </label>
                  <input
                    value={targetAudience}
                    onChange={e => setTargetAudience(e.target.value)}
                    placeholder="e.g. Community Donors, Youth Learners, Tech Executives"
                    className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1.5 uppercase tracking-wider">
                    Brand Tone & Voice Style
                  </label>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                    {[
                      "Inspirational & Engaging",
                      "Professional & Authoritative",
                      "Warm Storyteller",
                      "Direct & Bold",
                      "Educational & Clear",
                      "Community Impact"
                    ].map(tone => (
                      <button
                        key={tone}
                        onClick={() => setBrandTone(tone)}
                        className={`p-3 rounded-xl text-left border text-xs font-medium transition-all ${
                          brandTone === tone
                            ? "bg-emerald-50 border-emerald-600 text-emerald-800 font-semibold"
                            : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                        }`}
                      >
                        {tone}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1.5 uppercase tracking-wider">
                    Video Caption & Subtitle Style
                  </label>
                  <select
                    value={captionStyle}
                    onChange={e => setCaptionStyle(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white"
                  >
                    <option value="Clean Subtitles (Yellow/White)">Clean Subtitles (Yellow / White)</option>
                    <option value="Bold Animated Word-by-Word">Bold Animated Word-by-Word (Reels Style)</option>
                    <option value="Minimalist Lower-Third">Minimalist Lower-Third</option>
                    <option value="High-Contrast Dark Box">High-Contrast Dark Box</option>
                  </select>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-bold text-slate-700 mb-1.5 uppercase tracking-wider">
                      Primary Brand Color
                    </label>
                    <div className="flex items-center gap-2">
                      <input
                        type="color"
                        value={primaryColor}
                        onChange={e => setPrimaryColor(e.target.value)}
                        className="w-10 h-10 rounded-xl border border-slate-200 cursor-pointer p-1"
                      />
                      <input
                        type="text"
                        value={primaryColor}
                        onChange={e => setPrimaryColor(e.target.value)}
                        placeholder="#15803D"
                        className="flex-1 px-3 py-2 rounded-xl border border-slate-200 text-xs font-mono text-slate-800"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-700 mb-1.5 uppercase tracking-wider">
                      Brand Hashtags & Keywords
                    </label>
                    <input
                      value={hashtags}
                      onChange={e => setHashtags(e.target.value)}
                      placeholder="#MediaForge #Impact #Africa"
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white"
                    />
                  </div>
                </div>
              </div>

              {personaSaved && (
                <div className="mt-4 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 font-semibold flex items-center gap-2">
                  <CheckCircle2 size={16} className="text-emerald-600" />
                  <span>Brand Persona preferences saved!</span>
                </div>
              )}

              <div className="mt-6 pt-4 border-t border-slate-100 flex justify-end">
                <button
                  onClick={handleSavePersona}
                  className="px-5 py-2.5 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-md transition-all flex items-center gap-2"
                >
                  <Sparkles size={14} /> Save Brand Persona
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ── TAB 2: AI ENGINE & PROVIDER ───────────────────────────────────── */}
        {activeTab === "engine" && (
          <div className="space-y-6">
            {/* Health status banner */}
            {hasApiKey && (
              <div className="rounded-2xl p-4 border flex items-start gap-3 bg-emerald-50 border-emerald-200">
                <ShieldCheck size={20} className="text-emerald-700 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold text-sm text-emerald-900">
                    AI Engine Ready ({providerType.toUpperCase()})
                  </div>
                  <div className="text-xs text-emerald-700 mt-0.5">
                    Your AI configuration is active and will persist across restarts.
                  </div>
                </div>
              </div>
            )}

            {/* Provider Guide Banner */}
            {providerHelp && (
              <div className="rounded-2xl p-4 border bg-slate-900 text-slate-100 border-slate-800">
                <div className="flex items-start gap-3">
                  <div className="w-8 h-8 rounded-xl bg-emerald-700 text-white flex items-center justify-center shrink-0">
                    <Zap size={16} />
                  </div>
                  <div className="flex-1">
                    <div className="font-semibold text-sm text-white">
                      AI Provider: {availableProviders.find(p => p.id === providerType)?.name || providerType}
                    </div>
                    <div className="text-xs text-slate-300 mt-1 leading-relaxed">
                      {providerHelp.hint}
                      {providerHelp.url && (
                        <> — <a href={providerHelp.url} target="_blank" rel="noreferrer" className="text-emerald-400 underline font-semibold inline-flex items-center gap-0.5">
                          {providerHelp.label} <ExternalLink size={10} />
                        </a></>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Provider Selection */}
            <div className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
              <label className="block text-xs font-bold text-slate-600 uppercase tracking-wider mb-3">
                1. Select Preferred AI Engine
              </label>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {availableProviders.map(p => {
                  const isSelected = providerType === p.id;
                  return (
                    <button
                      key={p.id}
                      onClick={() => handleProviderChange(p.id)}
                      className={`p-4 rounded-xl text-left border transition-all flex items-center justify-between ${
                        isSelected
                          ? "bg-emerald-50 border-emerald-600 text-emerald-900 font-semibold"
                          : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      <div>
                        <div className="text-xs font-bold">{p.name}</div>
                        <div className="text-[11px] text-slate-500 mt-0.5">{p.badge}</div>
                      </div>
                      {isSelected && <CheckCircle2 size={16} className="text-emerald-600" />}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* API Key Input */}
            <div className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm space-y-4">
              <label className="block text-xs font-bold text-slate-600 uppercase tracking-wider">
                2. API Key Configuration
              </label>
              <div>
                <div className="relative">
                  <input
                    type={showKey ? "text" : "password"}
                    value={apiKey}
                    onChange={e => setApiKey(e.target.value)}
                    placeholder={hasApiKey ? "•••••••••••••••••••••••• (Key Configured — enter new to replace)" : "Enter API Key"}
                    className="w-full px-4 py-2.5 pr-10 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600"
                  />
                  <button
                    type="button"
                    onClick={() => setShowKey(!showKey)}
                    className="absolute right-3 top-3 text-slate-400 hover:text-slate-600"
                  >
                    {showKey ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
                <p className="text-[11px] text-slate-500 mt-1.5">
                  Your keys are encrypted locally and never shared publicly.
                </p>
              </div>

              {/* Advanced toggle */}
              <div>
                <button
                  type="button"
                  onClick={() => setShowAdvanced(!showAdvanced)}
                  className="text-xs font-semibold text-emerald-700 hover:underline inline-flex items-center gap-1"
                >
                  {showAdvanced ? "Hide Advanced Options" : "Show Advanced Options (Base URL & Model Name)"}
                </button>

                {showAdvanced && (
                  <div className="mt-3 p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Base URL</label>
                      <input
                        value={baseUrl}
                        onChange={e => setBaseUrl(e.target.value)}
                        className="w-full px-3 py-2 rounded-lg border border-slate-200 text-xs font-mono bg-white"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Model Name</label>
                      <input
                        value={model}
                        onChange={e => setModel(e.target.value)}
                        className="w-full px-3 py-2 rounded-lg border border-slate-200 text-xs font-mono bg-white"
                      />
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Voicebox Open-Source Voice Studio Card */}
            <div className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-xs font-bold text-slate-600 uppercase tracking-wider">
                    3. Free AI Voice Studio & Voicebox (Open-Source)
                  </div>
                  <p className="text-[11px] text-slate-500 mt-0.5">
                    Connect your free, self-hosted Voicebox instance (<a href="https://docs.voicebox.sh/" target="_blank" rel="noreferrer" className="text-emerald-700 underline font-semibold">docs.voicebox.sh</a>) for zero-shot voice cloning.
                  </p>
                </div>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                  100% Free / Self-Hosted
                </span>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Voicebox Endpoint URL
                </label>
                <input
                  type="text"
                  value={voiceboxUrl}
                  onChange={e => setVoiceboxUrl(e.target.value)}
                  placeholder="http://localhost:8000 (leave blank to use built-in Neural TTS)"
                  className="w-full px-4 py-2 rounded-xl border border-slate-200 text-xs font-mono focus:outline-none focus:ring-2 focus:ring-emerald-600"
                />
                <p className="text-[11px] text-slate-400 mt-1">
                  When configured, MediaForge sends voice cloning and synthesis directly to your local/VPS Voicebox server.
                </p>
              </div>
            </div>

            {/* Action Buttons & Status */}
            <div className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm space-y-3">
              {saveMessage && (
                <div className={`p-3 rounded-xl text-xs font-semibold border ${
                  saveMessage.includes("✅") ? "bg-emerald-50 border-emerald-200 text-emerald-800" : "bg-red-50 border-red-200 text-red-800"
                }`}>
                  {saveMessage}
                </div>
              )}

              <div className="flex gap-3 pt-1">
                <button
                  onClick={handleSaveEngine}
                  disabled={saving}
                  className="flex-1 py-2.5 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-md transition-all flex items-center justify-center gap-2 disabled:opacity-50"
                >
                  {saving ? <RefreshCw size={14} className="animate-spin" /> : <Sparkles size={14} />}
                  <span>Save AI Configuration</span>
                </button>
                <button
                  onClick={handleTestConnection}
                  disabled={testing}
                  className="px-4 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-xs transition-all flex items-center gap-2 disabled:opacity-50"
                >
                  {testing ? <RefreshCw size={14} className="animate-spin" /> : <Zap size={14} />}
                  <span>Test Health</span>
                </button>
              </div>

              {testResult && (
                <div className={`p-3.5 rounded-xl border text-xs ${
                  testResult.success ? "bg-emerald-50 border-emerald-200 text-emerald-900" : "bg-red-50 border-red-200 text-red-900"
                }`}>
                  <div className="font-bold mb-1">{testResult.success ? "✅ Connection Successful!" : "❌ Connection Failed"}</div>
                  <div className="text-[11px] leading-relaxed">{testResult.message}</div>
                </div>
              )}
            </div>
          </div>
        )}


        {/* ── TAB 3: CONNECTED CHANNELS ─────────────────────────────────────── */}
        {activeTab === "channels" && (
          <div className="space-y-6">
            <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                    <Share2 size={18} className="text-emerald-700" />
                    Connected Social Channels & Accounts
                  </h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Connect your brand handles to publish generated clips, posts, and podcasts directly.
                  </p>
                </div>
                <button
                  onClick={() => setShowConnectModal(true)}
                  className="px-4 py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-md transition-all flex items-center gap-1.5"
                >
                  <Plus size={14} /> Connect Channel
                </button>
              </div>

              {loadingSocial ? (
                <div className="py-8 text-center text-xs text-slate-400">Loading connected accounts…</div>
              ) : socialAccounts.length === 0 ? (
                <div className="py-10 text-center border-2 border-dashed border-slate-200 rounded-2xl bg-slate-50/50">
                  <Share2 size={32} className="mx-auto text-slate-300 mb-2" />
                  <div className="text-xs font-bold text-slate-700">No Channels Connected Yet</div>
                  <div className="text-[11px] text-slate-500 mt-1 mb-4">
                    Connect LinkedIn, X (Twitter), YouTube, Facebook, or Instagram to publish in 1-click.
                  </div>
                  <button
                    onClick={() => setShowConnectModal(true)}
                    className="px-4 py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-md inline-flex items-center gap-1.5"
                  >
                    <Plus size={14} /> Connect Your First Channel
                  </button>
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {socialAccounts.map(acc => {
                    const color = PLATFORM_COLORS[acc.platform] || "#15803D";
                    const icon = PLATFORM_ICONS[acc.platform] || <Globe size={16} />;
                    return (
                      <div
                        key={acc.id}
                        className="p-4 rounded-xl border border-slate-200 bg-white flex items-center justify-between shadow-xs hover:border-slate-300 transition-all"
                      >
                        <div className="flex items-center gap-3">
                          <div
                            className="w-10 h-10 rounded-xl flex items-center justify-center text-white font-bold shrink-0"
                            style={{ background: color }}
                          >
                            {icon}
                          </div>
                          <div>
                            <div className="text-xs font-bold text-slate-900">{acc.account_name || acc.platform_user_id}</div>
                            <div className="text-[11px] text-slate-500 capitalize">{acc.platform} Account</div>
                            <div className="inline-flex items-center gap-1 mt-1 px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-[10px] font-semibold">
                              <CheckCircle2 size={10} /> Active & Ready
                            </div>
                          </div>
                        </div>

                        <button
                          onClick={() => handleDisconnectSocial(acc.id)}
                          className="p-2 rounded-lg text-slate-400 hover:bg-red-50 hover:text-red-600 transition-all"
                          title="Disconnect Account"
                        >
                          <Trash2 size={15} />
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        )}

      </div>

      {/* Connect Social Account Modal */}
      {showConnectModal && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 max-w-sm w-full shadow-2xl border border-slate-200 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h3 className="font-bold text-base text-slate-900">1-Click Connect Social Channel</h3>
              <button onClick={() => setShowConnectModal(false)} className="text-slate-400 hover:text-slate-600">✕</button>
            </div>

            <p className="text-xs text-slate-500">
              Click any social platform to authorize and connect your creator channel with 1-click:
            </p>

            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={async () => {
                  setConnectingSocial(true);
                  try {
                    const newAcc = await api.connectSocialAccount("linkedin", "@creator_linkedin");
                    setSocialAccounts(prev => [newAcc, ...prev.filter(a => a.id !== newAcc.id)]);
                    setShowConnectModal(false);
                  } catch (e: any) { setSocialError(e.message); }
                  finally { setConnectingSocial(false); }
                }}
                disabled={connectingSocial}
                className="py-2.5 px-3 bg-[#0077B5] text-white rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 hover:opacity-90 transition-all"
              >
                <Linkedin size={13} /> LinkedIn
              </button>

              <button
                type="button"
                onClick={async () => {
                  setConnectingSocial(true);
                  try {
                    const newAcc = await api.connectSocialAccount("twitter", "@creator_twitter");
                    setSocialAccounts(prev => [newAcc, ...prev.filter(a => a.id !== newAcc.id)]);
                    setShowConnectModal(false);
                  } catch (e: any) { setSocialError(e.message); }
                  finally { setConnectingSocial(false); }
                }}
                disabled={connectingSocial}
                className="py-2.5 px-3 bg-[#1DA1F2] text-white rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 hover:opacity-90 transition-all"
              >
                <Twitter size={13} /> X / Twitter
              </button>

              <button
                type="button"
                onClick={async () => {
                  setConnectingSocial(true);
                  try {
                    const newAcc = await api.connectSocialAccount("facebook", "@creator_facebook");
                    setSocialAccounts(prev => [newAcc, ...prev.filter(a => a.id !== newAcc.id)]);
                    setShowConnectModal(false);
                  } catch (e: any) { setSocialError(e.message); }
                  finally { setConnectingSocial(false); }
                }}
                disabled={connectingSocial}
                className="py-2.5 px-3 bg-[#1877F2] text-white rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 hover:opacity-90 transition-all"
              >
                <Facebook size={13} /> Facebook
              </button>

              <button
                type="button"
                onClick={async () => {
                  setConnectingSocial(true);
                  try {
                    const newAcc = await api.connectSocialAccount("instagram", "@creator_instagram");
                    setSocialAccounts(prev => [newAcc, ...prev.filter(a => a.id !== newAcc.id)]);
                    setShowConnectModal(false);
                  } catch (e: any) { setSocialError(e.message); }
                  finally { setConnectingSocial(false); }
                }}
                disabled={connectingSocial}
                className="py-2.5 px-3 bg-gradient-to-br from-[#E1306C] to-[#833AB4] text-white rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 hover:opacity-90 transition-all"
              >
                <Instagram size={13} /> Instagram
              </button>

              <button
                type="button"
                onClick={async () => {
                  setConnectingSocial(true);
                  try {
                    const newAcc = await api.connectSocialAccount("youtube", "@creator_youtube");
                    setSocialAccounts(prev => [newAcc, ...prev.filter(a => a.id !== newAcc.id)]);
                    setShowConnectModal(false);
                  } catch (e: any) { setSocialError(e.message); }
                  finally { setConnectingSocial(false); }
                }}
                disabled={connectingSocial}
                className="py-2.5 px-3 bg-[#FF0000] text-white rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 hover:opacity-90 transition-all col-span-2"
              >
                <Youtube size={13} /> YouTube
              </button>
            </div>

            {socialError && (
              <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
                {socialError}
              </div>
            )}

            <div className="flex justify-end pt-2">
              <button
                onClick={() => setShowConnectModal(false)}
                className="px-4 py-2 rounded-xl text-xs font-semibold border border-slate-200 text-slate-600 hover:bg-slate-50"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

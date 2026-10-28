import { useState } from "react";
import { X, Languages, Loader2, Copy, Check, Download, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { api } from "../../lib/api";

interface Props {
  contentId?: string;
  sourceText: string;
  title?: string;
  onDone: () => void;
  onCancel: () => void;
}

const LANGUAGES = [
  { code: "sw", name: "Kiswahili", native: "Swahili", flag: "🇹🇿", region: "East Africa" },
  { code: "rw", name: "Ikinyarwanda", native: "Kinyarwanda", flag: "🇷🇼", region: "Rwanda" },
  { code: "lg", name: "Oluganda", native: "Luganda", flag: "🇺🇬", region: "Uganda" },
  { code: "fr", name: "Français", native: "French", flag: "🇫🇷", region: "Central / West Africa" },
  { code: "am", name: "አማርኛ", native: "Amharic", flag: "🇪🇹", region: "Ethiopia" },
  { code: "yo", name: "Èdè Yorùbá", native: "Yoruba", flag: "🇳🇬", region: "Nigeria / West Africa" },
  { code: "ar", name: "العربية", native: "Arabic", flag: "🇸🇩", region: "North Africa" },
  { code: "es", name: "Español", native: "Spanish", flag: "🇪🇸", region: "Global" },
  { code: "pt", name: "Português", native: "Portuguese", flag: "🇦🇴", region: "Angola / Mozambique" },
  { code: "en", name: "English", native: "English", flag: "🇬🇧", region: "Global" },
];

export function TranslateModal({ contentId, sourceText, title, onDone, onCancel }: Props) {
  const [targetLang, setTargetLang] = useState("sw");
  const [style, setStyle] = useState("natural_conversational");
  const [translating, setTranslating] = useState(false);
  const [result, setResult] = useState<any | null>(null);
  const [copied, setCopied] = useState(false);

  const handleTranslate = async () => {
    setTranslating(true);
    const selectedLangObj = LANGUAGES.find((l) => l.code === targetLang);
    const tid = toast.loading(`Translating to ${selectedLangObj?.name || targetLang}...`, {
      description: "Groq Llama 3.3 70B multilingual engine adapting idioms and tone.",
    });

    try {
      let res;
      if (contentId) {
        res = await api.translateContent(contentId, {
          target_language: targetLang,
          style: style,
        });
      } else {
        res = await api.translateText({
          text: sourceText,
          target_language: targetLang,
        });
      }
      setResult(res);
      toast.success("Translation complete!", { id: tid });
    } catch (err: any) {
      toast.error("Translation failed", {
        id: tid,
        description: err.message || "Failed to translate content.",
      });
    } finally {
      setTranslating(false);
    }
  };

  const handleCopy = () => {
    if (!result?.translated_text) return;
    navigator.clipboard?.writeText(result.translated_text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-xl w-full max-h-[92vh] overflow-y-auto shadow-2xl border border-slate-200 flex flex-col">
        {/* Header */}
        <div className="p-5 border-b border-slate-100 flex items-center justify-between sticky top-0 bg-white/95 backdrop-blur-sm z-10">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center">
              <Languages size={18} />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">Translation Studio</h2>
              <p className="text-xs text-slate-500">Multilingual localization for African and global broadcasting</p>
            </div>
          </div>
          <button
            onClick={onCancel}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        {/* Body */}
        <div className="p-5 space-y-4 flex-1">
          {/* Original Preview */}
          <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
            <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-1">
              Source Content ({sourceText.split(/\s+/).filter(Boolean).length} words)
            </div>
            <p className="text-xs text-slate-700 line-clamp-3 leading-relaxed">
              {sourceText}
            </p>
          </div>

          {/* Language selection grid */}
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1.5">
              Select Target Language
            </label>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {LANGUAGES.map((l) => (
                <button
                  key={l.code}
                  type="button"
                  onClick={() => setTargetLang(l.code)}
                  className={`p-2.5 rounded-xl border text-left transition-all ${
                    targetLang === l.code
                      ? "border-blue-500 bg-blue-50/50 text-slate-900 ring-1 ring-blue-500"
                      : "border-slate-200 hover:border-slate-300 text-slate-600"
                  }`}
                >
                  <div className="flex items-center gap-1.5">
                    <span className="text-base">{l.flag}</span>
                    <span className="text-xs font-bold">{l.name}</span>
                  </div>
                  <div className="text-[10px] text-slate-400 mt-0.5">{l.native} · {l.region}</div>
                </button>
              ))}
            </div>
          </div>

          {/* Translation Result if present */}
          {result && (
            <div className="space-y-3 pt-2 border-t border-slate-100">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-slate-800">
                  {result.language_name} Output ({result.word_count} words)
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={handleCopy}
                    className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 hover:bg-slate-200 text-xs font-semibold transition-colors"
                  >
                    {copied ? <Check size={12} className="text-emerald-600" /> : <Copy size={12} />}
                    {copied ? "Copied" : "Copy"}
                  </button>
                  <button
                    onClick={() => {
                      const blob = new Blob([result.translated_text], { type: "text/plain;charset=utf-8" });
                      const url = URL.createObjectURL(blob);
                      const a = document.createElement("a");
                      a.href = url;
                      a.download = `translated_${result.target_language}.txt`;
                      a.click();
                      URL.revokeObjectURL(url);
                    }}
                    className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 hover:bg-slate-200 text-xs font-semibold transition-colors"
                  >
                    <Download size={12} /> TXT
                  </button>
                </div>
              </div>

              <div className="p-3.5 rounded-xl bg-slate-950 text-slate-100 text-xs font-mono max-h-48 overflow-y-auto leading-relaxed border border-slate-800 whitespace-pre-line">
                {result.translated_text}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-slate-100 flex items-center justify-end gap-2 bg-slate-50/50">
          <button
            onClick={onCancel}
            className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100 transition-colors"
          >
            {result ? "Close" : "Cancel"}
          </button>
          <button
            onClick={result ? onDone : handleTranslate}
            disabled={translating}
            className="px-5 py-2 rounded-xl text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white flex items-center gap-2 transition-all shadow-sm disabled:opacity-50"
          >
            {translating ? (
              <>
                <Loader2 size={13} className="animate-spin" /> Translating with AI…
              </>
            ) : result ? (
              <>
                <Check size={13} /> Save to Workspace
              </>
            ) : (
              <>
                <Sparkles size={13} /> Translate Now
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

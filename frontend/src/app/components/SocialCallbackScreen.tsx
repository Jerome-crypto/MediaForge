import { useEffect, useState } from "react";
import { NavigateFn } from "../App";
import { CheckCircle2, AlertCircle, Loader2, FolderOpen } from "lucide-react";
import { api } from "../../lib/api";

interface Props {
  navigate: NavigateFn;
  params?: any;
}

const PLATFORM_LABELS: Record<string, string> = {
  linkedin: "LinkedIn",
  twitter: "X (Twitter)",
  facebook: "Facebook",
  instagram: "Instagram",
  youtube: "YouTube",
};

export function SocialCallbackScreen({ navigate, params }: Props) {
  const [status, setStatus] = useState<"loading" | "success" | "error">("loading");
  const [message, setMessage] = useState("");
  const [platform, setPlatform] = useState("");

  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search);
    const code = urlParams.get("code");
    const plat = urlParams.get("platform") || params?.platform || "";
    const error = urlParams.get("error");

    setPlatform(plat);

    if (error) {
      setStatus("error");
      setMessage(`Authorization was denied or cancelled on ${PLATFORM_LABELS[plat] || plat}.`);
      return;
    }

    if (!code) {
      setStatus("error");
      setMessage("No authorization code received. Please try connecting again.");
      return;
    }

    (async () => {
      try {
        await api.completeSocialOAuthCallback(plat, code);
        setStatus("success");
        setMessage(`${PLATFORM_LABELS[plat] || plat} account connected successfully!`);
        setTimeout(() => {
          // Try to close popup first, fallback to navigate
          if (window.opener) {
            window.opener.postMessage({ type: "SOCIAL_CONNECTED", platform: plat }, "*");
            window.close();
          } else {
            navigate("dashboard");
          }
        }, 2000);
      } catch (err: any) {
        setStatus("error");
        setMessage(err.message || "Failed to connect account. Please try again.");
      }
    })();
  }, []);

  const platformLabel = PLATFORM_LABELS[platform] || platform || "Social Media";

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center p-6" style={{ fontFamily: "'Inter', sans-serif" }}>
      <div className="w-full max-w-sm">
        <div className="flex items-center justify-center gap-2 mb-8">
          <div className="w-8 h-8 rounded-lg bg-emerald-700 flex items-center justify-center text-white">
            <FolderOpen className="w-4 h-4" />
          </div>
          <span className="font-bold text-lg text-white">MediaForge</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-2xl text-center">
          {status === "loading" && (
            <>
              <div className="flex justify-center mb-4">
                <Loader2 className="w-12 h-12 text-emerald-500 animate-spin" />
              </div>
              <h2 className="text-lg font-bold text-white mb-2">Connecting {platformLabel}…</h2>
              <p className="text-slate-400 text-sm">Verifying authorization and saving your account.</p>
            </>
          )}

          {status === "success" && (
            <>
              <div className="flex justify-center mb-4">
                <CheckCircle2 className="w-12 h-12 text-emerald-500" />
              </div>
              <h2 className="text-lg font-bold text-white mb-2">Connected!</h2>
              <p className="text-slate-400 text-sm">{message}</p>
              <p className="text-slate-600 text-xs mt-4">Redirecting you back…</p>
            </>
          )}

          {status === "error" && (
            <>
              <div className="flex justify-center mb-4">
                <AlertCircle className="w-12 h-12 text-red-500" />
              </div>
              <h2 className="text-lg font-bold text-white mb-2">Connection Failed</h2>
              <p className="text-slate-400 text-sm mb-6">{message}</p>
              <button
                onClick={() => navigate("dashboard")}
                className="w-full py-3 rounded-xl text-sm font-semibold bg-emerald-700 hover:bg-emerald-600 text-white"
              >
                Back to Dashboard
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

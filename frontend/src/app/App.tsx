import { useEffect, useState } from "react";
import { WelcomeScreen } from "./components/WelcomeScreen";
import { AuthScreens } from "./components/AuthScreens";
import { Layout } from "./components/Layout";
import { Dashboard } from "./components/Dashboard";
import { CreateProjectWizard } from "./components/CreateProjectWizard";
import { GenerationScreen } from "./components/GenerationScreen";
import { ProjectWorkspace } from "./components/ProjectWorkspace";
import { ProjectLibrary } from "./components/ProjectLibrary";
import { VoiceStudio } from "./components/VoiceStudio";
import { TemplateLibrary } from "./components/TemplateLibrary";
import { NotificationsScreen } from "./components/NotificationsScreen";
import { ProfileScreen } from "./components/ProfileScreen";
import { AISettingsScreen } from "./components/AISettingsScreen";
import { ResetPasswordScreen } from "./components/ResetPasswordScreen";
import { SocialCallbackScreen } from "./components/SocialCallbackScreen";
import { SocialHub } from "./components/SocialHub";
import { AIVideoStudio } from "./components/AIVideoStudio";
import { api } from "../lib/api";
import { clearTokens, getAccessToken, setUnauthorizedHandler } from "../lib/auth";
import type { User } from "../lib/types";

export type Screen =
  | "welcome" | "signin" | "signup"
  | "dashboard" | "create" | "generating" | "workspace"
  | "library" | "voices" | "templates" | "notifications" | "profile" | "ai-settings"
  | "social-hub" | "video-studio"
  | "reset-password" | "social-callback";

export type NavigateFn = (screen: Screen, params?: any) => void;

const authScreens: Screen[] = [
  "dashboard", "create", "generating", "workspace",
  "library", "voices", "templates", "notifications", "profile", "ai-settings",
  "social-hub", "video-studio",
];

function getActiveTab(screen: Screen): string {
  if (screen === "dashboard")   return "dashboard";
  if (screen === "library")     return "library";
  if (screen === "social-hub")  return "social-hub";
  if (screen === "video-studio")return "video-studio";
  if (screen === "create" || screen === "generating" || screen === "workspace") return "create";
  if (screen === "templates")   return "templates";
  if (screen === "voices")      return "voices";
  if (screen === "ai-settings") return "ai-settings";
  if (screen === "profile" || screen === "notifications") return "profile";
  return "dashboard";
}

function detectInitialScreen(): { screen: Screen; params: any } {
  const path = window.location.pathname;
  const search = new URLSearchParams(window.location.search);

  if (path.includes("reset-password") || search.get("token")) {
    return { screen: "reset-password", params: { token: search.get("token") } };
  }
  if (path.includes("social-callback")) {
    return {
      screen: "social-callback",
      params: {
        platform: search.get("platform"),
        code: search.get("code"),
      },
    };
  }
  return { screen: "welcome", params: null };
}

export default function App() {
  const initial = detectInitialScreen();
  const [screen, setScreen] = useState<Screen>(initial.screen);
  const [params, setParams] = useState<any>(initial.params);
  const [user, setUser] = useState<User | null>(null);
  const [authReady, setAuthReady] = useState(false);

  useEffect(() => {
    // Register global handler: if refresh fails → force sign-in without 401 flood
    setUnauthorizedHandler(() => {
      setUser(null);
      setScreen("signin");
      setParams(null);
    });

    const token = getAccessToken();
    if (!token) {
      setAuthReady(true);
      return;
    }
    api.getMe()
      .then((me) => {
        setUser(me);
        // Only redirect to dashboard if on an auth-only screen
        if (screen === "welcome" || screen === "signin" || screen === "signup") {
          setScreen("dashboard");
        }
      })
      .catch(() => {
        clearTokens();
        setUser(null);
      })
      .finally(() => setAuthReady(true));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const navigate: NavigateFn = (newScreen, newParams = null) => {
    if (authScreens.includes(newScreen) && !user) {
      setScreen("signin");
      setParams(null);
      return;
    }
    setScreen(newScreen);
    setParams(newParams);
  };

  const handleAuthSuccess = (me: User) => {
    setUser(me);
    setScreen("dashboard");
    setParams(null);
  };

  const handleLogout = async () => {
    await api.logout(); // blacklists the JWT server-side
    setUser(null);
    setScreen("welcome");
    setParams(null);
  };


  if (!authReady && getAccessToken()) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: "#F8FAFC", fontFamily: "'Inter', sans-serif" }}>
        <p style={{ color: "#64748B", fontSize: "14px" }}>Loading…</p>
      </div>
    );
  }

  // Screens that bypass the layout wrapper (fullscreen)
  if (screen === "welcome") return <WelcomeScreen navigate={navigate} />;
  if (screen === "signin") return <AuthScreens mode="signin" navigate={navigate} onAuthSuccess={handleAuthSuccess} />;
  if (screen === "signup") return <AuthScreens mode="signup" navigate={navigate} onAuthSuccess={handleAuthSuccess} />;
  if (screen === "reset-password") return <ResetPasswordScreen navigate={navigate} params={params} />;
  if (screen === "social-callback") return <SocialCallbackScreen navigate={navigate} params={params} />;

  return (
    <Layout navigate={navigate} activeTab={getActiveTab(screen)} user={user} onLogout={handleLogout}>
      {screen === "dashboard"     && <Dashboard navigate={navigate} user={user} />}
      {screen === "create"        && <CreateProjectWizard navigate={navigate} params={params} />}
      {screen === "generating"    && <GenerationScreen navigate={navigate} params={params} />}
      {screen === "workspace"     && <ProjectWorkspace navigate={navigate} params={params} />}
      {screen === "library"       && <ProjectLibrary navigate={navigate} />}
      {screen === "voices"        && <VoiceStudio navigate={navigate} />}
      {screen === "templates"     && <TemplateLibrary navigate={navigate} />}
      {screen === "ai-settings"   && <AISettingsScreen navigate={navigate} />}
      {screen === "notifications" && <NotificationsScreen navigate={navigate} />}
      {screen === "profile"       && <ProfileScreen navigate={navigate} user={user} onLogout={handleLogout} />}
      {screen === "social-hub"    && <SocialHub navigate={navigate} />}
      {screen === "video-studio"  && <AIVideoStudio navigate={navigate} />}
    </Layout>
  );
}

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
import { api } from "../lib/api";
import { clearTokens, getAccessToken } from "../lib/auth";
import type { User } from "../lib/types";

export type Screen =
  | "welcome" | "signin" | "signup"
  | "dashboard" | "create" | "generating" | "workspace"
  | "library" | "voices" | "templates" | "notifications" | "profile" | "ai-settings";

export type NavigateFn = (screen: Screen, params?: any) => void;

const authScreens: Screen[] = [
  "dashboard", "create", "generating", "workspace",
  "library", "voices", "templates", "notifications", "profile", "ai-settings",
];

function getActiveTab(screen: Screen): string {
  if (screen === "dashboard") return "dashboard";
  if (screen === "library") return "library";
  if (screen === "create" || screen === "generating" || screen === "workspace") return "create";
  if (screen === "templates") return "templates";
  if (screen === "voices") return "voices";
  if (screen === "ai-settings") return "ai-settings";
  if (screen === "profile" || screen === "notifications") return "profile";
  return "dashboard";
}

export default function App() {
  const [screen, setScreen] = useState<Screen>("welcome");
  const [params, setParams] = useState<any>(null);
  const [user, setUser] = useState<User | null>(null);
  const [authReady, setAuthReady] = useState(false);

  useEffect(() => {
    const token = getAccessToken();
    if (!token) {
      setAuthReady(true);
      return;
    }
    api.getMe()
      .then((me) => {
        setUser(me);
        if (authScreens.includes(screen) || screen === "welcome" || screen === "signin" || screen === "signup") {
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

  const handleLogout = () => {
    clearTokens();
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

  if (screen === "welcome") return <WelcomeScreen navigate={navigate} />;
  if (screen === "signin") return <AuthScreens mode="signin" navigate={navigate} onAuthSuccess={handleAuthSuccess} />;
  if (screen === "signup") return <AuthScreens mode="signup" navigate={navigate} onAuthSuccess={handleAuthSuccess} />;

  return (
    <Layout navigate={navigate} activeTab={getActiveTab(screen)}>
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
    </Layout>
  );
}

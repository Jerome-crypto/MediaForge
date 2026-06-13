import { useState } from "react";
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

export type Screen =
  | "welcome" | "signin" | "signup"
  | "dashboard" | "create" | "generating" | "workspace"
  | "library" | "voices" | "templates" | "notifications" | "profile";

export type NavigateFn = (screen: Screen, params?: any) => void;

const authScreens: Screen[] = [
  "dashboard", "create", "generating", "workspace",
  "library", "voices", "templates", "notifications", "profile",
];

function getActiveTab(screen: Screen): string {
  if (screen === "dashboard") return "dashboard";
  if (screen === "library") return "library";
  if (screen === "create" || screen === "generating" || screen === "workspace") return "create";
  if (screen === "templates") return "templates";
  if (screen === "profile" || screen === "voices" || screen === "notifications") return "profile";
  return "dashboard";
}

export default function App() {
  const [screen, setScreen] = useState<Screen>("welcome");
  const [params, setParams] = useState<any>(null);

  const navigate: NavigateFn = (newScreen, newParams = null) => {
    setScreen(newScreen);
    setParams(newParams);
  };

  // Unauthenticated screens
  if (screen === "welcome") return <WelcomeScreen navigate={navigate} />;
  if (screen === "signin") return <AuthScreens mode="signin" navigate={navigate} />;
  if (screen === "signup") return <AuthScreens mode="signup" navigate={navigate} />;

  // Authenticated: wrap in Layout
  return (
    <Layout navigate={navigate} activeTab={getActiveTab(screen)}>
      {screen === "dashboard"     && <Dashboard navigate={navigate} />}
      {screen === "create"        && <CreateProjectWizard navigate={navigate} />}
      {screen === "generating"    && <GenerationScreen navigate={navigate} params={params} />}
      {screen === "workspace"     && <ProjectWorkspace navigate={navigate} params={params} />}
      {screen === "library"       && <ProjectLibrary navigate={navigate} />}
      {screen === "voices"        && <VoiceStudio navigate={navigate} />}
      {screen === "templates"     && <TemplateLibrary navigate={navigate} />}
      {screen === "notifications" && <NotificationsScreen navigate={navigate} />}
      {screen === "profile"       && <ProfileScreen navigate={navigate} />}
    </Layout>
  );
}

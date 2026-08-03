import { clearTokens, getAccessToken, setAccessToken } from "./auth";
import type { AssetList, Project, ProjectList, TokenResponse, User } from "./types";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:5000/api/v1";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getAccessToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new ApiError(
      0,
      `Cannot reach the API at ${API_BASE}. Start the backend (port 5000) and check VITE_API_URL in frontend/.env.`,
    );
  }
  if (!response.ok) {
    let message = response.statusText;
    try {
      const body = await response.json();
      message = body.detail || body.message || message;
      if (Array.isArray(message)) {
        message = message.map((item: { msg?: string }) => item.msg || String(item)).join(", ");
      }
    } catch {
      /* ignore parse errors */
    }
    if (response.status === 401) {
      clearTokens();
    }
    throw new ApiError(response.status, String(message));
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  login(email: string, password: string): Promise<TokenResponse> {
    return request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }).then((data) => {
      setAccessToken(data.access_token);
      return data;
    });
  },

  register(name: string, email: string, password: string): Promise<User> {
    return request<User>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    });
  },

  getMe(): Promise<User> {
    return request<User>("/auth/me");
  },

  listProjects(limit = 50, offset = 0): Promise<ProjectList> {
    return request<ProjectList>(`/projects?limit=${limit}&offset=${offset}`);
  },

  createProject(title: string, description?: string): Promise<Project> {
    return request<Project>("/projects", {
      method: "POST",
      body: JSON.stringify({ title, description: description || null }),
    });
  },

  getProject(projectId: string): Promise<Project> {
    return request<Project>(`/projects/${projectId}`);
  },

  uploadAsset(projectId: string, file: File): Promise<unknown> {
    const form = new FormData();
    form.append("project_id", projectId);
    form.append("file", file);
    return request("/assets/upload", { method: "POST", body: form });
  },

  listProjectAssets(projectId: string): Promise<AssetList> {
    return request<AssetList>(`/assets/project/${projectId}`);
  },

  getAISettings(): Promise<{
    llm_provider_type: string;
    llm_base_url: string;
    llm_model: string;
    has_api_key: boolean;
    whisper_provider: string;
    available_providers: { id: string; name: string; badge: string }[];
    preset_models: Record<string, string[]>;
  }> {
    return request("/settings");
  },

  updateAISettings(data: {
    llm_provider_type?: string;
    llm_api_key?: string;
    llm_base_url?: string;
    llm_model?: string;
    whisper_provider?: string;
  }): Promise<any> {
    return request("/settings", {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  testAIConnection(): Promise<{
    success: boolean;
    message: string;
    provider: string;
    model: string;
  }> {
    return request("/settings/test", { method: "POST" });
  },

  getProjectContent(projectId: string): Promise<{ items: any[]; total: number }> {
    return request(`/content/project/${projectId}`);
  },

  getProjectTranscripts(projectId: string): Promise<{ items: any[]; total: number }> {
    return request(`/transcripts/project/${projectId}`);
  },

  generateContent(projectId: string, contentType: string, prompt?: string): Promise<any> {
    return request(`/projects/${projectId}/generate`, {
      method: "POST",
      body: JSON.stringify({ content_type: contentType, prompt }),
    });
  },

  generateProjectContent(projectId: string, contentType: string, prompt?: string): Promise<any> {
    return this.generateContent(projectId, contentType, prompt);
  },

  listGeneratedContent(projectId: string): Promise<{ items: any[]; total: number }> {
    return request(`/content/project/${projectId}`);
  },

  getGeneratedContent(contentId: string): Promise<any> {
    return request(`/content/${contentId}`);
  },

  updateProject(projectId: string, data: { title?: string; description?: string; status?: string }): Promise<import("./types").Project> {
    return request(`/projects/${projectId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  deleteProject(projectId: string): Promise<import("./types").Project> {
    return request(`/projects/${projectId}`, { method: "DELETE" });
  },


  // ── Video ─────────────────────────────────────────────────────────────────

  listProjectVideoRenders(projectId: string): Promise<{
    items: Array<{
      id: string;
      render_type: string;      // "final" | "preview"
      aspect_ratio: string;     // "16:9" | "9:16" | "1:1"
      resolution: string;       // "1080p" | "720p"
      format: string;
      duration_seconds: number;
      file_size: number;
      width: number;
      height: number;
      download_url: string;
    }>;
    total: number;
  }> {
    return request(`/videos/project/${projectId}`).then((res: any) => {
      // The API returns a list of VideoProjectResponse objects, each containing renders[].
      // Flatten all final renders from the latest video project.
      const items = res.items ?? [];
      const latest = items[0];
      if (!latest) return { items: [], total: 0 };
      const renders = (latest.renders ?? []) as any[];
      return { items: renders, total: renders.length };
    });
  },

  generateVideo(
    projectId: string,
    options: {
      story_id: string;
      template_type?: string;
      aspect_ratios?: string[];
      resolution?: string;
      narration_id?: string;
    }
  ): Promise<{ item: any; enqueued: boolean }> {
    return request("/videos/generate", {
      method: "POST",
      body: JSON.stringify({
        project_id: projectId,
        story_id: options.story_id,
        template_type: options.template_type ?? "documentary",
        aspect_ratios: options.aspect_ratios ?? ["16:9"],
        resolution: options.resolution ?? "1080p",
        narration_id: options.narration_id ?? null,
        background: false,
      }),
    });
  },

  trimAssetClip(
    assetId: string,
    startSeconds: number,
    endSeconds: number
  ): Promise<{
    clipped_asset_id: string;
    download_url: string;
    duration_seconds: number;
    file_size: number;
  }> {
    return request("/videos/clip-trim", {
      method: "POST",
      body: JSON.stringify({
        asset_id: assetId,
        start_seconds: startSeconds,
        end_seconds: endSeconds,
      }),
    });
  },

  // ── Voices & Audio ────────────────────────────────────────────────────────

  listVoices(): Promise<{ items: any[]; total: number }> {
    return request("/voices");
  },

  getVoicePreview(voiceId: string): Promise<{ voice: any; preview_url: string; duration_seconds: number }> {
    return request(`/voices/${voiceId}/preview`, { method: "POST" });
  },

  createCustomVoice(payload: {
    name: string;
    language?: string;
    gender?: string;
    description?: string;
    engine?: string;
    tone?: string;
  }): Promise<any> {
    return request("/voices/custom", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  listProjectPodcasts(projectId: string): Promise<{ items: any[]; total: number }> {
    return request(`/podcasts/project/${projectId}`);
  },

  listProjectNarrations(projectId: string): Promise<{ items: any[]; total: number }> {
    return request(`/narration/project/${projectId}`);
  },

  // ── Templates ─────────────────────────────────────────────────────────────

  listTemplates(category?: string, query?: string): Promise<import("./types").Template[]> {
    const params = new URLSearchParams();
    if (category && category !== "All") params.set("category", category);
    if (query) params.set("query", query);
    const qs = params.toString();
    return request(`/templates${qs ? `?${qs}` : ""}`);
  },

  getTemplate(templateId: string): Promise<import("./types").Template> {
    return request(`/templates/${templateId}`);
  },

  // ── Social Media & Direct Publishing ─────────────────────────────────────

  listSocialAccounts(): Promise<{ items: import("./types").SocialAccount[]; total: number }> {
    return request("/social/accounts");
  },

  connectSocialAccount(
    platform: string,
    handle: string,
    accountName?: string
  ): Promise<import("./types").SocialAccount> {
    return request("/social/connect", {
      method: "POST",
      body: JSON.stringify({ platform, handle, account_name: accountName }),
    });
  },

  disconnectSocialAccount(accountId: string): Promise<void> {
    return request(`/social/accounts/${accountId}`, { method: "DELETE" });
  },

  publishSocialContent(
    projectId: string,
    postText: string,
    accountIds: string[],
    contentId?: string,
    mediaUrl?: string,
    scheduledAt?: string | null
  ): Promise<{ publications: import("./types").SocialPublication[]; total_published: number }> {
    return request("/social/publish", {
      method: "POST",
      body: JSON.stringify({
        project_id: projectId,
        content_id: contentId || null,
        account_ids: accountIds,
        post_text: postText,
        media_url: mediaUrl || null,
        scheduled_at: scheduledAt || null,
      }),
    });
  },

  listProjectPublications(projectId: string): Promise<import("./types").SocialPublication[]> {
    return request(`/social/publications/project/${projectId}`);
  },

  listSocialQueue(): Promise<import("./types").SocialPublication[]> {
    return request("/social/queue");
  },

  getSocialOAuthUrl(platform: string): Promise<{ url: string; platform: string; client_id: string; redirect_uri: string }> {
    return request(`/social/oauth/${platform.toLowerCase()}/authorize`);
  },

  previewVoice(voiceId: string): Promise<{ voice: any; preview_url: string; duration_seconds: number }> {
    return request(`/voices/${voiceId}/preview`, { method: "POST" });
  },

  generateNarration(payload: { project_id: string; voice_id: string; text: string }): Promise<any> {
    return request("/narration/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getToken(): string | null {
    return getAccessToken();
  },
};

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

export function formatProjectDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function projectStatusLabel(status: string): string {
  if (status === "active") return "Active";
  if (status === "archived") return "Archived";
  return status.replace("_", " ");
}

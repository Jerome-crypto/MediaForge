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

  googleLogin(idToken: string): Promise<TokenResponse> {
    return request<TokenResponse>("/auth/google", {
      method: "POST",
      body: JSON.stringify({ id_token: idToken }),
    }).then((data) => {
      setAccessToken(data.access_token);
      return data;
    });
  },

  forgotPassword(email: string): Promise<{ message: string }> {
    return request("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },

  resetPassword(token: string, newPassword: string): Promise<{ message: string }> {
    return request("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({ token, new_password: newPassword }),
    });
  },

  getMe(): Promise<User> {
    return request<User>("/auth/me");
  },

  /** Blacklist the current access token server-side, then clear local storage. */
  async logout(): Promise<void> {
    try {
      await request<void>("/auth/logout", { method: "POST" });
    } catch {
      // Proceed with local clear even if server call fails
    }
    clearTokens();
  },

  updateProfile(name: string, email: string): Promise<User> {
    return request<User>("/auth/me", {
      method: "PATCH",
      body: JSON.stringify({ name: name || null, email: email || null }),
    });
  },

  getUserStorageStats(): Promise<{ used_bytes: number; used_gb: number; total_gb: number; file_count: number }> {
    return request<{ used_bytes: number; used_gb: number; total_gb: number; file_count: number }>("/assets/stats")
      .catch(() => ({ used_bytes: 0, used_gb: 0, total_gb: 10, file_count: 0 }));
  },

  deleteAsset(assetId: string): Promise<void> {
    return request(`/assets/${assetId}`, { method: "DELETE" });
  },

  listNotifications(): Promise<{ items: any[]; total: number }> {
    return request("/notifications");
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

  deleteContent(contentId: string): Promise<void> {
    return request(`/content/${contentId}`, { method: "DELETE" });
  },

  regenerateContent(contentId: string, promptOverride?: string): Promise<any> {
    return request("/content/regenerate", {
      method: "POST",
      body: JSON.stringify({ content_id: contentId, prompt_override: promptOverride || null }),
    });
  },

  generateStory(projectId: string, prompt?: string): Promise<any> {
    return request("/stories/generate", {
      method: "POST",
      body: JSON.stringify({ project_id: projectId, prompt: prompt || null }),
    });
  },

  listProjectStories(projectId: string): Promise<{ items: any[]; total: number }> {
    return request(`/stories/project/${projectId}`);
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

  cloneVoice(formData: FormData): Promise<any> {
    return request("/voices/clone", {
      method: "POST",
      body: formData,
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

  retryPublication(publicationId: string): Promise<import("./types").SocialPublication> {
    return request(`/social/publications/${publicationId}/retry`, { method: "POST" });
  },

  deletePublication(publicationId: string): Promise<void> {
    return request(`/social/publications/${publicationId}`, { method: "DELETE" });
  },

  listVideoEditPresets(): Promise<{ items: Array<{ id: string; name: string; description: string; target_aspect_ratio: string; remove_silence: boolean; color_grade: string }>; total: number }> {
    return request("/videos/ai-edit/presets");
  },

  startAIEdit(payload: {
    asset_id: string;
    preset_name?: string;
    target_aspect_ratio?: string;
    remove_silence?: boolean;
    color_grade?: string;
  }): Promise<{ job_id: string; status: string; progress: number; message: string }> {
    return request("/videos/ai-edit", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getAIEditJob(jobId: string): Promise<{
    job_id: string;
    asset_id: string;
    status: string;
    progress: number;
    message: string;
    output_asset_id?: string;
    output_download_url?: string;
    error_detail?: string;
  }> {
    return request(`/videos/ai-edit/${jobId}`);
  },

  getSocialOAuthUrl(platform: string): Promise<{ url: string; platform: string; client_id: string; redirect_uri: string }> {
    return request(`/social/oauth/${platform.toLowerCase()}/authorize`);
  },

  completeSocialOAuthCallback(platform: string, code: string, handle?: string): Promise<import("./types").SocialAccount> {
    return request("/social/oauth/callback", {
      method: "POST",
      body: JSON.stringify({ platform, code, handle: handle || null }),
    });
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

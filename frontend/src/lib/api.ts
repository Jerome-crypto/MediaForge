import {
  clearTokens,
  fireUnauthorized,
  getAccessToken,
  getRefreshToken,
  setAccessToken,
  setRefreshToken,
} from "./auth";
import type { AssetList, Project, ProjectList, TokenResponse, User } from "./types";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:5000/api/v1";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

// Tracks whether a token refresh is in-flight so concurrent 401s don't all
// race to call /auth/refresh at the same time.
let _refreshPromise: Promise<void> | null = null;

async function _doRefresh(): Promise<void> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    clearTokens();
    fireUnauthorized();
    throw new ApiError(401, "Session expired. Please sign in again.");
  }
  try {
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!res.ok) throw new Error("refresh failed");
    const data: TokenResponse = await res.json();
    setAccessToken(data.access_token);
    if (data.refresh_token) setRefreshToken(data.refresh_token);
  } catch {
    clearTokens();
    fireUnauthorized();
    throw new ApiError(401, "Session expired. Please sign in again.");
  }
}

async function request<T>(path: string, options: RequestInit = {}, _retry = true): Promise<T> {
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

  // ── Auto-refresh on 401 ──────────────────────────────────────────────────
  if (response.status === 401 && _retry) {
    // Ensure only one refresh runs at a time
    if (!_refreshPromise) {
      _refreshPromise = _doRefresh().finally(() => { _refreshPromise = null; });
    }
    await _refreshPromise;
    // Retry the original request once with the new token
    return request<T>(path, options, false);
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
      // Retry already failed — clear and redirect
      clearTokens();
      fireUnauthorized();
    }
    throw new ApiError(response.status, String(message));
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  /** Resolve relative storage/media URLs to the proper origin. */
  resolveMediaUrl(url?: string | null): string {
    if (!url) return "";
    if (url.startsWith("http://") || url.startsWith("https://") || url.startsWith("blob:")) {
      return url;
    }
    const origin = API_BASE.replace(/\/api\/v1\/?$/, "");
    return `${origin}${url.startsWith("/") ? "" : "/"}${url}`;
  },

  login(email: string, password: string): Promise<TokenResponse> {
    return request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }).then((data) => {
      setAccessToken(data.access_token);
      if (data.refresh_token) setRefreshToken(data.refresh_token);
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
      if (data.refresh_token) setRefreshToken(data.refresh_token);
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

  async uploadAssetDirect(projectId: string, file: File): Promise<any> {
    try {
      const ticket = await request<{
        asset_id: string;
        project_id: string;
        storage_path: string;
        upload_url: string;
        http_method: string;
        headers: Record<string, string>;
      }>("/assets/presigned-upload", {
        method: "POST",
        body: JSON.stringify({
          project_id: projectId,
          filename: file.name,
          content_type: file.type || "application/octet-stream",
          size_bytes: file.size,
        }),
      });

      const uploadRes = await fetch(ticket.upload_url, {
        method: ticket.http_method || "PUT",
        headers: ticket.headers || { "Content-Type": file.type || "application/octet-stream" },
        body: file,
      });

      if (!uploadRes.ok) {
        throw new Error(`Direct upload failed with status ${uploadRes.status}`);
      }

      return await request("/assets/confirm-upload", {
        method: "POST",
        body: JSON.stringify({
          asset_id: ticket.asset_id,
          project_id: ticket.project_id,
          file_name: file.name,
          original_filename: file.name,
          mime_type: file.type || "application/octet-stream",
          storage_path: ticket.storage_path,
          size: file.size,
        }),
      });
    } catch {
      // Graceful fallback to streaming multipart endpoint if direct upload fails
      const form = new FormData();
      form.append("project_id", projectId);
      form.append("file", file);
      return request("/assets/upload", { method: "POST", body: form });
    }
  },

  uploadAsset(projectId: string, file: File): Promise<unknown> {
    return this.uploadAssetDirect(projectId, file);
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
    voicebox_base_url?: string;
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
    voicebox_base_url?: string;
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

  listProjectTranscripts(projectId: string): Promise<{ items: any[]; total: number }> {
    return request(`/transcripts/project/${projectId}`);
  },

  requestTranscription(projectId: string, assetId: string): Promise<{ items: any[]; total: number }> {
    return request(`/transcripts/asset/${assetId}`).catch(() => request(`/transcripts/project/${projectId}`));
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

  generateStory(
    payload:
      | string
      | {
          project_id?: string | null;
          knowledge_record_id?: string | null;
          story_types?: string[];
          story_type?: string;
          audience?: string;
          framework_type?: string;
          supplemental_text?: string;
          prompt?: string;
          background?: boolean;
        },
    prompt?: string
  ): Promise<any> {
    if (typeof payload === "string") {
      return request("/stories/generate", {
        method: "POST",
        body: JSON.stringify({ project_id: payload, prompt: prompt || null }),
      });
    }
    return request("/stories/generate", {
      method: "POST",
      body: JSON.stringify({
        project_id: payload.project_id || null,
        knowledge_record_id: payload.knowledge_record_id || null,
        story_type: payload.story_type || "impact_story",
        story_types: payload.story_types || (payload.story_type ? [payload.story_type] : ["impact_story"]),
        audience: payload.audience || "general",
        framework_type: payload.framework_type || "heros_journey",
        supplemental_text: payload.supplemental_text || payload.prompt || null,
        background: payload.background ?? false,
      }),
    });
  },

  listProjectStories(projectId: string): Promise<{ items: any[]; total: number }> {
    return request(`/stories/project/${projectId}`);
  },

  listStories(projectId: string): Promise<{ items: any[]; total: number }> {
    return this.listProjectStories(projectId);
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

  getContentExportUrl(contentId: string, format: string = "txt"): string {
    return `${API_BASE}/content/${contentId}/export?format=${encodeURIComponent(format)}`;
  },

  generateVideo(
    projectId: string,
    options: {
      story_id: string;
      template_type?: string;
      aspect_ratios?: string[];
      resolution?: string;
      narration_id?: string;
      background?: boolean;
    }
  ): Promise<{ item: any; enqueued: boolean }> {
    const ratios = (options.aspect_ratios ?? ["16_9"]).map(r => r.replace(":", "_"));
    return request("/videos/generate", {
      method: "POST",
      body: JSON.stringify({
        project_id: projectId,
        story_id: options.story_id,
        template_type: options.template_type ?? "project_showcase",
        aspect_ratios: ratios,
        resolution: options.resolution ?? "1080p",
        narration_id: options.narration_id ?? null,
        background: options.background ?? false,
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

  generateClips(
    projectId: string,
    options?: {
      assetId?: string;
      preset?: string;
      maxClips?: number;
      minDurationS?: number;
      maxDurationS?: number;
    }
  ): Promise<{
    clips: Array<{
      asset_id: string;
      file_name: string;
      title: string;
      reason: string;
      start_seconds: number;
      end_seconds: number;
      duration_seconds: number;
      download_url: string;
      file_size: number;
      aspect_ratio: string;
      captions_burned: number;
    }>;
    total: number;
  }> {
    return request("/videos/generate-clips", {
      method: "POST",
      body: JSON.stringify({
        project_id: projectId,
        asset_id: options?.assetId || null,
        preset: options?.preset || "social_reel",
        max_clips: options?.maxClips || 3,
        min_duration_s: options?.minDurationS || 20,
        max_duration_s: options?.maxDurationS || 55,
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

  getVoiceAudioPreviewUrl(voiceId: string): string {
    return `${API_BASE}/voices/${voiceId}/audio-preview`;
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

  getVoiceCapabilities(): Promise<{
    cloning_available: boolean;
    cloning_provider: string | null;
    cloning_is_free: boolean;
  }> {
    return request("/voices/capabilities");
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

  listVideoEditPresets(): Promise<{ presets: Array<{ name: string; display_name: string; description: string; default_aspect_ratio: string; target_lufs: number }> }> {
    return request("/videos/ai-edit/presets");
  },

  startAIEdit(payload: {
    asset_id?: string;
    asset_ids?: string[];
    preset: string;
    remove_silences?: boolean;
    prune_retakes?: boolean;
    apply_bg_blur?: boolean;
    target_aspect_ratio?: string;
    brand_caption_colour?: string;
    caption_style?: string;
    music_mood?: string;
    music_volume?: number;
    motion_graphics?: {
      title?: string;
      speaker_name?: string;
      speaker_role?: string;
      accent_colour?: string;
      show_intro?: boolean;
      show_lower_third?: boolean;
    };
  }): Promise<{
    job_id: string;
    status: string;
    preset: string;
    progress_percent: number;
    edited_asset_id?: string;
    download_url?: string;
    error_message?: string;
  }> {
    return request("/videos/ai-edit", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getAIEditJob(jobId: string): Promise<{
    job_id: string;
    status: string;
    preset: string;
    progress_percent: number;
    edited_asset_id?: string;
    download_url?: string;
    processing_seconds?: number;
    silences_removed?: number;
    retakes_pruned?: number;
    captions_generated?: number;
    error_message?: string;
  }> {
    return request(`/videos/ai-edit/${jobId}`);
  },

  /**
   * Poll an AI Video edit job until it reaches a terminal state (completed / failed).
   * Uses exponential backoff: 3s → 5s → 8s → 13s → ... up to 20s max interval.
   * Throws an ApiError if the job fails or exceeds maxAttempts.
   */
  async pollAIEditJob(
    jobId: string,
    onProgress?: (pct: number) => void,
    maxAttempts = 120,
  ): Promise<{
    job_id: string;
    status: string;
    preset: string;
    progress_percent: number;
    edited_asset_id?: string;
    download_url?: string;
    processing_seconds?: number;
    silences_removed?: number;
    retakes_pruned?: number;
    captions_generated?: number;
  }> {
    let delay = 3000;
    for (let attempt = 0; attempt < maxAttempts; attempt++) {
      await new Promise((r) => setTimeout(r, delay));
      delay = Math.min(delay + 2000, 20000);
      const job = await this.getAIEditJob(jobId);
      if (onProgress) onProgress(job.progress_percent ?? 0);
      if (job.status === "completed") return job;
      if (job.status === "failed") {
        throw new ApiError(500, job.error_message || "AI Video edit job failed");
      }
    }
    throw new ApiError(408, "AI Video edit job timed out — check Dramatiq worker logs.");
  },

  /** Request a presigned PUT URL for direct-to-storage upload (no RAM on the server). */
  getPresignedUploadUrl(params: {
    projectId: string;
    filename: string;
    contentType: string;
    sizeBytes: number;
  }): Promise<{
    asset_id: string;
    project_id: string;
    storage_path: string;
    upload_url: string;
    http_method: string;
    headers: Record<string, string>;
  }> {
    return request("/assets/presigned-upload", {
      method: "POST",
      body: JSON.stringify({
        project_id: params.projectId,
        filename: params.filename,
        content_type: params.contentType,
        size_bytes: params.sizeBytes,
      }),
    });
  },

  /** Register an asset record after the browser finishes a direct storage upload. */
  confirmUpload(params: {
    assetId: string;
    projectId: string;
    fileName: string;
    originalFilename: string;
    mimeType: string;
    storagePath: string;
    size: number;
  }): Promise<import("./types").Asset> {
    return request("/assets/confirm-upload", {
      method: "POST",
      body: JSON.stringify({
        asset_id: params.assetId,
        project_id: params.projectId,
        file_name: params.fileName,
        original_filename: params.originalFilename,
        mime_type: params.mimeType,
        storage_path: params.storagePath,
        size: params.size,
      }),
    });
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

  generateNarration(payload: {
    project_id: string;
    voice_id: string;
    source_type?: string;
    narration_style?: string;
    custom_text?: string;
    story_id?: string | null;
    podcast_id?: string | null;
    generated_content_id?: string | null;
    output_formats?: string[];
    background?: boolean;
  }): Promise<any> {
    return request("/narration/generate", {
      method: "POST",
      body: JSON.stringify({
        project_id: payload.project_id,
        voice_id: payload.voice_id,
        source_type: payload.source_type || "custom_text",
        narration_style: payload.narration_style || "normal",
        custom_text: payload.custom_text || null,
        story_id: payload.story_id || null,
        podcast_id: payload.podcast_id || null,
        generated_content_id: payload.generated_content_id || null,
        output_formats: payload.output_formats || ["wav", "mp3"],
        background: payload.background ?? true,
      }),
    });
  },

  listPodcasts(projectId: string): Promise<{ items: any[]; total: number }> {
    return request(`/podcasts/project/${projectId}`);
  },

  generatePodcast(payload: {
    knowledge_record_id?: string | null;
    project_id?: string | null;
    podcast_format?: string;
    audience?: string;
    template_type?: string;
    story_id?: string | null;
    supplemental_text?: string;
    background?: boolean;
  }): Promise<any> {
    return request("/podcasts/generate", {
      method: "POST",
      body: JSON.stringify({
        knowledge_record_id: payload.knowledge_record_id || null,
        project_id: payload.project_id || null,
        podcast_format: payload.podcast_format || "solo_host",
        audience: payload.audience || "general",
        template_type: payload.template_type || "educational",
        story_id: payload.story_id || null,
        supplemental_text: payload.supplemental_text || null,
        background: payload.background ?? false,
      }),
    });
  },

  synthesizePodcastAudio(
    podcastId: string,
    options?: {
      voice_overrides?: Record<string, string>;
      include_music?: boolean;
      music_theme?: string;
    }
  ): Promise<{
    podcast_id: string;
    narration_id: string;
    download_url: string;
    duration_seconds: number;
    file_size: number;
    status: string;
    segments_rendered: number;
  }> {
    return request(`/podcasts/${podcastId}/synthesize-audio`, {
      method: "POST",
      body: JSON.stringify(options || {}),
    });
  },

  generateThumbnail(
    projectId: string,
    payload: {
      asset_id?: string | null;
      title: string;
      subtitle?: string | null;
      badge_text?: string | null;
      aspect_ratio?: "16:9" | "9:16" | "1:1";
      style?: "bold_yellow" | "clean_white" | "neon_cyber" | "minimal_dark";
      timestamp_seconds?: number | null;
    }
  ): Promise<{
    asset_id: string;
    project_id: string;
    download_url: string;
    aspect_ratio: string;
    width: number;
    height: number;
    file_size: number;
    title: string;
    file_name: string;
  }> {
    return request(`/projects/${projectId}/generate-thumbnail`, {
      method: "POST",
      body: JSON.stringify({ ...payload, project_id: projectId }),
    });
  },

  translateContent(
    contentId: string,
    payload: {
      target_language: string;
      style?: string | null;
      custom_instructions?: string | null;
    }
  ): Promise<{
    id: string;
    generated_content_id: string;
    target_language: string;
    language_name: string;
    original_text: string;
    translated_text: string;
    word_count: number;
  }> {
    return request(`/content/${contentId}/translate`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  translateText(
    payload: {
      text: string;
      target_language: string;
      content_type?: string;
      project_id?: string | null;
    }
  ): Promise<{
    target_language: string;
    language_name: string;
    original_text: string;
    translated_text: string;
    word_count: number;
  }> {
    return request(`/content/translate-text`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getBrandProfile(): Promise<{
    id: string;
    user_id: string;
    name: string;
    tagline?: string | null;
    tone_of_voice: string;
    primary_color: string;
    secondary_color: string;
    hashtags?: string | null;
    guidelines?: string | null;
    intro_text?: string | null;
    outro_text?: string | null;
    logo_storage_path?: string | null;
    logo_url?: string | null;
    is_default: boolean;
  }> {
    return request("/brands/me");
  },

  updateBrandProfile(payload: {
    name?: string;
    tagline?: string | null;
    tone_of_voice?: string;
    primary_color?: string;
    secondary_color?: string;
    hashtags?: string | null;
    guidelines?: string | null;
    intro_text?: string | null;
    outro_text?: string | null;
  }): Promise<{
    id: string;
    user_id: string;
    name: string;
    tagline?: string | null;
    tone_of_voice: string;
    primary_color: string;
    secondary_color: string;
    hashtags?: string | null;
    guidelines?: string | null;
    intro_text?: string | null;
    outro_text?: string | null;
    logo_storage_path?: string | null;
    logo_url?: string | null;
    is_default: boolean;
  }> {
    return request("/brands/me", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },




  deleteVoice(voiceId: string): Promise<void> {
    return request(`/voices/${voiceId}`, { method: "DELETE" });
  },

  /**
   * Instantly synthesize arbitrary text with a given voice.
   * Returns a Blob URL usable by an <audio> element for in-app playback.
   */
  async narrateTextQuick(voiceId: string, text: string): Promise<string> {
    const token = getAccessToken();
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (token) headers["Authorization"] = `Bearer ${token}`;
    const res = await fetch(`${API_BASE}/voices/${voiceId}/narrate-text`, {
      method: "POST",
      headers,
      body: JSON.stringify({ text }),
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new ApiError(res.status, body.detail || "Narration failed");
    }
    const blob = await res.blob();
    return URL.createObjectURL(blob);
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

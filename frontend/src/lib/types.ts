export interface User {
  id: string;
  name: string;
  email: string;
  role: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface Project {
  id: string;
  owner_id: string;
  title: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ProjectList {
  items: Project[];
  total: number;
  limit: number;
  offset: number;
}

export interface Asset {
  id: string;
  project_id: string;
  file_name: string;
  original_filename: string;
  file_type: string;
  mime_type: string;
  size: number;
  download_url: string | null;
  created_at: string;
}

export interface AssetList {
  items: Asset[];
  total: number;
}

export interface SocialAccount {
  id: string;
  user_id: string;
  platform: string;       // "facebook" | "linkedin" | "twitter" | "instagram" | "youtube"
  account_name: string;
  handle: string;
  status: string;
  avatar_url?: string | null;
  created_at: string;
}

export interface SocialPublication {
  id: string;
  project_id: string;
  content_id?: string | null;
  social_account_id: string;
  platform: string;
  post_text: string;
  post_url?: string | null;
  status: string;
  scheduled_at?: string | null;
  published_at: string;
}

export interface Voice {
  id: string;
  name: string;
  language: string;
  gender: string | null;
  description: string | null;
  engine: string;
  engine_voice_id: string;
  profile_type: string;
  sample_path: string | null;
  status: string;
  preview_url: string | null;
}

export interface Template {
  id: string;
  title: string;
  category: string;
  description: string;
  emoji: string;
  uses: number;
  estimated_time: string;
  suggested_content_type: string;
  suggested_style: string;
  default_prompt: string;
  default_aspect_ratio: string;
  default_voice_tone: string;
}


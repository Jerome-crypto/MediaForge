const ACCESS_TOKEN_KEY = "mediaforge_access_token";
const REFRESH_TOKEN_KEY = "mediaforge_refresh_token";

export function getAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function setAccessToken(token: string): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, token);
}

export function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function setRefreshToken(token: string): void {
  localStorage.setItem(REFRESH_TOKEN_KEY, token);
}

export function clearTokens(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

export function isAuthenticated(): boolean {
  return Boolean(getAccessToken());
}

// ── Global unauthorized handler ─────────────────────────────────────────────
// App.tsx registers this once at startup. When a non-retryable 401 is
// received (i.e., refresh also fails), this fires to redirect to sign-in.
let _onUnauthorized: (() => void) | null = null;

export function setUnauthorizedHandler(fn: () => void): void {
  _onUnauthorized = fn;
}

export function fireUnauthorized(): void {
  _onUnauthorized?.();
}

/** The browser uses the origin-relative API proxy; server renders use the internal API address. */
export function apiBaseUrl(): string {
  if (typeof window !== 'undefined') return window.location.origin;
  return process.env.API_INTERNAL_URL ?? 'http://127.0.0.1:8000';
}

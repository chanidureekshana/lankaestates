// The access token lives in memory only: never in localStorage or sessionStorage (pack 8.4).
// A page reload loses it; the refresh cookie then restores the session (Task 12).
let accessToken: string | null = null;

function assertBrowser(): void {
  if (typeof window === 'undefined') {
    // Module state on the server is shared between every visitor, so a token stored there
    // could leak from one person to another.
    throw new Error('Access tokens are only kept in the browser.');
  }
}

export function getAccessToken(): string | null {
  return accessToken;
}

export function setAccessToken(token: string): void {
  assertBrowser();
  accessToken = token;
}

export function clearAccessToken(): void {
  accessToken = null;
}
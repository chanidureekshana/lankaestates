import { clearAccessToken, setAccessToken } from './token';

type AuthResponse = {
  access_token: string;
};

let refreshPromise: Promise<boolean> | null = null;

export function refreshSession(baseUrl: string): Promise<boolean> {
  if (refreshPromise) return refreshPromise;

  refreshPromise = (async () => {
    try {
      const response = await fetch(`${baseUrl}/api/v1/auth/refresh`, {
        method: 'POST',
        credentials: 'include',
      });
      if (!response.ok) {
        clearAccessToken();
        return false;
      }

      const body = (await response.json()) as AuthResponse;
      if (typeof body.access_token !== 'string' || !body.access_token) {
        clearAccessToken();
        return false;
      }

      setAccessToken(body.access_token);
      return true;
    } catch {
      clearAccessToken();
      return false;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

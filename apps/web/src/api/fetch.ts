import { refreshSession } from './session';
import { getAccessToken } from './token';

const AUTH_PREFIX = '/api/v1/auth/';

async function errorCodeOf(response: Response): Promise<string | null> {
  try {
    const body = (await response.clone().json()) as { error?: { code?: unknown } };
    return typeof body.error?.code === 'string' ? body.error.code : null;
  } catch {
    return null;
  }
}

/** The fetch function the client uses. It adds the bearer token and, when the API says the
 *  access token has expired, refreshes the session once and retries the request. */
export function createAuthFetch(baseUrl: string): (request: Request) => Promise<Response> {
  return async function authFetch(request) {
    // Sign-in, sign-up, refresh and logout never carry (or need) a bearer token.
    if (new URL(request.url).pathname.startsWith(AUTH_PREFIX)) {
      return fetch(new Request(request, { credentials: 'include' }));
    }

    const retry = request.clone(); // a request body can only be sent once
    const token = getAccessToken();
    if (token) request.headers.set('Authorization', `Bearer ${token}`);

    const response = await fetch(request);
    if (response.status !== 401 || !token) return response;
    if ((await errorCodeOf(response)) !== 'token_expired') return response;

    // If another request already refreshed the session, just retry with the new token.
    if (getAccessToken() === token && !(await refreshSession(baseUrl))) return response;

    const fresh = getAccessToken();
    if (!fresh) return response;
    retry.headers.set('Authorization', `Bearer ${fresh}`);
    return fetch(retry);
  };
}
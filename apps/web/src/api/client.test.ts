import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { createApiClient } from './client';
import { ApiError, fieldErrors, unwrap, unwrapVoid } from './errors';
import { clearAccessToken, getAccessToken, setAccessToken } from './token';

const BASE = 'http://api.test';
const fetchMock = vi.fn<(input: Request | string, init?: RequestInit) => Promise<Response>>();

const json = (body: unknown, status = 200, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', ...headers },
  });

const errorBody = (code: string, details: { field: string | null; message: string }[] = []) => ({
  error: { code, message: `${code} message`, details, request_id: 'req-1' },
});

const USER = {
  id: '1',
  email: 'a@example.com',
  full_name: 'A',
  role: 'buyer',
  preferred_language: 'en',
  phone: null,
  seller_profile: null,
};
const session = (token: string) => ({
  access_token: token,
  token_type: 'bearer',
  expires_in: 900,
  user: USER,
});

const urlOf = (input: Request | string) => (typeof input === 'string' ? input : input.url);
const authOf = (input: Request | string) =>
  typeof input === 'string' ? null : input.headers.get('authorization');

/** /me works only with the refreshed token; the refresh endpoint hands it out. */
function serverWithExpiringToken(refreshResponse?: () => Response) {
  let refreshCalls = 0;
  fetchMock.mockImplementation(async (input) => {
    if (urlOf(input).endsWith('/api/v1/auth/refresh')) {
      refreshCalls += 1;
      return refreshResponse ? refreshResponse() : json(session('new-token'));
    }
    return authOf(input) === 'Bearer new-token'
      ? json(USER)
      : json(errorBody('token_expired'), 401);
  });
  return { refreshCalls: () => refreshCalls };
}

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal('fetch', fetchMock);
  clearAccessToken();
});

afterEach(() => {
  vi.unstubAllGlobals();
  clearAccessToken();
});

describe('bearer token', () => {
  it('is sent when the user is signed in', async () => {
    setAccessToken('tok-1');
    fetchMock.mockResolvedValue(json(USER));

    await createApiClient({ baseUrl: BASE }).GET('/api/v1/me');

    expect(authOf(fetchMock.mock.calls[0]![0])).toBe('Bearer tok-1');
  });

  it('is not sent to the auth endpoints', async () => {
    setAccessToken('tok-1');
    fetchMock.mockResolvedValue(json(session('t')));

    await createApiClient({ baseUrl: BASE }).POST('/api/v1/auth/login', {
      body: { email: 'a@example.com', password: 'a-long-password' },
    });

    expect(authOf(fetchMock.mock.calls[0]![0])).toBeNull();
  });

  it('is not invented when nobody is signed in', async () => {
    fetchMock.mockResolvedValue(json({ items: [], truncated: false }));

    await createApiClient({ baseUrl: BASE }).GET('/api/v1/locations');

    expect(authOf(fetchMock.mock.calls[0]![0])).toBeNull();
  });
});

describe('expired access token', () => {
  it('refreshes the session once and retries the request', async () => {
    setAccessToken('old-token');
    const server = serverWithExpiringToken();

    const result = await createApiClient({ baseUrl: BASE }).GET('/api/v1/me');

    expect(result.response.status).toBe(200);
    expect(server.refreshCalls()).toBe(1);
    expect(getAccessToken()).toBe('new-token');
  });

  it('shares one refresh between requests that fail together', async () => {
    setAccessToken('old-token');
    const server = serverWithExpiringToken();
    const client = createApiClient({ baseUrl: BASE });

    const [first, second] = await Promise.all([client.GET('/api/v1/me'), client.GET('/api/v1/me')]);

    expect(first.response.status).toBe(200);
    expect(second.response.status).toBe(200);
    expect(server.refreshCalls()).toBe(1);
  });

  it('gives up cleanly when the refresh is refused', async () => {
    setAccessToken('old-token');
    const server = serverWithExpiringToken(() => json(errorBody('refresh_token_invalid'), 401));

    const result = await createApiClient({ baseUrl: BASE }).GET('/api/v1/me');

    expect(result.response.status).toBe(401);
    expect(server.refreshCalls()).toBe(1);
    expect(getAccessToken()).toBeNull();
  });

  it('does not refresh for other kinds of 401', async () => {
    setAccessToken('bad-token');
    let refreshCalls = 0;
    fetchMock.mockImplementation(async (input) => {
      if (urlOf(input).endsWith('/auth/refresh')) refreshCalls += 1;
      return json(errorBody('token_invalid'), 401);
    });

    const result = await createApiClient({ baseUrl: BASE }).GET('/api/v1/me');

    expect(result.response.status).toBe(401);
    expect(refreshCalls).toBe(0);
  });
});

describe('unwrap', () => {
  it('returns the data of a successful call', async () => {
    fetchMock.mockResolvedValue(json({ items: [], truncated: false }));

    const data = await unwrap(createApiClient({ baseUrl: BASE }).GET('/api/v1/locations'));

    expect(data).toEqual({ items: [], truncated: false });
  });

  it('throws an ApiError that carries the stable code and the field details', async () => {
    fetchMock.mockResolvedValue(
      json(
        errorBody('email_taken', [{ field: 'email', message: 'This email is already registered.' }]),
        409,
      ),
    );

    const call = unwrap(
      createApiClient({ baseUrl: BASE }).POST('/api/v1/auth/register', {
        body: {
          email: 'a@example.com',
          password: 'a-long-password',
          full_name: 'A',
          role: 'buyer',
        },
      }),
    );

    await expect(call).rejects.toMatchObject({
      name: 'ApiError',
      status: 409,
      code: 'email_taken',
      requestId: 'req-1',
    });
    const error = (await call.catch((caught: unknown) => caught)) as ApiError;
    expect(fieldErrors(error)).toEqual({ email: 'This email is already registered.' });
  });

  it('reads Retry-After from rate-limited responses', async () => {
    fetchMock.mockResolvedValue(json(errorBody('rate_limited'), 429, { 'Retry-After': '30' }));

    const call = unwrap(createApiClient({ baseUrl: BASE }).GET('/api/v1/locations'));

    await expect(call).rejects.toMatchObject({
      status: 429,
      code: 'rate_limited',
      retryAfterSeconds: 30,
    });
  });

  it('turns a lost connection into network_error', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'));

    const call = unwrap(createApiClient({ baseUrl: BASE }).GET('/api/v1/locations'));

    await expect(call).rejects.toMatchObject({ status: 0, code: 'network_error' });
  });

  it('copes with an error page that is not in our format', async () => {
    fetchMock.mockResolvedValue(
      new Response('<html>Bad gateway</html>', {
        status: 502,
        headers: { 'Content-Type': 'text/html' },
      }),
    );

    const call = unwrap(createApiClient({ baseUrl: BASE }).GET('/api/v1/locations'));

    await expect(call).rejects.toMatchObject({ status: 502, code: 'internal_error' });
  });
});

describe('unwrapVoid', () => {
  it('accepts a 204 with no body', async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }));

    await expect(
      unwrapVoid(createApiClient({ baseUrl: BASE }).POST('/api/v1/auth/logout')),
    ).resolves.toBeUndefined();
  });
});

describe('access token store', () => {
  it('can be set and cleared in the browser', () => {
    setAccessToken('abc');
    expect(getAccessToken()).toBe('abc');
    clearAccessToken();
    expect(getAccessToken()).toBeNull();
  });
});
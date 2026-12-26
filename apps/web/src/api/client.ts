import createClient from 'openapi-fetch';

import { apiBaseUrl } from './base-url';
import { createAuthFetch } from './fetch';
import type { paths } from './schema';

export function createApiClient(options: { baseUrl?: string } = {}) {
  const baseUrl = options.baseUrl ?? apiBaseUrl();
  return createClient<paths>({ baseUrl, fetch: createAuthFetch(baseUrl) });
}

/** The shared client, for client components and server components alike.
 *  Paths, parameters and responses are all type-checked against the contract. */
export const api = createApiClient();
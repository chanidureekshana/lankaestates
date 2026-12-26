import type { components } from './schema';

/** Every error code the UI knows how to show. Codes come from the backend (see the contract),
 *  plus two raised in the browser. A test checks the contract against this list, and the
 *  message file has one entry per code under errors.api. */
export const apiErrorCodes = [
  'network_error',
  'unknown_error',
  'internal_error',
  'validation_error',
  'bad_request',
  'unauthorized',
  'not_authenticated',
  'token_expired',
  'token_invalid',
  'refresh_token_invalid',
  'refresh_token_missing',
  'invalid_credentials',
  'account_disabled',
  'email_taken',
  'forbidden',
  'seller_profile_missing',
  'not_found',
  'method_not_allowed',
  'conflict',
  'rate_limited',
  'http_error',
] as const;

export type ApiErrorCode = (typeof apiErrorCodes)[number];

const knownCodes = new Set<string>(apiErrorCodes);

/** Use as `t(apiErrorMessageKey(error.code))` with `useTranslations('errors.api')`.
 *  Unknown codes fall back to a generic message instead of showing English text from the API. */
export function apiErrorMessageKey(code: string): ApiErrorCode {
  return knownCodes.has(code) ? (code as ApiErrorCode) : 'unknown_error';
}

type ErrorResponse = components['schemas']['ErrorResponse'];

export type FieldDetail = { field: string | null; message: string };

export class ApiError extends Error {
  readonly status: number; // 0 when the server could not be reached
  readonly code: string;
  readonly details: FieldDetail[];
  readonly requestId: string | null;
  readonly retryAfterSeconds: number | null;

  constructor(init: {
    status: number;
    code: string;
    message?: string;
    details?: FieldDetail[];
    requestId?: string | null;
    retryAfterSeconds?: number | null;
  }) {
    super(init.message ?? init.code);
    this.name = 'ApiError';
    this.status = init.status;
    this.code = init.code;
    this.details = init.details ?? [];
    this.requestId = init.requestId ?? null;
    this.retryAfterSeconds = init.retryAfterSeconds ?? null;
  }
}

function hasErrorCode(body: unknown): body is ErrorResponse {
  if (typeof body !== 'object' || body === null) return false;
  const error = (body as { error?: unknown }).error;
  return typeof error === 'object' && error !== null && typeof (error as { code?: unknown }).code === 'string';
}

function codeForStatus(status: number): ApiErrorCode {
  if (status === 429) return 'rate_limited';
  if (status >= 500) return 'internal_error';
  if (status === 401) return 'unauthorized';
  if (status === 403) return 'forbidden';
  if (status === 404) return 'not_found';
  return 'unknown_error';
}

/** Builds an ApiError from a failed response, including responses that are not in our
 *  format (for example an HTML page from a proxy). */
export function parseApiError(status: number, body: unknown, response?: Response): ApiError {
  const retryHeader = Number.parseInt(response?.headers.get('Retry-After') ?? '', 10);
  const retryAfterSeconds = Number.isFinite(retryHeader) ? retryHeader : null;

  if (hasErrorCode(body)) {
    const { error } = body;
    return new ApiError({
      status,
      code: error.code,
      message: error.message,
      details: Array.isArray(error.details)
        ? error.details.map((detail) => ({ field: detail.field ?? null, message: detail.message }))
        : [],
      requestId: error.request_id ?? null,
      retryAfterSeconds,
    });
  }
  return new ApiError({ status, code: codeForStatus(status), retryAfterSeconds });
}

type Result<T> = { data?: T; error?: unknown; response: Response };

async function settle<R extends { response: Response }>(request: Promise<R>): Promise<R> {
  try {
    return await request;
  } catch (cause) {
    throw new ApiError({
      status: 0,
      code: 'network_error',
      message: cause instanceof Error ? cause.message : undefined,
    });
  }
}

/** Returns the response data, or throws an ApiError. */
export async function unwrap<T>(request: Promise<Result<T>>): Promise<T> {
  const result = await settle(request);
  if (result.error !== undefined || !result.response.ok) {
    throw parseApiError(result.response.status, result.error, result.response);
  }
  if (result.data === undefined) {
    throw new ApiError({
      status: result.response.status,
      code: 'unknown_error',
      message: 'The response had no body.',
    });
  }
  return result.data;
}

/** For endpoints that answer 204 with no body (logout). Throws an ApiError on failure. */
export async function unwrapVoid(request: Promise<Result<unknown>>): Promise<void> {
  const result = await settle(request);
  if (result.error !== undefined || !result.response.ok) {
    throw parseApiError(result.response.status, result.error, result.response);
  }
}

/** The first message for each field, ready to pass as the `error` prop of a form field.
 *  Field messages come from the API in English; translating them by code comes with the forms
 *  in Task 12. */
export function fieldErrors(error: ApiError): Record<string, string> {
  const byField: Record<string, string> = {};
  for (const detail of error.details) {
    if (detail.field && !(detail.field in byField)) byField[detail.field] = detail.message;
  }
  return byField;
}
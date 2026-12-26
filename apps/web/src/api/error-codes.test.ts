import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { describe, expect, it } from 'vitest';

import en from '@/messages/en.json';

import { apiErrorCodes, apiErrorMessageKey } from './errors';

const contractFile = resolve(process.cwd(), '../../contracts/openapi.json');

function collectErrorCodes(node: unknown, found = new Set<string>()): Set<string> {
  if (Array.isArray(node)) {
    node.forEach((item) => collectErrorCodes(item, found));
  } else if (node && typeof node === 'object') {
    const record = node as Record<string, unknown>;
    const error = record.error;
    if (
      error &&
      typeof error === 'object' &&
      typeof (error as { code?: unknown }).code === 'string'
    ) {
      found.add((error as { code: string }).code);
    }
    Object.values(record).forEach((value) => collectErrorCodes(value, found));
  }
  return found;
}

describe('API error codes', () => {
  it('has a message for every code the UI knows', () => {
    for (const code of apiErrorCodes) {
      expect(en.errors.api[code], code).toBeTruthy();
    }
  });

  it('falls back to a generic message for codes it does not know', () => {
    expect(apiErrorMessageKey('email_taken')).toBe('email_taken');
    expect(apiErrorMessageKey('something_new')).toBe('unknown_error');
  });

  it.skipIf(!existsSync(contractFile))(
    'covers every error code documented in the contract',
    () => {
      const documented = collectErrorCodes(JSON.parse(readFileSync(contractFile, 'utf8')));
      expect(documented.size).toBeGreaterThan(0);
      const missing = [...documented].filter(
        (code) => !(apiErrorCodes as readonly string[]).includes(code),
      );
      expect(missing, 'Add these codes to apiErrorCodes and errors.api').toEqual([]);
    },
  );
});

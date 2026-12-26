import { describe, expect, it } from 'vitest';

import { primaryNav } from '@/config/navigation';
import en from '@/messages/en.json';

function collectStrings(value: unknown, path: string[] = []): [string, string][] {
  if (typeof value === 'string') return [[path.join('.'), value]];
  if (value && typeof value === 'object') {
    return Object.entries(value).flatMap(([key, child]) => collectStrings(child, [...path, key]));
  }
  return [];
}

describe('English messages', () => {
  it('has no empty or whitespace-padded strings', () => {
    const problems = collectStrings(en)
      .filter(([, text]) => text.trim() === '' || text !== text.trim())
      .map(([key]) => key);
    expect(problems).toEqual([]);
  });

  it('has a label for every navigation item', () => {
    for (const item of primaryNav) {
      expect(en.nav[item.labelKey]).toBeTruthy();
    }
  });
});
import { defineConfig, globalIgnores } from 'eslint/config';
import nextVitals from 'eslint-config-next/core-web-vitals';
import nextTs from 'eslint-config-next/typescript';

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    rules: {
      // No hard-coded user-facing text: every string goes through the i18n files.
      'react/jsx-no-literals': [
        'error',
        { noStrings: false, allowedStrings: ['·', '|', '/', '—', '•'] },
      ],
    },
  },
  {
    files: ['**/*.test.{ts,tsx}'],
    rules: { 'react/jsx-no-literals': 'off' },
  },
  {
    files: ['src/app/design/**'],
    rules: { 'react/jsx-no-literals': 'off' },
  },
  globalIgnores(['.next/**', 'out/**', 'build/**', 'coverage/**', 'next-env.d.ts']),
]);
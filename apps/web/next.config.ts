import type { NextConfig } from 'next';
import createNextIntlPlugin from 'next-intl/plugin';

const withNextIntl = createNextIntlPlugin(); // finds src/i18n/request.ts

// Where the FastAPI backend lives. In Docker Compose this is set to http://api:8000.
const apiTarget = process.env.API_INTERNAL_URL ?? 'http://127.0.0.1:8000';

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,

  // The browser only talks to this origin; /api/* is forwarded to FastAPI.
  // This keeps the httpOnly refresh cookie same-site and avoids CORS entirely.
  async rewrites() {
    return [{ source: '/api/:path*', destination: `${apiTarget}/api/:path*` }];
  },

  // The pack lists both /search and /properties for the list page. /search is canonical.
  async redirects() {
    return [{ source: '/properties', destination: '/search', permanent: false }];
  },

  async headers() {
    return [
      {
        source: '/:path*',
        headers: [
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'X-Frame-Options', value: 'DENY' },
          { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
          // A Content-Security-Policy is added during hardening (M5).
        ],
      },
    ];
  },
};

export default withNextIntl(nextConfig);
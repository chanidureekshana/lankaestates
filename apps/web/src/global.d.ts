import type en from './messages/en.json';

// Makes every translation key and every locale name type-checked.
declare module 'next-intl' {
  interface AppConfig {
    Locale: 'en';
    Messages: typeof en;
  }
}
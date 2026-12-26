import { getRequestConfig } from 'next-intl/server';

import { defaultLocale } from './config';

export default getRequestConfig(async () => {
  const locale = defaultLocale;
  return {
    locale,
    // One fixed zone, so the server and the browser format dates identically.
    timeZone: 'Asia/Colombo',
    messages: (await import(`../messages/${locale}.json`)).default,
  };
});
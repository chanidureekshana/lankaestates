import { render } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import type { ReactElement } from 'react';

import en from '@/messages/en.json';

export function renderWithIntl(ui: ReactElement) {
  const wrap = (element: ReactElement) => (
    <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Colombo">
      {element}
    </NextIntlClientProvider>
  );
  const result = render(wrap(ui));

  return {
    ...result,
    rerender: (element: ReactElement) => result.rerender(wrap(element)),
  };
}
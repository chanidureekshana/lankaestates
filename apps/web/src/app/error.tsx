'use client';

import { useTranslations } from 'next-intl';

export default function ErrorPage({ reset }: { reset: () => void }) {
  const t = useTranslations('errors');

  return (
    <div className="container page">
      <h1>{t('genericTitle')}</h1>
      <p>{t('genericBody')}</p>
      <button type="button" className="button button--primary" onClick={reset}>
        {t('tryAgain')}
      </button>
    </div>
  );
}
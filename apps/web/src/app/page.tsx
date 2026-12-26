import Link from 'next/link';
import { getTranslations } from 'next-intl/server';

export default async function HomePage() {
  const t = await getTranslations('home');

  return (
    <div className="container page">
      <section className="hero">
        <h1>{t('title')}</h1>
        <p className="hero__intro">{t('intro')}</p>
        <p className="muted">{t('pilot')}</p>
        <Link href="/search" className="button button--primary button--large">
          {t('searchCta')}
        </Link>
      </section>
    </div>
  );
}
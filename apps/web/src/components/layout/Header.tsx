import Link from 'next/link';
import { getTranslations } from 'next-intl/server';

import { MobileNav } from '@/components/layout/MobileNav';
import { BrandMark } from '@/components/ui/BrandMark';
import { primaryNav } from '@/config/navigation';

export async function Header() {
  const common = await getTranslations('common');
  const t = await getTranslations('nav');

  return (
    <header className="site-header">
      <div className="site-header__inner container">
        <Link href="/" className="site-header__brand">
          <BrandMark size={32} />
          {common('siteName')}
        </Link>

        <nav className="site-header__nav" aria-label={t('primaryLabel')}>
          <ul>
            {primaryNav.map((item) => (
              <li key={item.href}>
                <Link href={item.href}>{t(item.labelKey)}</Link>
              </li>
            ))}
          </ul>
        </nav>

        <div className="site-header__actions">
          <Link href="/signin" className="button button--ghost">
            {t('signIn')}
          </Link>
          <Link href="/signup" className="button button--primary">
            {t('signUp')}
          </Link>
        </div>

        <MobileNav />
      </div>
    </header>
  );
}
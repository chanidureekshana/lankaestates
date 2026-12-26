'use client';

import Link from 'next/link';
import { useTranslations } from 'next-intl';
import { useEffect, useRef, useState } from 'react';

import { primaryNav } from '@/config/navigation';

export function MobileNav() {
  const t = useTranslations('nav');
  const [isOpen, setIsOpen] = useState(false);
  const buttonRef = useRef<HTMLButtonElement>(null);

  const closeMenu = () => {
    setIsOpen(false);
  };

  useEffect(() => {
    if (!isOpen) {
      return;
    }

    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setIsOpen(false);
        buttonRef.current?.focus();
      }
    };

    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isOpen]);

  return (
    <div className="mobile-nav">
      <button
        ref={buttonRef}
        type="button"
        className="mobile-nav__toggle"
        aria-expanded={isOpen}
        aria-controls="mobile-navigation"
        aria-label={isOpen ? t('closeMenu') : t('openMenu')}
        onClick={() => setIsOpen((open) => !open)}
      >
        <span aria-hidden="true">{isOpen ? '×' : '☰'}</span>
      </button>

      {isOpen ? (
        <nav
          id="mobile-navigation"
          className="mobile-nav__panel"
          aria-label={t('mobileLabel')}
        >
          <ul>
            {primaryNav.map((item) => (
              <li key={item.href}>
                <Link href={item.href} onClick={closeMenu}>
                  {t(item.labelKey)}
                </Link>
              </li>
            ))}
          </ul>
          <div className="mobile-nav__actions">
            <Link href="/signin" onClick={closeMenu}>
              {t('signIn')}
            </Link>
            <Link href="/signup" className="button button--primary" onClick={closeMenu}>
              {t('signUp')}
            </Link>
          </div>
        </nav>
      ) : null}
    </div>
  );
}

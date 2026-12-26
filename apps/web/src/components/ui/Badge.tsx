import { useTranslations } from 'next-intl';
import type { ReactNode } from 'react';

import { cx } from '@/lib/cx';

import { CheckCircleIcon, HelpCircleIcon } from './icons';

export type BadgeTone = 'neutral' | 'success' | 'warning' | 'danger' | 'info' | 'accent';

export function Badge({
  tone = 'neutral',
  icon,
  children,
}: {
  tone?: BadgeTone;
  icon?: ReactNode;
  children: ReactNode;
}) {
  return (
    <span className={cx('badge', `badge--${tone}`)}>
      {icon}
      {children}
    </span>
  );
}

/** Verified is set only by an admin. Both states carry an icon and text, never colour alone. */
export function VerifiedBadge({ verified }: { verified: boolean }) {
  const t = useTranslations('badges');
  return verified ? (
    <Badge tone="success" icon={<CheckCircleIcon />}>
      {t('verified')}
    </Badge>
  ) : (
    <Badge tone="neutral" icon={<HelpCircleIcon />}>
      {t('unverified')}
    </Badge>
  );
}
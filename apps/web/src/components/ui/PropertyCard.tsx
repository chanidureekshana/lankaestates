import Link from 'next/link';
import { useFormatter, useTranslations } from 'next-intl';
import type { ReactNode } from 'react';

import { useMoney } from '@/lib/useMoney';

import { VerifiedBadge } from './Badge';
import { ImageIcon, PinIcon } from './icons';
import { PricePerPerch } from './PricePerPerch';

// Replaced by the generated API types in Task 11.
export type PropertySource = 'seller_submitted' | 'agent_import' | 'field_collection';

export type PropertyCardProps = {
  href: string;
  title: string;
  locationLabel: string;
  askingPriceLkr: number;
  sizePerches: number;
  pricePerPerchLkr: number;
  verified: boolean;
  source: PropertySource;
  /** ISO 8601 date-time of the seller's last confirmation. */
  lastConfirmedAt: string;
  /** The photo, for example a next/image element. A placeholder is shown when omitted. */
  media?: ReactNode;
};

export function PropertyCard({
  href,
  title,
  locationLabel,
  askingPriceLkr,
  sizePerches,
  pricePerPerchLkr,
  verified,
  source,
  lastConfirmedAt,
  media,
}: PropertyCardProps) {
  const t = useTranslations('property');
  const format = useFormatter();
  const money = useMoney();

  return (
    <article className="card property-card">
      <div className="property-card__media">
        {media ?? (
          <div className="property-card__placeholder">
            <ImageIcon size={32} />
            <span>{t('noPhoto')}</span>
          </div>
        )}
      </div>

      <div className="property-card__body">
        <PricePerPerch amountLkr={pricePerPerchLkr} />

        <h3 className="property-card__title">
          <Link href={href} className="property-card__link">
            {title}
          </Link>
        </h3>

        <p className="property-card__location">
          <PinIcon />
          <span>{locationLabel}</span>
        </p>

        <dl className="property-card__facts">
          <div>
            <dt>{t('askingPrice')}</dt>
            <dd>{money(askingPriceLkr)}</dd>
          </div>
          <div>
            <dt>{t('size')}</dt>
            <dd>{t('perches', { count: sizePerches })}</dd>
          </div>
        </dl>

        <div className="property-card__meta">
          <VerifiedBadge verified={verified} />
          <span>{t('source', { source: t(`sources.${source}`) })}</span>
          <span>
            {t('lastConfirmed', {
              date: format.dateTime(new Date(lastConfirmedAt), { dateStyle: 'medium' }),
            })}
          </span>
        </div>
      </div>
    </article>
  );
}
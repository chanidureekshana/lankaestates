import { useTranslations } from 'next-intl';

import { cx } from '@/lib/cx';
import { useMoney } from '@/lib/useMoney';

/** The product's main comparison: the asking price divided by perches, always derived by the
 *  backend and never typed in. */
export function PricePerPerch({ amountLkr, size = 'md' }: { amountLkr: number; size?: 'md' | 'lg' }) {
  const t = useTranslations('property');
  const money = useMoney();

  return (
    <p className={cx('price-per-perch', size === 'lg' && 'price-per-perch--lg')}>
      {t.rich('pricePerPerch', {
        price: money(amountLkr),
        amount: (chunks) => <span className="price-per-perch__amount">{chunks}</span>,
      })}
    </p>
  );
}
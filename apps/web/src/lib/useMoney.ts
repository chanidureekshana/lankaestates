import { useFormatter, useTranslations } from 'next-intl';

/** Formats an LKR amount through the message catalogue, e.g. "LKR 2,500,000". */
export function useMoney(): (amountLkr: number) => string {
  const t = useTranslations('property');
  const format = useFormatter();
  return (amountLkr) =>
    t('money', { amount: format.number(amountLkr, { maximumFractionDigits: 0 }) });
}
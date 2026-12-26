import type { ElementType, ReactNode } from 'react';

import { cx } from '@/lib/cx';

type CardProps = {
  as?: ElementType;
  padded?: boolean;
  className?: string;
  children: ReactNode;
};

export function Card({ as: Tag = 'div', padded = true, className, children }: CardProps) {
  return <Tag className={cx('card', padded && 'card--padded', className)}>{children}</Tag>;
}
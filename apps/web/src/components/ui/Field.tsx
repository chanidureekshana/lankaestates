import { useTranslations } from 'next-intl';
import { useId, type ReactNode } from 'react';

import { cx } from '@/lib/cx';

import { AlertCircleIcon } from './icons';

export type FieldControlProps = {
  id: string;
  required: boolean;
  'aria-describedby': string | undefined;
  'aria-invalid': true | undefined;
};

type FieldProps = {
  label: string;
  hint?: string;
  error?: string;
  required?: boolean;
  children: (control: FieldControlProps) => ReactNode;
};

/** Label, hint and error wiring shared by every form control. Required fields are the
 *  default; optional ones say so in the label, which keeps short forms free of asterisks. */
export function Field({ label, hint, error, required = false, children }: FieldProps) {
  const t = useTranslations('common');
  const id = useId();
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const describedBy = [hintId, errorId].filter(Boolean).join(' ') || undefined;

  return (
    <div className={cx('field', error && 'field--error')}>
      <label className="field__label" htmlFor={id}>
        {label}
        {!required && (
          <>
            {' '}
            <span className="field__optional">{t('optional')}</span>
          </>
        )}
      </label>
      {hint && (
        <p id={hintId} className="field__hint">
          {hint}
        </p>
      )}
      {children({
        id,
        required,
        'aria-describedby': describedBy,
        'aria-invalid': error ? true : undefined,
      })}
      {error && (
        <p id={errorId} className="field__error">
          <AlertCircleIcon />
          <span>{error}</span>
        </p>
      )}
    </div>
  );
}
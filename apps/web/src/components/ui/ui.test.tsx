import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import { renderWithIntl } from '@/test/render';

import { VerifiedBadge } from './Badge';
import { Button } from './Button';
import { PricePerPerch } from './PricePerPerch';
import { PropertyCard, type PropertyCardProps } from './PropertyCard';
import { SelectField } from './SelectField';
import { TextField } from './TextField';

describe('Button', () => {
  it('is a plain button by default, so it never submits a form by accident', () => {
    renderWithIntl(<Button>Save</Button>);
    expect(screen.getByRole('button', { name: 'Save' })).toHaveAttribute('type', 'button');
  });

  it('blocks clicks while loading and tells assistive technology', () => {
    renderWithIntl(
      <Button loading loadingLabel="Signing in">
        Sign in
      </Button>,
    );
    const button = screen.getByRole('button');
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute('aria-busy', 'true');
    expect(button).toHaveTextContent('Signing in');
  });

  it('applies variant and size classes', () => {
    renderWithIntl(
      <Button variant="danger" size="lg" fullWidth>
        Delete
      </Button>,
    );
    expect(screen.getByRole('button')).toHaveClass(
      'button--danger',
      'button--large',
      'button--full',
    );
  });
});

describe('TextField', () => {
  it('labels required fields plainly and marks optional ones', () => {
    renderWithIntl(
      <>
        <TextField label="Email" required />
        <TextField label="Phone" />
      </>,
    );
    expect(screen.getByLabelText('Email')).toBeRequired();
    expect(screen.getByLabelText('Phone (optional)')).not.toBeRequired();
  });

  it('connects the hint and the error to the input', () => {
    renderWithIntl(
      <TextField
        label="Email"
        required
        hint="We only use this to sign you in."
        error="Enter a valid email."
      />,
    );
    const input = screen.getByLabelText('Email');
    expect(input).toHaveAttribute('aria-invalid', 'true');
    expect(input).toHaveAccessibleDescription(
      'We only use this to sign you in. Enter a valid email.',
    );
  });

  it('has no error state without an error', () => {
    renderWithIntl(<TextField label="Email" required />);
    expect(screen.getByLabelText('Email')).not.toHaveAttribute('aria-invalid');
  });
});

describe('SelectField', () => {
  it('offers a placeholder and the options', () => {
    renderWithIntl(
      <SelectField
        label="Land type"
        required
        placeholder="Choose one"
        options={[
          { value: 'residential', label: 'Residential' },
          { value: 'tourism', label: 'Tourism' },
        ]}
      />,
    );
    const select = screen.getByLabelText('Land type');
    expect(select).toHaveValue('');
    expect(screen.getAllByRole('option').map((option) => option.textContent)).toEqual([
      'Choose one',
      'Residential',
      'Tourism',
    ]);
  });
});

describe('VerifiedBadge', () => {
  it('says so in words, in both states', () => {
    const { rerender } = renderWithIntl(<VerifiedBadge verified />);
    expect(screen.getByText('Verified')).toBeInTheDocument();
    rerender(<VerifiedBadge verified={false} />);
    expect(screen.getByText('Not verified')).toBeInTheDocument();
  });
});

describe('PricePerPerch', () => {
  it('shows the amount in LKR with thousands separators', () => {
    const { container } = renderWithIntl(<PricePerPerch amountLkr={200000} />);
    expect(container).toHaveTextContent('LKR 200,000 per perch');
  });
});

const card: PropertyCardProps = {
  href: '/properties/abc',
  title: 'Flat plot near Ella',
  locationLabel: 'Ella, Badulla',
  askingPriceLkr: 2500000,
  sizePerches: 12.5,
  pricePerPerchLkr: 200000,
  verified: true,
  source: 'seller_submitted',
  lastConfirmedAt: '2026-12-24T10:00:00+05:30',
};

describe('PropertyCard', () => {
  it('shows the price per perch first, and the asking price, size, source and date plainly', () => {
    const { container } = renderWithIntl(<PropertyCard {...card} />);

    expect(container).toHaveTextContent('LKR 200,000 per perch');
    expect(screen.getByText('Asking price')).toBeInTheDocument();
    expect(screen.getByText('LKR 2,500,000')).toBeInTheDocument();
    expect(screen.getByText('12.5 perches')).toBeInTheDocument();
    expect(screen.getByText('Verified')).toBeInTheDocument();
    expect(screen.getByText('Source: Seller')).toBeInTheDocument();
    expect(screen.getByText('Last confirmed Dec 24, 2026')).toBeInTheDocument();
  });

  it('links the title to the listing', () => {
    renderWithIntl(<PropertyCard {...card} />);
    expect(screen.getByRole('link', { name: 'Flat plot near Ella' })).toHaveAttribute(
      'href',
      '/properties/abc',
    );
  });

  it('uses the singular for one perch', () => {
    renderWithIntl(<PropertyCard {...card} sizePerches={1} />);
    expect(screen.getByText('1 perch')).toBeInTheDocument();
  });

  it('shows an unverified listing honestly', () => {
    renderWithIntl(<PropertyCard {...card} verified={false} source="agent_import" />);
    expect(screen.getByText('Not verified')).toBeInTheDocument();
    expect(screen.getByText('Source: Agent')).toBeInTheDocument();
  });

  it('shows a placeholder when there is no photo', () => {
    renderWithIntl(<PropertyCard {...card} />);
    expect(screen.getByText('No photo yet')).toBeInTheDocument();
  });

  it('never calls an asking price a value or a sale price', () => {
    const { container } = renderWithIntl(<PropertyCard {...card} />);
    expect(container).not.toHaveTextContent(/\bvalue\b|sale price/i);
  });
});
import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import type { ReactNode } from 'react';

import { Badge, VerifiedBadge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ImageIcon } from '@/components/ui/icons';
import { PricePerPerch } from '@/components/ui/PricePerPerch';
import { PropertyCard } from '@/components/ui/PropertyCard';
import { SelectField } from '@/components/ui/SelectField';
import { Spinner } from '@/components/ui/Spinner';
import { TextField } from '@/components/ui/TextField';
import { api, ApiError, type components, unwrap } from '@/api';
import './design.css';

// Checked on every request, so staging can switch it on with ENABLE_DESIGN_PREVIEW=true.
export const dynamic = 'force-dynamic';

export const metadata: Metadata = {
  title: 'Design system',
  robots: { index: false, follow: false },
};

const swatchGroups: Record<string, string[]> = {
  Surfaces: ['color-bg', 'color-surface', 'color-surface-muted'],
  Text: ['color-text', 'color-text-muted', 'color-link'],
  Brand: [
    'color-brand',
    'color-brand-hover',
    'color-brand-active',
    'color-accent',
    'color-accent-text',
    'color-accent-surface',
  ],
  Lines: ['color-border', 'color-border-strong', 'color-focus'],
  Status: [
    'color-success',
    'color-success-surface',
    'color-warning-surface',
    'color-danger',
    'color-danger-surface',
    'color-info-surface',
    'color-neutral-surface',
  ],
  'Map markers': ['color-marker', 'color-marker-selected'],
};

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="design-section">
      <h2>{title}</h2>
      {children}
    </section>
  );
}

async function LocationsCheck() {
  let data: components['schemas']['LocationListResponse'] | null = null;
  let detail: string | null = null;

  try {
    data = await unwrap(api.GET('/api/v1/locations', { params: { query: { limit: 3 } } }));
  } catch (error) {
    detail = error instanceof ApiError ? `${error.code} (${error.status})` : 'unexpected error';
  }

  if (detail) return <p>{`The API call failed: ${detail}`}</p>;
  if (!data) return <p>The API call returned no data.</p>;

  return (
    <ul>
      {data.items.map((item) => (
        <li key={item.id}>
          {item.name_en} ({item.level})
        </li>
      ))}
    </ul>
  );
}

export default function DesignPage() {
  const enabled =
    process.env.NODE_ENV !== 'production' || process.env.ENABLE_DESIGN_PREVIEW === 'true';
  if (!enabled) notFound();

  return (
    <div className="container page">
      <h1>Design system</h1>
      <p className="muted">
        Every token and component in one place. Tokens live in src/styles/tokens.css. This page is
        for the team and is not part of the product.
      </p>

      <Section title="Colour tokens">
        {Object.entries(swatchGroups).map(([group, names]) => (
          <div key={group}>
            <h3>{group}</h3>
            <ul className="swatches">
              {names.map((name) => (
                <li key={name} className="swatch">
                  <span className="swatch__chip" style={{ background: `var(--${name})` }} />
                  <code>{`--${name}`}</code>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </Section>

      <Section title="API client (server-side fetch)">
        <p className="muted">
          Fetched on the server with the typed client. Against the real API this lists seeded
          locations; in mock mode it lists the contract example and the banner is visible.
        </p>
        <LocationsCheck />
      </Section>

      <Section title="Type">
        <h1>Heading 1: Land in Ella</h1>
        <h2>Heading 2: Price per perch</h2>
        <h3>Heading 3: Property details</h3>
        <p>Body text. Asking prices are set by sellers, and land sizes are in perches.</p>
        <p className="muted">Muted text for secondary information.</p>
        <p>
          Sinhala and Tamil rendering check (sample words only, to test fonts, not translations):
          ඉඩම් · நிலம்
        </p>
      </Section>

      <Section title="Buttons">
        <div className="design-row">
          <Button>Primary</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="danger">Danger</Button>
        </div>
        <div className="design-row" style={{ marginTop: 'var(--space-3)' }}>
          <Button size="lg">Large</Button>
          <Button loading loadingLabel="Loading">
            Loading
          </Button>
          <Button disabled>Disabled</Button>
        </div>
      </Section>

      <Section title="Form fields">
        <form className="design-form" noValidate>
          <TextField label="Email" type="email" name="email" required hint="We use this to sign you in." />
          <TextField label="Phone" type="tel" name="phone" inputMode="tel" />
          <TextField
            label="Password"
            type="password"
            name="password"
            required
            error="Use at least 10 characters."
          />
          <SelectField
            label="Land type"
            name="land_type"
            required
            placeholder="Choose a land type"
            options={[
              { value: 'residential', label: 'Residential' },
              { value: 'agricultural', label: 'Agricultural' },
              { value: 'tourism', label: 'Tourism' },
            ]}
          />
        </form>
      </Section>

      <Section title="Badges and price per perch">
        <div className="design-row">
          <VerifiedBadge verified />
          <VerifiedBadge verified={false} />
          <Badge tone="warning">Pending review</Badge>
          <Badge tone="danger">Rejected</Badge>
          <Badge tone="info">Info</Badge>
          <Badge tone="accent">Featured</Badge>
        </div>
        <div className="design-row" style={{ marginTop: 'var(--space-4)' }}>
          <PricePerPerch amountLkr={200000} />
          <PricePerPerch amountLkr={200000} size="lg" />
        </div>
      </Section>

      <Section title="Property cards">
        <div className="design-grid">
          <PropertyCard
            href="/design"
            title="Flat 12-perch plot near Ella town"
            locationLabel="Ella, Badulla"
            askingPriceLkr={2500000}
            sizePerches={12.5}
            pricePerPerchLkr={200000}
            verified
            source="seller_submitted"
            lastConfirmedAt="2026-12-20T09:00:00+05:30"
          />
          <PropertyCard
            href="/design"
            title="Tea-estate land with a long descriptive title that wraps onto several lines"
            locationLabel="Haputale, Badulla"
            askingPriceLkr={48000000}
            sizePerches={1}
            pricePerPerchLkr={48000000}
            verified={false}
            source="agent_import"
            lastConfirmedAt="2026-11-02T09:00:00+05:30"
          />
        </div>
      </Section>

      <Section title="Cards, empty and loading states">
        <div className="design-grid">
          <Card>
            <p>A plain card with padded content.</p>
          </Card>
          <Card>
            <EmptyState
              icon={<ImageIcon size={40} />}
              title="No land found"
              body="Try a different town or widen the price range."
              action={<Button variant="secondary">Clear filters</Button>}
            />
          </Card>
          <Card>
            <div className="design-row">
              <Spinner label="Loading" />
              <div className="skeleton" style={{ height: '1rem', width: '60%' }} />
            </div>
          </Card>
        </div>
      </Section>
    </div>
  );
}
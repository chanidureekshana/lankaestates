import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { NextIntlClientProvider } from 'next-intl';
import { describe, expect, it } from 'vitest';

import en from '@/messages/en.json';

import { MobileNav } from './MobileNav';

function renderNav() {
  return render(
    <NextIntlClientProvider locale="en" messages={en}>
      <MobileNav />
    </NextIntlClientProvider>,
  );
}

describe('MobileNav', () => {
  it('starts closed', () => {
    renderNav();
    expect(screen.getByRole('button', { name: en.nav.openMenu })).toHaveAttribute(
      'aria-expanded',
      'false',
    );
    expect(screen.queryByRole('link', { name: en.nav.search })).not.toBeInTheDocument();
  });

  it('opens and shows the links', async () => {
    const user = userEvent.setup();
    renderNav();

    await user.click(screen.getByRole('button', { name: en.nav.openMenu }));

    expect(screen.getByRole('button', { name: en.nav.closeMenu })).toHaveAttribute(
      'aria-expanded',
      'true',
    );
    expect(screen.getByRole('link', { name: en.nav.search })).toHaveAttribute('href', '/search');
    expect(screen.getByRole('link', { name: en.nav.signIn })).toHaveAttribute('href', '/signin');
  });

  it('closes on Escape and returns focus to the button', async () => {
    const user = userEvent.setup();
    renderNav();
    await user.click(screen.getByRole('button', { name: en.nav.openMenu }));

    await user.keyboard('{Escape}');

    const button = screen.getByRole('button', { name: en.nav.openMenu });
    expect(button).toHaveAttribute('aria-expanded', 'false');
    expect(button).toHaveFocus();
  });

  it('closes after a link is chosen', async () => {
    const user = userEvent.setup();
    renderNav();
    await user.click(screen.getByRole('button', { name: en.nav.openMenu }));

    await user.click(screen.getByRole('link', { name: en.nav.saved }));

    expect(screen.getByRole('button', { name: en.nav.openMenu })).toHaveAttribute(
      'aria-expanded',
      'false',
    );
  });
});
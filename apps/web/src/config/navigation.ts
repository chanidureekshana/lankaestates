// Labels are message keys under "nav" in src/messages/en.json, never text.
export const primaryNav = [
  { href: '/', labelKey: 'home' },
  { href: '/search', labelKey: 'search' },
  { href: '/saved', labelKey: 'saved' },
] as const;

export type NavLabelKey = (typeof primaryNav)[number]['labelKey'];

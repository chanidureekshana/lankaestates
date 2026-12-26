import type { Metadata } from 'next';
import { getTranslations } from 'next-intl/server';

import { PlaceholderPage } from '@/components/PlaceholderPage';

export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations('pages.saved');
  return { title: t('title') };
}

export default async function SavedPage() {
  const t = await getTranslations('pages');
  return <PlaceholderPage title={t('saved.title')} body={t('placeholderBody')} />;
}

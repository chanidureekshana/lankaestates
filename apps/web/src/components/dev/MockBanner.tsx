export function MockBanner() {
  if (process.env.NEXT_PUBLIC_API_MOCK !== 'true') return null;

  return (
    <div className="mock-banner" role="status">
      {'Mock API mode'}
    </div>
  );
}

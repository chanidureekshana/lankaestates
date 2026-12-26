// A simplified version of the logo's central motif, drawn for small sizes (the full ornamental
// border becomes noise below about 64px). The full artwork lives in public/brand/.
export function BrandMark({ size = 32 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 200 200"
      aria-hidden="true"
      focusable="false"
      className="brand-mark"
    >
      <rect x="6" y="6" width="188" height="188" className="brand-mark__frame" />
      <rect x="30" y="30" width="140" height="140" className="brand-mark__ink" />
      <path d="M100 30L170 100L100 170L30 100z" className="brand-mark__paper" />
      <rect x="82" y="82" width="36" height="36" className="brand-mark__ink" />
      <path d="M100 88L112 100L100 112L88 100z" className="brand-mark__gold" />
    </svg>
  );
}
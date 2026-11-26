interface Props {
  withheld: number;
  total: number;
}
export default function AbstentionBadge({ withheld, total }: Props) {
  if (withheld === 0) return null;
  return (
    <div className="abstention-banner" role="status" aria-live="polite" aria-atomic="true">
      <span className="abstention-banner__icon" aria-hidden="true">🛡</span>
      <div>
        <div className="abstention-banner__count">{withheld} of {total} values withheld due to low confidence.</div>
        <p style={{ marginBottom: 0, marginTop: 4, fontSize: 'var(--text-sm)' }}>
          These values fell below the reliability threshold and are intentionally excluded
          to prevent screen-reader users from receiving inaccurate data.
          A confidently wrong number is worse than no number.
        </p>
      </div>
    </div>
  );
}

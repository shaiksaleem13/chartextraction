import { useState, useMemo } from 'react';
import { PointData } from '../types/api';

interface Props {
  points: PointData[];
  chartType: string;
}

/**
 * Douglas-Peucker simplification on pixel coordinates to extract key vertices
 * (peaks, valleys, start, end) from dense line series.
 */
function extractKeyPoints(pts: PointData[], epsilon = 5.0): PointData[] {
  if (pts.length <= 15) return pts;

  const perpDist = (p: PointData, a: PointData, b: PointData) => {
    const dx = b.pixel_x - a.pixel_x;
    const dy = b.pixel_y - a.pixel_y;
    const lenSq = dx * dx + dy * dy;
    if (lenSq === 0) return Math.hypot(p.pixel_x - a.pixel_x, p.pixel_y - a.pixel_y);
    return Math.abs(dy * p.pixel_x - dx * p.pixel_y + b.pixel_x * a.pixel_y - b.pixel_y * a.pixel_x) / Math.sqrt(lenSq);
  };

  const dp = (slice: PointData[]): PointData[] => {
    if (slice.length <= 2) return slice;
    let maxDist = 0;
    let maxIdx = 0;
    const first = slice[0];
    const last = slice[slice.length - 1];
    for (let i = 1; i < slice.length - 1; i++) {
      const d = perpDist(slice[i], first, last);
      if (d > maxDist) {
        maxDist = d;
        maxIdx = i;
      }
    }
    if (maxDist > epsilon) {
      const left = dp(slice.slice(0, maxIdx + 1));
      const right = dp(slice.slice(maxIdx));
      return [...left.slice(0, -1), ...right];
    }
    return [first, last];
  };

  const rawKey = dp(pts);
  // Deduplicate vertices that are within 22px of each other (e.g. thick circle markers)
  const deduped: PointData[] = [];
  for (const pt of rawKey) {
    if (deduped.every(k => Math.hypot(pt.pixel_x - k.pixel_x, pt.pixel_y - k.pixel_y) > 22)) {
      deduped.push(pt);
    }
  }
  return deduped;
}

export default function ResultsTable({ points, chartType }: Props) {
  const canFilterKey = chartType === 'line' && points.length > 20;
  const [keyOnly, setKeyOnly] = useState(true);
  const [statusFilter, setStatusFilter] = useState<'all' | 'reported' | 'withheld'>('all');

  const displayedPoints = useMemo(() => {
    let base = canFilterKey && keyOnly ? extractKeyPoints(points, 10.0) : points;
    if (statusFilter !== 'all') {
      base = base.filter(p => p.status === statusFilter);
    }
    return base;
  }, [points, canFilterKey, keyOnly, statusFilter]);

  if (points.length === 0) {
    return <p style={{ color: 'var(--clr-text-muted)', fontStyle: 'italic' }}>No data points were detected.</p>;
  }

  const isCategorical = chartType === 'vertical_bar' || chartType === 'horizontal_bar' || chartType === 'dot';

  const getConfClass = (c: number) =>
    c >= 0.75 ? 'high' : c >= 0.50 ? 'medium' : 'low';

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
        <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center', flexWrap: 'wrap' }} role="group" aria-label="Filter points by status">
          {(['all', 'reported', 'withheld'] as const).map(f => (
            <button
              key={f}
              type="button"
              className={`btn btn-sm ${statusFilter === f ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setStatusFilter(f)}
              aria-pressed={statusFilter === f}
            >
              {f === 'all' ? `All (${points.length})` : f === 'reported' ? `Reported (${points.filter(p => p.status === 'reported').length})` : `Withheld (${points.filter(p => p.status === 'withheld').length})`}
            </button>
          ))}
        </div>
        {canFilterKey && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--clr-text-muted)' }}>
              {keyOnly ? 'Key vertices' : 'All sampled'} ({displayedPoints.length})
            </span>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setKeyOnly(k => !k)}
            >
              {keyOnly ? `Show All ${points.length} Points` : 'Show Key Vertices Only'}
            </button>
          </div>
        )}
      </div>
      <div className="results-table-wrap">
        <table className="results-table" aria-rowcount={displayedPoints.length}>
          <caption>
            Extracted Data Points — {points.filter(p => p.status === 'reported').length} reported,{' '}
            {points.filter(p => p.status === 'withheld').length} withheld
          </caption>
          <thead>
            <tr>
              <th scope="col">#</th>
              {isCategorical && <th scope="col">Label</th>}
              {!isCategorical && <th scope="col">X Value</th>}
              <th scope="col">Y Value</th>
              <th scope="col">Confidence</th>
              <th scope="col">Status</th>
            </tr>
          </thead>
          <tbody>
            {displayedPoints.map((pt) => (
              <tr key={pt.id} data-status={pt.status} aria-label={`Point ${pt.id}: ${pt.status}`}>
                <td>{pt.id}</td>
                {isCategorical && (
                  <td>{pt.label ?? <span style={{ color: 'var(--clr-text-muted)', fontStyle: 'italic' }}>—</span>}</td>
                )}
                {!isCategorical && (
                  <td>
                    {pt.x !== null ? pt.x.toFixed(2) : (
                      <span className="badge badge-withheld" aria-label="Withheld">WITHHELD</span>
                    )}
                  </td>
                )}
                <td>
                  {pt.y !== null ? pt.y.toFixed(2) : (
                    <span className="badge badge-withheld" aria-label="Withheld">WITHHELD</span>
                  )}
                </td>
                <td>
                  <div className="conf-bar" title={`Confidence: ${(pt.confidence * 100).toFixed(1)}%`}>
                    <div className="conf-bar__track" aria-hidden="true">
                      <div
                        className={`conf-bar__fill conf-bar__fill--${getConfClass(pt.confidence)}`}
                        style={{ width: `${(pt.confidence * 100).toFixed(0)}%` }}
                      />
                    </div>
                    <span style={{ fontSize: 'var(--text-xs)', fontFamily: 'var(--font-mono)', minWidth: '3rem', textAlign: 'right' }}>
                      {(pt.confidence * 100).toFixed(0)}%
                    </span>
                  </div>
                </td>
                <td>
                  <span
                    className={`badge badge-${pt.status}`}
                    aria-label={pt.status === 'withheld' ? `Withheld — ${pt.withhold_reason ?? ''}` : 'Reported'}
                  >
                    {pt.status === 'reported' ? '✓ Reported' : '✗ Withheld'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
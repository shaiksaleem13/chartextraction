import { useState, useEffect } from 'react';

interface Props {
  src: string;
  originalSrc?: string | null;
  chartType: string;
}

export default function AnnotatedImage({ src, originalSrc, chartType }: Props) {
  const [viewMode, setViewMode] = useState<'annotated' | 'original'>('annotated');
  const [zoomed, setZoomed] = useState(false);

  useEffect(() => {
    setViewMode('annotated');
  }, [src]);

  useEffect(() => {
    if (!zoomed) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setZoomed(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [zoomed]);

  const activeSrc = viewMode === 'original' && originalSrc ? originalSrc : src;

  return (
    <figure>
      {originalSrc && (
        <div style={{ display: 'flex', gap: 'var(--space-2)', marginBottom: 'var(--space-3)', flexWrap: 'wrap', alignItems: 'center' }}>
          <button
            type="button"
            className={`btn btn-sm ${viewMode === 'annotated' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setViewMode('annotated')}
          >
            Annotated Output
          </button>
          <button
            type="button"
            className={`btn btn-sm ${viewMode === 'original' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setViewMode('original')}
          >
            Original Chart
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setZoomed(true)}
            style={{ marginLeft: 'auto' }}
            aria-label="Enlarge chart image"
          >
            🔍 Zoom
          </button>
        </div>
      )}

      {!originalSrc && (
        <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 'var(--space-2)' }}>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setZoomed(true)}
            aria-label="Enlarge chart image"
          >
            🔍 Zoom
          </button>
        </div>
      )}

      <img
        src={activeSrc}
        alt={
          viewMode === 'original'
            ? `Original uploaded ${chartType.replace('_', ' ')} chart.`
            : `Annotated ${chartType.replace('_', ' ')} chart. Green circles mark reliably reported data points; red X marks indicate withheld points that did not meet the confidence threshold.`
        }
        className="annotated-image"
        style={{ cursor: 'zoom-in', maxHeight: 540, objectFit: 'contain', background: '#fff' }}
        onClick={() => setZoomed(true)}
        loading="lazy"
      />
      <figcaption style={{ fontSize: 'var(--text-xs)', color: 'var(--clr-text-muted)', marginTop: 'var(--space-2)', display: 'flex', gap: 'var(--space-4)', flexWrap: 'wrap' }}>
        <span>🟢 Reported points</span>
        <span>🔴 Withheld (abstained) points</span>
        <span>🟦 Calibrated plot boundary</span>
      </figcaption>

      {zoomed && (
        <div
          className="lightbox-backdrop"
          role="dialog"
          aria-modal="true"
          aria-label="Enlarged chart preview"
          onClick={() => setZoomed(false)}
        >
          <div className="lightbox-content" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <strong style={{ fontSize: 'var(--text-sm)' }}>
                {viewMode === 'original' ? 'Original Chart' : 'Annotated Chart'} ({chartType.replace('_', ' ')})
              </strong>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setZoomed(false)}
                autoFocus
              >
                ✕ Close (Esc)
              </button>
            </div>
            <img src={activeSrc} alt="Enlarged chart view" />
          </div>
        </div>
      )}
    </figure>
  );
}

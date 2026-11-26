import { useRef, useState, DragEvent, ChangeEvent } from 'react';
import { SampleChartItem } from '../types/api';

interface Props {
  onFile: (file: File) => void;
  onSample: (id: string) => void;
  samples: SampleChartItem[];
  loading: boolean;
}

export default function UploadZone({ onFile, onSample, samples, loading }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [preview, setPreview] = useState<{ name: string; url: string } | null>(null);
  const [showSamples, setShowSamples] = useState(true);

  const handleFile = (file: File) => {
    const url = URL.createObjectURL(file);
    setPreview({ name: file.name, url });
    onFile(file);
  };

  const onDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  const onInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
  };

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') inputRef.current?.click();
  };

  return (
    <div>
      {/* Main drop zone */}
      <div
        className={`upload-zone${dragging ? ' upload-zone--active' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
        onKeyDown={onKeyDown}
        role="button"
        tabIndex={0}
        aria-label="Upload chart image. Click or press Enter to open file picker, or drag and drop an image file here."
        aria-disabled={loading}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".png,.jpg,.jpeg,.bmp"
          onChange={onInputChange}
          className="upload-zone__input"
          tabIndex={-1}
          aria-hidden="true"
          disabled={loading}
        />
        <div className="upload-zone__icon" aria-hidden="true">📂</div>
        <div className="upload-zone__label">
          {dragging ? 'Drop to upload' : 'Click or drag & drop a chart image'}
        </div>
        <div className="upload-zone__hint">PNG, JPG, BMP · max 10 MB</div>

        {preview && (
          <div className="upload-zone__preview" onClick={(e) => e.stopPropagation()}>
            <img src={preview.url} alt={`Preview of uploaded chart: ${preview.name}`} />
            <span style={{ wordBreak: 'break-all' }}>{preview.name}</span>
          </div>
        )}
      </div>

      {/* Sample chart picker */}
      <div style={{ marginTop: 'var(--space-3)', textAlign: 'center' }}>
        <button
          className="btn btn-secondary btn-sm"
          onClick={() => setShowSamples(!showSamples)}
          aria-expanded={showSamples}
          aria-controls="sample-panel"
          disabled={loading}
        >
          🗂 Try a sample chart
        </button>
      </div>

      {showSamples && (
        <div id="sample-panel" aria-label="Built-in sample charts" style={{ marginTop: 'var(--space-4)' }}>
          <h3 style={{ marginBottom: 'var(--space-3)' }}>Sample Charts</h3>
          <div className="sample-grid">
            {samples.map((s) => (
              <button
                key={s.id}
                className="sample-card"
                onClick={() => { setShowSamples(false); onSample(s.id); }}
                aria-label={`Run analysis on ${s.name}. Expected: ${s.expected_reported} reported, ${s.expected_withheld} withheld.`}
              >
                <div className="sample-card__type">{s.chart_type.replace('_', ' ')}</div>
                <div className="sample-card__name">{s.name}</div>
                <div className="sample-card__desc">{s.description}</div>
                <div className="sample-card__stats">
                  <span className="badge badge-reported">✓ {s.expected_reported} reported</span>
                  {s.expected_withheld > 0 && (
                    <span className="badge badge-withheld">✗ {s.expected_withheld} withheld</span>
                  )}
                </div>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

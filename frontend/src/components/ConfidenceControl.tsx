interface Props {
  value: number;
  onChange: (v: number) => void;
  disabled?: boolean;
}
export default function ConfidenceControl({ value, onChange, disabled }: Props) {
  const pct = Math.round(value * 100);
  return (
    <div className="confidence-control">
      <label htmlFor="conf-slider">
        Abstention Confidence Threshold:{' '}
        <span className="slider-value" aria-label={`${pct} percent`}>{value.toFixed(2)}</span>
      </label>
      <div className="slider-wrap">
        <span style={{ fontSize: 'var(--text-xs)', color: 'var(--clr-text-muted)' }}>0.00</span>
        <input
          id="conf-slider"
          type="range"
          min={0}
          max={1}
          step={0.01}
          value={value}
          disabled={disabled}
          onChange={(e) => onChange(parseFloat(e.target.value))}
          aria-valuemin={0}
          aria-valuemax={1}
          aria-valuenow={value}
          aria-valuetext={`Confidence threshold ${pct}%`}
        />
        <span style={{ fontSize: 'var(--text-xs)', color: 'var(--clr-text-muted)' }}>1.00</span>
      </div>
      <p style={{ fontSize: 'var(--text-xs)', color: 'var(--clr-text-muted)', marginTop: 'var(--space-1)' }}>
        Points with composite reliability score below this value are withheld from the accessible data output.
        Default: 0.60. Higher values are stricter (more abstentions).
      </p>
    </div>
  );
}

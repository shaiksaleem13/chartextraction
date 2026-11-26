type Stage = 'idle' | 'active' | 'done' | 'error';

interface StageInfo {
  id: number;
  label: string;
  description: string;
  icon: string;
  status: Stage;
}

interface Props {
  currentStage: number; // 0 = idle, 1–4 = active, 5 = done, -1 = error
}

export default function PipelineProgress({ currentStage }: Props) {
  const stages: Omit<StageInfo, 'status'>[] = [
    { id: 1, label: 'Structure', description: 'Detecting plot region, axes and chart type', icon: '🔍' },
    { id: 2, label: 'Calibration', description: 'OCR tick labels, fit axis scale mapping', icon: '📐' },
    { id: 3, label: 'Extraction', description: 'Tracing bars, line curves, scatter dots', icon: '📊' },
    { id: 4, label: 'Confidence Gate', description: 'Scoring reliability, applying abstention', icon: '🛡' },
  ];

  const getStatus = (stageId: number): Stage => {
    if (currentStage === -1) return stageId <= 4 ? 'error' : 'idle';
    if (currentStage === 0) return 'idle';
    if (stageId < currentStage) return 'done';
    if (stageId === currentStage) return 'active';
    if (currentStage >= 5) return 'done';
    return 'idle';
  };

  return (
    <div aria-label="Pipeline progress" role="status" aria-live="polite">
      <div className="pipeline">
        {stages.map((s) => {
          const status = getStatus(s.id);
          const icon = status === 'done' ? '✓' : status === 'error' ? '✕' : s.icon;
          return (
            <div
              key={s.id}
              className={`pipeline__stage pipeline__stage--${status}`}
              aria-label={`Stage ${s.id}: ${s.label} — ${status}`}
              title={s.description}
            >
              <span className="pipeline__icon" aria-hidden="true">{icon}</span>
              <span>
                <strong>Stage {s.id}</strong><br />
                <span style={{ fontSize: 'var(--text-xs)' }}>{s.label}</span>
              </span>
            </div>
          );
        })}
      </div>
      {currentStage > 0 && currentStage <= 4 && (
        <p aria-live="assertive" style={{ fontSize: 'var(--text-sm)', color: 'var(--clr-text-muted)' }}>
          Running Stage {currentStage}: {stages[currentStage - 1].description}…
        </p>
      )}
    </div>
  );
}

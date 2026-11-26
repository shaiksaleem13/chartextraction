import { useState, useEffect } from 'react';
import { AnalysisResult, SampleChartItem } from '../types/api';
import { api } from '../api/client';
import UploadZone from '../components/UploadZone';
import PipelineProgress from '../components/PipelineProgress';
import ConfidenceControl from '../components/ConfidenceControl';
import AbstentionBadge from '../components/AbstentionBadge';
import ResultsTable from '../components/ResultsTable';
import AnnotatedImage from '../components/AnnotatedImage';
import AccessibleSummary from '../components/AccessibleSummary';
import ErrorBanner from '../components/ErrorBanner';

export default function Analyze() {
  const [samples, setSamples] = useState<SampleChartItem[]>([]);
  const [threshold, setThreshold] = useState(0.60);
  const [pendingThreshold, setPendingThreshold] = useState(0.60);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [stage, setStage] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [currentFile, setCurrentFile] = useState<File | null>(null);
  const [currentSample, setCurrentSample] = useState<string | null>(null);
  const [originalPreviewUrl, setOriginalPreviewUrl] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'table' | 'summary'>('table');

  useEffect(() => {
    api.listSamples().then(setSamples).catch(() => {});
  }, []);

  const runAnalysis = async (file: File, thresh: number) => {
    setError(null);
    setResult(null);
    setLoading(true);
    setStage(1);
    try {
      // Simulate staged progress for UX
      await delay(300); setStage(2);
      await delay(300); setStage(3);
      await delay(300); setStage(4);
      const res = await api.analyze(file, thresh);
      setStage(5);
      setResult(res);
      setThreshold(thresh);
    } catch (e: unknown) {
      setStage(-1);
      setError(e instanceof Error ? e.message : 'An unexpected error occurred.');
    } finally {
      setLoading(false);
    }
  };

  const handleFile = (file: File) => {
    setCurrentFile(file);
    setCurrentSample(null);
    setOriginalPreviewUrl(URL.createObjectURL(file));
    runAnalysis(file, pendingThreshold);
  };

  const handleSample = async (id: string) => {
    setCurrentSample(id);
    setCurrentFile(null);
    setOriginalPreviewUrl(api.getSampleImageUrl(id));
    setError(null);
    setResult(null);
    setLoading(true);
    setStage(1);
    try {
      await delay(300); setStage(2);
      await delay(300); setStage(3);
      await delay(300); setStage(4);
      const res = await api.analyzeSample(id, pendingThreshold);
      setStage(5);
      setResult(res);
      setThreshold(pendingThreshold);
    } catch (e: unknown) {
      setStage(-1);
      setError(e instanceof Error ? e.message : 'An unexpected error occurred.');
    } finally {
      setLoading(false);
    }
  };

  const rerun = () => {
    if (currentFile) runAnalysis(currentFile, pendingThreshold);
    else if (currentSample) handleSample(currentSample);
  };

  const downloadJSON = () => {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'chart_result.json';
    a.click();
  };

  const downloadImage = () => {
    if (!result?.annotated_image) return;
    const a = document.createElement('a');
    a.href = result.annotated_image;
    a.download = 'chart_annotated.png';
    a.click();
  };

  const downloadCSV = () => {
    if (!result) return;
    const header = 'id,label,x,y,confidence,status,withhold_reason\n';
    const rows = result.points.map(p =>
      [
        p.id,
        p.label ? `"${p.label.replace(/"/g, '""')}"` : '',
        p.x ?? '',
        p.y ?? '',
        p.confidence.toFixed(4),
        p.status,
        p.withhold_reason ? `"${p.withhold_reason.replace(/"/g, '""')}"` : '',
      ].join(',')
    ).join('\n');
    const blob = new Blob([header + rows], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'chart_data.csv';
    a.click();
  };

  return (
    <main id="main-content" className="page container">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', flexWrap: 'wrap', gap: 'var(--space-2)', marginBottom: 'var(--space-6)' }}>
        <h1 style={{ margin: 0 }}>Chart Analyzer</h1>
        <span className="text-sm text-muted">Supports single-series bar, line, scatter &amp; dot charts</span>
      </div>

      {/* Top 2-column control grid */}
      <div className="analyze-grid">
        {/* Upload section */}
        <section className="card" aria-labelledby="upload-title">
          <h2 id="upload-title" className="section-title">1. Upload or Select a Chart</h2>
          <UploadZone
            onFile={handleFile}
            onSample={handleSample}
            samples={samples}
            loading={loading}
          />
        </section>

        {/* Threshold control */}
        <section className="card" aria-labelledby="threshold-title">
          <h2 id="threshold-title" className="section-title">2. Confidence Gate</h2>
          <ConfidenceControl
            value={pendingThreshold}
            onChange={setPendingThreshold}
            disabled={loading}
          />
          {(currentFile || currentSample) && (
            <button
              className="btn btn-primary"
              onClick={rerun}
              disabled={loading}
              aria-label={`Re-analyze with threshold ${pendingThreshold.toFixed(2)}`}
              style={{ marginTop: 'var(--space-3)', width: '100%', justifyContent: 'center' }}
            >
              {loading ? '⏳ Analyzing…' : '🔄 Re-analyze with this threshold'}
            </button>
          )}
          <div style={{ marginTop: 'var(--space-4)', padding: 'var(--space-3)', background: 'var(--clr-surface-alt)', borderRadius: 'var(--radius-md)', border: '1px solid var(--clr-border)', fontSize: 'var(--text-xs)', color: 'var(--clr-text-muted)' }}>
            <strong style={{ color: 'var(--clr-text)' }}>Supported charts:</strong> Single-series vertical/horizontal bars, line charts, scatter/connected-scatter plots, and dot plots.<br />
            <strong style={{ color: 'var(--clr-text)' }}>Not supported:</strong> Dual-axis combo charts, pie charts, and 3D charts.
          </div>
        </section>
      </div>

      {/* Pipeline progress */}
      {(loading || stage !== 0) && (
        <section className="section" aria-labelledby="progress-title">
          <h2 id="progress-title" className="visually-hidden">Pipeline Progress</h2>
          <PipelineProgress currentStage={stage} />
          {loading && (
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', marginTop: 'var(--space-4)' }}>
              <span className="spinner" aria-hidden="true" />
              <span aria-live="polite" aria-atomic="true">Analyzing chart, please wait…</span>
            </div>
          )}
        </section>
      )}

      {/* Error */}
      {error && <ErrorBanner message={error} />}

      {/* Results */}
      {result && !loading && (
        <section className="section" aria-labelledby="results-title" aria-live="polite">
          <h2 id="results-title" className="section-title">3. Results</h2>

          {/* Overview cards */}
          <div className="metrics-grid">
            {[
              { label: 'Chart Type', value: result.chart_type.replace('_', ' '), sub: `${(result.type_confidence * 100).toFixed(1)}% confidence` },
              { label: 'X Axis', value: result.axis_info.x_scale, sub: `Status: ${result.axis_info.status}` },
              { label: 'Y Axis', value: result.axis_info.y_scale, sub: `Residual: ${result.axis_info.residual.toFixed(4)}` },
              { label: 'Detected', value: String(result.counts.detected), sub: 'total points' },
              { label: 'Reported', value: String(result.counts.reported), sub: 'above threshold' },
              { label: 'Withheld', value: String(result.counts.withheld), sub: 'below threshold' },
            ].map(c => (
              <div key={c.label} className="metric-card">
                <div className="metric-card__label">{c.label}</div>
                <div className="metric-card__value">{c.value}</div>
                <div className="metric-card__sub">{c.sub}</div>
              </div>
            ))}
          </div>

          {/* Abstention banner */}
          <AbstentionBadge withheld={result.counts.withheld} total={result.counts.detected} />

          {/* ===== ANNOTATED IMAGE — always visible inline ===== */}
          {result.annotated_image && (
            <div className="card" style={{ padding: 'var(--space-4)', marginBottom: 'var(--space-4)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                <h3 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>🖼 Chart Inspection</h3>
                <div style={{ display: 'flex', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
                  <button className="btn btn-secondary btn-sm" onClick={downloadImage} aria-label="Download annotated chart image">
                    ⬇ PNG
                  </button>
                  <button className="btn btn-secondary btn-sm" onClick={downloadCSV} aria-label="Download extracted data as CSV file">
                    📄 CSV
                  </button>
                  <button className="btn btn-secondary btn-sm" onClick={downloadJSON} aria-label="Download extracted data as JSON file">
                    📥 JSON
                  </button>
                </div>
              </div>
              <AnnotatedImage src={result.annotated_image} originalSrc={originalPreviewUrl} chartType={result.chart_type} />
            </div>
          )}

          {/* Tabs: Data Table / Summary */}
          <div role="tablist" aria-label="Results view" className="tabs">
            {(['table', 'summary'] as const).map((tab) => (
              <button
                key={tab}
                role="tab"
                className="tab-btn"
                aria-selected={activeTab === tab}
                aria-controls={`panel-${tab}`}
                id={`tab-${tab}`}
                onClick={() => setActiveTab(tab)}
              >
                {tab === 'table' ? '📋 Data Table' : '📝 Accessible Summary'}
              </button>
            ))}
          </div>

          {/* Tab Panels */}
          <div role="tabpanel" id="panel-table" aria-labelledby="tab-table" hidden={activeTab !== 'table'}>
            <ResultsTable points={result.points} chartType={result.chart_type} />
          </div>
          <div role="tabpanel" id="panel-summary" aria-labelledby="tab-summary" hidden={activeTab !== 'summary'}>
            <AccessibleSummary summary={result.accessible_summary} />
          </div>
        </section>
      )}
    </main>
  );
}

function delay(ms: number) {
  return new Promise<void>(r => setTimeout(r, ms));
}

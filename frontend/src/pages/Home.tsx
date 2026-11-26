import { navigate } from '../hooks/useLocation';

export default function Home() {
  return (
    <main id="main-content">
      {/* Hero */}
      <section className="hero" aria-labelledby="hero-title">
        <div className="hero__badges">
          <span className="hero__badge">AIML-72</span>
          <span className="hero__badge">KL University (KLEF)</span>
          <span className="hero__badge">CSE-2</span>
          <span className="hero__badge">WCAG AA Accessible</span>
        </div>
        <h1 id="hero-title">Making Chart Images Machine-Readable for Accessibility</h1>
        <p style={{ fontSize: 'var(--text-base)', opacity: 0.85, maxWidth: 580, margin: '0 auto var(--space-6)' }}>
          A four-stage OpenCV &amp; Tesseract OCR pipeline that converts bar, line, scatter
          and dot chart images into trustworthy numerical data for screen-reader users —
          with a <strong>Confidence-Gated Abstention Layer</strong> that withholds low-confidence
          values rather than reporting them as fact.
        </p>
        <div style={{ display: 'flex', gap: 'var(--space-3)', justifyContent: 'center', flexWrap: 'wrap' }}>
          <button className="btn btn-primary" onClick={() => navigate('/analyze')} style={{ background: '#fff', color: 'var(--clr-primary)', border: 'none' }}>
            🚀 Try the Analyzer
          </button>
          <button className="btn btn-secondary" onClick={() => navigate('/about')} style={{ color: '#fff', borderColor: '#fff' }}>
            📖 Learn More
          </button>
        </div>
      </section>

      {/* Key Features */}
      <section className="page container" aria-labelledby="features-title">
        <h2 id="features-title" className="section-title">Key Features</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(260px,1fr))', gap: 'var(--space-4)' }}>
          {[
            { icon: '🛡', title: 'Confidence-Gated Abstention', desc: 'Points below the reliability threshold are withheld — not reported with false precision. A wrong number is worse than no number.' },
            { icon: '🔍', title: '4-Stage Pipeline', desc: 'Structure Detection → Axis Calibration → Series Extraction → Confidence Gate. Each stage is independently testable and swappable.' },
            { icon: '♿', title: 'Screen-Reader First', desc: 'Outputs structured JSON, plain-language accessible summaries, and annotated images designed for NVDA / JAWS users.' },
            { icon: '📊', title: 'Multi-Chart Support', desc: 'Vertical & horizontal bar, line, scatter, and dot charts with linear, logarithmic, and categorical axis support.' },
            { icon: '🧠', title: 'Swappable Classifier', desc: 'The OpenCV heuristic classifier implements IChartClassifier — drop in a CNN or ViT model with no pipeline changes.' },
            { icon: '📐', title: 'Real-Time Threshold Control', desc: 'Adjust the confidence threshold slider and re-run analysis instantly to explore abstention sensitivity.' },
          ].map(f => (
            <div key={f.title} className="card card--interactive">
              <div style={{ fontSize: '2rem', marginBottom: 'var(--space-2)' }} aria-hidden="true">{f.icon}</div>
              <h3 style={{ marginBottom: 'var(--space-2)' }}>{f.title}</h3>
              <p style={{ margin: 0, fontSize: 'var(--text-sm)', color: 'var(--clr-text-muted)' }}>{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Pipeline Diagram */}
      <section className="container" style={{ marginBottom: 'var(--space-12)' }} aria-labelledby="pipeline-title">
        <h2 id="pipeline-title" className="section-title">Pipeline Overview</h2>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 'var(--text-sm)' }} aria-label="Four-stage pipeline description">
            <thead>
              <tr>
                <th scope="col" style={{ padding: 'var(--space-3)', background: 'var(--clr-surface)', borderBottom: '2px solid var(--clr-border)', textAlign: 'left' }}>Stage</th>
                <th scope="col" style={{ padding: 'var(--space-3)', background: 'var(--clr-surface)', borderBottom: '2px solid var(--clr-border)', textAlign: 'left' }}>Module</th>
                <th scope="col" style={{ padding: 'var(--space-3)', background: 'var(--clr-surface)', borderBottom: '2px solid var(--clr-border)', textAlign: 'left' }}>Description</th>
                <th scope="col" style={{ padding: 'var(--space-3)', background: 'var(--clr-surface)', borderBottom: '2px solid var(--clr-border)', textAlign: 'left' }}>Output</th>
              </tr>
            </thead>
            <tbody>
              {[
                ['1', 'Structure Detection', 'OpenCV contour analysis classifies chart type and locates plot bounds, axes and legend', 'chart_type, type_confidence, plot_bbox'],
                ['2', 'Axis Calibration', 'Tesseract OCR reads tick labels; linear/log/categorical scale fitting with NRMSE residual', 'scale type, residual, pixel→value mapping'],
                ['3', 'Series Extraction', 'Contour/keypoint tracing extracts bar tops, line curves, scatter centroids', 'Raw extracted points with pixel coordinates'],
                ['4', 'Confidence Gate', 'C_i = 0.30·S_cal + 0.50·S_det + 0.20·S_ocr; withheld if C_i < threshold', 'status: reported | withheld, abstained flag'],
              ].map(([s, m, d, o]) => (
                <tr key={s}>
                  <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--clr-border)', fontWeight: 700 }}>Stage {s}</td>
                  <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--clr-border)', fontFamily: 'var(--font-mono)' }}>{m}</td>
                  <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--clr-border)' }}>{d}</td>
                  <td style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--clr-border)', color: 'var(--clr-text-muted)' }}>{o}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}

export default function About() {
  return (
    <main id="main-content" className="page container">
      <div className="about-section">
        <h1 style={{ marginBottom: 'var(--space-6)' }}>About This Project</h1>

        {/* Background */}
        <section className="section card" aria-labelledby="bg-title">
          <h2 id="bg-title" className="section-title">Research Background</h2>
          <p>
            Over 253 million people live with moderate to severe visual impairment globally.
            Charts embedded in academic papers, news articles, dashboards and medical reports are
            effectively inaccessible to screen-reader users who rely on structured text.
          </p>
          <p>
            Existing tools such as ChartOCR and VIEW extract data from chart images but suffer a
            critical flaw: they report extracted values even when the extraction is deeply uncertain,
            producing <strong>confidently wrong numbers</strong>. For a blind user who cannot visually
            cross-reference an image, this is worse than saying nothing.
          </p>
        </section>

        {/* Confidence Gate Explanation */}
        <section className="section card" aria-labelledby="cg-title">
          <h2 id="cg-title" className="section-title">The Confidence-Gated Abstention Layer</h2>
          <p>
            Our key innovation is <strong>principled abstention</strong>. Every extracted data
            point receives a composite reliability score:
          </p>
          <div className="accessible-summary" style={{ maxHeight: 'none', fontSize: 'var(--text-sm)' }}>
{`C_i = w_cal × S_cal  +  w_det × S_det_i  +  w_ocr × S_ocr

where:
  w_cal = 0.30  (Axis Calibration weight)
  w_det = 0.50  (Geometric Detection weight)
  w_ocr = 0.20  (OCR Confidence weight)

  S_cal   = max(0, 1 − fit_residual) × status_multiplier
  S_det_i = geometric confidence of this specific point
  S_ocr   = mean OCR confidence across tick labels

Abstention Rule:
  if C_i ≥ θ  → status = "reported"  (value returned)
  if C_i < θ  → status = "withheld"  (value suppressed to null)`}
          </div>
          <p style={{ marginTop: 'var(--space-4)' }}>
            The default threshold θ = 0.60. The UI slider lets you explore the sensitivity of
            the abstention gate in real time.
          </p>
        </section>

        {/* Limitations */}
        <section className="section card" aria-labelledby="lim-title">
          <h2 id="lim-title" className="section-title">⚠ Limitations</h2>
          <ul className="limitation-list">
            <li><strong>Numerical accuracy against external ground truth has not yet been formally validated</strong> on the full Benetech Kaggle benchmark. The evaluation script is included for use when verified ground-truth CSVs are available.</li>
            <li>The OpenCV heuristic classifier can misclassify complex or heavily annotated charts. The swappable <code>IChartClassifier</code> interface is provided specifically to allow a trained deep-learning model to replace it.</li>
            <li>OCR accuracy for small, non-standard, or rotated tick labels may be low, triggering higher abstention rates.</li>
            <li>Charts with overlapping elements, 3-D perspectives, or decorative image backgrounds are not supported.</li>
            <li>Logarithmic-scale axis calibration requires at least three non-zero tick labels for reliable fit.</li>
          </ul>
        </section>

        {/* Credits */}
        <section className="section card" aria-labelledby="credits-title">
          <h2 id="credits-title" className="section-title">Project Credits</h2>
          <table className="credits-table" aria-label="Project team details">
            <thead>
              <tr><th scope="col">Role</th><th scope="col">Name</th></tr>
            </thead>
            <tbody>
              {[
                ['Team Member', 'Vangavolu Sai Keerthi'],
                ['Team Member', 'Shaik Mansoor Saleem'],
                ['Team Member', 'Kancheti Revanthnadh Chowdary'],
                ['Team Member', 'Badina Venkata Durga Aravindh'],
                ['Project Guide', 'Dr. Penubaka Balaji'],
                ['Institution', 'KL University (KLEF), Dept. of CSE-2'],
                ['Project Code', 'AIML-72'],
              ].map(([role, name]) => (
                <tr key={role + name}>
                  <td style={{ fontWeight: 600 }}>{role}</td>
                  <td>{name}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        {/* Accessibility Statement */}
        <section className="section card" aria-labelledby="a11y-title">
          <h2 id="a11y-title" className="section-title">Accessibility of This UI</h2>
          <ul className="limitation-list">
            <li>Semantic HTML5 with proper heading hierarchy (h1 → h2 → h3) and landmark regions.</li>
            <li>Skip-to-content link for keyboard users.</li>
            <li>All interactive elements are keyboard-navigable with visible focus indicators (3px outline).</li>
            <li><code>aria-live</code> regions announce pipeline progress and analysis results to screen readers.</li>
            <li>Data table uses <code>&lt;caption&gt;</code>, <code>scope</code> attributes, and status distinctions via text AND colour.</li>
            <li>Respects <code>prefers-reduced-motion</code> — all animations disabled when the system preference is set.</li>
            <li>High-contrast toggle for visual accessibility.</li>
            <li>WCAG AA colour contrast ratios met across all theme variants.</li>
          </ul>
        </section>
      </div>
    </main>
  );
}

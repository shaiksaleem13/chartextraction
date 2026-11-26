import { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import Analyze from './pages/Analyze';
import About from './pages/About';
import { useLocation } from './hooks/useLocation';

export default function App() {
  const [highContrast, setHighContrast] = useState(false);
  const path = useLocation();

  const toggleContrast = () => {
    setHighContrast(prev => {
      const next = !prev;
      document.documentElement.setAttribute('data-theme', next ? 'high-contrast' : 'light');
      return next;
    });
  };

  // Respect system preference
  useEffect(() => {
    const mq = window.matchMedia('(prefers-contrast: more)');
    if (mq.matches) {
      setHighContrast(true);
      document.documentElement.setAttribute('data-theme', 'high-contrast');
    }
  }, []);

  const page =
    path === '/analyze' ? <Analyze /> :
    path === '/about'   ? <About /> :
                          <Home />;

  return (
    <>
      <a href="#main-content" className="skip-link">Skip to main content</a>
      <Navbar highContrast={highContrast} onToggleContrast={toggleContrast} />
      {page}
      <footer
        style={{ background: 'var(--clr-surface)', borderTop: '1px solid var(--clr-border)', padding: 'var(--space-6)', textAlign: 'center', fontSize: 'var(--text-sm)', color: 'var(--clr-text-muted)', marginTop: 'var(--space-12)' }}
        role="contentinfo"
      >
        <p>Making Chart Images Machine-Readable for Accessibility (AIML-72) · KL University (KLEF) CSE-2 · Guide: Dr. Penubaka Balaji</p>
        <p>Vangavolu Sai Keerthi · Shaik Mansoor Saleem · Kancheti Revanthnadh Chowdary · Badina Venkata Durga Aravindh</p>
      </footer>
    </>
  );
}

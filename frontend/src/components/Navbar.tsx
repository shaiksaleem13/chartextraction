import { useLocation } from '../hooks/useLocation';

interface Props {
  highContrast: boolean;
  onToggleContrast: () => void;
}
export default function Navbar({ highContrast, onToggleContrast }: Props) {
  const path = useLocation();
  return (
    <header>
      <nav className="navbar" aria-label="Main navigation">
        <div className="navbar__inner">
          <a href="/" className="navbar__brand" aria-label="Home">
            <span aria-hidden="true">📊</span>
            <span>Chart Extractor</span>
            <span className="navbar__tag">AIML-72</span>
          </a>
          <ul className="navbar__nav" role="list">
            <li><a href="/" aria-current={path === '/' ? 'page' : undefined}>Home</a></li>
            <li><a href="/analyze" aria-current={path === '/analyze' ? 'page' : undefined}>Analyze</a></li>
            <li><a href="/about" aria-current={path === '/about' ? 'page' : undefined}>About</a></li>
            <li>
              <button
                onClick={onToggleContrast}
                className="btn btn-sm"
                style={{ background: highContrast ? '#ffe000' : 'rgba(255,255,255,0.15)', color: highContrast ? '#000' : '#fff', border: '1px solid rgba(255,255,255,0.4)' }}
                aria-pressed={highContrast}
                aria-label={highContrast ? 'Disable high contrast mode' : 'Enable high contrast mode'}
              >
                {highContrast ? '☀ Normal' : '◑ High Contrast'}
              </button>
            </li>
          </ul>
        </div>
      </nav>
    </header>
  );
}

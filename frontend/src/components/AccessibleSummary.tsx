import { useState, useEffect } from 'react';

interface Props {
  summary: string;
}

export default function AccessibleSummary({ summary }: Props) {
  const [copied, setCopied] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const speechSupported = typeof window !== 'undefined' && 'speechSynthesis' in window;

  useEffect(() => {
    return () => {
      if (speechSupported) window.speechSynthesis.cancel();
    };
  }, [summary, speechSupported]);

  const copy = async () => {
    await navigator.clipboard.writeText(summary);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const toggleSpeak = () => {
    if (!speechSupported) return;
    if (speaking) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(summary);
    utter.rate = 1.0;
    utter.onend = () => setSpeaking(false);
    utter.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utter);
  };

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-3)', flexWrap: 'wrap' }}>
        <h3 style={{ margin: 0, marginRight: 'auto' }}>Accessible Summary</h3>
        {speechSupported && (
          <button
            type="button"
            className={`btn btn-sm ${speaking ? 'btn-primary' : 'btn-secondary'}`}
            onClick={toggleSpeak}
            aria-pressed={speaking}
            aria-label={speaking ? 'Stop reading summary aloud' : 'Read summary aloud using speech synthesis'}
          >
            {speaking ? '⏹ Stop Reading' : '🔊 Read Aloud'}
          </button>
        )}
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={copy}
          aria-live="polite"
          aria-label={copied ? 'Summary copied to clipboard' : 'Copy summary to clipboard'}
        >
          {copied ? '✓ Copied!' : '📋 Copy'}
        </button>
      </div>
      <div
        className="accessible-summary"
        role="region"
        aria-label="Accessible plain-language chart summary for screen readers"
        tabIndex={0}
      >
        {summary}
      </div>
    </div>
  );
}

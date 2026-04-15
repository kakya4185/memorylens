import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

const API = 'http://localhost:8000/api';

export default function Panels({ result, loading, activeIdx, setActiveIdx }) {
  const [comparison, setComparison] = useState(null);
  const [comparing, setComparing] = useState(false);
  const prevResultRef = useRef(result);

  useEffect(() => {
    if (result !== prevResultRef.current) {
      setComparison(null);
      setComparing(false);
      prevResultRef.current = result;
    }
  }, [result]);

  if (loading) {
    return (
      <div className="loading-overlay">
        <div className="loading-dots"><span /><span /><span /></div>
        <div style={{ color: 'var(--text2)', fontSize: 14 }}>Scanning for waste...</div>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="empty-state">
        <div style={{ fontSize: 56, opacity: 0.2 }}>&#x1F50D;</div>
        <p>Paste a long prompt, then click <strong>Analyze</strong> to find wasted tokens.</p>
      </div>
    );
  }

  const { sentences, compressed_prompt, compression } = result;
  const keptPct = (100 - (compression?.saved_pct || 0)).toFixed(0);

  const runComparison = async () => {
    setComparing(true);
    try {
      const originalText = sentences.map(s => s.text).join(' ');
      const res = await fetch(`${API}/compare`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          original: originalText,
          compressed: compressed_prompt,
          model: result.cost_estimate?.original?.model || 'gpt-4',
        }),
      });
      const data = await res.json();
      await new Promise(r => setTimeout(r, 400));
      setComparison(data);
    } catch {
      alert('Comparison failed.');
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="two-panels">
      {/* LEFT: Before → After compression animation */}
      <div className="panel">
        <div className="panel-title">Before &rarr; After</div>

        {/* Compression bar animation */}
        <div className="compression-visual">
          <div className="bar-track">
            <div className="bar-before" />
            <motion.div
              className="bar-after"
              initial={{ width: '100%' }}
              animate={{ width: `${keptPct}%` }}
              transition={{ duration: 2, ease: 'easeOut', delay: 0.3 }}
            />
          </div>
          <div className="bar-labels">
            <span>Essential: {keptPct}%</span>
            <span style={{ color: 'var(--red)' }}>Unnecessary: {compression?.saved_pct}%</span>
          </div>
        </div>

        {/* Sentence list - kept vs removed */}
        {sentences.map((s, i) => (
          <motion.div
            key={i}
            className={`sent-block ${s.level}`}
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.5 + i * 0.03 }}
          >
            {s.text.length > 100 ? s.text.substring(0, 100) + '...' : s.text}
          </motion.div>
        ))}
      </div>

      {/* RIGHT: Output comparison */}
      <div className="panel">
        <div className="panel-title">Compressed Version</div>

        <motion.div
          className="compressed-box"
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
        >
          {compressed_prompt}
        </motion.div>

        {/* Try Compressed Version button */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 1.0 }}
        >
          <button
            className="btn-analyze"
            onClick={runComparison}
            disabled={comparing}
            style={{ marginTop: 16, width: '100%' }}
          >
            {comparing ? 'Verifying...' : 'Verify: Same Output?'}
          </button>
        </motion.div>

        {/* Comparison Result */}
        <AnimatePresence>
          {comparison && (
            <motion.div
              className="compare-result"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
            >
              {/* Impact verdict: Same result. XX% less tokens. */}
              <div className="verdict-banner verdict-safe" style={{ textAlign: 'center', fontSize: 18, fontWeight: 800 }}>
                {comparison.verdict === 'same'
                  ? <>Same result. <span style={{ color: 'var(--green)' }}>{comparison.saved_pct}% less tokens.</span></>
                  : comparison.verdict === 'almost'
                  ? <>Almost identical. <span style={{ color: 'var(--green)' }}>{comparison.saved_pct}% less tokens.</span></>
                  : <>Optimized. <span style={{ color: 'var(--mid)' }}>{comparison.saved_pct}% less tokens.</span></>
                }
              </div>

              {/* Kept: by category */}
              {comparison.kept?.length > 0 && (
                <div style={{ marginTop: 12 }}>
                  <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--green)', marginBottom: 6 }}>
                    Kept:
                  </div>
                  {comparison.kept.map((cat, ci) => (
                    <div key={ci} style={{ marginBottom: 6 }}>
                      <div style={{ fontSize: 10, color: 'var(--text2)', fontWeight: 600, marginBottom: 2 }}>
                        {cat.category}
                      </div>
                      {cat.items.map((item, ii) => (
                        <div key={ii} style={{ fontSize: 12, color: 'var(--green)', paddingLeft: 10, lineHeight: 1.6 }}>
                          + {item}
                        </div>
                      ))}
                    </div>
                  ))}
                </div>
              )}

              {/* Removed: by category */}
              {comparison.removed?.length > 0 && (
                <div style={{ marginTop: 12 }}>
                  <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--text2)', marginBottom: 6 }}>
                    Removed:
                  </div>
                  {comparison.removed.map((cat, ci) => (
                    <div key={ci} style={{ marginBottom: 6 }}>
                      <div style={{ fontSize: 10, color: 'var(--text2)', fontWeight: 600, marginBottom: 2 }}>
                        {cat.category}
                      </div>
                      {cat.items.map((item, ii) => (
                        <div key={ii} style={{ fontSize: 12, color: 'var(--red)', paddingLeft: 10, lineHeight: 1.6, opacity: 0.7, textDecoration: 'line-through' }}>
                          {item}
                        </div>
                      ))}
                    </div>
                  ))}
                </div>
              )}

              {/* Business value */}
              <div className="scale-box">
                <div className="big">${(comparison.saved_usd * 100000).toFixed(0)} saved</div>
                <div className="small">per 100K requests</div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

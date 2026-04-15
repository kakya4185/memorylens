import { motion } from 'framer-motion';

export default function StatsBar({ result }) {
  const { compression, cost_estimate } = result;
  const savedTokens = compression?.saved_tokens || 0;
  const savedPct = compression?.saved_pct || 0;
  const savedUsd = cost_estimate?.saved_usd || 0;
  const savedAt100k = Math.round(savedUsd * 100000);

  return (
    <motion.div
      className="hero-impact"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
    >
      {/* ① Big number: 564 TOKENS YOU DON'T NEED */}
      <motion.div
        className="hero-number fire"
        initial={{ scale: 0, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ delay: 0.2, type: 'spring', stiffness: 150, damping: 12 }}
      >
        {savedTokens.toLocaleString()}
      </motion.div>
      <motion.div
        className="hero-label"
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
      >
        TOKENS YOU DON'T NEED
      </motion.div>

      {/* ② 1行: Same result. 45% less tokens. */}
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.8 }}
        style={{ marginTop: 16, fontSize: 20, fontWeight: 700, color: 'var(--text)' }}
      >
        Same result. <span style={{ color: 'var(--green)' }}>{savedPct}% less tokens.</span>
      </motion.div>

      {/* ③ Small text: $1,692 saved / 100K requests */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 1.1 }}
        style={{ marginTop: 8, fontSize: 14, color: 'var(--text2)' }}
      >
        <span style={{ color: 'var(--green)', fontWeight: 600 }}>${savedAt100k.toLocaleString()}</span> saved / 100K requests
      </motion.div>
    </motion.div>
  );
}

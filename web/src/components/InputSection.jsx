export default function InputSection({ text, setText, model, setModel, onAnalyze, onSample, loading, tokenCount }) {
  return (
    <div className="input-section">
      <div className="textarea-wrap">
        <textarea
          value={text}
          onChange={e => setText(e.target.value)}
          placeholder="Paste your long prompt or conversation log here..."
          disabled={loading}
        />
      </div>
      <div className="input-bar">
        <select value={model} onChange={e => setModel(e.target.value)}>
          <option value="gpt-4">GPT-4</option>
          <option value="gpt-4o">GPT-4o</option>
          <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
          <option value="claude-3-opus">Claude 3 Opus</option>
          <option value="claude-3.5-sonnet">Claude 3.5 Sonnet</option>
          <option value="claude-3-haiku">Claude 3 Haiku</option>
        </select>
        <button className="btn-analyze" onClick={onAnalyze} disabled={loading || !text.trim()}>
          {loading ? 'Analyzing...' : 'Analyze'}
        </button>
        <button className="btn-compare" onClick={onSample} disabled={loading} style={{ fontSize: 12 }}>
          Load Sample
        </button>
        {tokenCount != null && (
          <span className="token-count">{tokenCount.toLocaleString()} tokens</span>
        )}
      </div>
    </div>
  );
}

# 🧠 MemoryLens SDK

> See what your AI actually needs.

One-line prompt analysis & compression. Drop it into any LLM pipeline.

## Install

```bash
pip install memorylens
```

## Quick Start

```python
from memorylens import analyze_prompt, compress_prompt

result = analyze_prompt("Your long prompt here...")
print(f"Saved {result.saved_pct}% ({result.saved_tokens} tokens)")
print(f"Cost: ${result.original_cost_usd} → ${result.compressed_cost_usd}")

# Or just get the compressed version
short = compress_prompt("Your long prompt here...")
```

## CLI

```bash
memorylens analyze prompt.txt
memorylens compress prompt.txt -o short.txt
memorylens check prompt.txt --max-tokens 500   # CI gate
```

## API

| Function | Description |
|---|---|
| `analyze_prompt(text, model)` | Full analysis with sentence-level importance |
| `compress_prompt(text)` | Return compressed prompt string |
| `estimate_cost(tokens, model)` | USD cost estimate |

## Supported Models

`gpt-4`, `gpt-4o`, `gpt-3.5-turbo`, `claude-3-opus`, `claude-3.5-sonnet`, `claude-3-haiku`

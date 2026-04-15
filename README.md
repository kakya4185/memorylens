# 🧠 MemoryLens

**Cut your LLM cost by 40% in 1 command.**

MemoryLens shows what parts of your prompt actually matter, and removes the rest — without losing meaning.

Ships in two forms:
- 🖥 **Web App** — Paste a prompt, see the waste visually
- 🛠 **DevTool (SDK + CLI + API)** — Drop it into any LLM pipeline

---

## 🎥 Demos

- 🖥 **Web App demo** → https://youtu.be/U7NFVEGqGLE
- 🛠 **DevTool demo** → https://youtu.be/rJFrzDKUlhM

---

## 📦 Repository Structure

```
memorylens/
├── web/          # React + FastAPI web app (visual analyzer)
├── sdk/          # Python SDK — pip install memorylens
├── api/          # Standalone FastAPI REST server
├── demo/         # 30-second CLI demo for judges
├── examples/     # OpenAI wrapper, GitHub Action integration
└── README.md
```

---

## 🚀 Quick Start

### Option 1 — Web App (visual)

```bash
cd web
# Backend
cd backend && pip install -r requirements.txt && python server.py &
# Frontend
cd ../ && npm install && npm run dev
```
Open http://localhost:5173 and paste a prompt.

### Option 2 — SDK (one line)

```bash
pip install -e sdk/
```

```python
from memorylens import analyze_prompt

result = analyze_prompt("Your long prompt...")
print(f"Saved {result.saved_pct}% — ${result.saved_usd * 100000:.0f}/100K requests")
```

### Option 3 — CLI

```bash
memorylens analyze prompt.txt
memorylens compress prompt.txt -o short.txt
memorylens check prompt.txt --max-tokens 500   # CI gate
```

### Option 4 — REST API

```bash
cd api && pip install -r requirements.txt
uvicorn main:app
curl -X POST localhost:8000/analyze -d '{"text": "..."}'
```

---

## ⚡ Example Output

```
🧠 MemoryLens Analysis  (model: gpt-4)
──────────────────────────────────────────
  Tokens:      345 → 199
  Cost:       $0.0103 → $0.0060
  Reduction:  42.3%  (146 tokens saved)
  @ 100K req: $438 saved
──────────────────────────────────────────
```

---

## 🖥 Features

- 🔥 Token usage visualization
- 🎯 Importance heatmap (TF-IDF + positional + filler detection)
- ✂️ Deterministic compression (no LLM calls — zero cost, offline)
- 🔍 Input → Output traceability
- 💰 Cost estimation for GPT-4 / GPT-4o / Claude 3 family

---

## 🏗 Built With

Python · FastAPI · Uvicorn · Pydantic · tiktoken · React · Vite · Framer Motion · Docker · GitHub Actions

---

## 🎯 Use Cases

- LLM application developers cutting API costs
- Prompt engineers tightening prompts
- AI startups enforcing token budgets in CI
- Platform teams adding LLM cost observability

---

## 🧠 Key Insight

> Most of the prompt is not used.
> MemoryLens helps you identify and remove that waste.

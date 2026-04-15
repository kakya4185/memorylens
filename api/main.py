"""MemoryLens REST API. Thin wrapper around the SDK."""
import sys
from pathlib import Path

# Make the SDK importable without install (for local dev)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sdk"))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from memorylens import analyze_prompt, compress_prompt, estimate_cost

app = FastAPI(title="MemoryLens API", version="0.1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


class PromptRequest(BaseModel):
    text: str
    model: str = "gpt-4"


class CompressRequest(BaseModel):
    text: str


@app.post("/analyze")
async def analyze(req: PromptRequest):
    return analyze_prompt(req.text, model=req.model).to_dict()


@app.post("/compress")
async def compress(req: CompressRequest):
    return {"compressed": compress_prompt(req.text)}


@app.get("/estimate")
async def estimate(tokens: int, model: str = "gpt-4"):
    return {"tokens": tokens, "model": model, "cost_usd": estimate_cost(tokens, model)}


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

"""MemoryLens core: token analysis, importance scoring, compression."""
import re
import math
from collections import Counter
from dataclasses import dataclass, field, asdict
from typing import Optional

try:
    import tiktoken
    _ENCODER = tiktoken.encoding_for_model("gpt-4")
except Exception:
    _ENCODER = None


MODEL_COSTS = {
    "gpt-4": 0.03,
    "gpt-4o": 0.005,
    "gpt-3.5-turbo": 0.0005,
    "claude-3-opus": 0.015,
    "claude-3.5-sonnet": 0.003,
    "claude-3-haiku": 0.00025,
}


@dataclass
class Sentence:
    index: int
    text: str
    tokens: int
    importance: float
    level: str


@dataclass
class AnalyzeResult:
    total_tokens: int
    compressed_tokens: int
    saved_tokens: int
    saved_pct: float
    original_cost_usd: float
    compressed_cost_usd: float
    saved_usd: float
    model: str
    compressed_prompt: str
    sentences: list = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["sentences"] = [asdict(s) for s in self.sentences]
        return d


def _tokenize(text: str) -> list:
    if _ENCODER:
        return _ENCODER.encode(text)
    return text.split()


def _split_sentences(text: str) -> list:
    parts = re.split(r'(?<=[.!?。！？\n])\s*', text)
    return [p.strip() for p in parts if p.strip()]


_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "to", "of", "in", "for",
    "on", "with", "at", "by", "from", "as", "into", "through", "during",
    "before", "after", "above", "below", "between", "and", "but", "or",
    "not", "no", "nor", "so", "if", "then", "than", "too", "very",
    "just", "about", "also", "that", "this", "these", "those", "it",
    "its", "i", "me", "my", "we", "our", "you", "your", "he", "she",
    "they", "them", "their", "which", "who", "whom", "what", "where",
    "when", "how", "all", "each", "every", "both", "few", "more",
    "most", "other", "some", "such", "only", "own", "same",
}

_IMPORTANT_PATTERNS = {
    "problem": r'\b(error|bug|issue|problem|fail|crash|broken|slow|timeout|bottleneck|race condition|critical)\b',
    "action": r'\b(need|must|require|implement|migrate|redesign|fix|resolve|address|urgent)\b',
    "technical": r'\b(database|api|server|query|latency|throughput|scalab|performance|security|compliance)\b',
    "specific": r'\b(\d+%|\d+ms|\d+\s*seconds?|\$[\d,]+|\d+,\d{3}|\d+k\b|99\.\d+%)\b',
}

_FILLER_PATTERNS = [
    r'\b(additionally|furthermore|moreover|also|one more thing)\b',
    r'\b(background information|may or may not be relevant)\b',
    r'\b(i also want to mention|i should note|by the way)\b',
    r'\b(you are an expert|you have deep expertise|your communication style)\b',
    r'\b(please provide|please help|can you help)\b',
    r'\b(for example|for instance|such as|e\.g\.|i\.e\.)\b',
]


def _compute_importance(sentences: list) -> list:
    if not sentences:
        return []

    sentence_words = []
    for s in sentences:
        sentence_words.append(re.findall(r'\b\w+\b', s.lower()))

    num_sentences = len(sentences)
    doc_freq = Counter()
    for words in sentence_words:
        for w in set(words):
            doc_freq[w] += 1

    raw_scores = []
    results = []

    for i, (sent, words) in enumerate(zip(sentences, sentence_words)):
        if not words:
            results.append(Sentence(i, sent, len(_tokenize(sent)), 0.0, "low"))
            raw_scores.append(0.0)
            continue

        content_words = [w for w in words if w not in _STOPWORDS]
        tfidf = 0
        if content_words:
            for w in content_words:
                tf = content_words.count(w) / len(content_words)
                idf = math.log(num_sentences / max(doc_freq[w], 1)) + 1
                tfidf += tf * idf
            tfidf /= len(content_words)

        keyword_score = 0
        sent_lower = sent.lower()
        for cat, pat in _IMPORTANT_PATTERNS.items():
            matches = re.findall(pat, sent_lower)
            keyword_score += len(matches) * (0.4 if cat == "specific" else 0.2)

        filler_penalty = 0
        for pat in _FILLER_PATTERNS:
            if re.search(pat, sent_lower):
                filler_penalty += 0.5

        position_score = 0
        if i >= num_sentences - 3:
            position_score = 0.3
        elif i <= 1:
            position_score = -0.2

        length_factor = min(len(content_words) / 8, 1.0)
        score = (tfidf * length_factor) + keyword_score - filler_penalty + position_score
        raw_scores.append(score)

        results.append(Sentence(i, sent, len(_tokenize(sent)), score, ""))

    if results:
        sorted_scores = sorted(raw_scores)
        n = len(sorted_scores)
        high_threshold = sorted_scores[max(int(n * 0.70), 0)] if n > 0 else 0
        med_threshold = sorted_scores[max(int(n * 0.40), 0)] if n > 0 else 0

        min_s = min(raw_scores)
        max_s = max(raw_scores)
        score_range = max_s - min_s if max_s != min_s else 1

        for j, r in enumerate(results):
            r.importance = round((raw_scores[j] - min_s) / score_range, 3)
            if raw_scores[j] >= high_threshold:
                r.level = "high"
            elif raw_scores[j] >= med_threshold:
                r.level = "medium"
            else:
                r.level = "low"

    return results


def compress_prompt(prompt: str) -> str:
    """Compress a prompt by keeping only high/medium importance sentences.

    Example:
        >>> compress_prompt("You are an expert. Fix the bug in the database.")
        'Fix the bug in the database.'
    """
    sentences = _split_sentences(prompt)
    scored = _compute_importance(sentences)
    kept = [s for s in scored if s.level in ("high", "medium")]
    if not kept:
        kept = scored[:3]
    return " ".join(s.text for s in kept)


def estimate_cost(tokens: int, model: str = "gpt-4") -> float:
    """Estimate USD cost for a given token count and model."""
    return round(tokens / 1000 * MODEL_COSTS.get(model, 0.03), 6)


def analyze_prompt(prompt: str, model: str = "gpt-4") -> AnalyzeResult:
    """Analyze a prompt: count tokens, score importance, suggest compression.

    Example:
        >>> result = analyze_prompt("Your long prompt here...")
        >>> print(f"Saved {result.saved_pct}% ({result.saved_tokens} tokens)")
    """
    total_tokens = len(_tokenize(prompt))
    sentences = _split_sentences(prompt)
    scored = _compute_importance(sentences)

    kept = [s for s in scored if s.level in ("high", "medium")]
    if not kept:
        kept = scored[:3]
    compressed_prompt = " ".join(s.text for s in kept)
    compressed_tokens = len(_tokenize(compressed_prompt))

    saved_tokens = total_tokens - compressed_tokens
    saved_pct = round(saved_tokens / max(total_tokens, 1) * 100, 1)

    orig_cost = estimate_cost(total_tokens, model)
    comp_cost = estimate_cost(compressed_tokens, model)

    return AnalyzeResult(
        total_tokens=total_tokens,
        compressed_tokens=compressed_tokens,
        saved_tokens=saved_tokens,
        saved_pct=saved_pct,
        original_cost_usd=orig_cost,
        compressed_cost_usd=comp_cost,
        saved_usd=round(orig_cost - comp_cost, 6),
        model=model,
        compressed_prompt=compressed_prompt,
        sentences=scored,
    )

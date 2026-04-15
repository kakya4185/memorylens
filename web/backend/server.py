"""MemoryLens Backend: Token analysis + importance scoring + compression suggestions"""
import re
import math
from collections import Counter
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

try:
    import tiktoken
    ENCODER = tiktoken.encoding_for_model("gpt-4")
except Exception:
    ENCODER = None

app = FastAPI(title="MemoryLens API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- Model definitions ----

class AnalyzeRequest(BaseModel):
    text: str
    model: str = "gpt-4"

class AnalyzeResponse(BaseModel):
    total_tokens: int
    sentences: list
    compression: dict
    cost_estimate: dict
    compressed_prompt: str

# ---- Cost per unit (USD per 1K tokens, input) ----

MODEL_COSTS = {
    "gpt-4": 0.03,
    "gpt-4o": 0.005,
    "gpt-3.5-turbo": 0.0005,
    "claude-3-opus": 0.015,
    "claude-3.5-sonnet": 0.003,
    "claude-3-haiku": 0.00025,
}

# ---- Analysis logic ----

def tokenize(text: str) -> list[int]:
    if ENCODER:
        return ENCODER.encode(text)
    return text.split()


def split_sentences(text: str) -> list[str]:
    parts = re.split(r'(?<=[.!?。！？\n])\s*', text)
    return [p.strip() for p in parts if p.strip()]


def compute_importance(sentences: list[str]) -> list[dict]:
    """TF-IDF based importance scoring (forced distribution method)

    Design: Always distribute approximately 30% high / 30% medium / 40% low regardless of sentence count.
    Uses relative ranking to ensure compression works even for long texts.
    """
    if not sentences:
        return []

    # Word frequency (TF)
    all_words = []
    sentence_words = []
    for s in sentences:
        words = re.findall(r'\b\w+\b', s.lower())
        sentence_words.append(words)
        all_words.extend(words)

    num_sentences = len(sentences)

    # IDF calculation
    doc_freq = Counter()
    for words in sentence_words:
        for w in set(words):
            doc_freq[w] += 1

    # Stopwords (common words that should reduce importance)
    stopwords = {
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

    # Important keywords (boosted by domain)
    important_patterns = {
        "problem": r'\b(error|bug|issue|problem|fail|crash|broken|slow|timeout|bottleneck|race condition|critical)\b',
        "action": r'\b(need|must|require|implement|migrate|redesign|fix|resolve|address|urgent)\b',
        "technical": r'\b(database|api|server|query|latency|throughput|scalab|performance|security|compliance)\b',
        "specific": r'\b(\d+%|\d+ms|\d+\s*seconds?|\$[\d,]+|\d+,\d{3}|\d+k\b|99\.\d+%)\b',
    }

    # Filler patterns (reduce importance)
    filler_patterns = [
        r'\b(additionally|furthermore|moreover|also|one more thing)\b',
        r'\b(background information|may or may not be relevant)\b',
        r'\b(i also want to mention|i should note|by the way)\b',
        r'\b(you are an expert|you have deep expertise|your communication style)\b',
        r'\b(please provide|please help|can you help)\b',
        r'\b(for example|for instance|such as|e\.g\.|i\.e\.)\b',
    ]

    # Score calculation for each sentence
    raw_scores = []
    results = []

    for i, (sent, words) in enumerate(zip(sentences, sentence_words)):
        if not words:
            results.append({
                "index": i, "text": sent, "tokens": len(tokenize(sent)),
                "importance": 0.0, "level": "low",
            })
            raw_scores.append(0.0)
            continue

        # 1) TF-IDF (excluding stopwords)
        content_words = [w for w in words if w not in stopwords]
        tfidf = 0
        if content_words:
            for w in content_words:
                tf = content_words.count(w) / len(content_words)
                idf = math.log(num_sentences / max(doc_freq[w], 1)) + 1
                tfidf += tf * idf
            tfidf /= len(content_words)  # Normalize by sentence length (suppress long sentence bias)

        # 2) Important keyword bonus
        keyword_score = 0
        sent_lower = sent.lower()
        for cat, pat in important_patterns.items():
            matches = re.findall(pat, sent_lower)
            if cat == "specific":  # Strongly boost specific numbers
                keyword_score += len(matches) * 0.4
            else:
                keyword_score += len(matches) * 0.2

        # 3) Filler penalty
        filler_penalty = 0
        for pat in filler_patterns:
            if re.search(pat, sent_lower):
                filler_penalty += 0.5

        # 4) Position score (last question sentences are important, opening persona setup is low)
        position_score = 0
        if i >= num_sentences - 3:  # Last 3 sentences = questions/requests
            position_score = 0.3
        elif i <= 1:  # Opening = persona/preamble (usually verbose)
            position_score = -0.2

        # 5) Sentence length factor (too short sentences have low importance)
        length_factor = min(len(content_words) / 8, 1.0)

        score = (tfidf * length_factor) + keyword_score - filler_penalty + position_score
        raw_scores.append(score)

        results.append({
            "index": i, "text": sent, "tokens": len(tokenize(sent)),
            "importance": score, "level": "",
        })

    # Forced distribution based on relative ranking (percentile method)
    if results:
        sorted_scores = sorted(raw_scores)
        n = len(sorted_scores)
        # Threshold: top 30% = high, next 30% = medium, bottom 40% = low
        high_threshold = sorted_scores[max(int(n * 0.70), 0)] if n > 0 else 0
        med_threshold = sorted_scores[max(int(n * 0.40), 0)] if n > 0 else 0

        # Normalize (0-1)
        min_s = min(raw_scores) if raw_scores else 0
        max_s = max(raw_scores) if raw_scores else 1
        score_range = max_s - min_s if max_s != min_s else 1

        for j, r in enumerate(results):
            normalized = round((raw_scores[j] - min_s) / score_range, 3)
            r["importance"] = normalized

            if raw_scores[j] >= high_threshold:
                r["level"] = "high"
            elif raw_scores[j] >= med_threshold:
                r["level"] = "medium"
            else:
                r["level"] = "low"

    return results


def generate_compressed(sentences_data: list[dict], original_text: str) -> str:
    """Compress prompt based on importance (non-AI version)"""
    # Keep only high + medium
    kept = [s for s in sentences_data if s["level"] in ("high", "medium")]
    if not kept:
        kept = sentences_data[:3]  # Fallback

    compressed = " ".join(s["text"] for s in kept)
    return compressed


def compute_compression(original_tokens: int, compressed_tokens: int) -> dict:
    if original_tokens == 0:
        return {"ratio": 0, "saved_tokens": 0, "saved_pct": 0}

    saved = original_tokens - compressed_tokens
    pct = round(saved / original_tokens * 100, 1)
    return {
        "ratio": round(compressed_tokens / original_tokens, 3),
        "saved_tokens": saved,
        "saved_pct": pct,
    }


def estimate_cost(tokens: int, model: str) -> dict:
    cost_per_1k = MODEL_COSTS.get(model, 0.03)
    cost = tokens / 1000 * cost_per_1k
    return {
        "model": model,
        "tokens": tokens,
        "cost_usd": round(cost, 6),
        "cost_per_1k": cost_per_1k,
    }


# ---- API endpoints ----

@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze(req: AnalyzeRequest):
    text = req.text.strip()
    model = req.model

    # Tokenize
    tokens = tokenize(text)
    total_tokens = len(tokens)

    # Split sentences → importance scoring
    sentences = split_sentences(text)
    scored = compute_importance(sentences)

    # Compression suggestion
    compressed = generate_compressed(scored, text)
    compressed_tokens = len(tokenize(compressed))

    # Compression ratio calculation
    compression = compute_compression(total_tokens, compressed_tokens)

    # Cost estimation (original vs compressed)
    original_cost = estimate_cost(total_tokens, model)
    compressed_cost = estimate_cost(compressed_tokens, model)

    return AnalyzeResponse(
        total_tokens=total_tokens,
        sentences=scored,
        compression=compression,
        cost_estimate={
            "original": original_cost,
            "compressed": compressed_cost,
            "saved_usd": round(original_cost["cost_usd"] - compressed_cost["cost_usd"], 6),
        },
        compressed_prompt=compressed,
    )


class CompareRequest(BaseModel):
    original: str
    compressed: str
    model: str = "gpt-4"

class CategoryItem(BaseModel):
    category: str
    items: list[str]

class CompareResponse(BaseModel):
    original_tokens: int
    compressed_tokens: int
    saved_pct: float
    original_cost_usd: float
    compressed_cost_usd: float
    saved_usd: float
    semantic_similarity: float
    kept: list  # CategoryItem dicts
    removed: list  # CategoryItem dicts
    verdict: str


@app.post("/api/compare", response_model=CompareResponse)
async def compare(req: CompareRequest):
    """Quality comparison: original prompt vs compressed prompt"""
    orig_tokens = len(tokenize(req.original))
    comp_tokens = len(tokenize(req.compressed))
    saved_pct = round((orig_tokens - comp_tokens) / max(orig_tokens, 1) * 100, 1)

    orig_cost = estimate_cost(orig_tokens, req.model)
    comp_cost = estimate_cost(comp_tokens, req.model)

    # Kept/removed analysis by category
    kept, removed = _categorize_changes(req.original, req.compressed)

    # Similarity: based on number of kept categories
    total_cats = len(kept) + len(removed)
    # Weight by total kept items vs total removed items
    kept_items = sum(len(c["items"]) for c in kept)
    removed_items = sum(len(c["items"]) for c in removed)
    similarity = round(kept_items / max(kept_items + removed_items, 1), 3)

    if similarity >= 0.75:
        verdict = "same"
    elif similarity >= 0.5:
        verdict = "almost"
    else:
        verdict = "different"

    return CompareResponse(
        original_tokens=orig_tokens,
        compressed_tokens=comp_tokens,
        saved_pct=saved_pct,
        original_cost_usd=orig_cost["cost_usd"],
        compressed_cost_usd=comp_cost["cost_usd"],
        saved_usd=round(orig_cost["cost_usd"] - comp_cost["cost_usd"], 6),
        semantic_similarity=similarity,
        kept=kept,
        removed=removed,
        verdict=verdict,
    )


def _categorize_changes(original: str, compressed: str) -> tuple[list, list]:
    """Compare original text with compressed version and classify kept/removed by category"""
    orig_lower = original.lower()
    comp_lower = compressed.lower()

    # Category definitions: (category name, search pattern list)
    categories = {
        "Performance Issues": [
            (r'(?:slow|latency|3 seconds|200ms|performance|bottleneck|query time)', "slow queries / latency issues"),
            (r'(?:race condition|conflict|locking)', "race conditions / conflicts"),
            (r'(?:synchronous|block|pipeline)', "synchronous bottlenecks"),
        ],
        "System Architecture": [
            (r'(?:postgresql|database|rds)', "database (PostgreSQL/RDS)"),
            (r'(?:redis|elasticache|cach)', "caching layer (Redis)"),
            (r'(?:celery|background task)', "task processing (Celery)"),
            (r'(?:ec2|load balancer|aws)', "infrastructure (AWS/EC2)"),
            (r'(?:monolith|microservice)', "architecture pattern"),
        ],
        "Requirements": [
            (r'(?:notification|alert|sms|push)', "notification system"),
            (r'(?:telemedicine|video|screen sharing)', "telemedicine features"),
            (r'(?:audit|logging|compliance)', "audit logging / compliance"),
            (r'(?:reporting|analytics|dashboard)', "analytics / reporting"),
            (r'(?:hipaa|regulation|legal)', "HIPAA compliance"),
            (r'(?:lab result|hl7|fhir)', "lab integration (HL7/FHIR)"),
        ],
        "Scale & Metrics": [
            (r'(?:50,000|daily active user)', "50K daily active users"),
            (r'(?:2 million|api request)', "2M API requests/day"),
            (r'(?:\$45,000|monthly.*bill)', "$45K monthly cost"),
            (r'(?:99\.9%|uptime|sla)', "99.9% uptime SLA"),
            (r'(?:10,000 lab|results per hour)', "10K lab results/hour"),
            (r'(?:500 concurrent|video session)', "500 concurrent sessions"),
            (r'(?:30 seconds|within \d+ second)', "30s delivery requirement"),
            (r'(?:90 days|within.*next)', "90-day deadline"),
        ],
        "Team & Background": [
            (r'(?:12 developers|3 qa|2 devops|team consist)', "team size & composition"),
            (r'(?:jenkins|ci/cd|github|jira)', "CI/CD tooling"),
            (r'(?:react native|mobile app)', "mobile app stack"),
            (r'(?:kafka|spark|data engineer)', "new hire / Kafka experience"),
            (r'(?:failed attempt|abandoned|18 months)', "past migration failure"),
            (r'(?:deployment.*45 minutes|maintenance window)', "deployment process"),
        ],
        "Persona & Filler": [
            (r'(?:you are an expert|years of experience|expertise)', "persona instructions"),
            (r'(?:communication style|precise.*actionable)', "style instructions"),
            (r'(?:additionally|one more thing|also want to mention)', "filler phrases"),
            (r'(?:please provide|please help|can you help)', "politeness phrases"),
            (r'(?:may or may not be relevant|background information)', "hedging language"),
        ],
    }

    kept = []
    removed = []

    for cat_name, patterns in categories.items():
        cat_kept_items = []
        cat_removed_items = []

        for pattern, label in patterns:
            in_original = bool(re.search(pattern, orig_lower))
            in_compressed = bool(re.search(pattern, comp_lower))

            if in_original and in_compressed:
                cat_kept_items.append(label)
            elif in_original and not in_compressed:
                cat_removed_items.append(label)

        if cat_kept_items:
            kept.append({"category": cat_name, "items": cat_kept_items})
        if cat_removed_items:
            removed.append({"category": cat_name, "items": cat_removed_items})

    return kept, removed


def _check_key_info(original: str, compressed: str) -> tuple[list, list]:
    """Check whether key information from the original text is preserved in the compressed version

    Extracts contextualized key facts, not just standalone numbers.
    """
    orig_lower = original.lower()
    comp_lower = compressed.lower()

    # 1) Contextualized numbers (meaningful chunks like "50,000 daily active users")
    fact_patterns = [
        # Monetary amounts
        (r'\$[\d,]+(?:\.\d+)?(?:\s*(?:per|/)\s*\w+)?', None),
        # Numbers + units (people, items, seconds, hours, etc.)
        (r'\d[\d,]*(?:\.\d+)?\s*(?:%|ms|seconds?|minutes?|hours?|days?|users?|requests?'
         r'|locations?|developers?|engineers?|clinics?|sessions?|results?)', None),
        # X to Y / from X to Y patterns
        (r'from\s+\d[\d,]*\s*\w*\s+to\s+(?:over\s+)?\d[\d,]*\s*\w*', None),
        # within X minutes/seconds
        (r'within\s+\d+\s+(?:seconds?|minutes?|hours?)', None),
    ]

    facts = []
    for pat, _ in fact_patterns:
        for m in re.finditer(pat, orig_lower):
            val = m.group().strip()
            if len(val) >= 3 and val not in facts:
                facts.append(val)

    # 2) Tech stack and proper nouns (deduplicated)
    tech_pattern = (
        r'\b(?:postgresql|redis|django|react native|react|fastapi|aws|kafka|spark|'
        r'hipaa|celery|ec2|rds|elasticache|websocket|docker|kubernetes|twilio|'
        r'fhir|hl7|jenkins|github|jira)\b'
    )
    techs = list(dict.fromkeys(re.findall(tech_pattern, orig_lower)))

    # 3) Problem keywords (contextualized short phrases)
    problem_phrases = []
    problem_pat = re.compile(
        r'(\w+\s+(?:is|are|has|have)\s+(?:becoming\s+)?(?:increasingly\s+)?'
        r'(?:slow|inadequate|insufficient|a (?:major )?bottleneck))',
        re.IGNORECASE,
    )
    for m in problem_pat.finditer(orig_lower):
        phrase = m.group().strip()
        if phrase not in problem_phrases:
            problem_phrases.append(phrase)

    # 4) Requirements (need to X, must X)
    action_pat = re.compile(r'(?:need to|must|require)\s+\w+(?:\s+\w+)?', re.IGNORECASE)
    actions = []
    for m in action_pat.finditer(orig_lower):
        a = m.group().strip()
        if a not in actions:
            actions.append(a)

    # Combine all key information (deduplicated, with limit)
    all_keys = []
    seen = set()
    for item in facts + techs + problem_phrases + actions:
        normalized = item.strip().lower()
        if normalized not in seen and len(normalized) >= 2:
            seen.add(normalized)
            all_keys.append(item)

    # Check if included in compressed version
    preserved = []
    lost = []
    for key in all_keys:
        if key.lower() in comp_lower:
            preserved.append(key)
        else:
            lost.append(key)

    return preserved[:15], lost[:8]


@app.get("/api/health")
async def health():
    return {"status": "ok", "tiktoken": ENCODER is not None}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

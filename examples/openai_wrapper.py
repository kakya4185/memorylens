"""Drop-in OpenAI wrapper: auto-compress before sending."""
from memorylens import analyze_prompt


def chat_with_memorylens(client, prompt: str, model: str = "gpt-4", auto_compress: bool = True):
    """Same signature as openai.chat — but cheaper."""
    result = analyze_prompt(prompt, model=model)
    final_prompt = result.compressed_prompt if auto_compress else prompt

    print(f"[MemoryLens] {result.total_tokens} → {result.compressed_tokens} tokens "
          f"({result.saved_pct}% saved, ${result.saved_usd:.4f})")

    return client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": final_prompt}],
    )


if __name__ == "__main__":
    # Demo without actual API call
    sample = (
        "You are an expert Python developer with deep expertise. "
        "Additionally, I should note that you have extensive experience. "
        "Please help me fix the database connection bug. "
        "The query is slow (3 seconds) due to a missing index."
    )
    result = analyze_prompt(sample)
    print(f"Original: {result.total_tokens} tokens")
    print(f"Compressed: {result.compressed_tokens} tokens ({result.saved_pct}% saved)")
    print(f"\nSent to API:\n{result.compressed_prompt}")

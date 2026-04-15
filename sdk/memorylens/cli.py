"""MemoryLens CLI: `memorylens analyze prompt.txt`"""
import argparse
import json
import sys
from pathlib import Path

from .core import analyze_prompt, compress_prompt, MODEL_COSTS


RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"


def _read_input(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def _cmd_analyze(args):
    text = _read_input(args.file)
    result = analyze_prompt(text, model=args.model)

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
        return

    print(f"{BOLD}🧠 MemoryLens Analysis{RESET}  {DIM}(model: {result.model}){RESET}")
    print(f"{DIM}{'─' * 50}{RESET}")
    print(f"  Tokens:     {RED}{result.total_tokens:>6}{RESET} → {GREEN}{result.compressed_tokens}{RESET}")
    print(f"  Cost:       {RED}${result.original_cost_usd:.4f}{RESET} → {GREEN}${result.compressed_cost_usd:.4f}{RESET}")
    print(f"  Reduction:  {BOLD}{GREEN}{result.saved_pct}%{RESET}  ({result.saved_tokens} tokens saved)")
    print(f"  @ 100K req: {BOLD}{GREEN}${result.saved_usd * 100000:.0f} saved{RESET}")
    print(f"{DIM}{'─' * 50}{RESET}")

    if args.verbose:
        print(f"\n{BOLD}Sentence breakdown:{RESET}")
        for s in result.sentences:
            color = {"high": RED, "medium": YELLOW, "low": DIM}[s.level]
            text_preview = s.text[:70] + ("..." if len(s.text) > 70 else "")
            print(f"  {color}[{s.level:6}]{RESET} {text_preview}")


def _cmd_compress(args):
    text = _read_input(args.file)
    compressed = compress_prompt(text)
    if args.out:
        Path(args.out).write_text(compressed, encoding="utf-8")
        print(f"{GREEN}✓{RESET} Written to {args.out}", file=sys.stderr)
    else:
        print(compressed)


def _cmd_check(args):
    """CI mode: fail if reduction exceeds threshold (cost regression gate)."""
    text = _read_input(args.file)
    result = analyze_prompt(text, model=args.model)

    threshold = args.max_tokens
    if threshold and result.total_tokens > threshold:
        print(
            f"{RED}✗ FAIL{RESET} prompt has {result.total_tokens} tokens "
            f"(limit: {threshold}). Cost: ${result.original_cost_usd:.4f}/req.",
            file=sys.stderr,
        )
        print(
            f"  {YELLOW}→ MemoryLens suggests {result.compressed_tokens} tokens "
            f"({result.saved_pct}% reduction).{RESET}",
            file=sys.stderr,
        )
        sys.exit(1)

    print(
        f"{GREEN}✓ OK{RESET} {result.total_tokens} tokens, "
        f"${result.original_cost_usd:.4f}/req"
    )


def main():
    parser = argparse.ArgumentParser(
        prog="memorylens",
        description="See what your AI actually needs.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_analyze = sub.add_parser("analyze", help="Analyze a prompt file")
    p_analyze.add_argument("file", help="Prompt file path (or '-' for stdin)")
    p_analyze.add_argument("--model", default="gpt-4", choices=list(MODEL_COSTS.keys()))
    p_analyze.add_argument("--json", action="store_true", help="Output JSON")
    p_analyze.add_argument("-v", "--verbose", action="store_true", help="Show sentence breakdown")
    p_analyze.set_defaults(func=_cmd_analyze)

    p_compress = sub.add_parser("compress", help="Output a compressed prompt")
    p_compress.add_argument("file", help="Prompt file path (or '-' for stdin)")
    p_compress.add_argument("-o", "--out", help="Write to file instead of stdout")
    p_compress.set_defaults(func=_cmd_compress)

    p_check = sub.add_parser("check", help="CI gate: fail if tokens exceed threshold")
    p_check.add_argument("file", help="Prompt file path (or '-' for stdin)")
    p_check.add_argument("--model", default="gpt-4", choices=list(MODEL_COSTS.keys()))
    p_check.add_argument("--max-tokens", type=int, help="Fail if prompt exceeds this token count")
    p_check.set_defaults(func=_cmd_check)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

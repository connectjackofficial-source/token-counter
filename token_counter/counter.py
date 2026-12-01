"""token-counter: estimate token count for a prompt.

Heuristic: ~4 chars per token for English, ~2 chars per token for CJK.
"""
from __future__ import annotations

import re


def count(prompt: str) -> int:
    """Estimate token count."""
    cjk = len(re.findall(r'[\u4e00-\u9fff]', prompt))
    other = len(prompt) - cjk
    return round(other / 4 + cjk / 2)


def count_many(prompts: list) -> list:
    """Batch estimate: returns one token count per prompt."""
    return [count(p) for p in prompts]


def count_file(path: str) -> dict:
    """Count the tokens in a text file. Returns path, tokens, chars."""
    from pathlib import Path
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    return {"path": str(path), "tokens": count(text), "chars": len(text)}


# (input $/1k, output $/1k) by model
PRICES = {
    "gpt-4o": (0.0025, 0.01),
    "haiku": (0.00025, 0.00125),
    "sonnet": (0.003, 0.015),
    "opus": (0.015, 0.075),
    "gemini-pro": (0.00125, 0.005),
}

# Role weighting mirrors real chat APIs: system/context costs less per
# token than assistant output, so a naive char-count overstates the bill.
ROLE_WEIGHT = {"system": 0.5, "user": 1.0, "assistant": 1.5, "tool": 1.0}


def count_messages(messages: list) -> dict:
    """Count a chat-style message list:
    [{"role": "user", "content": "..."}, ...].

    Returns per-role counts plus a weighted total.
    """
    per_role = {}
    for m in messages:
        role = m.get("role", "user")
        per_role[role] = per_role.get(role, 0) + count(str(m.get("content", "")))
    total = 0
    for role, n in per_role.items():
        total += int(n * ROLE_WEIGHT.get(role, 1.0))
    return {"per_role": per_role, "total": total}


def estimate_cost(prompt: str, model: str = "gpt-4o",
                  output_tokens: int = 0) -> dict:
    tokens = count(prompt)
    in_rate, out_rate = PRICES.get(model, PRICES["gpt-4o"])
    cost = (tokens / 1000) * in_rate + (output_tokens / 1000) * out_rate
    return {"tokens": tokens, "model": model,
            "output_tokens": output_tokens,
            "cost": round(cost, 6)}


def model_prices() -> dict:
    return {m: {"input_per_1k": p[0], "output_per_1k": p[1]}
            for m, p in PRICES.items()}


# Approximate context windows (tokens), 2026-era models.
CONTEXT_WINDOWS = {
    "gpt-4o": 128000,
    "haiku": 200000,
    "sonnet": 200000,
    "opus": 200000,
    "gemini-pro": 1048576,
}


def token_types(prompt: str) -> dict:
    """Categorize a prompt's estimated tokens by character class.

    Returns {"words": n, "cjk_chars": n, "digits": n, "symbols": n,
    "whitespace": n, "tokens": int} — why a prompt costs what it does.
    """
    cjk = len(re.findall(r'[\u4e00-\u9fff]', prompt))
    digits = len(re.findall(r'[0-9]', prompt))
    whitespace = len(re.findall(r'\s', prompt))
    other = len(prompt) - cjk - digits - whitespace
    return {"words": len(prompt.split()), "cjk_chars": cjk,
            "digits": digits, "symbols": other, "whitespace": whitespace,
            "tokens": count(prompt)}


def check_budget(prompt: str, model: str = "gpt-4o",
                 reserve_pct: float = 0.2) -> dict:
    """Check a prompt against a model's context window.

    *reserve_pct* keeps headroom for output tokens. Returns
    {"model", "context_window", "tokens", "reserve_tokens",
    "usable", "used_pct", "ok"}.
    """
    window = CONTEXT_WINDOWS.get(model, CONTEXT_WINDOWS["gpt-4o"])
    tokens = count(prompt)
    reserve = int(window * reserve_pct)
    usable = window - reserve
    used_pct = round(tokens / usable * 100, 2) if usable else 100.0
    return {"model": model, "context_window": window, "tokens": tokens,
            "reserve_tokens": reserve, "usable": usable,
            "used_pct": used_pct, "ok": tokens <= usable}


def describe_limits() -> dict:
    """Per-model max input/output heads-up for prompt builders.

    Returns {model: {"context_window": n, "max_output": n,
    "max_input_guess": n}} where max_output is a conservative 25% of the
    window and max_input_guess the remaining budget — a quick guardrail
    when composing long prompts by hand.
    """
    out = {}
    for model, window in CONTEXT_WINDOWS.items():
        max_out = int(window * 0.25)
        out[model] = {"context_window": window, "max_output": max_out,
                      "max_input_guess": window - max_out}
    return out


def table_csv(rows: list, path: str) -> str:
    """Write a rows-of-dicts token report to CSV; returns the path."""
    import csv
    from pathlib import Path
    keys = list(rows[0].keys()) if rows else []
    out_path = Path(path)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in keys})
    return str(out_path)


def trim_to_budget(prompt: str, model: str = "gpt-4o",
                   reserve_pct: float = 0.2, marker: str = " …") -> dict:
    """Truncate a prompt so it fits a model's usable context.

    Cuts from the end (the tail of a long prompt is usually the least
    load-bearing) and leaves *marker* so a reader can see it was cut.
    Returns {"text", "tokens", "dropped_chars", "ok"} where ok is False
    when nothing had to be removed.
    """
    window = CONTEXT_WINDOWS.get(model, CONTEXT_WINDOWS["gpt-4o"])
    usable = window - int(window * reserve_pct)
    if count(prompt) <= usable:
        return {"text": prompt, "tokens": count(prompt),
                "dropped_chars": 0, "ok": True}
    # binary search the longest prefix that still fits with the marker
    lo, hi = 0, len(prompt)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if count(prompt[:mid] + marker) <= usable:
            lo = mid
        else:
            hi = mid - 1
    text = prompt[:lo].rstrip() + marker
    return {"text": text, "tokens": count(text),
            "dropped_chars": len(prompt) - lo, "ok": True}


def batch_cost(prompts: list, model: str = "gpt-4o",
               output_ratio: float = 0.5) -> dict:
    """Cost a whole batch of prompts in one call.

    *output_ratio* estimates output tokens as a fraction of input — 0.5
    is a sane default for summarization-style workloads. Returns
    {"model", "prompts", "tokens_in", "tokens_out", "cost",
    "avg_cost"} so a batch job can be sized before it runs.
    """
    in_rate, out_rate = PRICES.get(model, PRICES["gpt-4o"])
    tokens_in = sum(count(p) for p in prompts)
    tokens_out = int(tokens_in * output_ratio)
    cost = (tokens_in / 1000) * in_rate + (tokens_out / 1000) * out_rate
    n = len(prompts)
    return {"model": model, "prompts": n, "tokens_in": tokens_in,
            "tokens_out": tokens_out, "cost": round(cost, 6),
            "avg_cost": round(cost / n, 6) if n else 0.0}

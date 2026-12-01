"""token-counter batch 5: budget trimming and batch costing."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from token_counter.counter import batch_cost, count, trim_to_budget


def test_trim_to_budget_cuts_tail():
    # a window tiny enough to force a cut: fence it with reserve_pct=0
    long = "word " * 110000  # ~550k chars -> ~137k estimated tokens
    r = trim_to_budget(long, model="gpt-4o", reserve_pct=0.0)
    assert r["ok"] is True
    assert r["text"].endswith("…")
    assert r["dropped_chars"] > 0
    assert r["tokens"] <= 128000
    assert len(r["text"]) < len(long)
    print("test_trim_to_budget_cuts_tail: ok")


def test_trim_to_budget_noop_when_it_fits():
    short = "hello world"
    r = trim_to_budget(short)
    assert r == {"text": short, "tokens": count(short),
                 "dropped_chars": 0, "ok": True}
    print("test_trim_to_budget_noop_when_it_fits: ok")


def test_batch_cost_scales_with_prompts():
    prompts = ["a" * 400, "b" * 800]  # 100 and 200 estimated tokens
    r = batch_cost(prompts, model="gpt-4o", output_ratio=0.5)
    assert r["prompts"] == 2
    assert r["tokens_in"] == 300
    assert r["tokens_out"] == 150
    # 300/1000 * 0.0025 + 150/1000 * 0.01 = 0.00075 + 0.0015
    assert r["cost"] == 0.00225
    assert r["avg_cost"] == 0.001125
    assert batch_cost([], model="gpt-4o")["cost"] == 0.0
    print("test_batch_cost_scales_with_prompts: ok")


if __name__ == "__main__":
    test_trim_to_budget_cuts_tail()
    test_trim_to_budget_noop_when_it_fits()
    test_batch_cost_scales_with_prompts()
    print("token-counter batch5 tests passed")

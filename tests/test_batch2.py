"""Tests for token-counter batch 2: token_types and check_budget."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from token_counter.counter import token_types, check_budget


def test_token_types():
    t = token_types("hello 42 中文 world")
    assert t["words"] == 4, t
    assert t["cjk_chars"] == 2, t
    assert t["digits"] == 2, t
    assert t["tokens"] > 0
    # chars = cjk + digits + symbols + whitespace
    assert t["cjk_chars"] + t["digits"] + t["symbols"] + t["whitespace"] \
        == len("hello 42 中文 world")
    print("test_token_types: ok")


def test_check_budget():
    small = check_budget("tiny prompt", model="gpt-4o")
    assert small["ok"] is True
    assert small["context_window"] == 128000
    assert small["reserve_tokens"] == 25600
    big = check_budget("x" * 500000, model="gpt-4o")
    assert big["ok"] is False
    assert big["used_pct"] > 100
    print("test_check_budget: ok")


if __name__ == "__main__":
    test_token_types()
    test_check_budget()
    print("token-counter batch2 tests passed")

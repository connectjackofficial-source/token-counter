"""Tests for token-counter batch 4: model limits and CSV export."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from token_counter.counter import describe_limits, table_csv, count


def test_describe_limits_guardrails():
    lim = describe_limits()
    assert set(lim) == {"gpt-4o", "haiku", "sonnet", "opus", "gemini-pro"}
    for m, d in lim.items():
        assert d["max_output"] + d["max_input_guess"] == d["context_window"]
        assert d["max_output"] > 0
    print("test_describe_limits_guardrails: ok")


def test_table_csv_roundtrip(tmp: Path):
    rows = [{"file": "a.py", "tokens": count("def a(): pass"),
             "chars": 14},
            {"file": "b.md", "tokens": count("hello world"), "chars": 11}]
    p = table_csv(rows, str(tmp / "report.csv"))
    assert Path(p).exists()
    text = Path(p).read_text(encoding="utf-8")
    assert text.startswith("file,tokens,chars")
    assert "a.py" in text and "b.md" in text
    print("test_table_csv_roundtrip: ok")


if __name__ == "__main__":
    import shutil
    d = tempfile.mkdtemp()
    try:
        test_describe_limits_guardrails()
        test_table_csv_roundtrip(Path(d))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("token-counter batch4 tests passed")

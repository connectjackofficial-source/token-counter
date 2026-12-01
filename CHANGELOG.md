# Changelog

## 0.5.0 - 2026-11-28

- `trim_to_budget(prompt, model)` — cut a prompt down to the usable
  context window with a marker, reporting how much was dropped
- `batch_cost(prompts, model, output_ratio)` — size a batch job before
  it runs: total input/output tokens, cost and per-prompt average

## 0.4.0 - 2026-10-28

- `describe_limits()` — per-model context-window / max-output guardrails
  for prompt builders
- `table_csv()` — write a token report (rows of dicts) to CSV

## 0.3.0 - 2026-10-10

- `count_messages()` chat-style counting with role weighting
- CLI `--messages` JSON input

## 0.2.0 - 2026-10-08

- `count_many()` batch counting
- Output-token cost estimation (input + output)
- `--file` batch mode in CLI
- Per-model input/output price table

## 0.1.0 - 2026-10-06

- Initial release
- Token counting heuristic (English + CJK)
- Cost estimation for 5 models
- CLI

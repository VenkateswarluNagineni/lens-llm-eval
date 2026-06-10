# Phase 1 — Core data model (design notes)

## What landed
- `dataset.py` with the three core types:
  - `EvalCase` — one input plus optional `context`, `reference`, and free-form `metadata`.
  - `EvalResult` — a model's `output` for a case, the `scores` it earned, and a `passed` flag.
  - `EvalSuite` — a named collection of cases; `len()` / iterable; `from_jsonl` / `to_jsonl`.
- `load_results_jsonl` for reading back results.
- 6 tests: roundtrip, blank-line skipping, malformed-line error reporting, results roundtrip.

## Decisions & trade-offs
- **JSONL as the interchange format.** One JSON object per line streams without loading the
  whole file, diffs cleanly in git (one case = one line), and is the de-facto standard for
  eval/golden datasets. Chosen over a single JSON array (doesn't stream, noisy diffs) or CSV
  (no nesting for `context`/`metadata`).
- **`context` and `reference` are optional.** Not every eval has a gold answer — some check
  guardrails or format only. Making them optional keeps one model usable for reference-based
  *and* reference-free evals.
- **Case vs. Result split.** Inputs (`EvalCase`) and outputs (`EvalResult`) are separate types
  joined by `case_id`. This lets the same golden suite be re-run across models/prompts, with
  each run producing its own results file — exactly what regression gating (phase 10) needs.
- **Loader reports the offending line.** `from_jsonl` raises `path:lineno: invalid EvalCase`
  on bad input instead of a bare pydantic error, so fixing a 500-line dataset is trivial.
- **pydantic does the JSON.** `model_validate_json` / `model_dump_json` handle (de)serialization
  and validation in one step, so there's no hand-rolled `json` parsing to drift out of sync
  with the schema.

## Next
Phase 2: the pluggable evaluator interface — register the Phase-0 metrics (exact match,
token-F1, groundedness) behind a common protocol and aggregate per-suite scores into a report.

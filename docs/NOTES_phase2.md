# Phase 2 — Pluggable evaluator interface (design notes)

## What landed
- `lens/evaluators.py`:
  - `Evaluator` — a `runtime_checkable` `Protocol`: a `name` + `evaluate(case, output)`.
  - `ExactMatch`, `TokenF1`, `Groundedness` — the Phase-0 metric *functions* wrapped as
    evaluators and registered by name.
  - A small registry (`register` / `get_evaluator` / `available` / `resolve`).
  - `evaluate_case(case, output, evaluators=None)` → one `EvalResult` with scores.
  - `score_suite(results)` → per-evaluator suite means (the CI-gate number).
- `tests/test_evaluators.py` — 9 tests; ruff + pytest green, no network.

## Decisions & trade-offs
- **Protocol, not a base class.** Using `typing.Protocol` keeps the contract structural:
  the Phase-6 LLM-as-judge, or any user evaluator, satisfies `Evaluator` just by having
  the right shape — no import of ours, no inheritance. `@runtime_checkable` lets tests
  assert conformance with `isinstance`.
- **`None` means "not applicable", not zero.** An evaluator returns `None` when the case
  lacks what it needs (e.g. `exact_match` with no `reference`). `score_suite` then *skips*
  those, so a metric's mean reflects only the cases it actually scored. Zero-filling would
  silently punish a suite for cases an evaluator was never meant to grade — a subtle way to
  make a model look worse than it is.
- **Name registry.** Evaluators are addressable by string so a later declarative harness
  (Phase 7, `suite.yaml`) can select them by name without importing classes. `resolve(None)`
  expands to all registered evaluators — the natural default for a full run.
- **Scores constrained to `[0, 1]`.** A uniform range keeps aggregation and thresholding
  meaningful across heterogeneous evaluators.

## Next
Phase 3: the model-runner abstraction — one interface over multiple targets, with an
Anthropic (Claude) runner plus a deterministic mock runner so the eval loop is testable
offline. That closes the loop: runner produces outputs → evaluators score them.

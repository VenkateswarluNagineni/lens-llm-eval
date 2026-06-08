# Lens Roadmap

Built in public, one phase at a time. Each phase ships tested code + a `docs/NOTES_<phase>.md`
design note. The daily build routine picks up the next unchecked phase.

> Convention: `[ ]` not started · `[~]` in progress · `[x]` done.

## Foundations
- [x] **Phase 0 — Scaffold.** Packaging, match metrics (exact match, token-F1),
  deterministic groundedness proxy, PII guardrail + redaction, `lens` CLI, tests, ruff,
  CI, Docker skeleton, roadmap.
- [ ] **Phase 1 — Core data model.** `EvalCase`, `EvalResult`, `EvalSuite` schemas;
  JSONL golden-dataset loader.
- [ ] **Phase 2 — Evaluator interface.** Pluggable evaluator protocol; register the
  Phase-0 metrics behind it; aggregate suite scores.

## Runners & guardrails
- [ ] **Phase 3 — Model runner abstraction.** One interface for multiple targets;
  Anthropic (Claude) runner + a deterministic mock runner for tests.
- [ ] **Phase 4 — Output guardrails.** JSON-schema validation, refusal detection,
  jailbreak/prompt-injection heuristics behind `GuardResult`.
- [ ] **Phase 5 — OOD-prompt detection.** Embed the eval set; flag prompts far from the
  evaluated distribution (distance/energy score).

## Faithfulness & calibration
- [ ] **Phase 6 — LLM-as-judge groundedness.** Model-graded faithfulness, *validated*
  against the deterministic proxy and human labels (agreement reported).
- [ ] **Phase 7 — Declarative eval harness.** YAML-defined suites; `lens run suite.yaml`
  produces a report; golden snapshots.
- [ ] **Phase 8 — Calibration.** Reliability diagrams + Expected Calibration Error on
  model confidence; temperature-scaling helper.

## Delivery & gating
- [ ] **Phase 9 — FastAPI eval service.** Submit runs, fetch reports, compare versions.
- [ ] **Phase 10 — CI regression gate.** Pytest plugin / action that fails the build when
  a metric regresses beyond a threshold vs. the baseline.
- [ ] **Phase 11 — Report generator.** HTML eval report: per-case diffs, score deltas,
  guardrail hits.

## Hardening & polish
- [ ] **Phase 12 — Caching & cost tracking.** Cache model calls; report tokens/cost per suite.
- [ ] **Phase 13 — Example end-to-end eval.** A real RAG task evaluated start to finish.
- [ ] **Phase 14 — Dockerized demo + docs.** One-command demo run.
- [ ] **Phase 15 — Architecture deep-dive + writeup.** Recruiter-ready walkthrough.

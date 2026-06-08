# Phase 0 — Scaffold (design notes)

## What landed
- `metrics.py`: QA-style normalization, **exact match**, **token-F1**, and a
  **deterministic groundedness** proxy (fraction of answer tokens present in context).
- `guardrails.py`: regex **PII detection + redaction** returning a typed `GuardResult`
  (pass flag, findings by category, redacted text).
- `cli.py`: a working `lens scan "..."` command (exit code 1 when PII is found — usable as
  a shell gate today).
- Full unit tests; ruff + pytest CI green from commit one.

## Decisions & trade-offs
- **Deterministic metrics first, model-graded later.** LLM-as-judge is powerful but noisy
  and circular if unmeasured. Phase 0 ships cheap, deterministic gates; the model-graded
  faithfulness evaluator (phase 6) is then *validated against* these + human labels.
- **Groundedness as a CI floor.** The token-overlap proxy won't catch subtle
  paraphrased hallucinations, but it reliably catches answers that assert entities never
  in the context — fast and free, perfect for a build gate.
- **Redaction is mandatory.** Guardrails return redacted text so eval logs never persist
  raw PII — eval infrastructure shouldn't become a data-leak vector.
- **Runner abstraction (phase 3).** Targets (Claude / open models) sit behind one
  interface plus a deterministic mock runner, so the harness is testable without network
  or API keys in CI.

## Next
Phase 1: the `EvalCase`/`EvalResult`/`EvalSuite` data model + a JSONL golden-dataset
loader, then the pluggable evaluator interface in Phase 2.

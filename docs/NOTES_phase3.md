# Phase 3 — Model runner abstraction (design notes)

## What landed
- `lens/runners.py`:
  - `ModelRunner` — a `runtime_checkable` Protocol (`name` + `generate(case) -> str`); any
    target that implements it plugs in.
  - `MockRunner` — deterministic, offline: canned answers by case id, falling back to a pure
    `responder` (echo by default).
  - `AnthropicRunner` — Claude via the official `anthropic` SDK, default `claude-opus-4-8`,
    lazy-imported and client-injectable.
  - `run_suite` / `run_cases` — generate an output per case, then score with the Phase-2
    evaluators, returning the `EvalResult` list `score_suite` aggregates.
- `tests/test_runners.py` (17). ruff + pytest green; the `anthropic` SDK is not imported in CI.

## Decisions & trade-offs
- **The runner is a seam, not a wrapper.** Evaluators score `(case, output)`; the runner is
  whatever produced `output`. Separating the two means the same suite can target a hosted
  model, a local model, or a fixture without the evaluation code knowing which — and the
  Phase-6 LLM-judge will itself be *graded by* this same harness.
- **A first-class deterministic runner, not a mock library.** `MockRunner` is shipped code,
  not a test artifact: it's the offline backbone of every suite test *and* a legitimate
  "echo" baseline target when bringing up a new evaluator (does the metric behave when the
  output trivially equals/ignores the reference?). Canned-by-id with a pure-function
  fallback keeps fixtures terse.
- **Claude via the official SDK, defaulting to `claude-opus-4-8`.** The runner calls
  `messages.create` through the `anthropic` SDK (not raw HTTP, not an OpenAI-compat shim) and
  defaults to the most capable current model; callers override per-runner. Thinking is left
  at the model default (off) — an eval *target* should return its direct answer, not a
  reasoning trace, so the metric measures the answer.
- **Lazy import + injectable client — same offline-test discipline as the other layers.**
  `anthropic` lives behind the optional `[runners]` extra and is imported only when a real
  client is first needed; the missing-extra path raises a message naming the extra. Tests
  inject a tiny fake exposing `messages.create(...)`, so prompt construction (context folded
  into the system prompt, system override + context combining) and response parsing (join the
  `text` blocks, ignore the rest) are all verified with no API key and no network.
- **Context grounds the model, doesn't just decorate it.** When a case carries `context`, it
  becomes a system instruction ("Use only the following context to answer") rather than being
  glued onto the user turn — so a groundedness/hallucination eval is actually testing whether
  the model stays within the provided context.

## Next
Phase 4: output guardrails (`GuardResult`) — JSON-schema validation, refusal detection, and
jailbreak/prompt-injection heuristics that wrap a runner's output before it's scored or
served, so a target can be evaluated *and* gated through one pipeline.

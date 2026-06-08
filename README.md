# Lens — LLM Evaluation & Guardrails Framework

[![CI](https://github.com/VenkateswarluNagineni/lens-llm-eval/actions/workflows/ci.yml/badge.svg)](https://github.com/VenkateswarluNagineni/lens-llm-eval/actions/workflows/ci.yml)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A library + service for **evaluating and guarding LLM outputs**: groundedness /
hallucination checks, regression test suites, out-of-distribution prompt detection,
confidence calibration, and input/output guardrails (PII, schema, jailbreak) — all
wired into **CI** so model and prompt changes are gated like any other code change.

> Why it exists: shipping an LLM feature without an eval harness is shipping untested
> code. Lens brings classic ML-validation rigor — regression tests, calibration, OOD
> detection — to LLM systems.

## Architecture

```mermaid
flowchart TB
    subgraph Inputs
      P[Prompts / test cases]
      C[Context / ground truth]
    end
    P --> GI[Input guardrails<br/>PII · injection · OOD prompt]
    GI --> RUN[Model runner<br/>Claude / open models]
    RUN --> GO[Output guardrails<br/>schema · PII · refusal]
    GO --> EV{Evaluators}
    EV --> G[Groundedness /<br/>hallucination]
    EV --> M[Match metrics<br/>exact · token-F1]
    EV --> CAL[Calibration<br/>reliability / ECE]
    G & M & CAL --> RPT[Eval report<br/>+ regression gate]
    RPT --> CI[CI check<br/>fail build on regression]
```

## Capabilities (target state)

| Area | What it does |
|------|--------------|
| **Match metrics** | Exact match, normalized token-F1 against references |
| **Groundedness** | Fraction of answer supported by provided context; flags unsupported claims |
| **Guardrails** | PII detection/redaction, output-schema validation, refusal/jailbreak checks |
| **OOD detection** | Flag prompts far from the evaluated distribution |
| **Calibration** | Reliability diagrams + Expected Calibration Error on model confidences |
| **Harness** | Declarative test suites, golden datasets, regression gating in CI |
| **Targets** | Pluggable runners — Claude (Anthropic API) and open models behind one interface |

## Tech stack

`Python 3.11` · `pydantic` · `numpy` · pluggable LLM runners (`Anthropic`, local/open
models) · `FastAPI` (eval service) · `pytest`-based regression gating · `Docker`

## Status

🚧 Built in public, in phases — see **[ROADMAP.md](ROADMAP.md)**. Each phase ships tested
code + a design note in [`docs/`](docs/).

## Quickstart

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT © Venkateswarlu Nagineni

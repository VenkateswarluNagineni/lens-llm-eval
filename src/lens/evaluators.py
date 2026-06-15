"""Pluggable evaluator interface.

Phase 0 gave us bare metric *functions*; this phase puts a uniform contract in front of
them so a suite can be scored by an arbitrary, configurable set of evaluators.

The design:
- ``Evaluator`` is a ``Protocol`` — anything with a ``name`` and an ``evaluate(case, output)``
  method counts, so model-graded judges (Phase 6) drop in later with no interface change.
- The Phase-0 metrics are wrapped as concrete evaluators (``ExactMatch``, ``TokenF1``,
  ``Groundedness``) and registered by name.
- ``evaluate_case`` runs a chosen set of evaluators over one output; ``score_suite``
  rolls per-case scores up into suite-level means — the number a CI gate watches.

Evaluators that lack what they need (e.g. a reference) return ``None`` for that case so
it's *skipped* in the mean, rather than scored 0 and silently dragging the metric down.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Protocol, runtime_checkable

from lens.dataset import EvalCase, EvalResult
from lens.metrics import exact_match, groundedness, token_f1


@runtime_checkable
class Evaluator(Protocol):
    """A named scorer for a single (case, output) pair.

    ``evaluate`` returns a score in ``[0, 1]``, or ``None`` when the case lacks the
    inputs this evaluator needs (so it's excluded from aggregation, not counted as 0).
    """

    name: str

    def evaluate(self, case: EvalCase, output: str) -> float | None: ...


class ExactMatch:
    """1.0 if the output matches the case reference after normalization, else 0.0."""

    name = "exact_match"

    def evaluate(self, case: EvalCase, output: str) -> float | None:
        if case.reference is None:
            return None
        return float(exact_match(output, case.reference))


class TokenF1:
    """SQuAD-style token-overlap F1 between output and reference."""

    name = "token_f1"

    def evaluate(self, case: EvalCase, output: str) -> float | None:
        if case.reference is None:
            return None
        return token_f1(output, case.reference)


class Groundedness:
    """Fraction of output tokens supported by the case context (hallucination proxy)."""

    name = "groundedness"

    def evaluate(self, case: EvalCase, output: str) -> float | None:
        if case.context is None:
            return None
        return groundedness(output, case.context)


# Built-in evaluators, addressable by name for declarative/config-driven suites.
_REGISTRY: dict[str, Evaluator] = {}


def register(evaluator: Evaluator) -> Evaluator:
    """Register an evaluator under its ``name`` (later registrations override)."""
    _REGISTRY[evaluator.name] = evaluator
    return evaluator


def get_evaluator(name: str) -> Evaluator:
    """Look up a registered evaluator by name."""
    try:
        return _REGISTRY[name]
    except KeyError:
        known = ", ".join(sorted(_REGISTRY)) or "<none>"
        raise KeyError(f"unknown evaluator {name!r}; registered: {known}") from None


def available() -> list[str]:
    """Names of all registered evaluators, sorted."""
    return sorted(_REGISTRY)


def resolve(evaluators: Iterable[Evaluator | str] | None) -> list[Evaluator]:
    """Turn a mixed list of evaluators / names into evaluator instances.

    ``None`` means "all registered evaluators" — the sensible default for a full run.
    """
    if evaluators is None:
        return [_REGISTRY[n] for n in available()]
    return [get_evaluator(e) if isinstance(e, str) else e for e in evaluators]


def evaluate_case(
    case: EvalCase,
    output: str,
    evaluators: Iterable[Evaluator | str] | None = None,
) -> EvalResult:
    """Score one model output for a case, attaching every applicable evaluator's score."""
    scores: dict[str, float] = {}
    for ev in resolve(evaluators):
        score = ev.evaluate(case, output)
        if score is not None:
            scores[ev.name] = score
    return EvalResult(case_id=case.id, output=output, scores=scores)


def score_suite(results: Sequence[EvalResult]) -> dict[str, float]:
    """Aggregate per-case scores into suite-level means, per evaluator.

    Missing scores are skipped (not zero-filled), so an evaluator's mean reflects only
    the cases it actually applied to.
    """
    totals: dict[str, float] = {}
    counts: dict[str, int] = {}
    for result in results:
        for name, value in result.scores.items():
            totals[name] = totals.get(name, 0.0) + value
            counts[name] = counts.get(name, 0) + 1
    return {name: totals[name] / counts[name] for name in totals}


# Register the built-ins on import.
register(ExactMatch())
register(TokenF1())
register(Groundedness())

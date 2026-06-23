"""Model-runner abstraction: one interface for every evaluation target.

An evaluator scores a ``(case, output)`` pair; a *runner* is what produces the ``output``.
Putting a uniform contract in front of "the thing under test" means the same suite can be
pointed at a hosted Claude model, a local model, or a canned fixture without touching the
evaluation code.

- ``ModelRunner`` is a ``Protocol`` — anything with a ``name`` and ``generate(case) -> str``
  qualifies, so new targets (a local-model runner, an HTTP endpoint) drop in later.
- ``MockRunner`` is a deterministic, network-free runner: a dict of canned answers and/or a
  pure function. Every test in the suite uses it, so the harness is fully exercised offline.
- ``AnthropicRunner`` calls Claude through the official SDK (the optional ``[runners]``
  extra, lazily imported and injectable), defaulting to ``claude-opus-4-8``.

``run_suite`` ties a runner to the Phase-2 evaluators: generate an output per case, then
score it, returning the ``EvalResult`` list that ``score_suite`` aggregates.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from typing import Protocol, runtime_checkable

from lens.dataset import EvalCase, EvalResult, EvalSuite
from lens.evaluators import Evaluator, evaluate_case

# Default target model. Claude Opus 4.8 is the most capable current model; callers can
# override per-runner without changing any evaluation code.
DEFAULT_MODEL = "claude-opus-4-8"


@runtime_checkable
class ModelRunner(Protocol):
    """A named producer of model outputs for an evaluation case."""

    name: str

    def generate(self, case: EvalCase) -> str: ...


class MockRunner:
    """Deterministic, offline runner — the backbone of the test suite.

    Resolution order for a case:
    1. an explicit canned answer in ``responses[case.id]``,
    2. otherwise the ``responder`` callable (defaults to echoing the case input).

    Because it never touches the network, it makes the whole evaluate-a-suite path testable
    and doubles as a baseline ("echo") target when wiring new evaluators.
    """

    def __init__(
        self,
        responses: dict[str, str] | None = None,
        *,
        responder: Callable[[EvalCase], str] | None = None,
        name: str = "mock",
    ) -> None:
        self.responses = responses or {}
        self.responder = responder or (lambda case: case.input)
        self.name = name

    def generate(self, case: EvalCase) -> str:
        if case.id in self.responses:
            return self.responses[case.id]
        return self.responder(case)


class AnthropicRunner:
    """Runner backed by Claude via the official ``anthropic`` SDK.

    The SDK is an optional dependency (``pip install 'lens-llm-eval[runners]'``) and is
    imported lazily, so it never weighs on CI. For tests, any object exposing
    ``messages.create(...)`` can be injected via ``client=`` — the prompt-construction and
    response-parsing glue is then covered offline, with no API key and no network.
    """

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        *,
        max_tokens: int = 1024,
        system: str | None = None,
        client=None,
        name: str | None = None,
    ) -> None:
        self.model = model
        self.max_tokens = max_tokens
        self.system = system
        self._client = client
        self.name = name or f"anthropic:{model}"

    @property
    def client(self):
        """Lazily construct the Anthropic client (only when actually generating)."""
        if self._client is None:
            try:
                import anthropic
            except ImportError as exc:  # pragma: no cover - only without the extra
                raise ImportError(
                    "AnthropicRunner requires: pip install 'lens-llm-eval[runners]'"
                ) from exc
            self._client = anthropic.Anthropic()
        return self._client

    def _system_for(self, case: EvalCase) -> str | None:
        """Fold any case context into the system prompt so the model is grounded on it."""
        parts = [p for p in (self.system, self._context_block(case)) if p]
        return "\n\n".join(parts) or None

    @staticmethod
    def _context_block(case: EvalCase) -> str | None:
        if case.context is None:
            return None
        return f"Use only the following context to answer.\n\n{case.context}"

    @staticmethod
    def _extract_text(response) -> str:
        """Concatenate the text blocks of a Messages API response."""
        blocks = getattr(response, "content", None) or []
        texts = [getattr(b, "text", "") for b in blocks if getattr(b, "type", None) == "text"]
        return "".join(texts).strip()

    def generate(self, case: EvalCase) -> str:
        kwargs = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [{"role": "user", "content": case.input}],
        }
        system = self._system_for(case)
        if system is not None:
            kwargs["system"] = system
        return self._extract_text(self.client.messages.create(**kwargs))


def run_suite(
    suite: EvalSuite,
    runner: ModelRunner,
    evaluators: Iterable[Evaluator | str] | None = None,
) -> list[EvalResult]:
    """Generate an output per case with ``runner`` and score each with the evaluators.

    The returned ``EvalResult`` list is exactly what :func:`lens.evaluators.score_suite`
    rolls up into suite-level means — so a full run is ``run_suite`` then ``score_suite``.
    """
    return [evaluate_case(case, runner.generate(case), evaluators) for case in suite]


def run_cases(
    cases: Sequence[EvalCase],
    runner: ModelRunner,
    evaluators: Iterable[Evaluator | str] | None = None,
) -> list[EvalResult]:
    """Like :func:`run_suite` but over a bare sequence of cases."""
    return [evaluate_case(case, runner.generate(case), evaluators) for case in cases]

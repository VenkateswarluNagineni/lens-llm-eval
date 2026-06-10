"""Core evaluation data model and golden-dataset I/O.

An eval is built from three types:
- ``EvalCase``  — one input (+ optional context/reference) to run a model on.
- ``EvalResult`` — what a model produced for a case, plus the scores it earned.
- ``EvalSuite``  — a named collection of cases, loadable from / dumpable to JSONL.

JSONL (one JSON object per line) is the interchange format: it streams, diffs cleanly in
git, and is the de-facto standard for eval/golden datasets.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class EvalCase(BaseModel):
    """A single evaluation case."""

    id: str
    input: str = Field(description="Prompt / question posed to the model")
    context: str | None = Field(default=None, description="Grounding context, if any")
    reference: str | None = Field(default=None, description="Gold/expected answer, if any")
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvalResult(BaseModel):
    """A model's output for a case plus the scores it earned."""

    case_id: str
    output: str
    scores: dict[str, float] = Field(default_factory=dict)
    passed: bool = True


class EvalSuite(BaseModel):
    """A named set of eval cases."""

    name: str
    cases: list[EvalCase] = Field(default_factory=list)

    def __len__(self) -> int:
        return len(self.cases)

    def __iter__(self) -> Iterator[EvalCase]:  # type: ignore[override]
        return iter(self.cases)

    @classmethod
    def from_jsonl(cls, path: str | Path, name: str | None = None) -> EvalSuite:
        """Load a suite from a JSONL file (one ``EvalCase`` object per line).

        Blank lines are skipped. ``name`` defaults to the file stem.
        """
        path = Path(path)
        cases: list[EvalCase] = []
        with path.open(encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    cases.append(EvalCase.model_validate_json(line))
                except ValueError as exc:
                    raise ValueError(f"{path}:{lineno}: invalid EvalCase: {exc}") from exc
        return cls(name=name or path.stem, cases=cases)

    def to_jsonl(self, path: str | Path) -> None:
        """Write the suite's cases to a JSONL file (one case per line)."""
        path = Path(path)
        with path.open("w", encoding="utf-8") as fh:
            for case in self.cases:
                fh.write(case.model_dump_json(exclude_none=True))
                fh.write("\n")


def load_results_jsonl(path: str | Path) -> list[EvalResult]:
    """Load evaluation results from a JSONL file (one ``EvalResult`` per line)."""
    path = Path(path)
    results: list[EvalResult] = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                results.append(EvalResult.model_validate_json(line))
    return results

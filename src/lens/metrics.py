"""Core evaluation metrics for LLM outputs.

Reference-based match metrics plus a lightweight, dependency-free groundedness proxy.
These are the deterministic building blocks; model-graded evaluators (LLM-as-judge)
arrive in a later phase and are themselves validated against these.
"""

from __future__ import annotations

import re
import string

_WS = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace — standard QA normalization."""
    text = text.lower().translate(str.maketrans("", "", string.punctuation))
    return _WS.sub(" ", text).strip()


def exact_match(prediction: str, reference: str) -> bool:
    """True if prediction equals reference after normalization."""
    return normalize_text(prediction) == normalize_text(reference)


def token_f1(prediction: str, reference: str) -> float:
    """Token-level F1 between prediction and reference (SQuAD-style)."""
    pred_tokens = normalize_text(prediction).split()
    ref_tokens = normalize_text(reference).split()
    if not pred_tokens or not ref_tokens:
        return float(pred_tokens == ref_tokens)

    common: dict[str, int] = {}
    ref_counts = _counts(ref_tokens)
    pred_counts = _counts(pred_tokens)
    for tok, n in pred_counts.items():
        if tok in ref_counts:
            common[tok] = min(n, ref_counts[tok])
    num_same = sum(common.values())
    if num_same == 0:
        return 0.0
    precision = num_same / len(pred_tokens)
    recall = num_same / len(ref_tokens)
    return 2 * precision * recall / (precision + recall)


def groundedness(answer: str, context: str) -> float:
    """Fraction of answer tokens that appear in the supporting context.

    A cheap, deterministic hallucination proxy: a low score means the answer asserts
    tokens the context never mentions. Not a substitute for model-graded faithfulness,
    but a fast CI gate and a sanity floor.
    """
    answer_tokens = normalize_text(answer).split()
    if not answer_tokens:
        return 0.0
    context_vocab = set(normalize_text(context).split())
    supported = sum(1 for t in answer_tokens if t in context_vocab)
    return supported / len(answer_tokens)


def _counts(tokens: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for t in tokens:
        out[t] = out.get(t, 0) + 1
    return out

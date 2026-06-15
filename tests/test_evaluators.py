from lens.dataset import EvalCase, EvalResult
from lens.evaluators import (
    Evaluator,
    available,
    evaluate_case,
    get_evaluator,
    register,
    resolve,
    score_suite,
)


def _case(**kw) -> EvalCase:
    base = {"id": "c1", "input": "q"}
    base.update(kw)
    return EvalCase(**base)


def test_builtins_are_registered():
    assert {"exact_match", "token_f1", "groundedness"} <= set(available())


def test_builtins_satisfy_protocol():
    assert all(isinstance(get_evaluator(n), Evaluator) for n in available())


def test_exact_match_scores_reference():
    case = _case(reference="Paris")
    result = evaluate_case(case, "paris", evaluators=["exact_match"])
    assert result.scores == {"exact_match": 1.0}


def test_evaluator_skips_when_inputs_missing():
    # No reference and no context -> nothing applicable -> empty scores, not zeros.
    result = evaluate_case(_case(), "anything")
    assert result.scores == {}


def test_evaluate_case_runs_all_applicable():
    case = _case(reference="the sky is blue", context="the sky is blue today")
    result = evaluate_case(case, "the sky is blue")
    assert result.scores["exact_match"] == 1.0
    assert result.scores["token_f1"] == 1.0
    assert result.scores["groundedness"] == 1.0


def test_score_suite_skips_missing_not_zero_fills():
    results = [
        EvalResult(case_id="a", output="x", scores={"exact_match": 1.0}),
        EvalResult(case_id="b", output="y", scores={}),  # evaluator didn't apply
        EvalResult(case_id="c", output="z", scores={"exact_match": 0.0}),
    ]
    # mean over the two cases that have the score, not three.
    assert score_suite(results) == {"exact_match": 0.5}


def test_resolve_none_means_all():
    assert len(resolve(None)) == len(available())


def test_get_evaluator_unknown_raises():
    try:
        get_evaluator("does_not_exist")
    except KeyError as exc:
        assert "does_not_exist" in str(exc)
    else:
        raise AssertionError("expected KeyError")


def test_custom_evaluator_registers_and_runs():
    class AlwaysHalf:
        name = "always_half"

        def evaluate(self, case, output):
            return 0.5

    register(AlwaysHalf())
    assert "always_half" in available()
    result = evaluate_case(_case(), "out", evaluators=["always_half"])
    assert result.scores == {"always_half": 0.5}

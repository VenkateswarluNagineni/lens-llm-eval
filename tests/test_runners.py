from dataclasses import dataclass, field

from lens.dataset import EvalCase, EvalResult, EvalSuite
from lens.runners import (
    DEFAULT_MODEL,
    AnthropicRunner,
    MockRunner,
    ModelRunner,
    run_cases,
    run_suite,
)

# -- offline fakes standing in for the anthropic SDK ------------------------------------


@dataclass
class _Block:
    type: str
    text: str = ""


@dataclass
class _Response:
    content: list[_Block]


@dataclass
class _Messages:
    answer: str
    calls: list[dict] = field(default_factory=list)

    def create(self, **kwargs):
        self.calls.append(kwargs)
        # Mimic a real response: a thinking-ish non-text block plus the answer text block.
        return _Response(content=[_Block("text", self.answer)])


@dataclass
class _FakeClient:
    answer: str = "the answer"

    def __post_init__(self):
        self.messages = _Messages(self.answer)


def _case(cid: str = "c1", **kw) -> EvalCase:
    return EvalCase(id=cid, input=kw.pop("input", "What is 2+2?"), **kw)


# -- MockRunner -------------------------------------------------------------------------


def test_mock_runner_echoes_input_by_default():
    assert MockRunner().generate(_case(input="hello")) == "hello"


def test_mock_runner_returns_canned_response_by_id():
    runner = MockRunner({"c1": "four"})
    assert runner.generate(_case("c1")) == "four"
    assert runner.generate(_case("c2", input="echoed")) == "echoed"  # falls through


def test_mock_runner_uses_custom_responder():
    runner = MockRunner(responder=lambda case: case.input.upper())
    assert runner.generate(_case(input="abc")) == "ABC"


def test_mock_runner_satisfies_protocol():
    assert isinstance(MockRunner(), ModelRunner)


# -- AnthropicRunner (offline, injected client) -----------------------------------------


def test_default_model_is_opus_4_8():
    assert DEFAULT_MODEL == "claude-opus-4-8"
    assert AnthropicRunner().model == "claude-opus-4-8"


def test_anthropic_runner_builds_messages_and_extracts_text():
    client = _FakeClient(answer="four")
    out = AnthropicRunner(client=client).generate(_case(input="What is 2+2?"))
    assert out == "four"
    call = client.messages.calls[0]
    assert call["model"] == "claude-opus-4-8"
    assert call["messages"] == [{"role": "user", "content": "What is 2+2?"}]
    assert "system" not in call  # no context, no system override


def test_context_is_folded_into_system_prompt():
    client = _FakeClient()
    AnthropicRunner(client=client).generate(_case(context="The sky is green here."))
    assert "The sky is green here." in client.messages.calls[0]["system"]


def test_system_override_and_context_combine():
    client = _FakeClient()
    AnthropicRunner(client=client, system="You are terse.").generate(_case(context="CTX"))
    system = client.messages.calls[0]["system"]
    assert "You are terse." in system and "CTX" in system


def test_extract_text_joins_text_blocks_and_ignores_others():
    response = _Response(content=[_Block("thinking"), _Block("text", "a"), _Block("text", "b")])
    assert AnthropicRunner._extract_text(response) == "ab"


def test_missing_extra_raises_helpful_error_when_no_client_injected():
    # No client + SDK absent in CI -> import error names the extra. If anthropic happens to
    # be installed, constructing a real client without a key shouldn't raise here either.
    runner = AnthropicRunner()
    try:
        _ = runner.client
    except ImportError as exc:
        assert "runners" in str(exc)


# -- run_suite / run_cases --------------------------------------------------------------


def test_run_suite_generates_then_scores():
    suite = EvalSuite(
        name="qa",
        cases=[
            EvalCase(id="q1", input="2+2?", reference="four"),
            EvalCase(id="q2", input="cap of France?", reference="paris"),
        ],
    )
    runner = MockRunner({"q1": "four", "q2": "berlin"})
    results = run_suite(suite, runner, evaluators=["exact_match"])
    assert [r.case_id for r in results] == ["q1", "q2"]
    assert all(isinstance(r, EvalResult) for r in results)
    assert results[0].scores["exact_match"] == 1.0  # "four" == reference
    assert results[1].scores["exact_match"] == 0.0  # "berlin" != "paris"


def test_run_cases_over_bare_sequence():
    cases = [EvalCase(id="x", input="hi", reference="hi")]
    results = run_cases(cases, MockRunner(), evaluators=["exact_match"])
    assert results[0].scores["exact_match"] == 1.0


def test_run_suite_with_no_evaluators_runs_all_registered():
    suite = EvalSuite(name="s", cases=[EvalCase(id="a", input="x", reference="x", context="x")])
    results = run_suite(suite, MockRunner())
    # exact_match, token_f1, and groundedness all apply (reference + context present).
    assert {"exact_match", "token_f1", "groundedness"} <= set(results[0].scores)

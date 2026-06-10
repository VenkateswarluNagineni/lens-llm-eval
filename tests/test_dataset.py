from lens.dataset import EvalCase, EvalResult, EvalSuite, load_results_jsonl


def test_evalcase_minimal_and_optional_fields():
    case = EvalCase(id="c1", input="What is 2+2?")
    assert case.context is None
    assert case.reference is None
    assert case.metadata == {}


def test_suite_len_and_iter():
    suite = EvalSuite(
        name="math",
        cases=[EvalCase(id="c1", input="a"), EvalCase(id="c2", input="b")],
    )
    assert len(suite) == 2
    assert [c.id for c in suite] == ["c1", "c2"]


def test_jsonl_roundtrip(tmp_path):
    suite = EvalSuite(
        name="qa",
        cases=[
            EvalCase(id="c1", input="Capital of France?", reference="Paris"),
            EvalCase(id="c2", input="2+2?", context="math", reference="4"),
        ],
    )
    path = tmp_path / "qa.jsonl"
    suite.to_jsonl(path)
    loaded = EvalSuite.from_jsonl(path)
    assert loaded.name == "qa"
    assert loaded.cases == suite.cases


def test_from_jsonl_skips_blank_lines(tmp_path):
    path = tmp_path / "s.jsonl"
    path.write_text(
        '{"id": "c1", "input": "x"}\n\n   \n{"id": "c2", "input": "y"}\n',
        encoding="utf-8",
    )
    suite = EvalSuite.from_jsonl(path)
    assert [c.id for c in suite] == ["c1", "c2"]


def test_from_jsonl_reports_bad_line(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text('{"id": "ok", "input": "x"}\n{"input": "missing id"}\n', encoding="utf-8")
    try:
        EvalSuite.from_jsonl(path)
    except ValueError as exc:
        assert "bad.jsonl:2" in str(exc)
    else:
        raise AssertionError("expected a ValueError for the malformed line")


def test_results_roundtrip(tmp_path):
    path = tmp_path / "r.jsonl"
    results = [
        EvalResult(case_id="c1", output="Paris", scores={"f1": 1.0}, passed=True),
        EvalResult(case_id="c2", output="5", scores={"f1": 0.0}, passed=False),
    ]
    path.write_text("\n".join(r.model_dump_json() for r in results) + "\n", encoding="utf-8")
    loaded = load_results_jsonl(path)
    assert loaded == results

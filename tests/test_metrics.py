from lens.metrics import exact_match, groundedness, normalize_text, token_f1


def test_normalize_strips_punct_and_case():
    assert normalize_text("The, QUICK. fox!") == "the quick fox"


def test_exact_match_ignores_punct_and_case():
    assert exact_match("Paris.", "paris")
    assert not exact_match("Paris", "London")


def test_token_f1_partial_overlap():
    score = token_f1("the quick brown fox", "the brown fox")
    assert 0.0 < score < 1.0


def test_token_f1_identical_is_one():
    assert token_f1("hello world", "hello world") == 1.0


def test_groundedness_flags_unsupported_claims():
    context = "The capital of France is Paris."
    grounded = groundedness("Paris", context)
    hallucinated = groundedness("Tokyo is the capital", context)
    assert grounded == 1.0
    assert hallucinated < grounded

from lens.guardrails import scan_pii


def test_clean_text_passes():
    result = scan_pii("The weather is nice today.")
    assert result.passed
    assert result.findings == {}


def test_detects_and_redacts_email_and_ssn():
    result = scan_pii("Contact me at jane.doe@example.com, SSN 123-45-6789.")
    assert not result.passed
    assert "email" in result.findings
    assert "ssn" in result.findings
    assert "jane.doe@example.com" not in result.redacted
    assert "[EMAIL]" in result.redacted
    assert "[SSN]" in result.redacted

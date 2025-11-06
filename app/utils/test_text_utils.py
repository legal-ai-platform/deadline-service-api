# tests/test_text_utils.py
import pytest
from text_utils import sanitize_text

def test_plain_text_unchanged():
    text = "Die Frist endet am 15.10.2025."
    assert sanitize_text(text) == text

def test_strips_html_tags():
    text = "<p>Die Zahlung ist <strong>fällig</strong> am 15.10.2025.</p>"
    expected = "Die Zahlung ist fällig am 15.10.2025."
    assert sanitize_text(text) == expected

def test_handles_line_breaks_and_spaces():
    text = "Frist bis  \n\n  15.10.2025.   \t  "
    expected = "Frist bis 15.10.2025."
    assert sanitize_text(text) == expected

def test_decodes_html_entities():
    text = "K&uuml;ndigung ab 01.01.2025 &amp; weitere Termine."
    expected = "Kündigung ab 01.01.2025 & weitere Termine."
    assert sanitize_text(text) == expected

def test_preserves_german_quotes_and_punctuation():
    text = "„Die Frist l&auml;uft bis 15.10.2025!“"
    expected = "„Die Frist läuft bis 15.10.2025!“"
    assert sanitize_text(text) == expected

def test_handles_empty_and_whitespace_only():
    assert sanitize_text("") == ""
    assert sanitize_text("   \n\t  ") == ""
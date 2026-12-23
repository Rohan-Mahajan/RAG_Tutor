"""Tests for verification layer."""
import pytest

from app.verify.normalize import normalize, is_numeric_token, extract_numeric_tokens
from app.verify.quotes import QuoteVerificationResult


class TestNormalization:
    """Test text normalization."""
    
    def test_normalize_basic(self):
        """Test basic normalization."""
        text = "  Hello   World!  "
        result = normalize(text)
        assert result == "hello world!"
    
    def test_normalize_smart_quotes(self):
        """Test smart quote normalization."""
        text = "He said “hello” and ‘world’"
        result = normalize(text)
        assert '"' in result
        assert "'" in result
    
    def test_normalize_hyphenation(self):
        """Test hyphenation line break removal."""
        text = "treat-\nment"
        result = normalize(text)
        assert result == "treatment"
    
    def test_is_numeric_token(self):
        """Test numeric token detection."""
        assert is_numeric_token("50")
        assert is_numeric_token("0.5")
        assert is_numeric_token("50-100")
        assert is_numeric_token("50%")
        assert not is_numeric_token("hello")
        assert not is_numeric_token("")
    
    def test_extract_numeric_tokens(self):
        """Test numeric token extraction."""
        text = "50 mg twice daily for 14 days"
        tokens = extract_numeric_tokens(text)
        assert "50" in tokens
        assert "14" in tokens


class TestQuoteVerification:
    """Test quote verification."""
    
    def test_quote_verification_result(self):
        """Test QuoteVerificationResult dataclass."""
        result = QuoteVerificationResult(
            quote="test quote",
            page_pdf=5,
            found=True,
            score=95.0,
            exact_match=True,
            reason="Exact match"
        )
        
        assert result.quote == "test quote"
        assert result.page_pdf == 5
        assert result.found is True
        assert result.score == 95.0
        assert result.exact_match is True
        assert result.reason == "Exact match"
    
    def test_quote_verification_with_exact_match(self):
        """Test quote verification with exact match."""
        pages = {
            1: "This is a test page with some content.",
        }
        
        # This test would require a real quote to verify
        # For now, just ensure the function exists
        from app.verify.quotes import verify_quote
        
        # Should return a result even if not found
        result = verify_quote(
            quote="nonexistent text",
            page_pdf=1,
            pages=pages,
        )
        
        assert result is not None
        assert hasattr(result, "found")


class TestNumericVerification:
    """Test numeric verification."""
    
    def test_extract_numeric_tokens(self):
        """Test extraction of numeric tokens."""
        from app.verify.numbers import extract_numeric_tokens
        
        text = "The dose is 50-100 mg/kg twice daily for 14 days."
        tokens = extract_numeric_tokens(text)
        
        # Should extract: 50-100, 14
        assert len(tokens) >= 2
        assert any("50" in t for t in tokens)
        assert any("14" in t for t in tokens)
    
    def test_verify_dosage_numeric_fidelity(self):
        """Test dosage numeric fidelity verification."""
        from app.verify.numbers import verify_dosage_numeric_fidelity
        
        dosage = {
            "dose": "500 mg",
            "max_dose": "1000 mg",
        }
        
        quote = "The recommended dose is 500 mg, with a maximum of 1000 mg."
        
        result = verify_dosage_numeric_fidelity(dosage, quote)
        
        assert result["passed"] is True


class TestIntuitionVerification:
    """Test intuition verification."""
    
    def test_intuition_with_digits(self):
        """Test intuition with digits should fail."""
        from app.verify.intuition import verify_intuition
        
        result = verify_intuition(
            title="Memory Story",
            story="This helps you remember it happens in 4 hours.",
        )
        
        assert result.valid is False
        assert any("digit" in issue.lower() for issue in result.issues)
    
    def test_intuition_with_units(self):
        """Test intuition with units should fail."""
        from app.verify.intuition import verify_intuition
        
        result = verify_intuition(
            title="Memory Story",
            story="This is like a 50 mg dose of medication.",
        )
        
        assert result.valid is False
        assert any("unit" in issue.lower() for issue in result.issues)
    
    def test_valid_intuition(self):
        """Test a valid intuition should pass."""
        from app.verify.intuition import verify_intuition
        
        result = verify_intuition(
            title="Memory Story",
            story="This concept is like building a house - you need a strong foundation first before adding the roof.",
        )
        
        assert result.valid is True


class TestItemVerification:
    """Test complete item verification."""
    
    def test_item_verification_with_quotes(self):
        """Test item verification with citations."""
        from app.verify.status import verify_item
        
        item_data = {
            "text": "The recommended dose is 500 mg.",
        }
        
        citations = [
            {"page_pdf": 5, "quote": "The recommended dose is 500 mg, with a maximum of 1000 mg."}
        ]
        
        # This test would need real pages for verification
        # For now, just ensure the function exists
        assert verify_item is not None
"""Tests for text chunking."""
from app.ingest.chunk import create_chunks, estimate_tokens, is_table_row


class TestChunking:
    """Test chunking functionality."""
    
    def test_estimate_tokens(self):
        """Test token estimation."""
        # Rough estimate: ~4 chars per token
        text = "Hello world, this is a test."
        tokens = estimate_tokens(text)
        assert tokens == len(text) // 4
        
        # Empty text
        assert estimate_tokens("") == 0
    
    def test_create_chunks_small_text(self):
        """Test chunking with small text."""
        page_texts = ["Short page 1", "Short page 2"]
        page_indices = [1, 2]
        
        chunks = create_chunks(page_texts, page_indices)
        
        assert len(chunks) == 1
        chunk = chunks[0]
        assert "Short page 1" in chunk.text
        assert "Short page 2" in chunk.text
        assert chunk.page_start == 1
        assert chunk.page_end == 2
    
    def test_create_chunks_large_text(self):
        """Test chunking with text that exceeds target size."""
        # Create a large text (simulating > 800 tokens)
        large_text = "word " * 1000  # ~5000 characters, > 800 tokens
        page_texts = [large_text]
        page_indices = [1]
        
        chunks = create_chunks(page_texts, page_indices)
        
        # Should be split into multiple chunks
        assert len(chunks) > 1
        
        # Check that chunks have overlap
        all_text = " ".join(chunk.text for chunk in chunks)
        assert large_text.strip() in all_text
    
    def test_create_chunks_multiple_pages(self):
        """Test chunking across multiple pages."""
        page_texts = [
            "Page 1 content. " * 50,  # ~750 chars, ~188 tokens
            "Page 2 content. " * 50,
            "Page 3 content. " * 50,
        ]
        page_indices = [1, 2, 3]
        
        chunks = create_chunks(page_texts, page_indices)
        
        # Should create chunks with proper page ranges
        for chunk in chunks:
            assert chunk.page_start <= chunk.page_end
            assert 1 <= chunk.page_start <= 3
            assert 1 <= chunk.page_end <= 3
    
    def test_is_table_row(self):
        """Test table row detection."""
        # Tab-separated table row
        assert is_table_row("Header1\tHeader2\tHeader3\nValue1\tValue2\tValue3")
        
        # Space-separated table row
        assert is_table_row("Header1  Header2  Header3\nValue1   Value2   Value3")
        
        # Not a table row (regular text)
        assert not is_table_row("This is a regular paragraph of text.")
        
        # Single line (not a table)
        assert not is_table_row("Just one line")
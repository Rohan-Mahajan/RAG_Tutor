"""Demo script for Phase 3 functionality."""
import asyncio
import logging
from pathlib import Path

from app.ingest.chunk import create_chunks, estimate_tokens
from app.ingest.outline import detect_outline, Section

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def demo_chunking():
    """Demonstrate chunking functionality."""
    print("=== Chunking Demo ===")
    
    # Create sample page texts
    page_texts = []
    page_indices = []
    
    for i in range(1, 6):
        # Create text with varying lengths
        text = f"Page {i} content. " * (i * 20)  # Vary length per page
        page_texts.append(text)
        page_indices.append(i)
    
    print(f"Created {len(page_texts)} pages")
    print(f"Total characters: {sum(len(t) for t in page_texts)}")
    print(f"Estimated tokens: {sum(estimate_tokens(t) for t in page_texts)}")
    
    # Create chunks
    chunks = create_chunks(page_texts, page_indices)
    
    print(f"\nCreated {len(chunks)} chunks:")
    for i, chunk in enumerate(chunks):
        print(f"  Chunk {i+1}: pages {chunk.page_start}-{chunk.page_end}, "
              f"~{estimate_tokens(chunk.text)} tokens")
    
    return chunks


def demo_outline_detection():
    """Demonstrate outline detection."""
    print("\n=== Outline Detection Demo ===")
    
    # Create sample page texts with headings
    page_texts = [
        "CHAPTER 1: INTRODUCTION\n\nThis chapter introduces the topic.",
        "METHODS AND MATERIALS\n\nWe used various methods in our study.",
        "RESULTS\n\nThe results showed significant findings.",
        "DISCUSSION\n\nWe discuss the implications of our results.",
        "CONCLUSION\n\nIn conclusion, we found important results.",
    ]
    page_indices = [1, 2, 3, 4, 5]
    
    print(f"Created {len(page_texts)} pages with headings")
    
    # Detect outline
    sections = detect_outline(page_texts, page_indices)
    
    print(f"\nDetected {len(sections)} sections:")
    for i, section in enumerate(sections):
        print(f"  Section {i+1}: '{section.title}' (pages {section.page_start}-{section.page_end})")
    
    return sections


def demo_table_row_detection():
    """Demonstrate table row detection."""
    print("\n=== Table Row Detection Demo ===")
    
    from app.ingest.chunk import is_table_row
    
    test_cases = [
        ("Tab-separated table", "Name\tAge\tCity\nAlice\t30\tNYC\nBob\t25\tLA", True),
        ("Space-separated table", "Name  Age  City\nAlice 30   NYC\nBob   25   LA", True),
        ("Regular paragraph", "This is a regular paragraph with no table structure.", False),
        ("Single line", "Just one line of text", False),
    ]
    
    for name, text, expected in test_cases:
        result = is_table_row(text)
        status = "✓" if result == expected else "✗"
        print(f"  {status} {name}: {result} (expected {expected})")


async def main():
    """Run all demos."""
    print("NurseDeck Phase 3 Demo\n")
    
    # Demo chunking
    await demo_chunking()
    
    # Demo outline detection
    demo_outline_detection()
    
    # Demo table row detection
    demo_table_row_detection()
    
    print("\n=== Phase 3 Components Summary ===")
    print("1. Database layer with job queue and progress tracking")
    print("2. Job poller with background processing")
    print("3. PDF ingestion processor with OCR integration")
    print("4. Text chunking with overlap and table preservation")
    print("5. Embedding generation with rate limiting")
    print("6. Outline detection with heading recognition")
    print("7. Rate limiting with token bucket algorithm")
    print("\nAll Phase 3 components are implemented and ready for integration.")


if __name__ == "__main__":
    asyncio.run(main())
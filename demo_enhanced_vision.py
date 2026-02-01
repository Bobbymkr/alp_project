"""
Quick demonstration of EnhancedVisionPDFLoader capabilities.
Run this to see the improvements over standard VisionPDFLoader.
"""

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def demo_table_extraction():
    """Demonstrate table parsing capabilities."""
    print("=" * 60)
    print("DEMO: Table Extraction")
    print("=" * 60)

    # Sample markdown table text
    sample_text = """
# Report

Here is some data:

| Product | Q1 Sales | Q2 Sales | Total |
|---------|----------|----------|-------|
| Widget A | $1000 | $1500 | $2500 |
| Widget B | $2000 | $1200 | $3200 |
| Widget C | $800 | $900 | $1700 |

More text here...

| Country | Population | GDP |
|---------|------------|-----|
| USA | 331M | $21T |
| China | 1.4B | $14T |
"""

    try:
        from src.ingestion.enhanced_vision_loader import EnhancedVisionPDFLoader

        loader = EnhancedVisionPDFLoader()

        # Use the table extraction method directly
        processed_text, tables = loader._extract_tables(sample_text)

        print(f"\n[OK] Found {len(tables)} tables")

        for i, table in enumerate(tables, 1):
            print(f"\nTable {i}:")
            print(f"  Headers: {table.headers}")
            print(f"  Rows: {len(table.rows)}")
            print(f"  Sample row: {table.rows[0] if table.rows else 'N/A'}")

            print(f"\n  Semantic chunks for RAG:")
            for j, chunk in enumerate(table.to_semantic_chunks()[:3], 1):
                print(f"    Chunk {j}: {chunk[:80]}...")

    except ImportError as e:
        print(f"[WARN]  Import error: {e}")
        print("   Run: pip install -e .")


def demo_smart_chunking():
    """Demonstrate smart chunking that preserves structure."""
    print("\n" + "=" * 60)
    print("DEMO: Smart Chunking")
    print("=" * 60)

    sample_doc = """
# Introduction

This is the introduction section. It contains important context about the document.

## Section 1: Background

Here we discuss the background. This section has multiple paragraphs.

More background information here. This helps set up the context.

## Section 2: Methodology

The methodology section explains how we did things.

- Step 1: Do this
- Step 2: Do that
- Step 3: Verify results

## Section 3: Results

Our results were excellent. Here are the details.

We found significant improvements in all metrics.

## Conclusion

In conclusion, this demonstrates smart chunking.
"""

    try:
        from src.ingestion.enhanced_vision_loader import EnhancedVisionPDFLoader

        loader = EnhancedVisionPDFLoader()

        # Get semantic chunks
        chunks = loader.get_semantic_chunks(
            sample_doc, chunk_size=300, chunk_overlap=50
        )

        print(f"\n[OK] Created {len(chunks)} semantic chunks")
        print(f"  (vs ~{len(sample_doc) // 300} standard chunks)")

        for i, chunk in enumerate(chunks[:3], 1):
            print(f"\n  Chunk {i} ({len(chunk)} chars):")
            # Show first line
            first_line = chunk.split("\n")[0][:50]
            print(f"    {first_line}...")

    except ImportError as e:
        print(f"[WARN]  Import error: {e}")


def demo_post_processing():
    """Demonstrate text post-processing cleanup."""
    print("\n" + "=" * 60)
    print("DEMO: Post-Processing Cleanup")
    print("=" * 60)

    # Messy text like what might come from PDF extraction
    messy_text = """
Introduction

This is a paragraph that continues
on the next line without proper spacing.




Too many line breaks above.

* Item 1
  - Item 2
+ Item 3

Page 5 of 10

More content here.
"""

    try:
        from src.ingestion.enhanced_vision_loader import EnhancedVisionPDFLoader

        loader = EnhancedVisionPDFLoader()
        cleaned = loader._post_process_text(messy_text)

        print("\nBefore:")
        print(repr(messy_text[:200]))

        print("\nAfter:")
        print(repr(cleaned[:200]))

        print("\n[OK] Cleaned up:")
        print("  - Normalized bullet points")
        print("  - Removed excessive whitespace")
        print("  - Removed page artifacts")

    except ImportError as e:
        print(f"[WARN]  Import error: {e}")


def demo_quality_metrics():
    """Demonstrate quality metrics tracking."""
    print("\n" + "=" * 60)
    print("DEMO: Quality Metrics")
    print("=" * 60)

    try:
        from src.ingestion.enhanced_vision_loader import ExtractionQuality

        # Simulate quality metrics
        quality = ExtractionQuality(
            total_pages=10,
            pages_with_content=9,
            tables_found=3,
            tables_parsed=3,
            images_found=5,
            images_described=4,
        )

        confidence = quality.calculate_confidence()

        print(f"\n[OK] Document Quality Report:")
        print(f"  Total pages: {quality.total_pages}")
        print(
            f"  Pages with content: {quality.pages_with_content} ({quality.pages_with_content / quality.total_pages:.0%})"
        )
        print(f"  Tables found: {quality.tables_found}")
        print(
            f"  Tables parsed: {quality.tables_parsed} ({quality.tables_parsed / quality.tables_found:.0%})"
        )
        print(f"  Images found: {quality.images_found}")
        print(
            f"  Images described: {quality.images_described} ({quality.images_described / quality.images_found:.0%})"
        )
        print(f"\n  [STATS] Overall Confidence: {confidence:.1%}")

        if confidence > 0.8:
            print("  [OK] High quality extraction")
        elif confidence > 0.6:
            print("  [WARN]  Medium quality extraction")
        else:
            print("  [FAIL] Low quality extraction - review recommended")

    except ImportError as e:
        print(f"[WARN]  Import error: {e}")


def main():
    """Run all demonstrations."""
    print("\n" + "=" * 60)
    print("EnhancedVisionPDFLoader Feature Demonstration")
    print("=" * 60)
    print("\nThis demonstrates improvements over standard VisionPDFLoader:\n")
    print("1. [OK] Structured table extraction with semantic chunking")
    print("2. [OK] Smart chunking preserving document structure")
    print("3. [OK] Text post-processing and cleanup")
    print("4. [OK] Quality metrics and confidence scoring")
    print("5. [OK] (Optional) Figure descriptions using vision models")

    try:
        demo_table_extraction()
    except Exception as e:
        print(f"\n[WARN] Table demo failed: {e}")

    try:
        demo_smart_chunking()
    except Exception as e:
        print(f"\n[WARN] Chunking demo failed: {e}")

    try:
        demo_post_processing()
    except Exception as e:
        print(f"\n[WARN] Post-processing demo failed: {e}")

    try:
        demo_quality_metrics()
    except Exception as e:
        print(f"\n[WARN] Quality metrics demo failed: {e}")

    print("\n" + "=" * 60)
    print("Demo Complete!")
    print("=" * 60)
    print("\nTo use in ALP:")
    print("1. See ENHANCED_VISION_GUIDE.py for configuration")
    print("2. Update UniversalLoader to use EnhancedVisionPDFLoader")
    print(
        "3. Optional: pip install transformers pillow torch (for figure descriptions)"
    )


if __name__ == "__main__":
    main()

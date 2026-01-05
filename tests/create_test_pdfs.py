"""
Helper script to create test PDF files for Week 4 testing.
Creates: good.pdf, scanned.pdf, and corrupted.pdf
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    try:
        import pymupdf as fitz  # Alternative import
        PYMUPDF_AVAILABLE = True
    except ImportError:
        PYMUPDF_AVAILABLE = False
        print("WARNING: PyMuPDF (fitz) not available.")
        print("Creating minimal PDF files using basic approach...")


def create_good_pdf(output_path: str):
    """Create a normal PDF with extractable text (at least 2 pages)."""
    if not PYMUPDF_AVAILABLE:
        # Create minimal valid PDF manually
        create_minimal_pdf(output_path, "good")
        return
    
    doc = fitz.open()  # Create new PDF
    
    # Page 1: Introduction
    page1 = doc.new_page()
    text1 = """
    AUTONOMOUS LEARNING PARTNER - TEST DOCUMENT
    
    This is a test document for Week 4 testing. It contains extractable text
    that should be successfully processed by the ingestion system.
    
    The document discusses various topics including machine learning, natural
    language processing, and vector databases. These technologies form the
    foundation of modern AI systems that can understand and process human language.
    
    Machine learning algorithms learn patterns from data. They can identify
    relationships and make predictions based on training examples. Deep learning
    is a subset of machine learning that uses neural networks with multiple layers.
    
    Natural language processing enables computers to understand, interpret, and
    generate human language. It combines computational linguistics with statistical
    machine learning and deep learning models.
    
    Vector databases store high-dimensional vectors that represent semantic
    meaning. They enable fast similarity search, which is crucial for retrieval-
    augmented generation systems.
    """
    page1.insert_text((50, 50), text1.strip(), fontsize=12)
    
    # Page 2: More content
    page2 = doc.new_page()
    text2 = """
    CONTINUATION OF TEST DOCUMENT
    
    This is the second page of the test document. It contains additional
    content to ensure the PDF has sufficient text for meaningful testing.
    
    The ingestion system should successfully extract text from both pages,
    chunk the content appropriately, generate embeddings, and store them
    in the vector database.
    
    Testing is crucial for software quality. It helps identify bugs early,
    ensures reliability, and builds confidence in the system. Unit tests
    verify individual components, while integration tests verify that
    components work together correctly.
    
    Error handling is essential for robust systems. Fail-soft behavior
    ensures that when one file fails, the system continues processing
    other files. This prevents a single corrupted file from stopping
    the entire ingestion process.
    
    Logging provides visibility into system behavior. It helps diagnose
    issues, track processing history, and understand system performance.
    Comprehensive logging is especially important for production systems.
    """
    page2.insert_text((50, 50), text2.strip(), fontsize=12)
    
    doc.save(output_path)
    doc.close()
    print(f"✓ Created {output_path}")


def create_scanned_pdf(output_path: str):
    """Create an image-based PDF (simulated scanned document)."""
    if not PYMUPDF_AVAILABLE:
        # Create minimal PDF that will appear as image-only
        create_minimal_pdf(output_path, "scanned")
        return
    
    doc = fitz.open()
    page = doc.new_page()
    
    # Create a simple image (this will be treated as image-only)
    # We'll create a page with an image but no extractable text
    rect = fitz.Rect(50, 50, 550, 750)
    
    # Draw a simple pattern (this creates an image-like content)
    # In reality, scanned PDFs are images, so we simulate this
    # by creating a page with only graphical content
    page.draw_rect(rect, color=(0.9, 0.9, 0.9), fill=(0.9, 0.9, 0.9))
    
    # Add some text as an image (not extractable)
    # We'll use a text block that's rendered as graphics
    text = "SCANNED DOCUMENT - NO EXTRACTABLE TEXT"
    # Draw text as graphics (not extractable)
    for i, char in enumerate(text):
        x = 100 + i * 15
        y = 200
        # Create a small rectangle for each character (simulating scanned text)
        page.draw_rect(fitz.Rect(x, y, x+10, y+15), color=(0, 0, 0), fill=(0, 0, 0))
    
    doc.save(output_path)
    doc.close()
    print(f"✓ Created {output_path} (image-based, should fail without OCR)")


def create_minimal_pdf(output_path: str, pdf_type: str):
    """Create a minimal valid PDF using basic PDF structure."""
    # Minimal PDF structure (valid PDF format)
    pdf_content = b"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj
2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj
3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 4 0 R
/Resources <<
/Font <<
/F1 <<
/Type /Font
/Subtype /Type1
/BaseFont /Helvetica
>>
>>
>>
>>
endobj
4 0 obj
<<
/Length 100
>>
stream
BT
/F1 12 Tf
50 700 Td
(Test PDF Content) Tj
0 -20 Td
(This is a test document for Week 4 testing.) Tj
ET
endstream
endobj
xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000250 00000 n 
trailer
<<
/Size 5
/Root 1 0 R
>>
startxref
350
%%EOF"""
    
    with open(output_path, 'wb') as f:
        f.write(pdf_content)
    print(f"✓ Created {output_path} ({pdf_type} PDF)")


def create_corrupted_pdf(output_path: str):
    """Create a fake PDF by writing invalid PDF data."""
    # Write invalid PDF header/data to simulate corruption
    with open(output_path, 'wb') as f:
        # Write some random bytes that are not valid PDF
        f.write(b'CORRUPTED PDF FILE - NOT A VALID PDF FORMAT\n')
        f.write(b'This file should trigger fitz.FileDataError when opened.\n')
        f.write(b'It simulates a corrupted or invalid PDF file.\n')
        f.write(b'\x00\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0A\x0B\x0C\x0D\x0E\x0F')
    
    print(f"✓ Created {output_path} (corrupted/invalid PDF)")


def main():
    """Create all test PDF files."""
    # Ensure test_documents directory exists
    test_dir = Path(__file__).parent / "test_documents"
    test_dir.mkdir(exist_ok=True)
    
    print("=" * 70)
    print("CREATING TEST PDF FILES FOR WEEK 4")
    print("=" * 70)
    print()
    
    # Create good.pdf
    good_pdf = test_dir / "good.pdf"
    create_good_pdf(str(good_pdf))
    
    # Create scanned.pdf
    scanned_pdf = test_dir / "scanned.pdf"
    create_scanned_pdf(str(scanned_pdf))
    
    # Create corrupted.pdf
    corrupted_pdf = test_dir / "corrupted.pdf"
    create_corrupted_pdf(str(corrupted_pdf))
    
    print()
    print("=" * 70)
    print("ALL TEST PDF FILES CREATED SUCCESSFULLY")
    print("=" * 70)
    print(f"Location: {test_dir}")
    print()


if __name__ == "__main__":
    main()


"""
Helper script to copy PDFs from data/new_books to tests/test_documents
"""
import shutil
import os

def copy_test_pdfs():
    """Copy PDFs to test directory."""
    src_dir = 'data/new_books'
    dst_dir = 'tests/test_documents'
    
    # Create destination directory
    os.makedirs(dst_dir, exist_ok=True)
    
    # Copy all PDF files
    copied = 0
    for filename in os.listdir(src_dir):
        if filename.endswith('.pdf'):
            src_path = os.path.join(src_dir, filename)
            dst_path = os.path.join(dst_dir, filename)
            shutil.copy2(src_path, dst_path)
            print(f"✓ Copied: {filename}")
            copied += 1
    
    print(f"\nTotal PDFs copied: {copied}")
    return copied

if __name__ == "__main__":
    copy_test_pdfs()

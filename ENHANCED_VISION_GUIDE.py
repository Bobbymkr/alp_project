"""
Enhanced Vision Loader Configuration & Usage Guide for ALP

This shows how to integrate the EnhancedVisionPDFLoader into ALP.
"""

# config.yaml additions for enhanced vision loader:

enhanced_vision_config = """
# Enhanced Vision Loader Configuration
universal_ingestion:
  vision:
    # Basic marker settings
    batch_multiplier: 2
    max_pages: null  # null = no limit
    start_page: null
    lang: null
    
    # Enhancement features (all default to True/False as shown)
    enable_table_parsing: true           # Extract structured table data
    enable_figure_descriptions: false    # Requires transformers & PIL (slow)
    enable_smart_chunking: true          # Preserve document structure in chunks
    enable_quality_metrics: true         # Track extraction confidence
    
    # Vision model for figure descriptions (only if enable_figure_descriptions=true)
    # Small, fast model for image captioning
    vision_model: "microsoft/git-base-coco"
    # Alternative: "Salesforce/blip-image-captioning-base"
    
    # Force vision mode (don't fall back to standard PDF processing)
    force_vision_mode: false
"""

# Integration example - how to use in your code:

integration_example = '''
# Option 1: Use in UniversalLoader (recommended)
from src.ingestion.enhanced_vision_loader import EnhancedVisionPDFLoader

# In your UniversalLoader._load_with_vision() method:
def _load_with_vision(self, file_path: str, **kwargs) -> Optional[str]:
    """Load PDF using EnhancedVisionPDFLoader."""
    try:
        if self.vision_loader is None:
            # Use enhanced loader instead of basic VisionPDFLoader
            self.vision_loader = EnhancedVisionPDFLoader(self.vision_config)
        
        logger.info(f"Loading PDF with enhanced vision mode: {file_path}")
        
        # Returns tuple of (text, quality_metrics)
        text, quality = self.vision_loader.load_document(file_path)
        
        # Log quality metrics
        logger.info(f"Extraction confidence: {quality.confidence_score:.1%}")
        logger.info(f"Tables found: {quality.tables_found}")
        logger.info(f"Images found: {quality.images_found}")
        
        if quality.warnings:
            logger.warning(f"Extraction warnings: {quality.warnings}")
        
        return text
        
    except Exception as e:
        logger.error(f"Enhanced vision mode failed: {e}")
        # Fall back to standard processing
        if not self.vision_config.get("force_vision_mode", False):
            logger.info("Falling back to standard PDF processing")
            return self._load_with_standard_pdf(file_path, **kwargs)
        return None


# Option 2: Direct usage for advanced scenarios
from src.ingestion.enhanced_vision_loader import EnhancedVisionPDFLoader

# Initialize with custom config
config = {
    "enable_table_parsing": True,
    "enable_figure_descriptions": False,  # Set True if you want image descriptions
    "enable_smart_chunking": True,
}

loader = EnhancedVisionPDFLoader(config)

# Load document
text, quality = loader.load_document("my_document.pdf")

# Access quality metrics
print(f"Confidence: {quality.confidence_score:.1%}")
print(f"Pages: {quality.total_pages}")
print(f"Tables extracted: {quality.tables_found}")

# Get semantic chunks (preserves structure)
chunks = loader.get_semantic_chunks(text, chunk_size=1000, chunk_overlap=200)
print(f"Created {len(chunks)} semantic chunks")

# Access extracted table data
for table in loader.get_last_tables():
    print(f"Table: {table.caption}")
    print(table.to_text())
    # Get row-by-row semantic chunks for RAG
    for chunk in table.to_semantic_chunks():
        print(f"  Row chunk: {chunk}")
'''

# Required dependencies:

dependencies = """
# Required (you already have these)
pymupdf>=1.23.0        # For fallback PDF processing
marker-pdf>=0.2.0      # For layout-preserving conversion

# Optional - for figure descriptions only
transformers>=4.30.0   # For vision model
pillow>=9.0.0          # For image processing
torch>=2.0.0           # Required by transformers

# Install enhanced dependencies:
pip install transformers pillow torch
"""

# Benefits comparison:

benefits = """
BENEFITS OF ENHANCED VISION LOADER:

Before (VisionPDFLoader):
- ✅ Extracts tables as markdown
- ✅ Preserves layout
- ❌ Tables are just text blocks
- ❌ No quality metrics
- ❌ No structured data extraction
- ❌ Standard chunking breaks tables

After (EnhancedVisionPDFLoader):
- ✅ Extracts tables as structured data
- ✅ Semantic table chunking (row-by-row)
- ✅ Quality confidence scores
- ✅ Smart chunking preserves sections
- ✅ Optional figure descriptions
- ✅ Post-processing cleanup
- ✅ Better RAG retrieval quality
"""

# Performance notes:

performance = """
PERFORMANCE CONSIDERATIONS:

1. Table Parsing: Fast (~10-50ms per table)
   - Pure regex processing
   - No ML models needed
   
2. Smart Chunking: Very fast (<5ms)
   - Regex-based section detection
   - Minimal overhead
   
3. Figure Descriptions: Slow (1-5s per image)
   - Requires loading vision model (~500MB)
   - GPU recommended but not required
   - Set enable_figure_descriptions=false unless needed
   
4. Quality Metrics: Free (negligible overhead)
   - Just counting and simple calculations

RECOMMENDED SETTINGS:
- General documents: enable_table_parsing=true, enable_figure_descriptions=false
- Academic papers: enable_figure_descriptions=true (for charts/diagrams)
- Large batches: Pre-load models to avoid repeated loading overhead
"""

if __name__ == "__main__":
    print(enhanced_vision_config)
    print("\n" + "=" * 60 + "\n")
    print(integration_example)
    print("\n" + "=" * 60 + "\n")
    print(dependencies)
    print("\n" + "=" * 60 + "\n")
    print(benefits)
    print("\n" + "=" * 60 + "\n")
    print(performance)

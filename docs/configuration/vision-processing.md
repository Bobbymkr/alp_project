# Vision Processing Guide

This guide explains how to use vision processing for scanned PDFs and image-based documents.

---

## What is Vision Processing?

Vision processing allows ALP to read documents that are images, not text. This includes:

- Scanned PDF documents
- Photos of documents
- PDFs created from images
- Documents with no selectable text

**Without vision processing**, these documents show as empty because there is no text to extract.

**With vision processing**, ALP uses AI to read the images and convert them to searchable text.

---

## When to Use Vision Processing

### Text-Based PDFs (No Vision Needed)

If you can select and copy text from your PDF, you do not need vision processing. ALP will process these quickly and accurately.

To test if your PDF is text-based:
1. Open the PDF in a PDF reader
2. Try to select text with your mouse
3. If you can select text, it is text-based

### Image-Based PDFs (Vision Required)

You need vision processing if:
- You cannot select any text from the PDF
- The PDF is a scanned document
- The PDF was created from images
- The PDF contains screenshots

---

## Vision Loader Options

ALP supports three vision loaders. Each has different strengths:

### Comparison Table

| Loader | Speed | Accuracy | Hardware Required | Best For |
|--------|-------|----------|-------------------|----------|
| **MinerU** | Medium | High | CPU or GPU | Most documents, complex layouts |
| **DeepSeek** | Fast | Medium | GPU required | Simple documents, fast processing |
| **Marker** | Slow | High | CPU or GPU | Fallback option |

### MinerU (Recommended)

**Best for:** Most use cases

**Pros:**
- Works on CPU and GPU
- High accuracy for complex layouts
- Good table detection
- Handles multiple languages

**Cons:**
- Slower than DeepSeek
- Requires more memory

**When to use:**
- You have complex PDFs with tables and figures
- You do not have a GPU
- You need high accuracy

### DeepSeek

**Best for:** Fast processing with GPU

**Pros:**
- Very fast with GPU
- Good accuracy for simple documents
- Modern AI model

**Cons:**
- Requires GPU (NVIDIA with 6GB+ VRAM)
- Very slow on CPU (not recommended)
- May struggle with complex layouts

**When to use:**
- You have an NVIDIA GPU
- Your documents are simple (mostly text)
- You need fast processing

### Marker

**Best for:** Fallback option

**Note:** Marker is older and less maintained. Use only if other loaders do not work.

**Pros:**
- Works on CPU and GPU
- Good for simple layouts

**Cons:**
- Slowest option
- Less accurate than MinerU
- Deprecated (not recommended)

---

## Configuration

### Enable Vision Processing

Open `config.yaml` and find the `universal_ingestion` section:

```yaml
universal_ingestion:
  vision:
    enabled: true
    primary_loader: "mineru"  # Options: "auto", "mineru", "deepseek", "marker"
```

### Choose Your Loader

**For most users (MinerU):**
```yaml
universal_ingestion:
  vision:
    enabled: true
    primary_loader: "mineru"
```

**For GPU users who want speed (DeepSeek):**
```yaml
universal_ingestion:
  vision:
    enabled: true
    primary_loader: "deepseek"
```

**For automatic selection:**
```yaml
universal_ingestion:
  vision:
    enabled: true
    primary_loader: "auto"
```

When set to "auto", ALP chooses based on your hardware:
- GPU with 6GB+ VRAM: DeepSeek
- CPU or less VRAM: MinerU

---

## Detailed Loader Configuration

### MinerU Settings

```yaml
universal_ingestion:
  vision:
    loaders:
      mineru:
        enabled: true
        batch_multiplier: 2     # Higher = faster but more memory
        max_pages: null         # null = process all pages
        start_page: null        # null = start from page 1
        lang: null              # null = auto-detect language
        use_gpu: true           # Use GPU if available
```

**Memory Usage:**
- `batch_multiplier: 1` - Lower memory, slower
- `batch_multiplier: 2` - Balanced (recommended)
- `batch_multiplier: 4` - Higher memory, faster

### DeepSeek Settings

```yaml
universal_ingestion:
  vision:
    loaders:
      deepseek:
        enabled: true
        model_name: "deepseek-ai/DeepSeek-OCR-2"
        device: "auto"          # "cuda", "cpu", or "auto"
        max_new_tokens: 4096    # Maximum output length
        batch_size: 1           # Processing batch size
        force_deepseek_cpu: false  # Allow CPU use (not recommended)
        torch_dtype: "float16"  # Precision
        cpu_num_workers: 4      # CPU workers for preprocessing
```

**Important Notes:**
- `force_deepseek_cpu: true` allows CPU use, but it will be very slow
- GPU with 6GB+ VRAM is strongly recommended
- `batch_size: 1` is recommended for stability

### Marker Settings

```yaml
universal_ingestion:
  vision:
    loaders:
      marker:
        enabled: false          # Set to true to enable
        batch_multiplier: 2
        max_pages: null
        start_page: null
        lang: null
        extract_images: false   # Extract embedded images
        force_vision_mode: false
        use_gpu: true
```

---

## Hardware Requirements

### For MinerU

| Hardware | Minimum | Recommended |
|----------|---------|-------------|
| CPU | 4 cores | 8+ cores |
| RAM | 8 GB | 16 GB |
| GPU | Not required | Any NVIDIA GPU |
| Disk | 5 GB | 10 GB |

### For DeepSeek

| Hardware | Minimum | Required |
|----------|---------|----------|
| GPU | NVIDIA 6GB VRAM | NVIDIA 8GB+ VRAM |
| RAM | 16 GB | 32 GB |
| CPU | - | 4+ cores for preprocessing |
| Disk | 10 GB | 20 GB |

### For Marker

| Hardware | Minimum | Recommended |
|----------|---------|-------------|
| CPU | 4 cores | 8+ cores |
| RAM | 8 GB | 16 GB |
| GPU | Not required | Any NVIDIA GPU |
| Disk | 5 GB | 10 GB |

---

## Processing Time Estimates

Times for processing a 50-page scanned PDF:

| Loader | CPU (8 cores) | GPU (RTX 3070) |
|--------|---------------|----------------|
| MinerU | 5-10 minutes | 2-3 minutes |
| DeepSeek | Not recommended | 1-2 minutes |
| Marker | 10-15 minutes | 3-5 minutes |

---

## How to Process Scanned PDFs

### Step 1: Enable Vision Processing

Edit `config.yaml`:
```yaml
universal_ingestion:
  vision:
    enabled: true
    primary_loader: "mineru"
```

### Step 2: Copy PDFs to Folder

Copy your scanned PDFs to `data/new_books/`

### Step 3: Run Ingestion

```bash
python main.py
# Select option 1: Ingest New Books
```

### Step 4: Monitor Progress

Vision processing takes longer than text processing. You will see progress updates.

### Step 5: Verify Results

After processing:
1. Select option `2` (Chat with Knowledge Base)
2. Ask a question about your document
3. Check if the answer is accurate

---

## Troubleshooting

### Problem: Vision processing is very slow

**Cause:** Using DeepSeek on CPU, or hardware is insufficient.

**Solutions:**

1. Switch to MinerU (works better on CPU):
   ```yaml
   primary_loader: "mineru"
   ```

2. Reduce batch multiplier:
   ```yaml
   batch_multiplier: 1
   ```

3. Process fewer pages at a time:
   ```yaml
   max_pages: 50
   ```

### Problem: Out of memory during processing

**Cause:** Not enough RAM or VRAM.

**Solutions:**

1. Reduce batch multiplier:
   ```yaml
   batch_multiplier: 1
   ```

2. Close other applications

3. Process smaller documents first

### Problem: Poor accuracy

**Cause:** Document quality is too low, or wrong loader for document type.

**Solutions:**

1. Try different loader:
   ```yaml
   primary_loader: "mineru"  # Most accurate
   ```

2. Check PDF quality:
   - Resolution should be at least 150 DPI
   - Text should be readable
   - Images should not be blurry

3. For complex layouts, use MinerU

### Problem: "No vision loaders available"

**Cause:** Vision dependencies not installed.

**Solutions:**

Install vision dependencies:
```bash
pip install magic-pdf[full]  # For MinerU
pip install transformers      # For DeepSeek
pip install marker-pdf        # For Marker (optional)
```

### Problem: DeepSeek fails to load

**Cause:** GPU not detected, or insufficient VRAM.

**Solutions:**

1. Check GPU:
   ```bash
   python -c "import torch; print(torch.cuda.is_available())"
   ```

2. If no GPU, use MinerU instead:
   ```yaml
   primary_loader: "mineru"
   ```

3. If GPU has less than 6GB VRAM, use MinerU

---

## Best Practices

### Document Preparation

1. **Resolution:** Scan at 150-300 DPI
2. **Format:** PDF is preferred
3. **Quality:** Ensure text is readable
4. **Clean pages:** Remove blank pages when possible

### Configuration Tips

1. **Start with MinerU** - It works on all hardware
2. **Use GPU if available** - Much faster processing
3. **Process in batches** - Split large documents into smaller parts
4. **Monitor memory** - Close other applications during processing

### When to Use Each Loader

| Document Type | Recommended Loader |
|---------------|-------------------|
| Scanned books | MinerU |
| Scanned articles | MinerU or DeepSeek (GPU) |
| Photos of documents | MinerU |
| Simple text scans | DeepSeek (GPU) or MinerU |
| Complex layouts | MinerU |

---

## Checking if Vision is Working

### Test Your PDF

Before processing, check if your PDF needs vision:

```bash
pdftotext your_document.pdf - | wc -w
```

- If result is `0`, the PDF is image-based (needs vision)
- If result is > 0, the PDF has text (no vision needed)

### Verify Vision is Enabled

Run ALP and check logs:

```bash
python main.py
```

Look for messages like:
- "Using MinerU for high-accuracy parsing"
- "Using DeepSeek-OCR-2 as primary loader"

---

## Next Steps

After enabling vision processing:

1. **[Add Documents](../workflows/ingestion.md)** - Process your scanned PDFs
2. **[Ask Questions](../workflows/chat.md)** - Query your documents
3. **[Check Performance](../configuration/performance.md)** - Optimize for your hardware

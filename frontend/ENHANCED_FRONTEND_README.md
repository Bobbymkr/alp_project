# ALP Enhanced Frontend Documentation

## 🎨 What's New in the Enhanced Frontend

The enhanced frontend (`index_enhanced.html`) provides a comprehensive web interface for managing documents, viewing processing status, and chatting with your knowledge base.

### Key Features

#### 1. 📁 Document Manager Dashboard
- **File Statistics**: Real-time counts of new, processed, failed, and total documents
- **Visual Indicators**: Color-coded status boxes (green=processed, yellow=new, red=failed)
- **Drag & Drop Upload**: Easy PDF upload with drag-and-drop support
- **One-Click Processing**: "Process Documents" button to start ingestion

#### 2. ⚡ Processing Status Monitor
- **Progress Bar**: Visual indication of processing progress
- **Quality Metrics**: Display extraction confidence score with color coding
  - 🟢 High (80%+): Excellent quality
  - 🟡 Medium (60-79%): Acceptable quality
  - 🔴 Low (<60%): Review recommended
- **Table Extraction**: Shows number of tables found and parsed
- **Real-time Updates**: Live processing status as documents are ingested

#### 3. 🗂️ Archive Management
- **Tabbed Interface**: Switch between Processed and Failed archives
- **Document Lists**: View all archived documents with status
- **Restore Functionality**: Move documents back to processing queue (placeholder)

#### 4. 💬 Enhanced Chat Interface
- **Message History**: Full conversation history with user/assistant distinction
- **Source Citations**: Automatic display of document sources used in answers
- **Timestamps**: Each message shows when it was sent
- **Clear Chat**: Button to reset conversation

#### 5. 🔌 API Configuration
- **URL Setting**: Configure backend API URL
- **Persistent Storage**: Settings saved in browser localStorage
- **Connection Status**: Real-time API health monitoring

## 📁 File Structure

```
frontend/
├── index.html                    # Original frontend (kept for compatibility)
├── index_enhanced.html          # ✅ New enhanced frontend
├── README.md                     # This documentation
└── serve.py                     # Development server
```

## 🚀 Quick Start

### Option 1: Use Enhanced Frontend

```bash
cd frontend

# Start server
python serve.py

# Open in browser (automatic)
# Or manually visit: http://localhost:3000/index_enhanced.html
```

### Option 2: Replace Original

To make the enhanced version the default:

```bash
cd frontend

# Backup original
copy index.html index_original.html

# Replace with enhanced version
copy index_enhanced.html index.html

# Start server
python serve.py
```

## 📊 Dashboard Features Explained

### Document Statistics Card

```
┌─────────────────────────────────────┐
│ 📁 Document Manager                 │
├──────────┬──────────┬──────────────┤
│    3     │    12    │      1       │
│   New    │ Processed│    Failed    │
│  (yellow)│  (green) │    (red)     │
├──────────┴──────────┴──────────────┤
│   📄 Drop PDFs here or click       │
│                                    │
│  [🚀 Process Documents]            │
│  [🔄 Refresh Stats]                │
└─────────────────────────────────────┘
```

**Features:**
- **New (Yellow)**: Documents waiting in `data/new_books/`
- **Processed (Green)**: Successfully archived to `data/processed/`
- **Failed (Red)**: Errors occurred, saved to `data/failed/`
- **Total**: Sum of all documents in the system

### Processing Status Card

```
┌─────────────────────────────────────┐
│ ⚡ Processing Status                │
├─────────────────────────────────────┤
│ Processing: document.pdf            │
│ ████████████░░░░░░░░ 60%           │
│ 3 of 5 files                        │
├─────────────────────────────────────┤
│ Quality Score: [ 94% ] 🟢           │
│ Tables: 2 found, 2 parsed           │
└─────────────────────────────────────┘
```

**Features:**
- **Progress Bar**: Visual progress of batch processing
- **Quality Badge**: Color-coded confidence score
- **Table Stats**: Shows table extraction results

### Archive Card

```
┌─────────────────────────────────────┐
│ 🗂️ Archive                         │
├─────────────────────────────────────┤
│ [Processed] [Failed]               │
├─────────────────────────────────────┤
│ • report.pdf          processed    │
│ • data.pdf            processed    │
│ • error.pdf           failed       │
├─────────────────────────────────────┤
│ [Restore Selected]                 │
└─────────────────────────────────────┘
```

**Features:**
- **Tabbed View**: Switch between processed and failed archives
- **Document List**: See all archived files
- **Restore Button**: Move files back to processing queue

## 🔌 API Endpoints Required

The enhanced frontend requires these API endpoints:

### 1. File Statistics
```http
GET /file-stats

Response:
{
    "new": 3,
    "processed": 12,
    "failed": 1,
    "total": 16
}
```

### 2. File Upload
```http
POST /upload
Content-Type: multipart/form-data

Body:
- file: PDF file

Response:
{
    "success": true,
    "filename": "document.pdf"
}
```

### 3. Ingest with Quality Metrics
```http
POST /ingest

Response:
{
    "files_processed": 3,
    "chunks_created": 145,
    "quality": {
        "confidence_score": 0.94,
        "tables_found": 5,
        "tables_parsed": 5,
        "images_found": 2,
        "images_described": 2
    }
}
```

### 4. Archive Listing
```http
GET /archive?type=processed

Response:
[
    {"name": "report.pdf", "size": 2048000, "date": "2024-01-15"},
    {"name": "data.pdf", "size": 1567000, "date": "2024-01-14"}
]
```

### 5. Existing Endpoints (Still Used)
- `GET /status` - System health check
- `POST /chat` - Ask questions

## 🎨 UI Components

### Status Indicators

**Connection Status:**
- 🟢 **Green Pulse**: Connected to API
- 🔴 **Red**: Disconnected or error

**Quality Scores:**
- 🟢 **Green Badge**: 80-100% confidence
- 🟡 **Yellow Badge**: 60-79% confidence
- 🔴 **Red Badge**: Below 60% confidence

**Document Status:**
- 🟢 **Green Box**: Processed documents
- 🟡 **Yellow Box**: New/Pending documents
- 🔴 **Red Box**: Failed documents

## 📱 Responsive Design

The enhanced frontend is fully responsive:

### Desktop (> 900px)
```
┌─────────────────────────────────────────────┐
│ [Sidebar 300px] │ [Main Content]            │
│                 │                           │
│ Document Stats  │ Chat Interface            │
│ Processing      │                           │
│ API Config      │ Recent Documents          │
│ Archive         │                           │
└─────────────────────────────────────────────┘
```

### Tablet/Mobile (< 900px)
```
┌─────────────────┐
│ Header          │
├─────────────────┤
│ Chat Interface  │ ← (First priority)
├─────────────────┤
│ Document Stats  │
├─────────────────┤
│ Processing      │
├─────────────────┤
│ Archive         │
└─────────────────┘
```

## ⚙️ Configuration

### API URL
Change the backend API URL:
1. Enter URL in "API Configuration" card
2. Click "Update Connection"
3. Settings saved automatically

### Browser Storage
The frontend uses localStorage for:
- `alp_api_url`: API endpoint URL
- `alp_api_key`: API authentication key (if used)

## 🎯 Usage Workflow

### Typical Workflow

```
1. Open Frontend
   ↓
2. Check Document Stats (see X new files)
   ↓
3. [Optional] Upload more PDFs via drag-drop
   ↓
4. Click "Process Documents"
   ↓
5. Watch Progress Bar & Quality Metrics
   ↓
6. Files automatically archived
   ↓
7. Chat with processed documents
   ↓
8. Check Archive for failed files (if any)
```

### Upload Workflow

```
1. Drag PDFs to upload area
   OR
   Click upload area → Select files
   ↓
2. Files uploaded to data/new_books/
   ↓
3. Stats update automatically
   ↓
4. Click "Process Documents"
```

### Chat Workflow

```
1. Type question in chat box
   ↓
2. Press Ctrl+Enter or click "Ask"
   ↓
3. View answer with source citations
   ↓
4. Continue conversation or clear chat
```

## 🐛 Troubleshooting

### Issue: "API Offline" Status
**Solution:**
1. Check backend is running: `python -m src.main --api`
2. Verify API URL matches backend port
3. Check firewall settings

### Issue: Upload Fails
**Solution:**
1. Ensure files are PDF format
2. Check file size (max typically 100MB)
3. Verify `data/new_books/` directory exists

### Issue: Processing Shows 0 Files
**Solution:**
1. Check "New" count in Document Manager
2. If 0, upload files first
3. Click "Refresh Stats" to update

### Issue: Quality Metrics Not Showing
**Solution:**
1. Quality metrics require Enhanced Vision Loader
2. Check backend config: `enable_quality_metrics: true`
3. Ensure marker-pdf is installed

## 🎨 Customization

### Change Colors
Edit CSS variables in `<style>` section:

```css
/* Primary Gradient */
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);

/* Success Color */
background: #28a745;

/* Warning Color */
background: #ffc107;

/* Error Color */
background: #dc3545;
```

### Add Custom Features
The frontend is vanilla HTML/JS - easy to extend:

```javascript
// Example: Add custom button handler
function customFeature() {
    // Your custom logic here
    fetch(`${API_URL}/custom-endpoint`)
        .then(response => response.json())
        .then(data => {
            // Handle response
        });
}
```

## 📊 Comparison: Original vs Enhanced

| Feature | Original | Enhanced |
|---------|----------|----------|
| Chat Interface | ✅ Basic | ✅ Enhanced with history |
| File Upload | ❌ None | ✅ Drag & drop |
| Document Stats | ❌ None | ✅ Full dashboard |
| Processing Status | ❌ None | ✅ Real-time progress |
| Quality Metrics | ❌ None | ✅ Confidence scores |
| Archive View | ❌ None | ✅ Tabbed interface |
| Responsive | ✅ Basic | ✅ Full responsive |
| Source Citations | ✅ Basic | ✅ Enhanced display |

## 🚀 Next Steps

1. **Start Backend**: Ensure API is running on port 8000
2. **Open Frontend**: Navigate to `index_enhanced.html`
3. **Upload Documents**: Use drag-drop or "Process Documents"
4. **Start Chatting**: Ask questions about your documents

## 📞 Support

For issues:
1. Check browser console for errors (F12)
2. Verify API endpoints are accessible
3. Review backend logs
4. Consult main ALP documentation

---

**Enjoy the enhanced ALP experience! 🎉**

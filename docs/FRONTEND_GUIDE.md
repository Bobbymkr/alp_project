# ALP Frontend Guide

## Overview

ALP provides multiple web interface options for interacting with the system. This guide covers all frontend implementations and helps you choose the right one for your needs.

## Quick Start

```bash
# Option 1: Legacy Enhanced Frontend (HTML/JS)
cd frontend
python serve.py
# Opens at http://localhost:3000/index_enhanced.html

# Option 2: Modern TypeScript Frontend (Recommended for development)
cd frontend-v2
npm install
npm run dev
# Opens at http://localhost:5173
```

## Frontend Options

### 1. Modern TypeScript Frontend (Recommended) ⭐

The **frontend-v2** is a modern, enterprise-grade implementation built with TypeScript, Vite, and Web Components. This is the recommended choice for production deployments and developers.

**Key Features:**
- 🚀 **TypeScript** - Type-safe development with modern tooling
- ⚡ **Vite** - Lightning-fast development and optimized builds
- 🧩 **Web Components** - Framework-agnostic, reusable components
- ⌨️ **Advanced Keyboard Navigation** - Full shortcut system with help modal
- ♿ **WCAG 2.1 AA Accessibility** - Screen reader support, ARIA labels, focus management
- 🎨 **Design System** - Consistent tokens for colors, spacing, typography
- 📱 **Responsive Design** - Mobile-first approach with breakpoints
- 🔄 **Real-time Chat** - Live message streaming with source citations
- 📎 **Universal Ingestion** - Drag-and-drop PDF upload, YouTube URL processing
- 📊 **Processing Dashboard** - Real-time stats and progress monitoring
- 🌙 **Theme Support** - Dynamic light/dark themes

**Development Setup:**
```bash
cd frontend-v2
npm install          # Install dependencies
npm run dev          # Start development server
npm run build        # Build for production
npm run lint         # Run ESLint
npm run test         # Run Vitest tests
```

**Architecture:**
```
frontend-v2/
├── src/
│   ├── components/         # Web Components (alp-chat, alp-input, etc.)
│   ├── core/
│   │   ├── api/           # API client with retry logic
│   │   ├── events/        # Event bus system
│   │   ├── services/      # Keyboard shortcuts, etc.
│   │   ├── state/         # Global state management
│   │   └── utils/         # Accessibility, lazy loading, markdown
│   ├── design-system/     # Theme tokens, colors, animations
│   └── main.ts           # Application entry point
├── index.html            # App shell
├── package.json          # Dependencies and scripts
├── vite.config.ts        # Vite configuration
└── tsconfig.json         # TypeScript configuration
```

**Keyboard Shortcuts:**
- `Ctrl+K` - Open command palette
- `Ctrl+N` - New conversation
- `Ctrl+/` - Toggle persona selector
- `Ctrl+Enter` - Submit message
- `?` - Show keyboard help
- `Escape` - Close modals
- `↑/↓` - Navigate messages

**Accessibility Features:**
- Skip link for keyboard navigation
- Focus trapping in modals
- ARIA live regions for announcements
- Screen reader announcements for actions
- Enhanced focus indicators (3px solid outline)
- Reduced motion support (`prefers-reduced-motion`)
- High contrast mode support (`prefers-contrast`)
- Color contrast validation (4.5:1 AA standard)

### 2. Legacy Enhanced Frontend (HTML/JS)

The **frontend/index_enhanced.html** provides a comprehensive dashboard with document management capabilities. Best for quick deployment without build tools.

**Key Features:**
- 📁 **Document Manager Dashboard**
  - Real-time file statistics (new, processed, failed, total)
  - Color-coded status indicators
  - Drag-and-drop PDF upload
  - One-click document processing

- ⚡ **Processing Status Monitor**
  - Visual progress bar for batch processing
  - Quality metrics with confidence scores
  - Table extraction statistics
  - Real-time updates

- 🗂️ **Archive Management**
  - Tabbed interface (Processed/Failed)
  - Document lists with status
  - Restore functionality

- 💬 **Enhanced Chat Interface**
  - Full conversation history
  - Source citations with document references
  - Message timestamps
  - Clear chat functionality

- 🔌 **API Configuration**
  - Configurable backend URL
  - Persistent settings (localStorage)
  - Real-time connection status

**Quick Start:**
```bash
cd frontend
python serve.py
# Opens automatically at http://localhost:3000
```

**Access:** Navigate to `http://localhost:3000/index_enhanced.html`

### 3. Original Frontend (Legacy)

The original frontend (`frontend/index.html`) provides basic chat functionality for minimal use cases.

**Features:**
- Simple question input
- Basic status display
- Source citations
- API configuration

**Quick Start:**
```bash
cd frontend
python -m http.server 3000
```

**Access:** Navigate to `http://localhost:3000/index.html`

## Installation

### Prerequisites

- Modern web browser (Chrome 80+, Firefox 75+, Safari 13+, Edge 80+)
- Backend API running on port 8000 (default)
- Network connectivity to API server

### Modern Frontend Setup (Recommended)

1. **Navigate to frontend-v2:**
   ```bash
   cd frontend-v2
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Start development:**
   ```bash
   npm run dev
   ```

4. **Open in browser:**
   Navigate to `http://localhost:5173`

### Legacy Frontend Setup

1. **Navigate to frontend:**
   ```bash
   cd frontend
   ```

2. **Start the server:**
   ```bash
   # Using the enhanced development server (recommended)
   python serve.py
   
   # Or using Python's built-in server
   python -m http.server 3000
   
   # Or using Node.js
   npx serve .
   ```

3. **Open in browser:**
   - Enhanced: `http://localhost:3000/index_enhanced.html`
   - Original: `http://localhost:3000/index.html`

## Configuration

### API URL

By default, the frontend connects to `http://localhost:8000`.

To use a different backend:
1. Open the web interface
2. Navigate to settings/API configuration section
3. Enter your server URL (e.g., `http://192.168.1.100:8000`)
4. Click "Update Connection" or save settings

### Security

- **API Key**: If authentication is enabled, enter your API key in the configuration section
- **HTTPS**: For production, use HTTPS URLs
- **CORS**: Ensure backend CORS is configured for your frontend URL

### Accessibility Preferences

The modern frontend automatically detects user preferences:
- Reduced motion (`prefers-reduced-motion`)
- High contrast (`prefers-contrast`)
- Dark/light theme based on system preference

## Usage Workflows

### Document Upload & Processing

**Modern Frontend:**
1. Open the interface
2. Drag PDFs into the upload zone or click "Upload"
3. Click "Process Documents" button
4. Monitor real-time progress in the dashboard

**Legacy Frontend:**
1. Open Enhanced Frontend
2. Check Document Stats - See count of new files
3. Upload PDFs - Drag and drop files or click upload area
4. Click "Process Documents" - Start ingestion
5. Monitor Progress - Watch progress bar and quality metrics
6. Files Archived - Automatically moved to processed/failed folders

### Chat Interface

1. **Type Question** - Enter your question in the chat box
2. **Submit** - Press Ctrl+Enter or click "Ask"
3. **View Answer** - Read response with source citations
4. **Continue** - Ask follow-up questions or clear chat

### Archive Management

1. **Switch Tabs** - Click "Processed" or "Failed"
2. **View Documents** - See list of archived files
3. **Restore** - Select files and click "Restore Selected"

## Troubleshooting

### "Cannot connect to API"

1. Check backend is running:
   ```bash
   uvicorn api.app:app --host 0.0.0.0 --port 8000
   ```
2. Verify API URL matches your backend
3. Check firewall settings
4. Try `http://127.0.0.1:8000` instead of `localhost`

### Modern Frontend Won't Start

1. Check Node.js version (requires 18+):
   ```bash
   node --version
   ```
2. Clear npm cache and reinstall:
   ```bash
   rm -rf node_modules package-lock.json
   npm install
   ```
3. Check for port conflicts (default: 5173)

### "Loading..." Never Stops

1. Check server logs for errors
2. Verify ChromaDB has documents
3. Large documents may take 30-60 seconds on CPU

### Upload Fails

1. Ensure files are PDF format
2. Check file size (max typically 100MB)
3. Verify `data/new_books/` directory exists

### No Sources Shown

1. Normal if no relevant documents found
2. Try asking a different question
3. Ensure documents are ingested first

## Browser Compatibility

### Modern Frontend (frontend-v2)
- Chrome 90+ (required for Web Components v1)
- Firefox 90+
- Safari 14+
- Edge 90+

### Legacy Frontend (frontend/)
- Chrome 80+
- Firefox 75+
- Safari 13+
- Edge 80+

## Responsive Design

Both frontends are fully responsive:

- **Desktop (> 1024px)**: Full sidebar layout with all features
- **Tablet (768px - 1024px)**: Collapsed sidebar, optimized touch targets
- **Mobile (< 768px)**: Stacked layout, chat prioritized, swipe gestures

## Network Access

### From Laptop to Server

If accessing from a different machine:
1. Find server IP: `ip addr show` (Linux) or `ipconfig` (Windows)
2. Enter IP in API Configuration: `http://SERVER_IP:8000`
3. Ensure server firewall allows port 8000

### From Phone/Tablet

Same as above, use mobile browser to access the IP address.

## Development

### Modern Frontend Development

**Key Technologies:**
- TypeScript 5.0+
- Vite 5.0+ (build tool)
- Web Components (native custom elements)
- Vitest (testing)
- ESLint (linting)

**Adding a New Component:**
```typescript
// src/components/my-component.ts
import { AlpComponent, defineComponent } from './base';

export class MyComponent extends AlpComponent {
  protected initialize(): void {
    this.setProps({ title: 'My Component' });
  }
  
  protected render(): void {
    this.shadow.innerHTML = `
      <style>
        :host { display: block; }
      </style>
      <div>${this.getProp('title')}</div>
    `;
  }
}

defineComponent('alp-my-component', MyComponent);
```

**State Management:**
```typescript
import { store } from './core/state/store';

// Subscribe to events
store.onEvent('DOCUMENT_UPLOADED', (event) => {
  console.log('Document uploaded:', event.payload);
});

// Dispatch events
store.dispatch({
  type: 'CUSTOM_EVENT',
  payload: { data: 'value' }
});
```

**API Client:**
```typescript
import { createAPIClient } from './core/api/client';

const api = createAPIClient({
  baseUrl: 'http://localhost:8000',
  apiKey: 'your-api-key'
});

const response = await api.chat('Your question here');
```

### API Endpoints Used

- `GET /status` - System health check
- `POST /chat` - Ask questions
- `POST /ingest` - Process documents
- `POST /upload` - File upload
- `GET /file-stats` - Document statistics
- `GET /archive` - Archive listing
- `POST /youtube-ingest` - YouTube URL processing (modern frontend)

## Security Notes

- Never commit API keys to version control
- Use HTTPS in production
- Configure CORS properly on backend
- Keep frontend and backend versions compatible
- Validate all user inputs
- Sanitize HTML content before rendering

## Performance Optimization

### Modern Frontend
- Lazy loading of components
- Code splitting with dynamic imports
- Optimized builds with tree shaking
- Service worker for offline support (PWA ready)

### Legacy Frontend
- Minified HTML/CSS/JS
- Gzip compression enabled
- CDN assets for third-party libraries

## Support

For issues:
1. Check browser console (F12) for errors
2. Verify API endpoints are accessible
3. Review backend logs
4. See [DEVELOPER_TROUBLESHOOTING.md](DEVELOPER_TROUBLESHOOTING.md)

## Migration Guide

### From Legacy to Modern Frontend

1. Install dependencies:
   ```bash
   cd frontend-v2
   npm install
   ```

2. Update API configuration in `src/main.ts`

3. Copy any custom features from `frontend/` to `frontend-v2/src/`

4. Test all workflows before switching

5. Update deployment scripts to use `frontend-v2/dist/` instead of `frontend/`

## Version History

### Modern Frontend (frontend-v2)
- **v2.1.0** (Current) - WCAG 2.1 AA accessibility compliance, enhanced keyboard navigation
- **v2.0.0** - TypeScript migration, Web Components, Vite build system
- **v1.0.0** - Initial TypeScript prototype

### Legacy Frontend (frontend/)
- **v4.0.0** - Enhanced frontend with dashboard, upload, archive management
- **v1.0** (Week 12) - Original web interface

---

**For API specifications, see:** [API_SPECIFICATION.md](../frontend/API_SPECIFICATION.md)

**For deployment guide, see:** [DEPLOYMENT.md](DEPLOYMENT.md)

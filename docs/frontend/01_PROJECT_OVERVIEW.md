# 01 - Project Overview

## What is ALP?

ALP stands for Adaptive Learning Platform. It is a chat application that uses AI to answer questions about your documents.

### How It Works

1. You upload documents (PDF, text, YouTube videos)
2. The system reads and stores them
3. You ask questions
4. The AI answers using your documents as source
5. You see which documents the answer came from

### Key Features

- **Document Upload:** PDF, text files, YouTube URLs
- **Smart Search:** Finds relevant parts of your documents
- **Source Citations:** Shows you where the answer came from
- **Personas:** Different response styles (Academic, Executive, Conversational)
- **Time-Aware Themes:** Colors change based on time of day

## System Architecture

```
User Interface (Frontend)
         |
         v
   FastAPI Backend
         |
         v
   +-----------+     +-----------+
   |  LLM      |     | ChromaDB  |
   |  (Local)  |     | (Vectors) |
   +-----------+     +-----------+
```

### Frontend (TypeScript)

The frontend is what users see and click. It has two versions.

#### Version 0.5.0 (Root Folder)

Location: Project root folder  
Technology: Lit (web components library)  
Status: Fully working

**Good for:** Learning the system, stable development

**File structure:**
```
/
├── src/
│   ├── components/     # UI pieces
│   ├── core/          # Services
│   ├── personas/      # Persona configs
│   └── main.ts        # Entry point
├── index.html
└── package.json
```

#### Version 2.0.0 (frontend-v2/)

Location: `frontend-v2/` folder  
Technology: Vanilla TypeScript (no frameworks)  
Status: Fully functional with working backend connection

**Good for:** Production use, modern features, comprehensive testing

**File structure:**
```
frontend-v2/
├── src/
│   ├── components/     # UI pieces
│   ├── core/          # API, state, events
│   ├── design-system/ # Colors, tokens
│   ├── personas/      # Persona configs
│   └── main.ts        # Entry point
├── index.html
└── package.json
```

### Backend (Python)

Location: `api/` folder  
Technology: FastAPI

**Key files:**
- `app.py` - Main application
- `security.py` - Authentication
- `migration_routes.py` - Data migration

### Database (ChromaDB)

Stores document content as vectors for fast searching.

Location: `data/` folder

## Key Concepts

### 1. RAG (Retrieval-Augmented Generation)

RAG is the main technology. It works like this:

1. Documents are cut into small chunks
2. Each chunk is converted to numbers (vectors)
3. When you ask a question, the system finds similar chunks
4. The AI reads those chunks and writes an answer
5. You get the answer plus the source documents

### 2. Personas

Personas change how the AI responds and how the UI looks.

**Three personas:**

| Persona | Use Case | Look |
|---------|----------|------|
| Academic | Research, studying | Blue, serif fonts, spacious |
| Executive | Business, quick decisions | Navy, clean fonts, compact |
| Conversational | Casual chat, friendly | Orange, warm colors, inviting |

**Personas affect:**
- Colors (background, text, buttons)
- Fonts (serif vs sans-serif)
- Spacing (roomy vs tight)
- AI tone (formal vs casual)

### 3. Time-Aware Themes

The UI changes colors based on the time of day.

**Four themes:**

| Time | Theme | Colors |
|------|-------|--------|
| 6:00 - 12:00 | Morning | Blue, fresh, focused |
| 12:00 - 17:00 | Afternoon | Purple, energetic |
| 17:00 - 22:00 | Evening | Indigo, calm |
| 22:00 - 6:00 | Night | Dark, professional |

### 4. Web Components

Both versions use Web Components. These are custom HTML elements.

Example:
```html
<alp-chat></alp-chat>
<alp-input></alp-input>
<alp-message></alp-message>
```

**Benefits:**
- Reusable across the app
- Encapsulated (styles don't leak)
- Work in any framework

### 5. Shadow DOM

Each component has its own private DOM. This means:

- Component styles don't affect other components
- Component structure is hidden from outside
- Only specific parts are visible externally

## Technology Comparison

| Feature | v0.5.0 | v2.0.0 |
|---------|--------|--------|
| Component Library | Lit 3.1 | Vanilla TS |
| Build Tool | Vite 5 | Vite 7 |
| TypeScript | 5.3 | 5.9 |
| State Management | Lit reactive | Custom StateManager |
| Styling | Lit CSS | Design tokens + inline |
| Testing | None | Vitest (7 test suites) |
| Backend Status | Working | Working |
| File Upload | Basic | Click and drag-drop |
| Test Coverage | N/A | 100% on core modules |

## File Locations Reference

### Configuration Files

| File | Purpose |
|------|---------|
| `package.json` | v0.5.0 dependencies |
| `frontend-v2/package.json` | v2.0.0 dependencies |
| `vite.config.ts` | v0.5.0 build settings |
| `frontend-v2/vite.config.ts` | v2.0.0 build settings |
| `tsconfig.json` | TypeScript settings |
| `pyproject.toml` | Python dependencies |

### Source Code

| Location | v0.5.0 | v2.0.0 |
|----------|--------|--------|
| Entry Point | `src/main.ts` | `frontend-v2/src/main.ts` |
| Components | `src/components/` | `frontend-v2/src/components/` |
| Services | `src/core/services/` | `frontend-v2/src/core/services/` |
| State | Lit built-in | `frontend-v2/src/core/state/` |
| Design | In components | `frontend-v2/src/design-system/` |
| Personas | `src/personas/` | `frontend-v2/src/personas/` |

## Development Approach

### When to Use v0.5.0

- Learning the system
- Building stable features
- Testing backend integration
- Demonstrating to users

### When to Use v2.0.0

- Production deployments
- Building new UI features
- Testing component architecture
- Working on design system
- Using comprehensive testing suite
- Reliable file upload functionality

### Recommended Workflow

1. Start with v0.5.0 to understand the system
2. Make changes in v0.5.0 for stability
3. Port changes to v2.0.0 when ready
4. Test both versions before committing

## Recent Updates (February 2026)

**Version 2.0.0 is now production-ready** with the following improvements:

- Fixed all file upload issues (both click and drag-drop working)
- Backend API connection fully operational
- Added comprehensive error handling via error boundaries
- Added centralized logging system
- Added 7 test suites with full coverage
- Removed all security vulnerabilities
- All TypeScript build errors resolved
- Event delegation pattern implemented for reliability

## Next Steps

Read these documents in order:

1. **02_SETUP_GUIDE.md** - Get the code running
2. **03_COMPONENT_SYSTEM.md** - Learn component basics
3. **06_API_INTEGRATION.md** - Backend communication

---

**Last Updated:** 2026-02-10
**Document Version:** 1.1

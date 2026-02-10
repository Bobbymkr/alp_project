# START HERE

Welcome to ALP (Adaptive Learning Platform) frontend documentation.

## What is This Project?

ALP is a chat application. It uses AI to answer questions based on documents you upload. The system reads your documents and uses them to give accurate answers.

## Two Frontend Versions

This project has two frontend versions:

| Version | Location | Status | Technology |
|---------|----------|--------|------------|
| v0.5.0 | Root folder (`/`) | Stable and working | Lit (web components library) |
| v2.0.0 | `frontend-v2/` folder | Fully functional with all features working | Vanilla TypeScript |

## Which Document to Read?

### First Day: Read in This Order

1. **01_PROJECT_OVERVIEW.md** - Understand what you are building
2. **02_SETUP_GUIDE.md** - Get the code running on your computer
3. **03_COMPONENT_SYSTEM.md** - Learn how to make UI components

### Working on Specific Tasks?

**You need to add a new UI component:**
- Read: 03_COMPONENT_SYSTEM.md
- Also read: 05_DESIGN_SYSTEM.md

**You need to add new styling or change colors:**
- Read: 05_DESIGN_SYSTEM.md

**You need to connect to backend API:**
- Read: 06_API_INTEGRATION.md

**You need to manage application state:**
- Read: 04_STATE_MANAGEMENT.md

**You need daily development guidance:**
- Read: 07_DEVELOPMENT_WORKFLOW.md

## Current Status

### v0.5.0 (Root Folder)
- Fully working
- Uses Lit library for components
- Backend responds correctly
- Good for learning the system

### v2.0.0 (frontend-v2/)
- Fully functional
- All UI components working
- State management operational
- Backend API connection active
- File upload (click and drag-drop) working
- Ready for production use

## Quick Start for New Developers

```bash
# 1. Clone the repository
git clone <repository-url>

# 2. Install dependencies
npm install
cd frontend-v2 && npm install

# 3. Start backend (in another terminal)
alp-api

# 4. Start v0.5.0 frontend
npm run dev

# 5. Start v2.0.0 frontend (in another terminal)
cd frontend-v2 && npm run dev
```

## Document List

| Document | Purpose | Page Count |
|----------|---------|------------|
| START_HERE.md | This file. Navigation guide. | 1 page |
| 01_PROJECT_OVERVIEW.md | Architecture and concepts | 3-4 pages |
| 02_SETUP_GUIDE.md | Installation and first run | 2-3 pages |
| 03_COMPONENT_SYSTEM.md | Building components | 5-6 pages |
| 04_STATE_MANAGEMENT.md | Application state | 4-5 pages |
| 05_DESIGN_SYSTEM.md | Styling and themes | 4-5 pages |
| 06_API_INTEGRATION.md | Backend communication | 4-5 pages |
| 07_DEVELOPMENT_WORKFLOW.md | Daily work practices | 3-4 pages |

## Reading Time

- Complete read: 25-35 minutes
- Quick scan: 10 minutes
- Deep study: 1 hour

## Recent Updates (February 2026)

The following improvements were made to frontend-v2:

**Bug Fixes**
- Fixed file upload functionality (click and drag-drop)
- Removed hardcoded API key (now uses environment variables)
- Implemented missing document refresh feature

**New Features**
- Added centralized logging system
- Added error boundary utilities
- Added TypeScript environment declarations

**Testing**
- Added 7 comprehensive test suites
- Achieved 100% coverage on core utilities
- All tests passing

See FRONTEND_IMPROVEMENTS_SUMMARY.md for complete details.

## Questions?

Check the troubleshooting sections in each document first.

If you cannot find the answer, ask the team lead.

---

**Last Updated:** 2026-02-10
**Document Version:** 1.1

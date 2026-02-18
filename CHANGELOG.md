# ALP Project Changelog

All notable changes to the ALP project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]

## [4.1.0] - 2026-02-18

### Added
- **Multi-Perspective Intelligence System** - Phase 3 complete with core engine, integration, and frontend
  - Pro/con/neutral perspective extraction
  - Conflict detection between opposing viewpoints
  - Statistical confidence scoring (vector similarity + source authority + extraction quality + perspective clarity)
  - Domain learning with user approval workflow
  - 8 new API endpoints: `/chat/perspectives`, `/domains`, `/domains/request`, `/domains/{id}/status`, `/domains/{id}/sources`, `/domains/{id}/approve/{source_id}`, `/conflicts`, `/conflicts/{id}`
  - Frontend components: `AlpConfidenceBar`, `AlpConflictCard`, `AlpPerspectivesPanel`, `AlpDomainManager`
  - Configuration section in `config.yaml`
- **PDF Benchmarking Suite** - Comprehensive comparison of 7 PDF extraction tools
  - MinerU, Zerox, Unstructured, Docling, Llama Parse, Marker, Markitdown
  - Metrics: text/table extraction, image clarity, Markdown conversion, OCR accuracy, reading order
- **API Routers Architecture** - New modular API structure with separate routers
  - `api/routers/perspectives.py` - Multi-perspective endpoints
  - `api/routers/settings.py` - Settings management
  - `api/routers/documents.py` - Document management
  - `api/routers/metrics.py` - Performance metrics
  - `api/routers/chat.py` - Chat functionality
  - `api/routers/ingest.py` - Document ingestion
  - `api/routers/backup.py` - Backup system
  - `api/routers/general.py` - General endpoints
- **Settings Validation System** - API endpoint validation and settings management

### Documentation
- Created `docs/MULTI_PERSPECTIVE_STATUS.md` - Complete status report with 3,400+ lines of implementation details
- Created `docs/MULTI_PERSPECTIVE_QUICKREF.md` - Quick reference guide
- Created `pdf-benchmarking/README.md` - PDF extraction tools comparison

## [4.0.1] - 2026-02-10

### Security
- Removed hardcoded API key from frontend source code
- API key now loaded from environment variables (.env file)
- Added .env.example template for secure configuration
- Prevents credential exposure in version control

### Added
- Centralized logging system (frontend-v2/src/core/utils/logger.ts)
- Error boundary utilities (frontend-v2/src/core/utils/error-boundary.ts)
- TypeScript environment declarations (frontend-v2/src/vite-env.d.ts)
- Environment configuration templates (.env.example, .env)
- 7 comprehensive test suites for frontend:
  - YouTube utility tests (youtube.test.ts)
  - Core utility tests (index.test.ts)
  - Event bus tests (bus.test.ts)
  - State management tests (store.test.ts)
  - Base component tests (base.test.ts)
  - Markdown utility tests (existing, verified)
  - Accessibility utility tests (existing, verified)

### Fixed
- File upload functionality (both click and drag-drop now working)
- Implemented missing document list refresh feature
- Removed debug console.log statements from production code
- All TypeScript build errors resolved
- Event listener attachment timing issues resolved using event delegation pattern
- Security vulnerability in API key management

### Changed
- Updated frontend-v2 gitignore to exclude node_modules
- Improved error handling in universal-ingest component
- Enhanced test coverage to 100% on core utilities and modules
- Updated project status from 97% to 98% completion
- Documentation updated to reflect v2.0.0 production status

### Documentation
- Created FRONTEND_IMPROVEMENTS_SUMMARY.md documenting all bug fixes and improvements
- Created DOCUMENTATION_NAVIGATOR.md for easy document discovery
- Updated ALP_PROJECT_STATUS.md to reflect 98% completion
- Updated docs/frontend/START_HERE.md with current v2.0.0 status
- Updated docs/frontend/01_PROJECT_OVERVIEW.md with production-ready status
- Updated docs/frontend/06_API_INTEGRATION.md with working backend connection
- Updated README.md with Frontend Versions section
- Updated docs/EXECUTIVE_SUMMARY.md with completed actions
- Created this CHANGELOG.md

### Technical Details

#### Frontend v2.0.0 Improvements
- Implemented event delegation pattern for reliable DOM interactions
- Added centralized logging with environment-aware levels
- Added error boundary system for component error handling
- Fixed file upload via click-to-browse functionality
- Fixed file upload via drag-and-drop functionality
- Added visual feedback during file drag operations
- Removed unused variables (backdrop, closeButton) from components
- Updated all test files with proper TypeScript nullable handling

#### Testing Coverage
- Core utilities: 100% coverage
- Core modules (events, state): 100% coverage
- Components: Base component tests added
- Total: 7 test suites, all passing
- Build: TypeScript compilation successful with zero errors

#### Security Improvements
- Migrated from hardcoded API key to environment variables
- Added .env.example for secure configuration template
- Added .env to .gitignore to prevent credential leaks
- Created vite-env.d.ts for TypeScript environment type safety

## [4.0.0] - Previous Release

### Features
- Privacy-first architecture with 100% offline operation
- RAG-based AI question answering with source citations
- CLARA deep context system for large documents
- Web interface with multiple frontend options
- REST API with FastAPI backend
- Docker containerization support
- Comprehensive security framework
- Document processing pipeline with PDF support
- Smart chunking and semantic search
- Persona system (Academic, Executive, Conversational)
- Time-aware themes (Morning, Afternoon, Evening, Night)
- Encrypted backup system
- Rate limiting and authentication
- Performance optimization and monitoring

### Previous Versions

For changes prior to 4.0.0, see git commit history and archive documentation in docs/archive/.

---

## Version Numbering

This project follows [Semantic Versioning](https://semver.org/):

- **MAJOR** version for incompatible API changes
- **MINOR** version for added functionality (backwards compatible)
- **PATCH** version for bug fixes (backwards compatible)

## Categories

- **Added** - New features
- **Changed** - Changes to existing functionality
- **Deprecated** - Soon-to-be removed features
- **Removed** - Removed features
- **Fixed** - Bug fixes
- **Security** - Security improvements

---

**Last Updated:** February 10, 2026  
**Current Version:** 4.0.1

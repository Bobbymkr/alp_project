# Changelog

All notable changes to the ALP (Autonomous Learning Partner) project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]

### Added
- **Learning Management System**: Comprehensive knowledge graph and learning scheduler
  - Agent-based learning with goal decomposition
  - Fact extraction and synthesis engine  
  - Perspective balancing for multi-viewpoint analysis
  - User interaction tracking for personalized learning
  - Knowledge export capabilities

- **Enhanced Chat System**: Ollama client integration for local LLM support
  - Streaming responses with real-time updates
  - Conversation memory and context management
  - Multi-model support with fallback handling

- **Advanced Retrieval System**:
  - Hierarchical document tree builder
  - Graph-based retrieval with Neo4j support
  - Vector store integration with ChromaDB
  - Smart context routing (CLARA) for deep document analysis

- **API Enhancements**:
  - Advisory router for learning recommendations
  - Correction router for feedback handling
  - Learning router for progress tracking
  - Graph export router for knowledge visualization

- **Frontend Improvements**:
  - Graph visualization component for knowledge mapping
  - Enhanced TypeScript state management
  - Modular UI components for better UX
  - Real-time WebSocket integration

- **Document Processing**:
  - Improved ingestion pipeline with better error handling
  - Enhanced metadata extraction
  - Duplicate detection with SHA256 hashing
  - Batch processing capabilities

### Changed
- Refactored chat engine for better performance and reliability
- Updated configuration system for easier deployment
- Improved API security with enhanced rate limiting
- Optimized database queries for faster retrieval

### Fixed
- Resolved CI/CD pipeline issues
- Fixed document routing edge cases
- Improved error handling in ingestion pipeline
- Enhanced security validation

## [4.0.0] - 2025-02

### Added
- Multi-tenant architecture support
- Perspective-based learning system
- Archive and backup management
- Settings validation framework
- Rate limiting middleware

### Security
- bcrypt-based authentication
- API key management
- Request rate limiting
- Secure backup encryption

---

## Release Notes

**Version 4.0+** represents a major evolution of ALP with:
- Complete learning management capabilities
- Local LLM integration via Ollama
- Enhanced privacy with 100% offline operation
- Improved developer and user experience

For detailed documentation, see [docs/README.md](docs/README.md).

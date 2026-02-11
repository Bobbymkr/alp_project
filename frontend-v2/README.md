# Frontend-v2 - ALP Web Application

A modern React-based web application for the Autonomous Learning Partner (ALP) system.

## Overview

This is the second iteration of the ALP frontend, built with modern web technologies:

- **React 18** - UI library
- **Vite** - Build tool and dev server
- **TypeScript** - Type safety
- **Tailwind CSS** - Utility-first CSS framework
- **Framer Motion** - Animation library
- **Lucide React** - Icon library

## Quick Start

### Prerequisites

- Node.js 16 or higher
- npm or yarn

### Installation

```bash
cd frontend-v2
npm install
```

### Development

```bash
npm run dev
```

The application will open at `http://localhost:3000`.

### Build

```bash
# Production build
npm run build

# Development build (with source maps)
npm run build:dev
```

### Preview Production Build

```bash
npm run preview
```

### Testing

```bash
# Run all tests
npm run test

# Run tests with UI
npm run test:ui

# Run tests with coverage
npm run test:coverage

# Validate application
npm run validate
```

## Architecture

### Directory Structure

```
src/
├── core/              # Core utilities and services
│   ├── api/          # API client and configurations
│   ├── hooks/        # Custom React hooks
│   ├── state/        # Global state management
│   └── utils/        # Utility functions
├── components/        # Reusable UI components
├── design-system/     # Design tokens and utilities
│   ├── tokens/       # Colors, fonts, spacing
│   └── primitives/   # Basic UI elements
├── features/          # Feature modules
│   ├── chat/         # Chat interface
│   ├── documents/    # Document management
│   └── settings/     # Application settings
├── personas/          # Persona configurations
└── App.tsx           # Main application component
```

### Key Features

- **Chat Interface**: RAG-based conversational interface
- **Document Management**: Upload and manage PDF documents
- **Persona System**: Configurable AI personalities
- **Settings**: Application configuration and customization

## Bundle Optimization

For detailed information about bundle optimization, see [BUNDLE_OPTIMIZATION.md](BUNDLE_OPTIMIZATION.md).

## Contributing

Please follow the guidelines in [CONTRIBUTING.md](CONTRIBUTING.md).

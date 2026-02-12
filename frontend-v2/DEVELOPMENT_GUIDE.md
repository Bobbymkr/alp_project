# ALP Frontend Development Setup

## Quick Start (3 Commands)

### 1. Start Backend Server
```bash
cd C:\Users\Admin\Onedrive\Desktop\alp_project
python api\app.py
```

### 2. Start Frontend Dev Server
```bash
cd C:\Users\Admin\Onedrive\Desktop\alp_project\frontend-v2
npm run dev
```

### 3. Access Application
Open browser to: **http://localhost:5173**

---

## What Each Command Does

### `npm run dev`
- Starts **Vite development server** on port 5173
- **Hot module replacement** - changes appear instantly
- **TypeScript checking** - catches errors in real-time
- **Auto-reload** - browser refreshes on file changes

### `npm run build`
- **TypeScript compilation** (`tsc`) - type checking
- **Production build** (`vite build`) - optimized bundle
- Creates `dist/` folder with production assets
- **Bundle analysis** - size reports

### `npm run test`
- Runs **Vitest test suite**
- **Fast feedback** - single file changes
- **Coverage reports** - code coverage
- **Watch mode** - re-runs on changes

---

## Development Workflow

### Everyday Development
```bash
# Terminal 1: Backend (keep running)
cd api && python app.py

# Terminal 2: Frontend (keep running)
cd frontend-v2 && npm run dev
```

### Making Changes
1. Edit any TypeScript file in `src/`
2. **Vite auto-reloads** browser instantly
3. See changes without manual refresh
4. TypeScript errors appear in console

### Testing Your Changes
```bash
# Run specific test
npm run test -- chat-store.test.ts

# Run tests with coverage
npm run test:coverage

# Interactive test UI
npm run test:ui
```

### Building for Production
```bash
# Type check + build
npm run build

# Preview production build locally
npm run preview
```

---

## Project Structure (Ready for Development)

```
frontend-v2/
├── src/
│   ├── components/          # UI components
│   │   ├── alp-modal.ts
│   │   └── alp-menu.ts
│   ├── views/             # Page components
│   │   └── alp-chat-view.ts
│   ├── core/              # Core logic
│   │   ├── chat/          # Chat store
│   │   ├── settings/      # Settings system
│   │   ├── websocket/     # Real-time
│   │   ├── performance/   # Performance monitoring
│   │   ├── security/      # Security utilities
│   │   └── events/        # Event bus
│   └── testing/           # Test utilities
├── tests/               # Unit & integration tests
├── e2e/                # End-to-end tests
└── dist/                # Production build output
```

---

## Available Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start development server |
| `npm run build` | Build for production |
| `npm run preview` | Preview production build |
| `npm run test` | Run unit tests |
| `npm run test:ui` | Test UI dashboard |
| `npm run test:coverage` | Run tests with coverage |
| `npm run lint` | Run ESLint |
| `npm run lint:fix` | Auto-fix linting issues |
| `npm run typecheck` | TypeScript type checking |

---

## Development Tips

### Hot Module Replacement (HMR)
- Change component files → instant browser update
- Change stores → state updates immediately
- Change styles → CSS updates without full reload

### TypeScript Integration
- Type errors appear in browser console
- VS Code integration for inline errors
- Auto-import suggestions

### Performance in Development
- Vite's fast cold start (~100ms)
- Optimized dependency pre-bundling
- Source maps for debugging

### Testing During Development
- `vitest` runs fast (single process)
- File watching for test updates
- Coverage reporting available

---

## Common Development Issues & Solutions

### Port Already in Use
```bash
# Change port
npm run dev -- --port 5174
```

### TypeScript Errors
```bash
# Check all types
npm run typecheck

# Auto-fix common issues
npm run lint:fix
```

### Module Resolution Issues
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install
```

---

## Ready to Go! 🚀

**You're all set!** Just run the two commands above and start developing. The entire ALP frontend with ~9,500 lines of production code is ready for your changes.

**Happy coding!** 🎉

# 07 - Development Workflow

## Daily Development Process

### Start of Day

1. Pull latest code
   ```bash
   git pull origin main
   ```

2. Start backend
   ```bash
   alp-api
   ```

3. Start both frontends
   ```bash
   # Terminal 1: v0.5.0
   npm run dev
   
   # Terminal 2: v2.0.0
   cd frontend-v2 && npm run dev
   ```

4. Open browser tabs
   - http://localhost:3000 (v0.5.0)
   - http://localhost:5173 (v2.0.0)

### Making Changes

**Step 1: Create Feature Branch**
```bash
git checkout -b feature/my-feature
```

**Step 2: Make Changes**
- Edit files
- Test in both versions
- Run type checker

**Step 3: Check Code Quality**
```bash
# v0.5.0
npm run typecheck
npm run lint

# v2.0.0
cd frontend-v2 && npm run typecheck
cd frontend-v2 && npm run lint
cd frontend-v2 && npm run test
```

**Step 4: Commit Changes**
```bash
git add .
git commit -m "Add feature: description"
```

**Step 5: Push and Create Pull Request**
```bash
git push origin feature/my-feature
```

## Code Conventions

### File Naming

| Type | Pattern | Example |
|------|---------|---------|
| Components | kebab-case.ts | `alp-chat.ts` |
| Services | camelCase.ts | `personaService.ts` |
| Types | PascalCase.ts | `ChatMessage.ts` |
| Utils | camelCase.ts | `formatDate.ts` |

### Class Naming

- Components: AlpPascalCase
  ```typescript
  export class AlpChat extends LitElement {}
  export class AlpButton extends AlpComponent {}
  ```

- Services: camelCase
  ```typescript
  export class apiClient {}
  export class stateManager {}
  ```

### Code Style

**TypeScript:**
```typescript
// Use explicit types
function add(a: number, b: number): number {
  return a + b;
}

// Use interfaces for objects
interface User {
  id: string;
  name: string;
}

// Use const for unchanging values
const API_URL = 'http://localhost:8000';

// Use let for changing values
let count = 0;

// No var
// Bad: var x = 1;
// Good: let x = 1;
```

**CSS:**
```css
/* Use kebab-case for classes */
.chat-container {
  padding: 16px;
}

/* Group related properties */
.button {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px 16px;
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 4px;
}
```

## Git Workflow

### Branch Naming

```
feature/description    - New features
fix/description        - Bug fixes
docs/description       - Documentation
refactor/description   - Code refactoring
test/description       - Tests
```

### Commit Messages

Format:
```
<type>: <subject>

<body>
```

Types:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation
- `style:` Formatting
- `refactor:` Code change
- `test:` Tests
- `chore:` Maintenance

Examples:
```
feat: add file upload progress bar

fix: resolve persona switching delay

docs: update API integration guide
```

## Testing

### Running Tests

**v2.0.0 Tests:**
```bash
cd frontend-v2

# Run tests once
npm run test

# Run tests in watch mode
npm run test -- --watch

# Run tests with UI
npm run test:ui

# Run tests with coverage
npm run test:coverage
```

### Writing Tests

Basic test structure:
```typescript
import { describe, it, expect } from 'vitest';
import { MyComponent } from './my-component.js';

describe('MyComponent', () => {
  it('should render correctly', () => {
    const component = new MyComponent();
    expect(component).toBeDefined();
  });

  it('should handle click', () => {
    const component = new MyComponent();
    const spy = vi.fn();
    component.addEventListener('click', spy);
    component.click();
    expect(spy).toHaveBeenCalled();
  });
});
```

### Test File Location

```
frontend-v2/
├── src/
│   └── components/
│       └── alp-button.ts
└── tests/
    └── components/
        └── alp-button.test.ts
```

## Debugging

### Browser DevTools

**Console:**
```javascript
// Check state
stateManager.getState()

// Check API client
client.checkStatus()

// Log events
eventBus.on('*', console.log)
```

**Network Tab:**
- Check API requests
- View request/response data
- Check for CORS errors

**Elements Tab:**
- Inspect component structure
- Check computed styles
- Test CSS changes

### Console Logging

```typescript
// Good logging
console.log('State changed:', newState);
console.error('API Error:', error);
console.warn('Deprecated function used');

// Group related logs
console.group('API Request');
console.log('URL:', url);
console.log('Data:', data);
console.groupEnd();

// Remove before committing
// Bad: console.log('here')
// Good: Use debugger or proper logging
```

## Performance Guidelines

### Do

- Debounce input handlers
- Lazy load heavy components
- Use CSS animations (not JS)
- Minimize DOM updates
- Cache API responses

### Do Not

- Run heavy calculations on main thread
- Update state too frequently
- Load all components at once
- Forget to unsubscribe from events

### Debounce Example

```typescript
import { debounce } from '../core/utils/index.js';

// Wait 300ms after last keystroke
const debouncedSearch = debounce((query: string) => {
  performSearch(query);
}, 300);

input.addEventListener('input', (e) => {
  debouncedSearch(e.target.value);
});
```

## Common Tasks

### Adding a New Component

1. Create file: `src/components/alp-new.ts`
2. Write component code
3. Export from `src/components/index.ts`
4. Test in browser
5. Write tests
6. Document in code

### Adding a New API Endpoint

1. Add method to `src/core/api/client.ts`
2. Add types to `src/core/types.ts`
3. Test the endpoint
4. Handle errors
5. Update documentation

### Adding a New Persona

1. Create config in `src/personas/config.ts`
2. Add colors to design tokens
3. Add fonts
4. Test switching
5. Update documentation

## Troubleshooting

### Build Fails

```bash
# Clean and reinstall
rm -rf node_modules
rm package-lock.json
npm install

# Clear Vite cache
rm -rf node_modules/.vite
```

### Type Errors

```bash
# Check types
npm run typecheck

# Fix specific file
npx tsc --noEmit src/components/alp-chat.ts
```

### Tests Fail

```bash
# Run specific test
npm run test -- alp-chat

# Debug test
npm run test -- --reporter=verbose
```

## Resources

### Documentation
- 01_PROJECT_OVERVIEW.md - Architecture
- 02_SETUP_GUIDE.md - Installation
- 03_COMPONENT_SYSTEM.md - Components
- 04_STATE_MANAGEMENT.md - State
- 05_DESIGN_SYSTEM.md - Styling
- 06_API_INTEGRATION.md - Backend

### Code References
- `frontend-v2/src/core/api/client.ts` - API methods
- `frontend-v2/src/core/state/store.ts` - State management
- `frontend-v2/src/design-system/tokens/colors.ts` - Design tokens

### External Links
- TypeScript Handbook: https://www.typescriptlang.org/docs/
- Web Components: https://developer.mozilla.org/en-US/docs/Web/Web_Components
- Lit Documentation: https://lit.dev/docs/

## Next Steps

You now know:
- How the project works
- How to set it up
- How to build components
- How to manage state
- How to style
- How to connect to backend
- How to work day-to-day

Start building features!

---

**Last Updated:** 2026-02-09  
**Document Version:** 1.0

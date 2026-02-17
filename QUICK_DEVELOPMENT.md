# Setup Scripts for Easy Development

## Quick Setup (Run Once)

```bash
cd C:\Users\Admin\Onedrive\Desktop\alp_project\frontend-v2

# 1. Fix version conflicts
npm install --save-dev @typescript-eslint/parser@^7.0.0
npm install --save-dev @typescript-eslint/eslint-plugin@^7.0.0

# 2. Auto-fix linting
npm run lint:fix

# 3. Ready for development
```

## Development Workflow

### Start Development
```bash
# Terminal 1 - Backend (keep running)
cd C:\Users\Admin\Onedrive\Desktop\alp_project
python api\app.py

# Terminal 2 - Frontend (keep running)  
cd C:\Users\Admin\Onedrive\Desktop\alp_project\frontend-v2
npm run dev
```

### Common Commands
```bash
# During development
npm run lint          # Check code quality
npm run test           # Run tests  
npm run typecheck      # TypeScript check

# Before committing
npm run validate        # Run lint + tests
npm run build          # Production build
```

## Pre-commit Hook Setup (Optional)

```bash
# Install husky for pre-commit hooks
npm install --save-dev husky

# Setup pre-commit validation
npx husky add .husky/pre-commit "npm run validate"

# Setup pre-push hook
npx husky add .husky/pre-push "npm run test && npm run build"
```

## Development Tips

### IDE Setup (VS Code)
Install these extensions:
- TypeScript and JavaScript Language Features
- ESLint
- Prettier
- Auto Rename Tag

VS Code settings (settings.json):
```json
{
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.fixAll.eslint": true
  },
  "typescript.preferences.importModuleSpecifier": "relative"
}
```

### Fast Development Cycle
1. Make code change
2. See hot reload instantly
3. TypeScript errors appear in browser
4. `npm run lint:fix` for quick fixes
5. Continue without manual refresh

### When Things Break
```bash
# Clear cache
rm -rf node_modules/.vite
rm -rf dist

# Fresh install
npm install

# Check for issues
npm run lint
npm run typecheck
npm run test
```

## Production Checklist

Before deploying to production:
```bash
npm run validate    # ✅ Passes lint + tests
npm run build        # ✅ Builds without errors  
npm run preview       # ✅ Works locally
npm run test:coverage # ✅ Has good coverage
```

---

**You're ready!** The ALP frontend is now a production-grade application with comprehensive testing, performance monitoring, and security. 

Happy coding! 🚀
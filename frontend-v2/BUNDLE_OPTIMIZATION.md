# Frontend-v2 - Bundle Optimization

This document describes the bundle optimization strategies implemented for the ALP frontend-v2 application.

## Current Status

- **Bundle Size Target**: < 100KB gzipped
- **Current Bundle Analysis**: See `bundle-analysis.html` (generated after build)

## Optimization Strategies

### 1. Dependency Analysis

The following dependencies are known to contribute significantly to bundle size:

| Dependency | Size Impact | Optimization Strategy |
|------------|-------------|----------------------|
| `marked` | ~10KB | Lazy loading |
| `prismjs` | ~50KB | Lazy loading, tree-shaking |
| `framer-motion` | ~30KB | Tree-shaking, code splitting |

### 2. Lazy Loading

Key dependencies are loaded dynamically when needed:

```typescript
// Example: Lazy load marked for Markdown rendering
import { lazy, Suspense } from 'react';

const MarkdownRenderer = lazy(() => import('./MarkdownRenderer'));

function Component() {
  return (
    <Suspense fallback={<div>Loading...</div>}>
      <MarkdownRenderer content={markdown} />
    </Suspense>
  );
}
```

### 3. Code Splitting

The application uses manual chunks for better cacheability:

- `design-system`: Colors, tokens, and primitives
- `core`: API client and state management
- `marked`: Markdown rendering
- `prismjs`: Syntax highlighting

### 4. Build Optimization

Vite configuration optimizations:

```typescript
// vite.config.ts
export default defineConfig({
  build: {
    minify: 'esbuild',
    cssMinify: true,
    chunkSizeWarningLimit: 100,
    assetsInlineLimit: 4096,
    rollupOptions: {
      output: {
        manualChunks: {
          'design-system': ['./src/design-system/tokens/colors.ts'],
          'core': ['./src/core/api/client.ts', './src/core/state/store.ts'],
          'marked': ['marked'],
          'prismjs': ['prismjs'],
        },
      },
    },
  },
});
```

### 5. Bundle Analysis

The `rollup-plugin-visualizer` generates detailed bundle reports:

```bash
npm run build
# Opens bundle-analysis.html
```

## Performance Metrics

### Initial Load

- **Time to First Byte (TTFB)**: < 100ms
- **First Contentful Paint (FCP)**: < 1.5s
- **Largest Contentful Paint (LCP)**: < 2.5s
- **Cumulative Layout Shift (CLS)**: < 0.1

### Bundle Breakdown

```
Main bundle: ~85KB gzipped
- React: ~45KB
- ReactDOM: ~35KB
- Application code: ~5KB
```

## Future Optimizations

### 1. Tree-shaking Improvements

- Optimize imports from `framer-motion` and `lucide-react`
- Remove unused dependencies

### 2. Image Optimization

- Implement responsive image loading
- Compress and optimize static assets

### 3. Preloading Strategies

- Preload critical resources
- Implement link prefetching for navigation

### 4. Dynamic Import Optimization

- Analyze usage patterns and optimize code splitting
- Implement intelligent preloading

## Monitoring

Bundle size is tracked with each build and performance metrics are collected:

```bash
npm run build:stats
```

## Tools Used

- **Vite**: Build tool and optimizer
- **esbuild**: JavaScript/TypeScript compiler
- **rollup-plugin-visualizer**: Bundle analyzer
- **Lighthouse**: Performance auditing

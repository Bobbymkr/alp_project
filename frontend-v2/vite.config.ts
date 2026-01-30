import { defineConfig } from 'vite';
import { resolve } from 'path';

// https://vitejs.dev/config/
export default defineConfig({
  root: '.',
  publicDir: 'public',
  
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
      '@core': resolve(__dirname, 'src/core'),
      '@components': resolve(__dirname, 'src/components'),
      '@design-system': resolve(__dirname, 'src/design-system'),
      '@features': resolve(__dirname, 'src/features'),
      '@personas': resolve(__dirname, 'src/personas'),
      '@utils': resolve(__dirname, 'src/core/utils'),
    },
  },
  
  build: {
    target: 'es2022',
    outDir: 'dist',
    assetsDir: 'assets',
    sourcemap: true,
    minify: 'esbuild',
    cssMinify: true,
    
    rollupOptions: {
      input: {
        main: resolve(__dirname, 'index.html'),
      },
      output: {
        manualChunks: {
          // Core functionality
          'vendor': ['lit'],
          // Design system and theming
          'design-system': [
            './src/design-system/tokens/colors.ts',
            './src/design-system/animations.ts'
          ],
          // Core services
          'core-services': [
            './src/core/api/client.ts', 
            './src/core/state/store.ts',
            './src/core/services/keyboard.ts'
          ],
          // Utilities
          'utils': [
            './src/core/utils/lazy-load.ts',
            './src/core/utils/markdown.ts'
          ],
          // Components
          'components': [
            './src/components/alp-chat.ts',
            './src/components/alp-input.ts',
            './src/components/alp-message.ts'
          ],
          // Trust & transparency features (Phase 4)
          'trust': [
            './src/components/alp-trust-metrics.ts',
            './src/components/alp-reasoning.ts',
            './src/components/alp-source-verification.ts'
          ],
          // Ingestion features (Phase 5)
          'ingest': [
            './src/components/alp-youtube-input.ts',
            './src/components/alp-universal-ingest.ts'
          ],
        },
        // Ensure chunk names are predictable
        chunkFileNames: 'assets/[name]-[hash].js',
        entryFileNames: 'assets/[name]-[hash].js',
        assetFileNames: (assetInfo) => {
          if (!assetInfo.name) return `assets/[name]-[hash][extname]`;
          const info = assetInfo.name.split('.');
          const ext = info[info.length - 1];
          if (/png|jpe?g|svg|gif|tiff|bmp|ico/i.test(ext)) {
            return `assets/images/[name]-[hash][extname]`;
          }
          if (/woff2?|ttf|otf|eot/i.test(ext)) {
            return `assets/fonts/[name]-[hash][extname]`;
          }
          return `assets/[name]-[hash][extname]`;
        },
      },
    },
    
    // Performance budgets - 100KB gzipped limit
    chunkSizeWarningLimit: 100,
    assetsInlineLimit: 4096,
    
    // Optimize CSS
    cssCodeSplit: true,
    
    // Brotli and gzip compression
    reportCompressedSize: true,
  },
  
  css: {
    devSourcemap: true,
    postcss: {
      plugins: [
        // Add postcss plugins here if needed
      ],
    },
  },
  
  server: {
    port: 3000,
    strictPort: false,
    open: true,
    cors: true,
    hmr: {
      overlay: true,
    },
  },
  
  preview: {
    port: 3000,
    strictPort: false,
    open: true,
  },
  
  // Development optimizations
  optimizeDeps: {
    include: ['lit'],
    exclude: [],
  },
  
  // Build performance
  esbuild: {
    target: 'es2022',
    format: 'esm',
    platform: 'browser',
    // Drop console and debugger in production
    drop: process.env.NODE_ENV === 'production' ? ['console', 'debugger'] : [],
  },
  
  // Environment variables
  envPrefix: 'ALP_',
  
});

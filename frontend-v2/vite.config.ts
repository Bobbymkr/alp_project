import { defineConfig } from 'vite';
import { resolve } from 'path';
import { visualizer } from 'rollup-plugin-visualizer';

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
          'design-system': ['./src/design-system/tokens/colors.ts'],
          'core': ['./src/core/api/client.ts', './src/core/state/store.ts'],
          'marked': ['marked'],
          'prismjs': ['prismjs'],
        },
      },
      plugins: [
        visualizer({
          open: false,
          filename: 'bundle-analysis.html',
          gzipSize: true,
          brotliSize: true,
        }),
      ],
    },
    
    // Performance budgets
    chunkSizeWarningLimit: 100,
    assetsInlineLimit: 4096,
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
    include: [],
  },
  
  // Build performance
  esbuild: {
    target: 'es2022',
    format: 'esm',
    platform: 'browser',
  },
  
  // Environment variables
  envPrefix: ['VITE_', 'ALP_'],
});

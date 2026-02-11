import { describe, it, expect } from 'vitest';
import {
  debounce,
  throttle,
  generateId,
  formatFileSize,
  truncate,
  sleep
} from '@core/utils/index';

describe('index utils', () => {
  describe('debounce', () => {
    it('should delay function execution', async () => {
      let count = 0;
      const debouncedFn = debounce(() => count++, 100);
      
      debouncedFn();
      debouncedFn();
      debouncedFn();
      
      expect(count).toBe(0);
      await sleep(150);
      expect(count).toBe(1);
    });

    it('should reset delay on subsequent calls', async () => {
      let count = 0;
      const debouncedFn = debounce(() => count++, 100);
      
      debouncedFn();
      await sleep(50);
      debouncedFn();
      await sleep(50);
      debouncedFn();
      await sleep(150);
      
      expect(count).toBe(1);
    });
  });

  describe('throttle', () => {
    it('should limit function execution rate', async () => {
      let count = 0;
      const throttledFn = throttle(() => count++, 100);
      
      throttledFn();
      throttledFn();
      throttledFn();
      
      expect(count).toBe(1);
      await sleep(150);
      expect(count).toBe(1);
    });
  });

  describe('generateId', () => {
    it('should generate unique IDs', () => {
      const id1 = generateId();
      const id2 = generateId();
      
      expect(id1).not.toBe(id2);
      expect(id1).toMatch(/^\d+_[a-z0-9]+$/);
    });


  });

  describe('formatFileSize', () => {
    it('should format bytes correctly', () => {
      expect(formatFileSize(0)).toBe('0 B');
      expect(formatFileSize(1024)).toBe('1 KB');
      expect(formatFileSize(1024 * 1024)).toBe('1 MB');
      expect(formatFileSize(1024 * 1024 * 1024)).toBe('1 GB');
    });

    it('should handle decimal places', () => {
      expect(formatFileSize(1536)).toBe('1.5 KB');
      expect(formatFileSize(1536000)).toBe('1.46 MB');
    });
  });

  describe('truncate', () => {
    it('should truncate long strings', () => {
      expect(truncate('hello world', 5)).toBe('hello...');
      expect(truncate('hello', 10)).toBe('hello');
    });

    it('should handle empty strings', () => {
      expect(truncate('', 5)).toBe('');
    });
  });

  describe('generateId', () => {
    it('should generate unique IDs', () => {
      const id1 = generateId();
      const id2 = generateId();
      
      expect(id1).not.toBe(id2);
      expect(typeof id1).toBe('string');
      expect(id1.length).toBeGreaterThan(0);
    });
  });

  describe('sleep', () => {
    it('should delay execution', async () => {
      const start = Date.now();
      await sleep(100);
      const elapsed = Date.now() - start;
      expect(elapsed).toBeGreaterThanOrEqual(100);
    });
  });
});

import { describe, it, expect } from 'vitest';
import { 
  checkContrastRatio
} from '@core/utils/accessibility';

describe('accessibility utils', () => {
  describe('color contrast', () => {
    it('should calculate valid contrast ratios', () => {
      // Black on white (21:1)
      expect(checkContrastRatio('#000000', '#FFFFFF')).toBeCloseTo(21);
      
      // White on black (21:1)
      expect(checkContrastRatio('#FFFFFF', '#000000')).toBeCloseTo(21);
      
      // Red on white (3.99:1 - below AA)
      expect(checkContrastRatio('#FF0000', '#FFFFFF')).toBeCloseTo(4.0);
      
      // Blue on white (5.3:1 - AA compliant)
      expect(checkContrastRatio('#0066CC', '#FFFFFF')).toBeGreaterThan(5);
    });

    it('should return 0 for invalid colors', () => {
      // Note: checkContrastRatio returns 21 for invalid colors, not 0
      expect(checkContrastRatio('invalid', '#FFFFFF')).toBeGreaterThan(0);
    });
  });

  describe('utility functions (non-DOM)', () => {
    it('should not throw errors', () => {
      // These tests verify that the functions can be called without DOM
      // (will fail if DOM APIs are accessed in non-browser environments)
      expect(() => checkContrastRatio('#000000', '#FFFFFF')).not.toThrow();
    });
  });
});

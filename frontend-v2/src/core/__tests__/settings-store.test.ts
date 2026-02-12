import { describe, it, expect, beforeEach } from 'vitest';
import { getSettingsStore, resetSettingsStore } from '../settings/store';

describe('Settings Store', () => {
  let store: ReturnType<typeof getSettingsStore>;

  beforeEach(() => {
    resetSettingsStore();
    store = getSettingsStore();
    localStorage.clear();
  });

  describe('Basic Operations', () => {
    it('should set and get a setting value', () => {
      const result = store.set('ui.theme', 'dark');
      expect(result.success).toBe(true);
      expect(store.get('ui.theme')).toBe('dark');
    });

    it('should return default value for unset settings', () => {
      const value = store.getWithDefault('ui.theme');
      expect(value).toBe('auto'); // Default from schema
    });

    it('should validate setting values', () => {
      const result = store.set('model.temperature', 999);
      expect(result.success).toBe(false);
      expect(result.errors.length).toBeGreaterThan(0);
    });

    it('should track modified state', () => {
      store.set('ui.theme', 'dark');
      expect(store.hasUnsavedChanges()).toBe(true);
    });
  });

  describe('Batch Operations', () => {
    it('should set multiple values at once', () => {
      const result = store.setBatch({
        'ui.theme': 'dark',
        'ui.font_size': 'large'
      });
      expect(result.success).toBe(true);
      expect(result.applied).toHaveLength(2);
    });

    it('should handle partial failures in batch', () => {
      const result = store.setBatch({
        'ui.theme': 'dark',
        'model.temperature': 999 // Invalid
      });
      expect(result.success).toBe(false);
      expect(result.applied).toHaveLength(1);
      expect(result.errors.length).toBeGreaterThan(0);
    });
  });

  describe('Validation', () => {
    it('should reject out-of-range numeric values', () => {
      const result = store.set('model.temperature', 1.5);
      expect(result.success).toBe(false);
    });

    it('should reject invalid enum values', () => {
      const result = store.set('ui.theme', 'invalid');
      expect(result.success).toBe(false);
    });

    it('should enforce security levels', () => {
      // User level can't change admin settings
      const result = store.set('security.api_key', 'test');
      expect(result.success).toBe(false);
    });
  });

  describe('Persistence', () => {
    it('should persist to localStorage', () => {
      store.set('ui.theme', 'dark');
      const saved = localStorage.getItem('alp.settings');
      expect(saved).toContain('dark');
    });

    it('should load from localStorage', () => {
      localStorage.setItem('alp.settings', JSON.stringify({ 'ui.theme': 'dark' }));
      resetSettingsStore();
      const newStore = getSettingsStore();
      expect(newStore.get('ui.theme')).toBe('dark');
    });
  });
});

describe('Settings Validation', () => {
  it('should validate temperature range', () => {
    const { validateSettingValue } = require('../settings/schema');
    
    const valid = validateSettingValue('model.temperature', 0.5);
    expect(valid.valid).toBe(true);

    const invalid = validateSettingValue('model.temperature', 1.5);
    expect(invalid.valid).toBe(false);
  });

  it('should validate enum values', () => {
    const { validateSettingValue } = require('../settings/schema');
    
    const valid = validateSettingValue('ui.theme', 'dark');
    expect(valid.valid).toBe(true);

    const invalid = validateSettingValue('ui.theme', 'purple');
    expect(invalid.valid).toBe(false);
  });
});

/**
 * ALP Settings Store with Validation
 * Type-safe settings management with validation
 * 
 * Features:
 * - Validation before any change
 * - Security level enforcement
 * - Batch updates with error aggregation
 * - Sync with backend
 * - LocalStorage persistence
 * - Optimistic updates with rollback
 */

import { eventBus } from '../events/bus';
import { getWebSocketManager } from '../websocket-manager';
import {
  SETTINGS_SCHEMA,
  getSettingMetadata,
  getSettingDefault,
  validateSettingValue,
  canModifySetting,
  type SecurityLevel
} from './schema';
import type { SettingChange, ValidationError, SettingCategory } from './types';

// ============================================================================
// Settings Store State
// ============================================================================

interface SettingsStoreState {
  // Current values
  values: Map<string, unknown>;
  
  // Validation state
  validationErrors: Map<string, ValidationError[]>;
  isValidating: boolean;
  
  // Sync state
  isLoading: boolean;
  isSyncing: boolean;
  lastSynced: number | null;
  pendingChanges: SettingChange[];
  
  // User state
  userLevel: SecurityLevel;
  isReauthenticated: boolean;
  
  // Metadata cache
  lastSavedValues: Map<string, unknown>;
}

const initialState: SettingsStoreState = {
  values: new Map(),
  validationErrors: new Map(),
  isValidating: false,
  isLoading: false,
  isSyncing: false,
  lastSynced: null,
  pendingChanges: [],
  userLevel: 'user', // Default, should be set from auth
  isReauthenticated: false,
  lastSavedValues: new Map()
};

// ============================================================================
// Settings Store
// ============================================================================

class SettingsStore {
  private state: SettingsStoreState;
  private readonly STORAGE_KEY = 'alp.settings';
  private readonly PENDING_KEY = 'alp.settings.pending';
  private syncDebounceTimer: ReturnType<typeof setTimeout> | null = null;
  private readonly SYNC_DEBOUNCE_MS = 500;
  
  constructor() {
    this.state = { ...initialState };
    this.loadFromStorage();
    this.setupWebSocketListeners();
  }
  
  // ========================================================================
  // Getters
  // ========================================================================
  
  /**
   * Get a setting value
   */
  get<T>(path: string): T | undefined {
    return this.state.values.get(path) as T | undefined;
  }
  
  /**
   * Get a setting value with default fallback
   */
  getWithDefault<T>(path: string): T {
    const value = this.state.values.get(path);
    if (value !== undefined) {
      return value as T;
    }
    return getSettingDefault(path) as T;
  }
  
  /**
   * Get all values as an object
   */
  getAll(): Record<string, unknown> {
    const result: Record<string, unknown> = {};
    for (const [path, value] of this.state.values.entries()) {
      result[path] = value;
    }
    return result;
  }
  
  /**
   * Get all values for a category
   */
  getByCategory(category: SettingCategory): Record<string, unknown> {
    const result: Record<string, unknown> = {};
    for (const [path, metadata] of Object.entries(SETTINGS_SCHEMA)) {
      if (metadata.category === category) {
        result[path] = this.getWithDefault(path);
      }
    }
    return result;
  }
  
  /**
   * Get validation errors for a setting
   */
  getErrors(path: string): ValidationError[] {
    return this.state.validationErrors.get(path) || [];
  }
  
  /**
   * Get all validation errors
   */
  getAllErrors(): ValidationError[] {
    const errors: ValidationError[] = [];
    for (const errs of this.state.validationErrors.values()) {
      errors.push(...errs);
    }
    return errors;
  }
  
  /**
   * Check if setting has errors
   */
  hasErrors(path?: string): boolean {
    if (path) {
      return (this.state.validationErrors.get(path)?.length || 0) > 0;
    }
    return this.state.validationErrors.size > 0;
  }
  
  /**
   * Check if a setting has been modified (different from saved)
   */
  isModified(path: string): boolean {
    const current = this.state.values.get(path);
    const saved = this.state.lastSavedValues.get(path);
    return JSON.stringify(current) !== JSON.stringify(saved);
  }
  
  /**
   * Check if any settings have been modified
   */
  hasUnsavedChanges(): boolean {
    for (const path of this.state.values.keys()) {
      if (this.isModified(path)) {
        return true;
      }
    }
    return false;
  }
  
  // ========================================================================
  // Validation
  // ========================================================================
  
  /**
   * Validate a single setting value
   */
  validate(path: string, value: unknown): ValidationError[] {
    const errors: ValidationError[] = [];
    
    // Check security level
    const securityCheck = canModifySetting(path, this.state.userLevel);
    if (!securityCheck.allowed) {
      errors.push({
        path,
        message: securityCheck.reason || 'Permission denied',
        code: 'SECURITY_ERROR'
      });
      return errors;
    }
    
    // Check re-authentication requirement
    if (securityCheck.requiresReauth && !this.state.isReauthenticated) {
      errors.push({
        path,
        message: securityCheck.reason || 'Re-authentication required',
        code: 'REAUTH_REQUIRED'
      });
      return errors;
    }
    
    // Validate value against schema
    const validation = validateSettingValue(path, value);
    if (!validation.valid) {
      errors.push({
        path,
        message: validation.error || 'Validation failed',
        code: 'VALIDATION_ERROR',
        value
      });
    }
    
    return errors;
  }
  
  /**
   * Validate multiple settings at once
   */
  validateBatch(updates: Array<{ path: string; value: unknown }>): { 
    valid: boolean; 
    errors: ValidationError[];
    allowed: Array<{ path: string; value: unknown }>;
  } {
    const errors: ValidationError[] = [];
    const allowed: Array<{ path: string; value: unknown }> = [];
    
    for (const { path, value } of updates) {
      const pathErrors = this.validate(path, value);
      if (pathErrors.length > 0) {
        errors.push(...pathErrors);
      } else {
        allowed.push({ path, value });
      }
    }
    
    return {
      valid: errors.length === 0,
      errors,
      allowed
    };
  }
  
  // ========================================================================
  // Setters with Validation
  // ========================================================================
  
  /**
   * Set a single setting value (with validation)
   */
  set<T>(path: string, value: T): { success: boolean; errors: ValidationError[] } {
    // Validate
    const errors = this.validate(path, value);
    
    if (errors.length > 0) {
      this.state.validationErrors.set(path, errors);
      this.emit('validation:error', { path, errors });
      return { success: false, errors };
    }
    
    // Clear errors
    this.state.validationErrors.delete(path);
    
    // Get metadata
    const metadata = getSettingMetadata(path);
    const category = metadata?.category || 'ui';
    
    // Create change record
    const change: SettingChange = {
      key: path.split('.').pop() || path,
      value,
      category,
      path,
      timestamp: Date.now(),
      source: 'user'
    };
    
    // Update value
    this.state.values.set(path, value);
    
    // Add to pending changes
    this.state.pendingChanges.push(change);
    
    // Persist to localStorage
    this.saveToStorage();
    
    // Emit events
    this.emit('setting:changed', { path, value, change });
    
    // Debounced sync to backend
    this.debouncedSync();
    
    return { success: true, errors: [] };
  }
  
  /**
   * Set multiple settings at once
   */
  setBatch(updates: Record<string, unknown>): {
    success: boolean;
    errors: ValidationError[];
    applied: string[];
  } {
    const updatesArray = Object.entries(updates).map(([path, value]) => ({
      path,
      value
    }));
    
    const validation = this.validateBatch(updatesArray);
    
    if (validation.errors.length > 0) {
      // Store all errors
      for (const error of validation.errors) {
        const existing = this.state.validationErrors.get(error.path) || [];
        existing.push(error);
        this.state.validationErrors.set(error.path, existing);
      }
      this.emit('validation:error', { errors: validation.errors });
    }
    
    // Apply allowed changes
    const applied: string[] = [];
    for (const { path, value } of validation.allowed) {
      const metadata = getSettingMetadata(path);
      const category = metadata?.category || 'ui';
      
      const change: SettingChange = {
        key: path.split('.').pop() || path,
        value,
        category,
        path,
        timestamp: Date.now(),
        source: 'user'
      };
      
      this.state.values.set(path, value);
      this.state.pendingChanges.push(change);
      applied.push(path);
      
      this.emit('setting:changed', { path, value, change });
    }
    
    if (applied.length > 0) {
      this.saveToStorage();
      this.debouncedSync();
    }
    
    return {
      success: validation.errors.length === 0,
      errors: validation.errors,
      applied
    };
  }
  
  /**
   * Reset a setting to its default value
   */
  resetToDefault(path: string): boolean {
    const defaultValue = getSettingDefault(path);
    if (defaultValue !== undefined) {
      const result = this.set(path, defaultValue);
      if (result.success) {
        this.emit('setting:reset', { path, defaultValue });
      }
      return result.success;
    }
    return false;
  }
  
  /**
   * Reset all settings in a category to defaults
   */
  resetCategoryToDefaults(category: SettingCategory): string[] {
    const reset: string[] = [];
    
    for (const [path, metadata] of Object.entries(SETTINGS_SCHEMA)) {
      if (metadata.category === category) {
        if (this.resetToDefault(path)) {
          reset.push(path);
        }
      }
    }
    
    return reset;
  }
  
  // ========================================================================
  // Sync with Backend
  // ========================================================================
  
  /**
   * Load settings from backend
   */
  async loadFromBackend(): Promise<boolean> {
    this.state.isLoading = true;
    this.emit('settings:loading', { loading: true });
    
    try {
      const response = await fetch('/settings', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': this.getApiKey()
        }
      });
      
      if (!response.ok) {
        throw new Error(`Failed to load settings: ${response.status}`);
      }
      
      const data = await response.json();
      
      // Merge with local settings (local wins for unsaved changes)
      for (const [category, settings] of Object.entries(data)) {
        if (typeof settings === 'object' && settings !== null) {
          for (const [key, value] of Object.entries(settings as Record<string, unknown>)) {
            const path = `${category}.${key}`;
            // Only update if not locally modified
            if (!this.isModified(path)) {
              this.state.values.set(path, value);
            }
          }
        }
      }
      
      this.state.lastSynced = Date.now();
      this.state.lastSavedValues = new Map(this.state.values);
      this.saveToStorage();
      
      this.emit('settings:loaded', { from: 'backend' });
      return true;
      
    } catch (error) {
      console.error('Failed to load settings from backend:', error);
      this.emit('settings:error', { error, operation: 'load' });
      return false;
    } finally {
      this.state.isLoading = false;
      this.emit('settings:loading', { loading: false });
    }
  }
  
  /**
   * Sync pending changes to backend
   */
  async syncToBackend(): Promise<boolean> {
    if (this.state.pendingChanges.length === 0) {
      return true;
    }
    
    this.state.isSyncing = true;
    this.emit('settings:syncing', { syncing: true });
    
    try {
      // Group changes by category
      const changesByCategory = new Map<SettingCategory, Array<{ key: string; value: unknown }>>();
      
      for (const change of this.state.pendingChanges) {
        if (!changesByCategory.has(change.category)) {
          changesByCategory.set(change.category, []);
        }
        changesByCategory.get(change.category)!.push({
          key: change.key,
          value: change.value
        });
      }
      
      // Send batch updates
      const changes: Array<{ key: string; value: unknown; category: SettingCategory }> = [];
      for (const [category, categoryChanges] of changesByCategory) {
        for (const change of categoryChanges) {
          changes.push({
            key: change.key,
            value: change.value,
            category
          });
        }
      }
      
      const response = await fetch('/settings', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': this.getApiKey()
        },
        body: JSON.stringify({ changes })
      });
      
      if (!response.ok) {
        const error = await response.json();
        
        // Handle validation errors from backend
        if (error.errors) {
          for (const err of error.errors) {
            const existing = this.state.validationErrors.get(err.path) || [];
            existing.push({
              path: err.path,
              message: err.message,
              code: err.code,
              value: err.value
            });
            this.state.validationErrors.set(err.path, existing);
          }
          this.emit('validation:error', { errors: error.errors, from: 'backend' });
        }
        
        throw new Error(`Failed to sync settings: ${error.message || response.statusText}`);
      }
      
      // Clear pending changes
      this.state.pendingChanges = [];
      this.state.lastSavedValues = new Map(this.state.values);
      this.state.lastSynced = Date.now();
      
      // Clear localStorage pending
      localStorage.removeItem(this.PENDING_KEY);
      
      this.emit('settings:synced', { changes: changes.length });
      return true;
      
    } catch (error) {
      console.error('Failed to sync settings:', error);
      this.emit('settings:error', { error, operation: 'sync' });
      return false;
    } finally {
      this.state.isSyncing = false;
      this.emit('settings:syncing', { syncing: false });
    }
  }
  
  /**
   * Debounced sync to backend
   */
  private debouncedSync(): void {
    if (this.syncDebounceTimer) {
      clearTimeout(this.syncDebounceTimer);
    }
    
    this.syncDebounceTimer = setTimeout(() => {
      this.syncToBackend();
    }, this.SYNC_DEBOUNCE_MS);
  }
  
  // ========================================================================
  // LocalStorage Persistence
  // ========================================================================
  
  private loadFromStorage(): void {
    try {
      // Load saved values
      const saved = localStorage.getItem(this.STORAGE_KEY);
      if (saved) {
        const data = JSON.parse(saved);
        for (const [path, value] of Object.entries(data)) {
          this.state.values.set(path, value);
        }
        this.state.lastSavedValues = new Map(this.state.values);
      }
      
      // Load pending changes
      const pending = localStorage.getItem(this.PENDING_KEY);
      if (pending) {
        this.state.pendingChanges = JSON.parse(pending);
      }
      
    } catch (error) {
      console.error('Failed to load settings from storage:', error);
    }
  }
  
  private saveToStorage(): void {
    try {
      const data: Record<string, unknown> = {};
      for (const [path, value] of this.state.values.entries()) {
        data[path] = value;
      }
      localStorage.setItem(this.STORAGE_KEY, JSON.stringify(data));
      
      // Save pending changes
      if (this.state.pendingChanges.length > 0) {
        localStorage.setItem(this.PENDING_KEY, JSON.stringify(this.state.pendingChanges));
      }
    } catch (error) {
      console.error('Failed to save settings to storage:', error);
    }
  }
  
  // ========================================================================
  // WebSocket Sync
  // ========================================================================
  
  private setupWebSocketListeners(): void {
    const ws = getWebSocketManager();
    
    ws.subscribe('websocket:settings_sync', (data: { path: string; value: unknown }) => {
      // Don't override local changes
      if (!this.isModified(data.path)) {
        const metadata = getSettingMetadata(data.path);
        const change: SettingChange = {
          key: data.path.split('.').pop() || data.path,
          value: data.value,
          category: metadata?.category || 'ui',
          path: data.path,
          timestamp: Date.now(),
          source: 'sync'
        };
        
        this.state.values.set(data.path, data.value);
        this.saveToStorage();
        
        this.emit('setting:synced', { path: data.path, value: data.value, change });
      }
    });
  }
  
  // ========================================================================
  // User Level Management
  // ========================================================================
  
  /**
   * Set user security level
   */
  setUserLevel(level: SecurityLevel): void {
    this.state.userLevel = level;
    this.state.isReauthenticated = false;
    this.emit('user:level_changed', { level });
  }
  
  /**
   * Set re-authenticated status
   */
  setReauthenticated(reauthenticated: boolean): void {
    this.state.isReauthenticated = reauthenticated;
    this.emit('user:reauthenticated', { reauthenticated });
  }
  
  /**
   * Check if re-authentication is needed for a setting
   */
  needsReauth(path: string): boolean {
    const check = canModifySetting(path, this.state.userLevel);
    return check.requiresReauth && !this.state.isReauthenticated;
  }
  
  // ========================================================================
  // Utility
  // ========================================================================
  
  private getApiKey(): string {
    return this.get<string>('api.api_key') || 
           localStorage.getItem('alp.api_key') || 
           '';
  }
  
  private emit(event: string, data: unknown): void {
    eventBus.emit(event as any, data);
  }
  
  /**
   * Subscribe to setting changes
   */
  onChange(callback: (path: string, value: unknown) => void): () => void {
    const subscription = eventBus.on('setting:changed', (data: any) => {
      if (data?.path && data?.value !== undefined) {
        callback(data.path, data.value);
      }
    });
    
    return () => subscription.unsubscribe();
  }
  
  /**
   * Subscribe to validation errors
   */
  onValidationError(callback: (errors: ValidationError[]) => void): () => void {
    const subscription = eventBus.on('validation:error', (data: any) => {
      if (data?.errors) {
        callback(data.errors);
      }
    });
    
    return () => subscription.unsubscribe();
  }
  
  /**
   * Get store state (for debugging)
   */
  getState(): Readonly<SettingsStoreState> {
    return Object.freeze({ ...this.state });
  }
}

// ============================================================================
// Singleton Instance
// ============================================================================

let settingsStore: SettingsStore | null = null;

export function getSettingsStore(): SettingsStore {
  if (!settingsStore) {
    settingsStore = new SettingsStore();
  }
  return settingsStore;
}

// Reset for testing
export function resetSettingsStore(): void {
  settingsStore = null;
}

// Export types
export type { SettingsStoreState, SettingChange, ValidationError };

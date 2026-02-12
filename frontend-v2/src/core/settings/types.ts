/**
 * ALP Settings Types
 * Core type definitions for settings management
 */

export type SettingCategory = 
  | 'model' 
  | 'rag' 
  | 'text_processing' 
  | 'features' 
  | 'ui' 
  | 'security';

export interface SettingChange {
  key: string;
  value: unknown;
  category: SettingCategory;
  path: string;
  timestamp: number;
  source: 'user' | 'sync' | 'system';
}

export interface ValidationError {
  path: string;
  message: string;
  code: string;
  value?: unknown;
}

export interface ValidationResult {
  valid: boolean;
  errors: ValidationError[];
}

export type SecurityLevel = 'user' | 'power_user' | 'admin';

export interface SettingsState {
  values: Record<string, unknown>;
  validationErrors: ValidationError[];
  isLoading: boolean;
  lastSynced: number | null;
  pendingChanges: SettingChange[];
  userLevel: SecurityLevel;
}

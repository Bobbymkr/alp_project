/**
 * ALP Settings Module
 * Centralized settings management with validation
 * 
 * Usage:
 *   import { getSettingsStore, SETTINGS_SCHEMA, validateSetting } from './settings';
 *   
 *   // Get store
 *   const store = getSettingsStore();
 *   
 *   // Set a value
 *   const result = store.set('ui.theme', 'dark');
 *   if (!result.success) {
 *     console.error(result.errors);
 *   }
 *   
 *   // Get a value
 *   const theme = store.getWithDefault('ui.theme');
 *   
 *   // Subscribe to changes
 *   const unsubscribe = store.onChange((path, value) => {
 *     console.log(`${path} changed to ${value}`);
 *   });
 */

// Export schema
export {
  SETTINGS_SCHEMA,
  getSettingMetadata,
  getSettingDefault,
  validateSettingValue,
  canModifySetting,
  getSettingsByCategory,
  getUIGroups,
  exportSchemaToJSON,
  type SettingMetadata,
  type SettingType,
  type SecurityLevel
} from './schema';

// Export types
export type {
  SettingCategory,
  SettingChange,
  ValidationError,
  ValidationResult
} from './types';

// Export store
export {
  getSettingsStore,
  resetSettingsStore,
  type SettingsStoreState
} from './store';

// Export validation middleware
export {
  validateSetting,
  validateSettingsBatch,
  createValidationMiddleware,
  type ValidationMiddleware
} from './validation';

// Export UI components
export {
  SettingsForm,
  SettingField,
  ValidationErrorDisplay,
  SecurityLevelBadge,
  type SettingsFormProps,
  type SettingFieldProps
} from './components';

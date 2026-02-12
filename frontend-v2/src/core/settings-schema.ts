/**
 * ALP Settings Validation Schema
 * Comprehensive type-safe validation for all settings
 * 
 * Features:
 * - Type validation (string, number, boolean, enum, array)
 * - Range validation (min, max)
 * - Pattern matching (regex)
 * - Enum validation
 * - Custom validation functions
 * - Security level enforcement
 * - Version tracking for conflict resolution
 */

import { z } from 'zod';

// ============================================================================
// Security Levels
// ============================================================================

export type SecurityLevel = 'user' | 'power_user' | 'admin';

export interface SecurityRequirement {
  level: SecurityLevel;
  requiresReauth: boolean;
  reason?: string;
}

// Map settings to security levels
export const SETTING_SECURITY_LEVELS: Record<string, SecurityRequirement> = {
  // Level 1: User - Safe UI preferences
  'ui.theme': { level: 'user', requiresReauth: false },
  'ui.font_size': { level: 'user', requiresReauth: false },
  'ui.sidebar_collapsed': { level: 'user', requiresReauth: false },
  
  // Level 2: Power User - Model and behavior settings
  'model.temperature': { level: 'power_user', requiresReauth: false },
  'model.max_tokens': { level: 'power_user', requiresReauth: false },
  'rag.top_k': { level: 'power_user', requiresReauth: false },
  'rag.similarity_threshold': { level: 'power_user', requiresReauth: false },
  
  // Level 3: Admin - Security and system settings
  'api.api_key': { level: 'admin', requiresReauth: true, reason: 'Changing API key requires re-authentication' },
  'security.max_login_attempts': { level: 'admin', requiresReauth: true, reason: 'Security-critical setting' },
  'security.backup_encryption_enabled': { level: 'admin', requiresReauth: false },
};

// ============================================================================
// Base Validation Types
// ============================================================================

export interface ValidationRule<T = unknown> {
  type: 'string' | 'number' | 'boolean' | 'enum' | 'array' | 'object';
  required?: boolean;
  default?: T;
  description?: string;
  
  // Range validation (for numbers)
  min?: number;
  max?: number;
  
  // String validation
  minLength?: number;
  maxLength?: number;
  pattern?: RegExp;
  
  // Enum validation
  enum?: T[];
  
  // Array validation
  minItems?: number;
  maxItems?: number;
  itemType?: ValidationRule;
  
  // Custom validation
  validate?: (value: T) => boolean | string;
  
  // Transform function
  transform?: (value: T) => T;
}

// ============================================================================
// Settings Schema Definition
// ============================================================================

export const ModelSettingsSchema = z.object({
  model_name: z.string()
    .min(1, 'Model name cannot be empty')
    .max(100, 'Model name too long')
    .default('llama3'),
    
  temperature: z.number()
    .min(0, 'Temperature must be >= 0')
    .max(1, 'Temperature must be <= 1')
    .default(0.1),
    
  max_tokens: z.number()
    .int('Must be an integer')
    .min(1, 'Must be at least 1')
    .max(4096, 'Cannot exceed 4096')
    .default(512),
    
  embedding_model: z.string()
    .min(1, 'Embedding model cannot be empty')
    .default('all-MiniLM-L6-v2'),
    
  embedding_device: z.enum(['cuda', 'cpu', 'auto'])
    .default('cpu'),
});

export const RAGSettingsSchema = z.object({
  top_k: z.number()
    .int()
    .min(1, 'Must retrieve at least 1 document')
    .max(20, 'Cannot retrieve more than 20 documents')
    .default(5),
    
  similarity_threshold: z.number()
    .min(0, 'Threshold must be >= 0')
    .max(1, 'Threshold must be <= 1')
    .default(0.7),
    
  citations_enabled: z.boolean()
    .default(true),
    
  anti_hallucination: z.boolean()
    .default(true),
    
  hierarchical_retrieval: z.boolean()
    .default(false),
});

export const TextProcessingSettingsSchema = z.object({
  chunk_size: z.number()
    .int()
    .min(100, 'Chunk size must be at least 100')
    .max(2000, 'Chunk size cannot exceed 2000')
    .default(512),
    
  chunk_overlap: z.number()
    .int()
    .min(0, 'Overlap cannot be negative')
    .max(500, 'Overlap cannot exceed 500')
    .refine(
      (val) => val < 512,
      { message: 'Overlap must be less than chunk size' }
    )
    .default(50),
    
  separators: z.array(z.string())
    .min(1, 'Must have at least one separator')
    .default(['\n\n', '\n', ' ', '']),
});

export const FeatureSettingsSchema = z.object({
  vision_enabled: z.boolean()
    .default(false),
    
  audio_enabled: z.boolean()
    .default(false),
    
  auto_pilot: z.boolean()
    .default(true),
    
  hierarchical_retrieval: z.boolean()
    .default(false),
    
  real_time_sync: z.boolean()
    .default(true),
});

export const UISettingsSchema = z.object({
  theme: z.enum(['auto', 'morning', 'afternoon', 'evening', 'night'])
    .default('auto'),
    
  font_size: z.enum(['small', 'medium', 'large'])
    .default('medium'),
    
  sidebar_collapsed: z.boolean()
    .default(false),
    
  menu_animation_speed: z.enum(['fast', 'medium', 'slow'])
    .default('fast'),
    
  show_tutorial: z.boolean()
    .default(true),
});

export const SecuritySettingsSchema = z.object({
  max_login_attempts: z.number()
    .int()
    .min(1, 'Must allow at least 1 attempt')
    .max(10, 'Cannot exceed 10 attempts')
    .default(3),
    
  lockout_duration_seconds: z.number()
    .int()
    .min(60, 'Minimum 60 seconds')
    .max(3600, 'Maximum 1 hour')
    .default(300),
    
  backup_encryption_enabled: z.boolean()
    .default(true),
    
  require_password_on_resume: z.boolean()
    .default(false),
});

// ============================================================================
// Complete Settings Schema
// ============================================================================

export const SettingsSchema = z.object({
  model: ModelSettingsSchema,
  rag: RAGSettingsSchema,
  text_processing: TextProcessingSettingsSchema,
  features: FeatureSettingsSchema,
  ui: UISettingsSchema,
  security: SecuritySettingsSchema,
});

export type Settings = z.infer<typeof SettingsSchema>;

// ============================================================================
// Validation Functions
// ============================================================================

export interface ValidationResult {
  success: boolean;
  errors: ValidationError[];
  warnings: ValidationWarning[];
  value?: unknown;
}

export interface ValidationError {
  path: string;
  message: string;
  code: string;
  value?: unknown;
}

export interface ValidationWarning {
  path: string;
  message: string;
  code: string;
}

/**
 * Validate a single setting value
 */
export function validateSetting(
  key: string,
  value: unknown,
  category: string
): ValidationResult {
  const errors: ValidationError[] = [];
  const warnings: ValidationWarning[] = [];
  
  try {
    // Get the appropriate schema
    const schema = getSchemaForCategory(category);
    if (!schema) {
      return {
        success: true,
        errors: [],
        warnings: [{
          path: `${category}.${key}`,
          message: `Unknown category: ${category}`,
          code: 'UNKNOWN_CATEGORY'
        }],
        value
      };
    }
    
    // Parse and validate
    const result = schema.parse({ [key]: value });
    
    return {
      success: true,
      errors: [],
      warnings,
      value: result[key]
    };
    
  } catch (error) {
    if (error instanceof z.ZodError) {
      error.errors.forEach((err) => {
        errors.push({
          path: `${category}.${key}`,
          message: err.message,
          code: err.code,
          value
        });
      });
    } else {
      errors.push({
        path: `${category}.${key}`,
        message: String(error),
        code: 'UNKNOWN_ERROR',
        value
      });
    }
    
    return {
      success: false,
      errors,
      warnings
    };
  }
}

/**
 * Validate complete settings object
 */
export function validateSettings(settings: unknown): ValidationResult {
  try {
    const parsed = SettingsSchema.parse(settings);
    
    // Additional cross-field validation
    const warnings = crossFieldValidation(parsed);
    
    return {
      success: true,
      errors: [],
      warnings,
      value: parsed
    };
    
  } catch (error) {
    const errors: ValidationError[] = [];
    
    if (error instanceof z.ZodError) {
      error.errors.forEach((err) => {
        errors.push({
          path: err.path.join('.'),
          message: err.message,
          code: err.code,
          value: err.message
        });
      });
    } else {
      errors.push({
        path: '',
        message: String(error),
        code: 'UNKNOWN_ERROR'
      });
    }
    
    return {
      success: false,
      errors,
      warnings: []
    };
  }
}

/**
 * Cross-field validation
 */
function crossFieldValidation(settings: Settings): ValidationWarning[] {
  const warnings: ValidationWarning[] = [];
  
  // Check chunk overlap vs chunk size
  if (settings.text_processing.chunk_overlap >= settings.text_processing.chunk_size) {
    warnings.push({
      path: 'text_processing.chunk_overlap',
      message: 'Chunk overlap should be less than chunk size',
      code: 'CHUNK_OVERLAP_WARNING'
    });
  }
  
  // Check temperature vs precision
  if (settings.model.temperature > 0.8) {
    warnings.push({
      path: 'model.temperature',
      message: 'High temperature may reduce response accuracy',
      code: 'HIGH_TEMPERATURE_WARNING'
    });
  }
  
  // Check top_k vs similarity threshold
  if (settings.rag.top_k > 10 && settings.rag.similarity_threshold < 0.5) {
    warnings.push({
      path: 'rag',
      message: 'Low similarity threshold with high top_k may return irrelevant results',
      code: 'RAG_CONFIG_WARNING'
    });
  }
  
  return warnings;
}

/**
 * Get schema for a specific category
 */
function getSchemaForCategory(category: string): z.ZodTypeAny | null {
  const schemas: Record<string, z.ZodTypeAny> = {
    'model': ModelSettingsSchema,
    'rag': RAGSettingsSchema,
    'text_processing': TextProcessingSettingsSchema,
    'features': FeatureSettingsSchema,
    'ui': UISettingsSchema,
    'security': SecuritySettingsSchema
  };
  
  return schemas[category] || null;
}

// ============================================================================
// Security Validation
// ============================================================================

export interface SecurityValidationResult {
  allowed: boolean;
  requiresReauth: boolean;
  reason?: string;
  currentLevel: SecurityLevel;
  requiredLevel: SecurityLevel;
}

/**
 * Check if user can modify a setting based on security level
 */
export function validateSecurityLevel(
  settingPath: string,
  userLevel: SecurityLevel,
  isReauthenticated: boolean = false
): SecurityValidationResult {
  const requirement = SETTING_SECURITY_LEVELS[settingPath];
  
  if (!requirement) {
    // Unknown setting - allow with warning
    return {
      allowed: true,
      requiresReauth: false,
      reason: 'Unknown setting - no security restrictions',
      currentLevel: userLevel,
      requiredLevel: 'user'
    };
  }
  
  const levelOrder: SecurityLevel[] = ['user', 'power_user', 'admin'];
  const userLevelIndex = levelOrder.indexOf(userLevel);
  const requiredLevelIndex = levelOrder.indexOf(requirement.level);
  
  if (userLevelIndex < requiredLevelIndex) {
    return {
      allowed: false,
      requiresReauth: false,
      reason: `Setting requires ${requirement.level} privileges. Current level: ${userLevel}`,
      currentLevel: userLevel,
      requiredLevel: requirement.level
    };
  }
  
  if (requirement.requiresReauth && !isReauthenticated) {
    return {
      allowed: false,
      requiresReauth: true,
      reason: requirement.reason || 'Re-authentication required for this setting',
      currentLevel: userLevel,
      requiredLevel: requirement.level
    };
  }
  
  return {
    allowed: true,
    requiresReauth: false,
    currentLevel: userLevel,
    requiredLevel: requirement.level
  };
}

// ============================================================================
// Default Settings
// ============================================================================

export const DEFAULT_SETTINGS: Settings = {
  model: {
    model_name: 'llama3',
    temperature: 0.1,
    max_tokens: 512,
    embedding_model: 'all-MiniLM-L6-v2',
    embedding_device: 'cpu'
  },
  rag: {
    top_k: 5,
    similarity_threshold: 0.7,
    citations_enabled: true,
    anti_hallucination: true,
    hierarchical_retrieval: false
  },
  text_processing: {
    chunk_size: 512,
    chunk_overlap: 50,
    separators: ['\n\n', '\n', ' ', '']
  },
  features: {
    vision_enabled: false,
    audio_enabled: false,
    auto_pilot: true,
    hierarchical_retrieval: false,
    real_time_sync: true
  },
  ui: {
    theme: 'auto',
    font_size: 'medium',
    sidebar_collapsed: false,
    menu_animation_speed: 'fast',
    show_tutorial: true
  },
  security: {
    max_login_attempts: 3,
    lockout_duration_seconds: 300,
    backup_encryption_enabled: true,
    require_password_on_resume: false
  }
};

// ============================================================================
// Settings Migration
// ============================================================================

export interface SettingsMigration {
  fromVersion: number;
  toVersion: number;
  migrations: Array<(settings: Settings) => Settings>;
}

export const CURRENT_SETTINGS_VERSION = 2;

export function migrateSettings(
  settings: Settings,
  fromVersion: number
): { settings: Settings; migrated: boolean; changes: string[] } {
  const migratedSettings = { ...settings };
  const changes: string[] = [];
  
  // Version 1 -> 2: Added hierarchical_retrieval
  if (fromVersion < 2) {
    const ragSettings = migratedSettings.rag as any;
    if (!ragSettings.hierarchical_retrieval) {
      ragSettings.hierarchical_retrieval = false;
      changes.push('Added rag.hierarchical_retrieval (default: false)');
    }
  }
  
  return {
    settings: migratedSettings,
    migrated: changes.length > 0,
    changes
  };
}

// ============================================================================
// Export utilities
// ============================================================================

export {
  z
};

export default {
  validateSetting,
  validateSettings,
  validateSecurityLevel,
  migrateSettings,
  DEFAULT_SETTINGS,
  CURRENT_SETTINGS_VERSION,
  SETTING_SECURITY_LEVELS
};

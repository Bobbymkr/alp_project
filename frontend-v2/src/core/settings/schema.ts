/**
 * ALP Settings Schema Definitions
 * Comprehensive schema for all application settings
 * Mirrors backend validation rules for consistency
 * 
 * Features:
 * - Type-safe setting definitions
 * - Validation rules (min, max, enum, etc.)
 * - Security levels for access control
 * - Default values
 * - Descriptions for UI
 */

import type { SettingCategory } from './types';

// ============================================================================
// Type Definitions
// ============================================================================

export type SettingType = 'string' | 'int' | 'float' | 'bool' | 'array' | 'enum' | 'object';

export type SecurityLevel = 'user' | 'power_user' | 'admin';

export interface SettingMetadata {
  type: SettingType;
  category: SettingCategory;
  defaultValue: unknown;
  description: string;
  label: string;
  icon?: string;
  // Validation rules
  min?: number;
  max?: number;
  minLength?: number;
  maxLength?: number;
  enumValues?: string[];
  itemType?: SettingType;
  minItems?: number;
  maxItems?: number;
  // Security
  securityLevel: SecurityLevel;
  requiresReauth?: boolean;
  reauthReason?: string;
  // UI hints
  uiComponent?: 'slider' | 'dropdown' | 'toggle' | 'text' | 'textarea' | 'number' | 'array';
  uiGroup?: string;
  helpText?: string;
  placeholder?: string;
}

export interface SettingsSchema {
  [key: string]: SettingMetadata;
}

// ============================================================================
// Settings Schema Definition
// ============================================================================

export const SETTINGS_SCHEMA: SettingsSchema = {
  // ==========================================================================
  // Model Settings
  // ==========================================================================
  'model.model_name': {
    type: 'string',
    category: 'model',
    defaultValue: 'gpt-4o-mini',
    description: 'The AI model used for generating responses',
    label: 'Model',
    icon: '🤖',
    minLength: 1,
    maxLength: 100,
    securityLevel: 'power_user',
    uiComponent: 'dropdown',
    uiGroup: 'model.basics',
    helpText: 'Select the AI model that best suits your needs',
    enumValues: ['gpt-4o-mini', 'gpt-4o', 'claude-3-haiku', 'claude-3-sonnet']
  },
  
  'model.temperature': {
    type: 'float',
    category: 'model',
    defaultValue: 0.3,
    description: 'Controls randomness in responses (0 = deterministic, 1 = creative)',
    label: 'Temperature',
    icon: '🌡️',
    min: 0.0,
    max: 1.0,
    securityLevel: 'power_user',
    uiComponent: 'slider',
    uiGroup: 'model.basics',
    helpText: 'Lower values make responses more focused and deterministic. Higher values make them more creative.'
  },
  
  'model.max_tokens': {
    type: 'int',
    category: 'model',
    defaultValue: 2048,
    description: 'Maximum number of tokens in the response',
    label: 'Max Tokens',
    icon: '📝',
    min: 1,
    max: 4096,
    securityLevel: 'power_user',
    uiComponent: 'slider',
    uiGroup: 'model.basics',
    helpText: 'Maximum length of the AI response'
  },
  
  'model.embedding_model': {
    type: 'string',
    category: 'model',
    defaultValue: 'text-embedding-3-small',
    description: 'Model used for document embeddings',
    label: 'Embedding Model',
    icon: '🔢',
    minLength: 1,
    securityLevel: 'power_user',
    uiComponent: 'dropdown',
    uiGroup: 'model.advanced',
    helpText: 'Model used to convert documents into searchable vectors'
  },
  
  'model.embedding_device': {
    type: 'enum',
    category: 'model',
    defaultValue: 'auto',
    description: 'Device for running embeddings (auto, cuda, cpu)',
    label: 'Embedding Device',
    icon: '💻',
    enumValues: ['auto', 'cuda', 'cpu'],
    securityLevel: 'power_user',
    uiComponent: 'dropdown',
    uiGroup: 'model.advanced',
    helpText: 'Choose GPU (cuda) for faster processing, CPU for compatibility, or Auto for automatic selection'
  },
  
  // ==========================================================================
  // RAG Settings
  // ==========================================================================
  'rag.top_k': {
    type: 'int',
    category: 'rag',
    defaultValue: 5,
    description: 'Number of relevant document chunks to retrieve',
    label: 'Top K Results',
    icon: '📚',
    min: 1,
    max: 20,
    securityLevel: 'power_user',
    uiComponent: 'slider',
    uiGroup: 'rag.retrieval',
    helpText: 'How many document chunks to consider when answering questions'
  },
  
  'rag.similarity_threshold': {
    type: 'float',
    category: 'rag',
    defaultValue: 0.7,
    description: 'Minimum similarity score for document chunks',
    label: 'Similarity Threshold',
    icon: '🎯',
    min: 0.0,
    max: 1.0,
    securityLevel: 'power_user',
    uiComponent: 'slider',
    uiGroup: 'rag.retrieval',
    helpText: 'Only use documents with similarity score above this threshold'
  },
  
  'rag.citations_enabled': {
    type: 'bool',
    category: 'rag',
    defaultValue: true,
    description: 'Show citations for document references',
    label: 'Enable Citations',
    icon: '📖',
    securityLevel: 'user',
    uiComponent: 'toggle',
    uiGroup: 'rag.display',
    helpText: 'Show which documents were used to generate each response'
  },
  
  'rag.anti_hallucination': {
    type: 'bool',
    category: 'rag',
    defaultValue: true,
    description: 'Reduce hallucinations by grounding responses in documents',
    label: 'Anti-Hallucination',
    icon: '🛡️',
    securityLevel: 'user',
    uiComponent: 'toggle',
    uiGroup: 'rag.quality',
    helpText: 'Helps prevent the AI from making up information not in your documents'
  },
  
  'rag.hierarchical_retrieval': {
    type: 'bool',
    category: 'rag',
    defaultValue: false,
    description: 'Use hierarchical document structure for better retrieval',
    label: 'Hierarchical Retrieval',
    icon: '🌳',
    securityLevel: 'power_user',
    uiComponent: 'toggle',
    uiGroup: 'rag.advanced',
    helpText: 'Uses document sections and subsections for more precise retrieval'
  },
  
  // ==========================================================================
  // Text Processing Settings
  // ==========================================================================
  'text_processing.chunk_size': {
    type: 'int',
    category: 'text_processing',
    defaultValue: 1000,
    description: 'Size of text chunks for embedding',
    label: 'Chunk Size',
    icon: '✂️',
    min: 100,
    max: 2000,
    securityLevel: 'power_user',
    uiComponent: 'slider',
    uiGroup: 'text_processing.basics',
    helpText: 'Larger chunks preserve more context but may be less precise'
  },
  
  'text_processing.chunk_overlap': {
    type: 'int',
    category: 'text_processing',
    defaultValue: 200,
    description: 'Overlap between consecutive chunks',
    label: 'Chunk Overlap',
    icon: '↔️',
    min: 0,
    max: 500,
    securityLevel: 'power_user',
    uiComponent: 'slider',
    uiGroup: 'text_processing.basics',
    helpText: 'Overlap helps maintain context across chunk boundaries'
  },
  
  'text_processing.separators': {
    type: 'array',
    category: 'text_processing',
    defaultValue: ['\\n\\n', '\\n', '. ', ' ', ''],
    description: 'Separators used for splitting text into chunks',
    label: 'Separators',
    icon: '📏',
    itemType: 'string',
    minItems: 1,
    securityLevel: 'admin',
    uiComponent: 'array',
    uiGroup: 'text_processing.advanced',
    helpText: 'Characters or strings used to split text. Tried in order until chunks fit.'
  },
  
  // ==========================================================================
  // Feature Settings
  // ==========================================================================
  'features.vision_enabled': {
    type: 'bool',
    category: 'features',
    defaultValue: false,
    description: 'Enable image analysis capabilities',
    label: 'Vision',
    icon: '👁️',
    securityLevel: 'user',
    uiComponent: 'toggle',
    uiGroup: 'features.capabilities',
    helpText: 'Allow the AI to analyze and describe images'
  },
  
  'features.audio_enabled': {
    type: 'bool',
    category: 'features',
    defaultValue: false,
    description: 'Enable voice input and output',
    label: 'Audio',
    icon: '🔊',
    securityLevel: 'user',
    uiComponent: 'toggle',
    uiGroup: 'features.capabilities',
    helpText: 'Enable voice commands and text-to-speech'
  },
  
  'features.auto_pilot': {
    type: 'bool',
    category: 'features',
    defaultValue: false,
    description: 'Automatically process documents without confirmation',
    label: 'Auto-Pilot',
    icon: '✈️',
    securityLevel: 'power_user',
    uiComponent: 'toggle',
    uiGroup: 'features.automation',
    helpText: 'Automatically process uploaded documents without asking'
  },
  
  'features.real_time_sync': {
    type: 'bool',
    category: 'features',
    defaultValue: true,
    description: 'Sync settings across devices in real-time',
    label: 'Real-Time Sync',
    icon: '🔄',
    securityLevel: 'user',
    uiComponent: 'toggle',
    uiGroup: 'features.sync',
    helpText: 'Keep settings synchronized across all your devices'
  },
  
  // ==========================================================================
  // UI Settings
  // ==========================================================================
  'ui.theme': {
    type: 'enum',
    category: 'ui',
    defaultValue: 'auto',
    description: 'Application color theme',
    label: 'Theme',
    icon: '🎨',
    enumValues: ['auto', 'morning', 'afternoon', 'evening', 'night'],
    securityLevel: 'user',
    uiComponent: 'dropdown',
    uiGroup: 'ui.appearance',
    helpText: 'Choose your preferred color scheme'
  },
  
  'ui.font_size': {
    type: 'enum',
    category: 'ui',
    defaultValue: 'medium',
    description: 'Text size throughout the application',
    label: 'Font Size',
    icon: '🔤',
    enumValues: ['small', 'medium', 'large'],
    securityLevel: 'user',
    uiComponent: 'dropdown',
    uiGroup: 'ui.appearance',
    helpText: 'Adjust text size for better readability'
  },
  
  'ui.sidebar_collapsed': {
    type: 'bool',
    category: 'ui',
    defaultValue: false,
    description: 'Whether the sidebar is collapsed',
    label: 'Collapse Sidebar',
    icon: '◀️',
    securityLevel: 'user',
    uiComponent: 'toggle',
    uiGroup: 'ui.layout',
    helpText: 'Show or hide the sidebar for more space'
  },
  
  'ui.menu_animation_speed': {
    type: 'enum',
    category: 'ui',
    defaultValue: 'medium',
    description: 'Speed of menu animations',
    label: 'Animation Speed',
    icon: '⚡',
    enumValues: ['fast', 'medium', 'slow'],
    securityLevel: 'user',
    uiComponent: 'dropdown',
    uiGroup: 'ui.behavior',
    helpText: 'How fast menus and transitions animate'
  },
  
  'ui.show_tutorial': {
    type: 'bool',
    category: 'ui',
    defaultValue: true,
    description: 'Show tutorial on first visit',
    label: 'Show Tutorial',
    icon: '🎓',
    securityLevel: 'user',
    uiComponent: 'toggle',
    uiGroup: 'ui.behavior',
    helpText: 'Show the getting started tutorial for new users'
  },
  
  // ==========================================================================
  // Security Settings
  // ==========================================================================
  'security.max_login_attempts': {
    type: 'int',
    category: 'security',
    defaultValue: 5,
    description: 'Maximum failed login attempts before lockout',
    label: 'Max Login Attempts',
    icon: '🔐',
    min: 1,
    max: 10,
    securityLevel: 'admin',
    requiresReauth: true,
    reauthReason: 'Changing security settings requires re-authentication',
    uiComponent: 'slider',
    uiGroup: 'security.access',
    helpText: 'Number of failed login attempts before account is temporarily locked'
  },
  
  'security.lockout_duration_seconds': {
    type: 'int',
    category: 'security',
    defaultValue: 300,
    description: 'Duration of account lockout in seconds',
    label: 'Lockout Duration',
    icon: '⏱️',
    min: 60,
    max: 3600,
    securityLevel: 'admin',
    requiresReauth: true,
    reauthReason: 'Changing security settings requires re-authentication',
    uiComponent: 'slider',
    uiGroup: 'security.access',
    helpText: 'How long to lock the account after too many failed attempts (in seconds)'
  },
  
  'security.backup_encryption_enabled': {
    type: 'bool',
    category: 'security',
    defaultValue: true,
    description: 'Encrypt backup files',
    label: 'Encrypt Backups',
    icon: '🔒',
    securityLevel: 'admin',
    requiresReauth: true,
    reauthReason: 'Changing encryption settings requires re-authentication',
    uiComponent: 'toggle',
    uiGroup: 'security.data',
    helpText: 'Encrypt your backup files for added security'
  },
  
  'security.require_password_on_resume': {
    type: 'bool',
    category: 'security',
    defaultValue: false,
    description: 'Require password when resuming from background',
    label: 'Password on Resume',
    icon: '🔑',
    securityLevel: 'admin',
    uiComponent: 'toggle',
    uiGroup: 'security.access',
    helpText: 'Require password when returning to the app after switching away'
  },
  
  // ==========================================================================
  // API Settings (Admin Only)
  // ==========================================================================
  'api.api_key': {
    type: 'string',
    category: 'security',
    defaultValue: '',
    description: 'API key for authentication',
    label: 'API Key',
    icon: '🔑',
    minLength: 32,
    maxLength: 128,
    securityLevel: 'admin',
    requiresReauth: true,
    reauthReason: 'Changing API key requires re-authentication for security',
    uiComponent: 'text',
    uiGroup: 'api.credentials',
    helpText: 'Your secret API key for accessing the service',
    placeholder: 'Enter your API key...'
  }
};

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Get setting metadata by path
 */
export function getSettingMetadata(path: string): SettingMetadata | undefined {
  return SETTINGS_SCHEMA[path];
}

/**
 * Get all settings for a category
 */
export function getSettingsByCategory(category: SettingCategory): Array<[string, SettingMetadata]> {
  return Object.entries(SETTINGS_SCHEMA)
    .filter(([_, metadata]) => metadata.category === category);
}

/**
 * Get default value for a setting
 */
export function getSettingDefault(path: string): unknown {
  return SETTINGS_SCHEMA[path]?.defaultValue;
}

/**
 * Check if user can modify a setting
 */
export function canModifySetting(
  path: string, 
  userLevel: SecurityLevel
): { allowed: boolean; requiresReauth: boolean; reason?: string | undefined } {
  const metadata = SETTINGS_SCHEMA[path];
  
  if (!metadata) {
    return { allowed: true, requiresReauth: false };
  }
  
  const levelOrder: SecurityLevel[] = ['user', 'power_user', 'admin'];
  const userIndex = levelOrder.indexOf(userLevel);
  const requiredIndex = levelOrder.indexOf(metadata.securityLevel);
  
  if (userIndex < requiredIndex) {
    return {
      allowed: false,
      requiresReauth: false,
      reason: `Setting requires ${metadata.securityLevel} privileges. Current level: ${userLevel}`
    };
  }
  
  return {
    allowed: true,
    requiresReauth: metadata.requiresReauth || false,
    reason: metadata.reauthReason || undefined
  };
}

/**
 * Validate a setting value against its schema
 */
export function validateSettingValue(path: string, value: unknown): { valid: boolean; error?: string } {
  const metadata = SETTINGS_SCHEMA[path];
  
  if (!metadata) {
    return { valid: true }; // Unknown settings pass through
  }
  
  // Type validation
  const typeValid = validateType(value, metadata.type, metadata.itemType);
  if (!typeValid.valid) {
    return typeValid;
  }
  
  // Range validation for numbers
  if (metadata.type === 'int' || metadata.type === 'float') {
    const numValue = value as number;
    if (metadata.min !== undefined && numValue < metadata.min) {
      return { valid: false, error: `Value must be at least ${metadata.min}` };
    }
    if (metadata.max !== undefined && numValue > metadata.max) {
      return { valid: false, error: `Value must be at most ${metadata.max}` };
    }
  }
  
  // Length validation for strings
  if (metadata.type === 'string' && typeof value === 'string') {
    if (metadata.minLength !== undefined && value.length < metadata.minLength) {
      return { valid: false, error: `Must be at least ${metadata.minLength} characters` };
    }
    if (metadata.maxLength !== undefined && value.length > metadata.maxLength) {
      return { valid: false, error: `Must be at most ${metadata.maxLength} characters` };
    }
  }
  
  // Enum validation
  if (metadata.type === 'enum' && metadata.enumValues) {
    if (!metadata.enumValues.includes(value as string)) {
      return { valid: false, error: `Must be one of: ${metadata.enumValues.join(', ')}` };
    }
  }
  
  // Array validation
  if (metadata.type === 'array' && Array.isArray(value)) {
    if (metadata.minItems !== undefined && value.length < metadata.minItems) {
      return { valid: false, error: `Must have at least ${metadata.minItems} items` };
    }
    if (metadata.maxItems !== undefined && value.length > metadata.maxItems) {
      return { valid: false, error: `Must have at most ${metadata.maxItems} items` };
    }
  }
  
  return { valid: true };
}

/**
 * Validate type of a value
 */
function validateType(
  value: unknown, 
  expectedType: SettingType, 
  itemType?: SettingType
): { valid: boolean; error?: string } {
  switch (expectedType) {
    case 'string':
      if (typeof value !== 'string') {
        return { valid: false, error: `Expected string, got ${typeof value}` };
      }
      break;
      
    case 'int':
      if (!Number.isInteger(value)) {
        return { valid: false, error: `Expected integer, got ${typeof value}` };
      }
      break;
      
    case 'float':
      if (typeof value !== 'number' || Number.isNaN(value)) {
        return { valid: false, error: `Expected number, got ${typeof value}` };
      }
      break;
      
    case 'bool':
      if (typeof value !== 'boolean') {
        return { valid: false, error: `Expected boolean, got ${typeof value}` };
      }
      break;
      
    case 'array':
      if (!Array.isArray(value)) {
        return { valid: false, error: `Expected array, got ${typeof value}` };
      }
      if (itemType) {
        for (let i = 0; i < value.length; i++) {
          const itemValid = validateType(value[i], itemType);
          if (!itemValid.valid) {
            return { valid: false, error: `Item ${i}: ${itemValid.error}` };
          }
        }
      }
      break;
      
    case 'enum':
      if (typeof value !== 'string') {
        return { valid: false, error: `Expected enum string, got ${typeof value}` };
      }
      break;
      
    case 'object':
      if (typeof value !== 'object' || value === null || Array.isArray(value)) {
        return { valid: false, error: `Expected object, got ${typeof value}` };
      }
      break;
  }
  
  return { valid: true };
}

/**
 * Get all setting paths grouped by category
 */
export function getSettingsByCategoryGrouped(): Record<SettingCategory, string[]> {
  const grouped: Record<string, string[]> = {};
  
  for (const [path, metadata] of Object.entries(SETTINGS_SCHEMA)) {
    if (metadata) {
      const cat = metadata.category;
      if (!grouped[cat]) {
        grouped[cat] = [];
      }
      grouped[cat].push(path);
    }
  }
  
  return grouped as Record<SettingCategory, string[]>;
}

/**
 * Get UI groups for a category
 */
export function getUIGroups(category: SettingCategory): Record<string, string[]> {
  const groups: Record<string, string[]> = {};
  
  for (const [path, metadata] of Object.entries(SETTINGS_SCHEMA)) {
    if (metadata?.category === category && metadata.uiGroup) {
      const uiGroup: string = metadata.uiGroup;
      if (!groups[uiGroup]) {
        groups[uiGroup] = [];
      }
      groups[uiGroup].push(path);
    }
  }
  
  return groups;
}

// ============================================================================
// Export Schema as JSON (for backend sync)
// ============================================================================

export function exportSchemaToJSON(): string {
  return JSON.stringify(SETTINGS_SCHEMA, null, 2);
}

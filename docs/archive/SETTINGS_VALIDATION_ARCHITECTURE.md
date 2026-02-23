# Deep Dive D: Settings Validation Architecture

## Overview

This document details the comprehensive settings validation architecture for ALP (Advanced Language Partner), providing type-safe, secure, and synchronized settings management across frontend and backend.

## Architecture Components

### 1. Settings Schema (`schema.ts`)

**Purpose**: Single source of truth for all setting definitions

**Features**:
- **689 lines** of comprehensive setting definitions
- **31 settings** across 6 categories: model, rag, text_processing, features, ui, security
- **Type-safe metadata**: type, category, defaults, validation rules
- **Security levels**: user, power_user, admin
- **UI hints**: component types, groups, help text

**Example Setting Definition**:
```typescript
'model.temperature': {
  type: 'float',
  category: 'model',
  defaultValue: 0.3,
  min: 0.0,
  max: 1.0,
  securityLevel: 'power_user',
  uiComponent: 'slider',
  helpText: 'Controls randomness in responses'
}
```

### 2. Settings Store (`store.ts`)

**Purpose**: Centralized state management with validation

**Features**:
- **700 lines** of robust store implementation
- **Optimistic updates** with rollback capability
- **LocalStorage persistence** for offline support
- **Debounced backend sync** (500ms)
- **Real-time WebSocket sync** for multi-device
- **Validation on every change**
- **Security level enforcement**

**Key Methods**:
```typescript
// Set with validation
store.set('ui.theme', 'dark'); // Returns { success, errors }

// Get with default fallback
const theme = store.getWithDefault('ui.theme');

// Batch updates
store.setBatch({ 'ui.theme': 'dark', 'ui.font_size': 'large' });

// Subscribe to changes
const unsubscribe = store.onChange((path, value) => {
  console.log(`${path} = ${value}`);
});

// Reset to defaults
store.resetToDefault('ui.theme');
```

### 3. Validation Middleware (`validation.ts`)

**Purpose**: Extensible validation pipeline

**Features**:
- **350 lines** of middleware infrastructure
- **Chain-of-responsibility pattern**
- **Built-in middlewares**: rate limiting, audit logging
- **Custom validator support**

**Middleware Types**:
```typescript
// Rate limiting
const rateLimit = createRateLimitMiddleware(
  maxRequests: 10,
  windowMs: 60000
);

// Audit logging
const audit = createAuditMiddleware((entry) => {
  console.log('Setting changed:', entry);
});

// Custom validation
const custom = createCustomValidationMiddleware((context) => {
  if (context.path === 'model.temperature' && context.value > 0.8) {
    return { valid: false, error: 'Temperature too high' };
  }
  return { valid: true };
});
```

### 4. UI Components (`components.ts`)

**Purpose**: User-friendly settings interface with validation feedback

**Features**:
- **1,113 lines** of Lit components
- **4 main components**: SecurityBadge, ErrorDisplay, SettingField, SettingsForm
- **Automatic component selection** based on schema
- **Touch-friendly design** (44px touch targets)
- **Real-time validation feedback**

**Component Hierarchy**:
```
SettingsForm
├── Status Bar (sync status, errors)
├── Form Groups
│   └── SettingField (repeated)
│       ├── Label + Security Badge
│       ├── Help Text
│       ├── Input (auto-selected type)
│       └── Validation Errors
└── Actions (Save, Reset)
```

**Supported Input Types**:
- **slider**: For numeric ranges (temperature, max_tokens)
- **toggle**: For booleans (features, UI options)
- **dropdown**: For enums (theme, font_size)
- **text/number**: For strings and numbers
- **array**: For list values (separators)

## Security Architecture

### Security Levels

| Level | Description | Examples |
|-------|-------------|----------|
| **user** | Safe UI preferences | theme, font_size, citations |
| **power_user** | Model & behavior settings | temperature, top_k, chunk_size |
| **admin** | Security & system settings | api_key, encryption, lockout |

### Permission Checking

```typescript
// Check if user can modify
const check = canModifySetting('security.api_key', 'user');
// Returns: { allowed: false, requiresReauth: false, reason: "Requires admin" }

// With re-auth requirement
const check = canModifySetting('security.api_key', 'admin');
// Returns: { allowed: true, requiresReauth: true, reason: "Changing API key requires..." }
```

### Re-authentication Flow

1. User attempts to change admin setting
2. Frontend detects `requiresReauth: true`
3. Prompts for password re-entry
4. Sets `store.setReauthenticated(true)`
5. Allows the change
6. Auto-resets reauth after timeout or change

## Validation Pipeline

### Frontend Validation Flow

```
User Input
    ↓
SettingField.onChange()
    ↓
store.set() → validateSettingValue()
    ↓
canModifySetting() [Security Check]
    ↓
Schema Validation [Type, Range, Enum]
    ↓
Success: Update State + Debounced Sync
Error: Show ValidationErrorDisplay
```

### Backend Validation Flow

```
PATCH /settings
    ↓
validation_middleware.validate_request()
    ↓
Security Check [User Level vs Required]
    ↓
Schema Validation [Pydantic Models]
    ↓
Rate Limiting [10 req/min]
    ↓
Apply Changes
    ↓
Broadcast via WebSocket
```

### Error Types

| Code | Description | Example |
|------|-------------|---------|
| `VALIDATION_ERROR` | Schema validation failed | "Value must be between 0 and 1" |
| `SECURITY_ERROR` | Insufficient privileges | "Requires admin level" |
| `REAUTH_REQUIRED` | Need re-authentication | "Changing API key requires..." |
| `RATE_LIMIT_ERROR` | Too many changes | "Max 10 changes per 60s" |
| `CUSTOM_VALIDATION_ERROR` | Custom rule failed | "Temperature too high" |

## Synchronization Architecture

### Frontend-Backend Sync

```
┌──────────────┐     PATCH /settings     ┌──────────────┐
│   Frontend   │ ─────────────────────── │   Backend    │
│   Store      │                         │   API        │
└──────────────┘                         └──────────────┘
       │                                          │
       │  1. Debounced (500ms)                   │
       │  2. Batch multiple changes              │
       │  3. Optimistic update                   │
       │                                          │
       │  Validation Response                     │
       │ ◄─────────────────────────────────────── │
       │                                          │
       │  WebSocket: settings_sync                │
       │ ◄─────────────────────────────────────── │
       │  (Broadcast to other devices)            │
```

### Conflict Resolution

1. **Last-Write-Wins**: Backend is authoritative
2. **Local Changes Win**: If user has unsaved local changes, they take precedence over remote sync
3. **Automatic Retry**: Failed syncs are queued and retried

### Offline Support

```typescript
// Changes are persisted to localStorage
localStorage.setItem('alp.settings', JSON.stringify(values));

// Pending changes tracked separately
localStorage.setItem('alp.settings.pending', JSON.stringify(changes));

// Auto-sync when back online
window.addEventListener('online', () => {
  store.syncToBackend();
});
```

## Usage Examples

### Basic Usage

```typescript
import { getSettingsStore } from './settings';

const store = getSettingsStore();

// Get current theme
const theme = store.getWithDefault<string>('ui.theme');

// Change theme (with validation)
const result = store.set('ui.theme', 'night');
if (!result.success) {
  console.error('Validation failed:', result.errors);
}

// Subscribe to changes
store.onChange((path, value) => {
  console.log(`Setting ${path} changed to:`, value);
});
```

### Batch Updates

```typescript
const result = store.setBatch({
  'ui.theme': 'dark',
  'ui.font_size': 'large',
  'model.temperature': 0.5
});

if (result.success) {
  console.log('Updated:', result.applied);
} else {
  console.error('Errors:', result.errors);
}
```

### With Custom Validation

```typescript
import { validateSetting, createCustomValidationMiddleware } from './settings';

const customValidator = createCustomValidationMiddleware((context) => {
  // Custom business logic
  if (context.path === 'model.temperature' && context.value > 0.9) {
    return {
      valid: false,
      error: 'High temperature may produce unreliable results'
    };
  }
  return { valid: true };
});

const result = await validateSetting(
  'model.temperature',
  0.95,
  'power_user',
  false,
  [customValidator]
);
```

### React/Vue Integration

```typescript
// React Hook
function useSetting(path: string) {
  const store = getSettingsStore();
  const [value, setValue] = useState(store.get(path));
  const [errors, setErrors] = useState<ValidationError[]>([]);
  
  useEffect(() => {
    return store.onChange((changedPath, newValue) => {
      if (changedPath === path) {
        setValue(newValue);
      }
    });
  }, [path]);
  
  const update = (newValue: unknown) => {
    const result = store.set(path, newValue);
    setErrors(result.errors);
    return result.success;
  };
  
  return { value, update, errors };
}

// Usage
function ThemeSelector() {
  const { value, update, errors } = useSetting('ui.theme');
  
  return (
    <select value={value} onChange={e => update(e.target.value)}>
      <option value="light">Light</option>
      <option value="dark">Dark</option>
    </select>
  );
}
```

## Best Practices

### 1. Always Validate Before Setting

```typescript
// ❌ Bad
store.set('model.temperature', 999);

// ✅ Good
const result = store.set('model.temperature', 0.7);
if (!result.success) {
  showErrors(result.errors);
}
```

### 2. Use Type-Safe Accessors

```typescript
// ❌ Bad
const temp = store.get('model.temperature');

// ✅ Good
const temp = store.getWithDefault<number>('model.temperature');
// Returns: number (never undefined)
```

### 3. Handle Async Sync

```typescript
// ✅ Good
async function saveSettings() {
  showLoading(true);
  try {
    const success = await store.syncToBackend();
    if (success) {
      showToast('Settings saved!');
    }
  } catch (error) {
    showToast('Failed to save', 'error');
  } finally {
    showLoading(false);
  }
}
```

### 4. Clean Up Subscriptions

```typescript
// ✅ Good
useEffect(() => {
  const unsubscribe = store.onChange((path, value) => {
    // Handle change
  });
  
  return () => unsubscribe();
}, []);
```

### 5. Respect Security Levels

```typescript
// ✅ Good
const check = canModifySetting(path, userLevel);
if (!check.allowed) {
  disableField(path);
  showMessage(check.reason);
}
```

## Testing

### Unit Tests

```typescript
import { validateSettingValue, canModifySetting } from './settings';

describe('Settings Validation', () => {
  test('validates temperature range', () => {
    const result = validateSettingValue('model.temperature', 0.5);
    expect(result.valid).toBe(true);
  });
  
  test('rejects out-of-range temperature', () => {
    const result = validateSettingValue('model.temperature', 1.5);
    expect(result.valid).toBe(false);
    expect(result.error).toContain('above maximum');
  });
  
  test('enforces security levels', () => {
    const check = canModifySetting('security.api_key', 'user');
    expect(check.allowed).toBe(false);
  });
});
```

### Integration Tests

```typescript
describe('Settings Store', () => {
  let store: SettingsStore;
  
  beforeEach(() => {
    store = new SettingsStore();
  });
  
  test('syncs to backend', async () => {
    store.set('ui.theme', 'dark');
    const success = await store.syncToBackend();
    expect(success).toBe(true);
  });
  
  test('handles validation errors', () => {
    const result = store.set('model.temperature', 999);
    expect(result.success).toBe(false);
    expect(store.hasErrors()).toBe(true);
  });
});
```

## File Structure

```
frontend-v2/src/core/settings/
├── index.ts           # Public API exports
├── schema.ts          # 689 lines - Setting definitions
├── types.ts           # TypeScript types
├── store.ts           # 700 lines - State management
├── validation.ts      # 350 lines - Validation pipeline
└── components.ts      # 1113 lines - UI components
```

## Summary

This architecture provides:

✅ **Type Safety**: Full TypeScript coverage with strict validation
✅ **Security**: Three-tier security levels with re-authentication
✅ **Validation**: Multi-layer validation (schema, custom, security)
✅ **Sync**: Real-time WebSocket + HTTP fallback
✅ **Offline**: LocalStorage persistence with queue
✅ **UX**: Real-time feedback, touch-friendly, accessible
✅ **Extensibility**: Middleware pattern for custom validators

**Total Implementation**: ~3,000 lines of production-ready code

---

Next: Phase 2 Implementation - Modal Component, View Components, Integration Testing

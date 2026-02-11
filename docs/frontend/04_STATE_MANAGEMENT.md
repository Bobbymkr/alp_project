# 04 - State Management

## What is State?

State is data that changes over time. Examples:
- Current persona selection
- List of messages
- Loading status
- Error messages

## State Management System

v0.5.0 uses Lit built-in reactive properties.
v2.0.0 uses a custom StateManager class.

## StateManager Class (v2.0.0)

Location: `frontend-v2/src/core/state/store.ts`

The StateManager is a singleton. This means there is only one instance for the whole app.

### How It Works

1. Store holds all application data
2. Components subscribe to changes
3. When data changes, components update automatically
4. State persists to localStorage

### State Structure

```typescript
interface AppState {
  // API Configuration
  apiUrl: string;
  apiKey: string;
  
  // System Status
  systemStatus: 'online' | 'offline' | 'degraded';
  
  // Documents
  documents: Document[];
  
  // Chat
  chatHistory: Message[];
  currentConversation: string | null;
  
  // UI State
  ui: {
    theme: 'morning' | 'afternoon' | 'evening' | 'night';
    currentPersona: string;
    isLoading: boolean;
    error: string | null;
    sidebarOpen: boolean;
  };
}
```

## Using StateManager

### Getting State

```typescript
import { stateManager } from '../core/state/store.js';

// Get entire state
const state = stateManager.getState();

// Get specific value
const currentPersona = stateManager.getState().ui.currentPersona;

// Check loading status
const isLoading = stateManager.getState().ui.isLoading;
```

### Setting State

```typescript
import { stateManager } from '../core/state/store.js';

// Set a value
stateManager.setState('ui.currentPersona', 'academic');

// Set multiple values
stateManager.setState('ui', {
  theme: 'morning',
  currentPersona: 'executive',
  isLoading: false,
  error: null,
  sidebarOpen: true
});

// Set nested value
stateManager.setState('ui.theme', 'evening');
```

### Subscribing to Changes

```typescript
import { stateManager } from '../core/state/store.js';

// Subscribe to all changes
const unsubscribe = stateManager.subscribe((newState, oldState) => {
  console.log('State changed from', oldState, 'to', newState);
});

// Subscribe to specific path
const unsubscribePersona = stateManager.subscribe(
  (newState) => {
    console.log('Persona changed:', newState.ui.currentPersona);
  },
  'ui.currentPersona'  // Only listen to this path
);

// Unsubscribe when done
unsubscribe();
unsubscribePersona();
```

## State Events

StateManager emits events when state changes.

### Listening to Events

```typescript
import { stateManager } from '../core/state/store.js';

// Listen for state changes
stateManager.on('STATE_CHANGED', (event) => {
  console.log('Path:', event.path);
  console.log('New value:', event.value);
  console.log('Old value:', event.previousValue);
});

// Listen for specific paths
stateManager.on('STATE_CHANGED', (event) => {
  if (event.path === 'ui.currentPersona') {
    updatePersonaUI(event.value);
  }
});
```

### Common State Events

| Event | When It Fires | Data |
|-------|--------------|------|
| `STATE_CHANGED` | Any state change | `{ path, value, previousValue }` |
| `STATE_PERSISTED` | Saved to localStorage | None |
| `STATE_LOADED` | Loaded from localStorage | None |

## v0.5.0: Lit Reactive Properties

v0.5.0 uses Lit's built-in state management.

### Using @state Decorator

```typescript
import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';

@customElement('alp-counter')
export class AlpCounter extends LitElement {
  // Internal state
  @state() private _count = 0;
  @state() private _message = '';

  render() {
    return html`
      <div>Count: ${this._count}</div>
      <div>Message: ${this._message}</div>
      <button @click=${this._increment}>Add</button>
    `;
  }

  private _increment() {
    this._count++;
    this._message = `Clicked ${this._count} times`;
    // Lit automatically re-renders when @state changes
  }
}
```

### Using @property Decorator

```typescript
import { LitElement, html } from 'lit';
import { customElement, property } from 'lit/decorators.js';

@customElement('alp-greeter')
export class AlpGreeter extends LitElement {
  // External property (set from outside)
  @property({ type: String }) name = 'World';
  
  // Reflected property (syncs with attribute)
  @property({ type: Boolean, reflect: true }) active = false;

  render() {
    return html`
      <div>Hello, ${this.name}!</div>
      <div>Active: ${this.active ? 'Yes' : 'No'}</div>
    `;
  }
}
```

Usage:
```html
<alp-greeter name="John" active></alp-greeter>
```

## State Comparison

| Feature | v0.5.0 (Lit) | v2.0.0 (StateManager) |
|---------|--------------|----------------------|
| Syntax | Decorators (@state, @property) | Methods (getState, setState) |
| Reactivity | Automatic on @state change | Manual subscription |
| Scope | Component level | Global application |
| Persistence | Manual localStorage | Built-in |
| Events | Component events | Global event bus |
| Performance | Component re-renders | Selective updates |

## Common State Patterns

### Pattern 1: Form Input Binding

**v0.5.0:**
```typescript
@state() private _inputValue = '';

render() {
  return html`
    <input 
      .value=${this._inputValue}
      @input=${this._handleInput}
    >
  `;
}

private _handleInput(e: Event) {
  this._inputValue = (e.target as HTMLInputElement).value;
}
```

**v2.0.0:**
```typescript
// In component
private _inputValue = '';

protected render(): void {
  const input = document.createElement('input');
  input.value = this._inputValue;
  input.addEventListener('input', (e) => {
    this._inputValue = (e.target as HTMLInputElement).value;
  });
  this.shadowRoot?.appendChild(input);
}

// Or using global state
stateManager.setState('ui.formInput', value);
```

### Pattern 2: Loading State

**v0.5.0:**
```typescript
@state() private _loading = false;

async fetchData() {
  this._loading = true;
  try {
    const data = await api.getData();
    this._data = data;
  } finally {
    this._loading = false;
  }
}

render() {
  if (this._loading) {
    return html`<div>Loading...</div>`;
  }
  return html`<div>${this._data}</div>`;
}
```

**v2.0.0:**
```typescript
// Start loading
stateManager.setState('ui.isLoading', true);

try {
  const data = await api.getData();
  stateManager.setState('documents', data);
} finally {
  stateManager.setState('ui.isLoading', false);
}

// In component, subscribe to loading state
stateManager.subscribe(
  (state) => {
    if (state.ui.isLoading) {
      this._showLoading();
    } else {
      this._hideLoading();
    }
  },
  'ui.isLoading'
);
```

### Pattern 3: Error Handling

**v0.5.0:**
```typescript
@state() private _error: string | null = null;

async doSomething() {
  try {
    this._error = null;
    await api.call();
  } catch (e) {
    this._error = e.message;
  }
}

render() {
  return html`
    ${this._error ? html`<div class="error">${this._error}</div>` : ''}
    <button @click=${this.doSomething}>Try</button>
  `;
}
```

**v2.0.0:**
```typescript
// Set error
try {
  stateManager.setState('ui.error', null);
  await api.call();
} catch (e) {
  stateManager.setState('ui.error', e.message);
}

// Show error in component
stateManager.subscribe(
  (state) => {
    const errorEl = this.shadowRoot?.querySelector('.error');
    if (state.ui.error) {
      if (errorEl) {
        errorEl.textContent = state.ui.error;
        errorEl.style.display = 'block';
      }
    } else {
      if (errorEl) {
        errorEl.style.display = 'none';
      }
    }
  },
  'ui.error'
);
```

## State Persistence

### v2.0.0 Automatic Persistence

StateManager automatically saves state to localStorage.

**What gets saved:**
- API URL
- API Key
- Current persona
- Theme preference
- Chat history (if enabled)

**What does not get saved:**
- Loading states
- Error messages
- Temporary UI state

### Clearing Persisted State

```typescript
// Clear all persisted state
localStorage.removeItem('alp-state');

// Or reload page with clear flag
window.location.href = window.location.pathname + '?clear-state';
```

## Best Practices

### Do

- Keep state as flat as possible
- Use specific paths for subscriptions (better performance)
- Clean up subscriptions in disconnectedCallback
- Use TypeScript types for state
- Group related state together

### Do Not

- Put everything in global state
- Subscribe to root state in many components (slow)
- Mutate state directly
- Forget to unsubscribe (memory leaks)
- Store sensitive data in localStorage

## Example: Complete State Flow

### v2.0.0 Example

```typescript
// 1. User clicks send button
// In alp-input.ts
sendButton.addEventListener('click', () => {
  const text = input.value;
  
  // Update state
  stateManager.setState('ui.isLoading', true);
  stateManager.setState('chatHistory', [
    ...stateManager.getState().chatHistory,
    { role: 'user', content: text }
  ]);
  
  // Send to API
  api.sendMessage(text);
});

// 2. API responds
// In api client
async sendMessage(text: string) {
  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      body: JSON.stringify({ message: text })
    });
    
    const data = await response.json();
    
    // Update state with response
    stateManager.setState('chatHistory', [
      ...stateManager.getState().chatHistory,
      { role: 'assistant', content: data.answer }
    ]);
  } catch (error) {
    stateManager.setState('ui.error', error.message);
  } finally {
    stateManager.setState('ui.isLoading', false);
  }
}

// 3. UI updates
// In alp-chat.ts
connectedCallback() {
  super.connectedCallback();
  
  // Subscribe to chat history
  this._unsubscribe = stateManager.subscribe(
    (state) => {
      this._renderMessages(state.chatHistory);
    },
    'chatHistory'
  );
  
  // Subscribe to loading state
  this._unsubscribeLoading = stateManager.subscribe(
    (state) => {
      if (state.ui.isLoading) {
        this._showLoading();
      } else {
        this._hideLoading();
      }
    },
    'ui.isLoading'
  );
}

disconnectedCallback() {
  // Clean up subscriptions
  this._unsubscribe?.();
  this._unsubscribeLoading?.();
  super.disconnectedCallback();
}
```

## Next Steps

Learn more about:
- **05_DESIGN_SYSTEM.md** - Styling based on state
- **06_API_INTEGRATION.md** - State and API working together

---

**Last Updated:** 2026-02-09  
**Document Version:** 1.0

# 03 - Component System

## What are Components?

Components are reusable pieces of UI. Think of them like LEGO blocks. You build the app by combining components.

Examples of components in this project:
- `alp-chat` - The main chat window
- `alp-input` - Where you type messages
- `alp-message` - A single message bubble
- `alp-button` - Clickable buttons

## Component Architecture

This project has two different ways to make components.

### v0.5.0: Lit Components

Uses the Lit library. Lit makes Web Components easier.

**Key features:**
- Decorators: `@customElement`, `@state`, `@property`
- Template syntax: `html` tagged template
- CSS syntax: `css` tagged template

### v2.0.0: Vanilla Components

Uses plain TypeScript. No libraries.

**Key features:**
- Extends `AlpComponent` base class
- Imperative DOM manipulation
- Manual event handling

## Component Comparison

Here is the same component in both versions.

### Simple Button Component

**v0.5.0 (Lit):**
```typescript
import { LitElement, html, css } from 'lit';
import { customElement, property } from 'lit/decorators.js';

@customElement('alp-button')
export class AlpButton extends LitElement {
  // Properties that can be set from outside
  @property({ type: String }) label = 'Click me';
  @property({ type: Boolean }) disabled = false;

  // Styles for this component only
  static styles = css`
    :host {
      display: inline-block;
    }
    
    button {
      padding: 8px 16px;
      background: #3b82f6;
      color: white;
      border: none;
      border-radius: 4px;
      cursor: pointer;
    }
    
    button:disabled {
      background: #9ca3af;
      cursor: not-allowed;
    }
    
    button:hover:not(:disabled) {
      background: #2563eb;
    }
  `;

  // Render function returns HTML
  render() {
    return html`
      <button ?disabled=${this.disabled} @click=${this._handleClick}>
        ${this.label}
      </button>
    `;
  }

  // Event handler
  private _handleClick() {
    this.dispatchEvent(new CustomEvent('alp-click', {
      bubbles: true,
      composed: true
    }));
  }
}
```

**v2.0.0 (Vanilla):**
```typescript
import { AlpComponent } from './base.js';

export class AlpButton extends AlpComponent {
  // Private fields
  private _label = 'Click me';
  private _disabled = false;

  // Getters and setters for properties
  get label(): string {
    return this._label;
  }

  set label(value: string) {
    this._label = value;
    this._updateView();
  }

  get disabled(): boolean {
    return this._disabled;
  }

  set disabled(value: boolean) {
    this._disabled = value;
    this._updateView();
  }

  // Create the DOM structure
  protected render(): void {
    // Create button element
    const button = document.createElement('button');
    button.textContent = this._label;
    button.disabled = this._disabled;
    
    // Apply styles
    button.style.cssText = `
      padding: 8px 16px;
      background: #3b82f6;
      color: white;
      border: none;
      border-radius: 4px;
      cursor: pointer;
    `;
    
    // Add event listener
    button.addEventListener('click', () => this._handleClick());
    
    // Add to shadow DOM
    this.shadowRoot?.appendChild(button);
  }

  // Update view when properties change
  private _updateView(): void {
    const button = this.shadowRoot?.querySelector('button');
    if (button) {
      button.textContent = this._label;
      button.disabled = this._disabled;
    }
  }

  // Event handler
  private _handleClick(): void {
    this.dispatchEvent(new CustomEvent('alp-click', {
      bubbles: true,
      composed: true
    }));
  }
}

// Register the component
customElements.define('alp-button', AlpButton);
```

## Component Lifecycle

Both versions follow similar lifecycle:

1. **Constructor** - Create the component
2. **connectedCallback** - Added to page
3. **render** - Create visual elements
4. **Event binding** - Connect interactions
5. **disconnectedCallback** - Removed from page (cleanup)

## Creating a New Component

### Step-by-Step: v0.5.0 (Lit)

**Step 1:** Create a new file
```bash
touch src/components/alp-my-component.ts
```

**Step 2:** Add the basic structure
```typescript
import { LitElement, html, css } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';

@customElement('alp-my-component')
export class AlpMyComponent extends LitElement {
  // External properties (set from parent)
  @property({ type: String }) title = '';
  
  // Internal state (private to component)
  @state() private _count = 0;

  // Styles
  static styles = css`
    :host {
      display: block;
      padding: 16px;
    }
    
    h2 {
      color: #1f2937;
      margin: 0 0 12px 0;
    }
    
    .counter {
      font-size: 24px;
      color: #3b82f6;
    }
  `;

  // Render function
  render() {
    return html`
      <h2>${this.title}</h2>
      <div class="counter">Count: ${this._count}</div>
      <button @click=${this._increment}>Add</button>
    `;
  }

  // Private methods
  private _increment() {
    this._count++;
  }
}
```

**Step 3:** Export from index

Add to `src/components/index.ts`:
```typescript
export * from './alp-my-component.js';
```

**Step 4:** Use the component

In HTML or another component:
```html
<alp-my-component title="My Component"></alp-my-component>
```

### Step-by-Step: v2.0.0 (Vanilla)

**Step 1:** Create a new file
```bash
touch frontend-v2/src/components/alp-my-component.ts
```

**Step 2:** Add the basic structure
```typescript
import { AlpComponent } from './base.js';

export class AlpMyComponent extends AlpComponent {
  // Private fields
  private _title = '';
  private _count = 0;

  // Getters and setters
  get title(): string {
    return this._title;
  }

  set title(value: string) {
    this._title = value;
    this._updateTitle();
  }

  // Render function - called once
  protected render(): void {
    // Create container
    const container = document.createElement('div');
    container.style.cssText = `
      display: block;
      padding: 16px;
    `;
    
    // Create title element
    const titleEl = document.createElement('h2');
    titleEl.textContent = this._title;
    titleEl.style.cssText = `
      color: #1f2937;
      margin: 0 0 12px 0;
    `;
    titleEl.className = 'component-title';
    container.appendChild(titleEl);
    
    // Create counter element
    const counterEl = document.createElement('div');
    counterEl.textContent = `Count: ${this._count}`;
    counterEl.style.cssText = `
      font-size: 24px;
      color: #3b82f6;
    `;
    counterEl.className = 'counter-value';
    container.appendChild(counterEl);
    
    // Create button
    const button = document.createElement('button');
    button.textContent = 'Add';
    button.addEventListener('click', () => this._increment());
    container.appendChild(button);
    
    // Add to shadow DOM
    this.shadowRoot?.appendChild(container);
  }

  // Update methods
  private _updateTitle(): void {
    const titleEl = this.shadowRoot?.querySelector('.component-title');
    if (titleEl) {
      titleEl.textContent = this._title;
    }
  }

  private _updateCounter(): void {
    const counterEl = this.shadowRoot?.querySelector('.counter-value');
    if (counterEl) {
      counterEl.textContent = `Count: ${this._count}`;
    }
  }

  // Event handlers
  private _increment(): void {
    this._count++;
    this._updateCounter();
  }
}

// Register component
customElements.define('alp-my-component', AlpMyComponent);
```

**Step 3:** Export from index

Add to `frontend-v2/src/components/index.ts`:
```typescript
export * from './alp-my-component.js';
```

**Step 4:** Use the component

Same as v0.5.0:
```html
<alp-my-component title="My Component"></alp-my-component>
```

## Component Categories

### Chat Components

**alp-chat** - Main chat container
- Shows list of messages
- Handles scrolling
- Displays loading state

**alp-input** - Message input box
- Text input field
- Send button
- File attachment option

**alp-message** - Single message bubble
- Shows user or AI message
- Displays timestamps
- Shows message status

### Persona Components

**alp-persona-selector** - Persona switcher
- Shows available personas
- Highlights current selection
- Triggers persona change

### Ingestion Components

**alp-universal-ingest** - Upload interface
- Drag and drop zone
- File type icons
- Upload progress

**alp-youtube-input** - YouTube URL input
- URL validation
- Preview thumbnail
- Submit button

### Trust Components

**alp-reasoning** - Shows AI thinking
- Collapsible section
- Step-by-step reasoning
- Confidence scores

**alp-source-verification** - Document sources
- List of source documents
- Relevance scores
- Citation links

**alp-trust-metrics** - Reliability indicators
- Overall trust score
- Breakdown by category
- Visual indicators

## Event Handling

### Custom Events

Components communicate through custom events.

**Sending an event:**
```typescript
this.dispatchEvent(new CustomEvent('alp-event-name', {
  detail: { data: 'value' },  // Event data
  bubbles: true,              // Bubble up to parents
  composed: true              // Cross shadow DOM boundary
}));
```

**Listening to an event:**

v0.5.0 (Lit):
```typescript
render() {
  return html`
    <alp-child @alp-event-name=${this._handleEvent}></alp-child>
  `;
}

private _handleEvent(e: CustomEvent) {
  console.log(e.detail.data);  // 'value'
}
```

v2.0.0 (Vanilla):
```typescript
protected render(): void {
  const child = document.createElement('alp-child');
  child.addEventListener('alp-event-name', (e: Event) => {
    const customEvent = e as CustomEvent;
    console.log(customEvent.detail.data);  // 'value'
  });
  this.shadowRoot?.appendChild(child);
}
```

### Common Events

| Event Name | Sent By | Data | Purpose |
|------------|---------|------|---------|
| `alp-message-sent` | alp-input | `{ text: string }` | User sent message |
| `alp-persona-changed` | alp-persona-selector | `{ persona: string }` | Persona switched |
| `alp-file-selected` | alp-universal-ingest | `{ file: File }` | File chosen |
| `alp-loading-started` | alp-chat | None | Show loading |
| `alp-loading-complete` | alp-chat | None | Hide loading |

## Component Communication

### Parent to Child

Use properties (attributes):
```html
<alp-child title="Hello" count="5"></alp-child>
```

### Child to Parent

Use events:
```typescript
// Child sends
dispatchEvent(new CustomEvent('alp-action', { detail: data }));

// Parent listens
element.addEventListener('alp-action', handler);
```

### Sibling to Sibling

Use the global event bus (v2.0.0):
```typescript
import { eventBus } from '../core/events/bus.js';

// Send
eventBus.emit('global-event', data);

// Listen
eventBus.on('global-event', (data) => {
  // Handle event
});
```

## Best Practices

### Do

- Keep components small and focused
- Use clear, descriptive names
- Document public properties and events
- Clean up event listeners in disconnectedCallback
- Use TypeScript types

### Do Not

- Make components too big
- Access parent components directly
- Modify DOM outside shadow root
- Forget to remove event listeners
- Use any type

## Testing Components

### v2.0.0 Example Test

```typescript
import { describe, it, expect, beforeEach } from 'vitest';
import { AlpButton } from './alp-button.js';

describe('AlpButton', () => {
  let button: AlpButton;

  beforeEach(() => {
    button = new AlpButton();
    document.body.appendChild(button);
  });

  it('should render with default label', () => {
    const btn = button.shadowRoot?.querySelector('button');
    expect(btn?.textContent).toBe('Click me');
  });

  it('should emit click event', () => {
    const spy = vi.fn();
    button.addEventListener('alp-click', spy);
    
    const btn = button.shadowRoot?.querySelector('button');
    btn?.click();
    
    expect(spy).toHaveBeenCalled();
  });
});
```

## Next Steps

Learn more about:
- **04_STATE_MANAGEMENT.md** - Managing application data
- **05_DESIGN_SYSTEM.md** - Styling components

---

**Last Updated:** 2026-02-09  
**Document Version:** 1.0

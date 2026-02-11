# 05 - Design System

## What is a Design System?

A design system is a set of rules for how things look. It includes:
- Colors
- Fonts
- Spacing
- Animations

This keeps the app looking consistent.

## Design Tokens

Design tokens are variables that store design values.

Location: `frontend-v2/src/design-system/tokens/colors.ts`

### Color Tokens

Colors change based on time of day.

#### Morning Theme (6:00 - 12:00)

```typescript
morning: {
  background: '#f0f9ff',      // Light blue
  surface: '#ffffff',          // White
  primary: '#0284c7',          // Blue
  secondary: '#0369a1',        // Dark blue
  text: '#0c4a6e',             // Dark blue text
  textMuted: '#475569',        // Gray text
  accent: '#0ea5e9',           // Bright blue
  success: '#10b981',          // Green
  warning: '#f59e0b',          // Orange
  error: '#ef4444',            // Red
}
```

#### Afternoon Theme (12:00 - 17:00)

```typescript
afternoon: {
  background: '#faf5ff',       // Light purple
  surface: '#ffffff',
  primary: '#9333ea',          // Purple
  secondary: '#7e22ce',        // Dark purple
  text: '#581c87',
  textMuted: '#6b7280',
  accent: '#a855f7',
  success: '#22c55e',
  warning: '#f97316',
  error: '#dc2626',
}
```

#### Evening Theme (17:00 - 22:00)

```typescript
evening: {
  background: '#eef2ff',       // Light indigo
  surface: '#ffffff',
  primary: '#4f46e5',          // Indigo
  secondary: '#4338ca',        // Dark indigo
  text: '#312e81',
  textMuted: '#64748b',
  accent: '#6366f1',
  success: '#059669',
  warning: '#d97706',
  error: '#b91c1c',
}
```

#### Night Theme (22:00 - 6:00)

```typescript
night: {
  background: '#0f172a',       // Dark slate
  surface: '#1e293b',          // Darker slate
  primary: '#60a5fa',          // Light blue
  secondary: '#3b82f6',
  text: '#f1f5f9',             // Light text
  textMuted: '#94a3b8',        // Gray text
  accent: '#38bdf8',
  success: '#34d399',
  warning: '#fbbf24',
  error: '#f87171',
}
```

## Using Colors

### In Components

**v0.5.0 (Lit CSS):**
```typescript
static styles = css`
  :host {
    background: var(--persona-background, #f8fafc);
    color: var(--persona-text, #1e293b);
  }
  
  .button {
    background: var(--persona-primary, #3b82f6);
    color: white;
  }
  
  .button:hover {
    background: var(--persona-secondary, #2563eb);
  }
`;
```

**v2.0.0 (Inline Styles):**
```typescript
protected render(): void {
  const container = document.createElement('div');
  container.style.cssText = `
    background: var(--color-background, #f8fafc);
    color: var(--color-text, #1e293b);
    padding: var(--spacing-md, 16px);
  `;
}
```

### Applying Themes

Themes are applied automatically based on time. You can also set them manually.

```typescript
import { stateManager } from '../core/state/store.js';

// Set morning theme
stateManager.setState('ui.theme', 'morning');

// Set night theme
stateManager.setState('ui.theme', 'night');
```

## Spacing Tokens

Spacing uses an 8-pixel grid.

```typescript
spacing: {
  xs: '4px',    // Extra small
  sm: '8px',    // Small
  md: '16px',   // Medium
  lg: '24px',   // Large
  xl: '32px',   // Extra large
  xxl: '48px',  // Extra extra large
}
```

Usage:
```css
element {
  padding: var(--spacing-md);  /* 16px */
  margin-bottom: var(--spacing-lg);  /* 24px */
  gap: var(--spacing-sm);  /* 8px */
}
```

## Typography Tokens

### Font Families

```typescript
fonts: {
  sans: 'Inter, system-ui, sans-serif',
  serif: 'Merriweather, Georgia, serif',
  mono: 'Fira Code, monospace',
}
```

### Font Sizes

Uses a 1.25 ratio scale.

```typescript
fontSizes: {
  xs: '0.75rem',    // 12px
  sm: '0.875rem',   // 14px
  base: '1rem',     // 16px
  lg: '1.125rem',   // 18px
  xl: '1.25rem',    // 20px
  '2xl': '1.5rem',  // 24px
  '3xl': '1.875rem',// 30px
  '4xl': '2.25rem', // 36px
}
```

### Font Weights

```typescript
fontWeights: {
  normal: '400',
  medium: '500',
  semibold: '600',
  bold: '700',
}
```

### Line Heights

```typescript
lineHeights: {
  tight: '1.25',
  normal: '1.5',
  relaxed: '1.75',
}
```

## Persona-Specific Styling

Each persona has its own style.

### Academic Persona

```typescript
academic: {
  colors: {
    background: '#f8fafc',
    primary: '#1e40af',      // Deep blue
    secondary: '#1e3a8a',
    text: '#0f172a',
  },
  fonts: {
    body: 'Merriweather, serif',
    heading: 'Merriweather, serif',
  },
  spacing: {
    paragraph: '1.8',        // More space between lines
    section: '32px',
  }
}
```

### Executive Persona

```typescript
executive: {
  colors: {
    background: '#ffffff',
    primary: '#1e3a5f',      // Navy
    secondary: '#0f172a',
    text: '#020617',
  },
  fonts: {
    body: 'Inter, sans-serif',
    heading: 'Inter, sans-serif',
  },
  spacing: {
    paragraph: '1.5',
    section: '24px',
  }
}
```

### Conversational Persona

```typescript
conversational: {
  colors: {
    background: '#fff7ed',   // Warm white
    primary: '#ea580c',      // Orange
    secondary: '#c2410c',
    text: '#431407',
  },
  fonts: {
    body: 'Inter, sans-serif',
    heading: 'Inter, sans-serif',
  },
  spacing: {
    paragraph: '1.6',
    section: '20px',
  }
}
```

## Elevation (Shadows)

Shadows show depth.

```typescript
shadows: {
  sm: '0 1px 2px rgba(0, 0, 0, 0.05)',
  md: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
  lg: '0 10px 15px -3px rgba(0, 0, 0, 0.1)',
  xl: '0 20px 25px -5px rgba(0, 0, 0, 0.1)',
}
```

Usage:
```css
.card {
  box-shadow: var(--shadow-md);
}

.card:hover {
  box-shadow: var(--shadow-lg);
}
```

## Border Radius

```typescript
borderRadius: {
  none: '0',
  sm: '2px',
  md: '4px',
  lg: '8px',
  xl: '12px',
  full: '9999px',  // For circles
}
```

## Motion (Animations)

### Duration Tokens

```typescript
duration: {
  fast: '150ms',
  normal: '250ms',
  slow: '350ms',
}
```

### Easing Functions

```typescript
easing: {
  default: 'cubic-bezier(0.4, 0, 0.2, 1)',
  bounce: 'cubic-bezier(0.68, -0.55, 0.265, 1.55)',
}
```

### Usage Example

```css
.button {
  transition: all var(--duration-fast) var(--easing-default);
}

.button:hover {
  transform: scale(1.05);
}

.message {
  animation: slideIn var(--duration-normal) var(--easing-default);
}

@keyframes slideIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
```

## Creating New Tokens

To add a new design token:

1. Add to `frontend-v2/src/design-system/tokens/colors.ts`
2. Update theme application in `main.ts`
3. Document the token

Example:
```typescript
// In tokens/colors.ts
export const newToken = {
  morning: '#123456',
  afternoon: '#234567',
  evening: '#345678',
  night: '#456789',
};

// In main.ts
applyTheme(theme) {
  root.style.setProperty('--color-new-token', newToken[theme]);
}
```

## Best Practices

### Do

- Use tokens instead of hardcoded values
- Follow the 8px spacing grid
- Use persona-appropriate colors
- Test in all time-based themes
- Keep animations subtle

### Do Not

- Use random colors
- Ignore the spacing grid
- Mix persona styles
- Make animations too slow
- Hardcode values in components

## Accessibility

### Color Contrast

All color combinations must meet WCAG AA standards.

- Normal text: 4.5:1 contrast ratio
- Large text: 3:1 contrast ratio

### Reduced Motion

Respect user preferences:

```css
@media (prefers-reduced-motion: reduce) {
  * {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

## Next Steps

Learn more about:
- **03_COMPONENT_SYSTEM.md** - Apply design tokens to components
- **06_API_INTEGRATION.md** - Loading states and feedback

---

**Last Updated:** 2026-02-09  
**Document Version:** 1.0

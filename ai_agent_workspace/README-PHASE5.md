# ALP Frontend - Phase 5: Adaptive Persona System

## Overview

Phase 5 introduces an **Adaptive Persona System** that automatically adjusts the chat interface and response style based on user intent and preferences. Three distinct personas provide tailored experiences for different use cases.

## Components

### 1. Persona Configuration (`src/personas/config.ts`)

Defines three personas with full styling and behavior configuration:

- **Academic** 📚
  - Blue theme (#1565C0)
  - Merriweather serif font
  - Citations prominently displayed
  - Formal, structured language
  - Keywords: research, study, analysis, paper, thesis

- **Executive** 💼
  - Navy theme (#1A237E)
  - Inter sans-serif font
  - Compact layout with summaries first
  - Bullet points, action-oriented
  - Keywords: summary, action, decision, strategy, ROI

- **Conversational** 💬
  - Warm orange theme (#E65100)
  - Open Sans font
  - Friendly, casual style
  - Emoji support
  - Keywords: help, explain, how to, thanks

### 2. Persona Service (`src/core/services/persona.ts`)

Singleton service managing persona state:

```typescript
// Get current persona
const persona = personaService.getCurrentPersona();

// Switch persona manually
personaService.setPersona('academic');

// Auto-detect from text
const result = personaService.autoDetectPersona('Can you analyze this research paper?');
console.log(result.suggested.id); // 'academic'

// Subscribe to changes
const unsubscribe = personaService.subscribe((persona) => {
  console.log('Persona changed to:', persona.name);
});
```

**Features:**
- Persists selection to localStorage
- Auto-detection with keyword analysis
- Confidence scoring
- CSS variable application
- Event subscription system

### 3. Persona Selector Component (`src/components/alp-persona-selector.ts`)

Interactive dropdown for manual persona selection:

- Button showing current persona icon
- Dropdown with all 3 persona options
- Preview cards with colors and descriptions
- Checkmark indicator for active selection
- Keyboard accessible (Enter, Escape)
- Emits `persona-change` custom event

### 4. Updated Components

**AlpChat** (`src/components/alp-chat.ts`):
- Listens for persona changes via service
- Applies CSS variables dynamically
- Shows/hides citations based on persona
- Adjusts spacing (compact vs. normal)
- Auto-detects persona on first message

**AlpMessage** (`src/components/alp-message.ts`):
- Academic: Formal text, citation links, serif font
- Executive: Bullet point formatting, minimal
- Conversational: Friendly tone, rounded corners

**AlpInput** (`src/components/alp-input.ts`):
- Dynamic placeholder text per persona
- Persona-specific styling (border radius, colors)
- Auto-resizing textarea
- Character count with warnings

### 5. Main Entry Point (`src/main.ts`)

Application initialization:
- Loads stored persona preference
- Creates UI with persona selector in header
- Sets up event listeners
- Exposes global `window.ALP` for debugging

## Usage

### Installation

```bash
npm install
npm run dev
```

### API Usage

```typescript
import { ALPApplication, personaService } from './src/main.js';

// Initialize
const app = new ALPApplication('#app');
app.initialize();

// Switch persona programmatically
app.setPersona('executive');

// Get current persona
const current = app.getCurrentPersona();
console.log(current.name, current.colors.primary);

// Reset to default
app.resetPersona();
```

### HTML Usage

```html
<alp-persona-selector position="bottom"></alp-persona-selector>

<alp-chat id="chat"></alp-chat>

<alp-message 
  .message="${messageData}"
  .persona="${personaConfig}"
  ?compact="${true}"
></alp-message>

<alp-input 
  .persona="${personaConfig}"
  @submit="${handleSubmit}"
></alp-input>
```

## CSS Variables

Each persona sets these CSS custom properties:

```css
--persona-primary: #xxx;        /* Primary accent color */
--persona-secondary: #xxx;      /* Secondary accent color */
--persona-background: #xxx;     /* Background color */
--persona-font: 'Font Name';    /* Typography */
--persona-line-height: x.x;     /* Line spacing */
--persona-compact: 0|1;         /* Compact mode flag */
--persona-show-citations: 0|1;  /* Citations visibility */
```

Components read these variables in their Shadow DOM styles.

## Auto-Detection Algorithm

The system analyzes user input for keywords associated with each persona:

1. Normalize text to lowercase
2. Count keyword matches for each persona
3. Calculate confidence score (highest / total)
4. Suggest persona with highest score
5. Auto-switch if confidence >= threshold (default: 0.3)

Example:
```
Input: "Can you help me analyze this research paper and find citations?"
Scores: academic=3, executive=0, conversational=1
Confidence: 3/4 = 0.75
Result: Switches to Academic persona
```

## Persistence

Persona preference is stored in localStorage:

```typescript
localStorage.setItem('alp_persona', 'academic');
const saved = localStorage.getItem('alp_persona');
```

The system loads this value on initialization and saves on every change.

## Architecture

```
src/
├── personas/
│   └── config.ts          # Persona definitions & types
├── core/
│   └── services/
│       └── persona.ts     # Singleton service
├── components/
│   ├── alp-persona-selector.ts
│   ├── alp-chat.ts
│   ├── alp-message.ts
│   └── alp-input.ts
└── main.ts                # App initialization
```

## Browser Support

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+
- Requires ES2020 and CSS Custom Properties

## Development

```bash
# Install dependencies
npm install

# Start dev server
npm run dev

# Type check
npm run typecheck

# Build for production
npm run build
```

## License

MIT License - ALP Project

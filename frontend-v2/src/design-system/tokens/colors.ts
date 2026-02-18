/**
 * ALP Design System - Core Tokens
 * World-class design foundation for top 1% experience
 * Version: 1.0.0
 */

// ============================================================
// COLOR TOKENS - Dynamic Adaptive System
// Based on time-of-day psychology and content context
// ============================================================

export interface ColorTheme {
  // Primary brand colors
  primary: string;
  primaryLight: string;
  primaryDark: string;

  // Secondary accent colors
  secondary: string;
  secondaryLight: string;
  secondaryDark: string;

  // Semantic colors
  success: string;
  warning: string;
  error: string;
  info: string;

  // Background layers
  background: string;
  surface: string;
  elevated: string;

  // Text colors
  textPrimary: string;
  textSecondary: string;
  textTertiary: string;
  textInverse: string;

  // Border and divider
  border: string;
  divider: string;

  // Interactive states
  hover: string;
  active: string;
  focus: string;
  disabled: string;
}

// Morning Theme - Focus, Trust, Clarity (Blue dominant)
export const morningTheme: ColorTheme = {
  primary: '#2563eb',
  primaryLight: '#3b82f6',
  primaryDark: '#1d4ed8',

  secondary: '#10b981',
  secondaryLight: '#34d399',
  secondaryDark: '#059669',

  success: '#22c55e',
  warning: '#f59e0b',
  error: '#ef4444',
  info: '#3b82f6',

  background: '#f8fafc',
  surface: '#ffffff',
  elevated: '#f1f5f9',

  textPrimary: '#0f172a',
  textSecondary: '#475569',
  textTertiary: '#94a3b8',
  textInverse: '#ffffff',

  border: '#e2e8f0',
  divider: '#f1f5f9',

  hover: 'rgba(37, 99, 235, 0.08)',
  active: 'rgba(37, 99, 235, 0.12)',
  focus: 'rgba(37, 99, 235, 0.2)',
  disabled: '#cbd5e1'
};

// Afternoon Theme - Energy, Creativity (Purple/Orange)
export const afternoonTheme: ColorTheme = {
  primary: '#7c3aed',
  primaryLight: '#8b5cf6',
  primaryDark: '#6d28d9',

  secondary: '#f59e0b',
  secondaryLight: '#fbbf24',
  secondaryDark: '#d97706',

  success: '#22c55e',
  warning: '#f97316',
  error: '#ef4444',
  info: '#8b5cf6',

  background: '#faf5ff',
  surface: '#ffffff',
  elevated: '#f3e8ff',

  textPrimary: '#1e1b4b',
  textSecondary: '#4338ca',
  textTertiary: '#818cf8',
  textInverse: '#ffffff',

  border: '#e9d5ff',
  divider: '#f3e8ff',

  hover: 'rgba(124, 58, 237, 0.08)',
  active: 'rgba(124, 58, 237, 0.12)',
  focus: 'rgba(124, 58, 237, 0.2)',
  disabled: '#ddd6fe'
};

// Evening Theme - Calm, Reflection (Indigo/Pink)
export const eveningTheme: ColorTheme = {
  primary: '#4f46e5',
  primaryLight: '#6366f1',
  primaryDark: '#4338ca',

  secondary: '#ec4899',
  secondaryLight: '#f472b6',
  secondaryDark: '#db2777',

  success: '#22c55e',
  warning: '#f59e0b',
  error: '#ef4444',
  info: '#6366f1',

  background: '#f5f3ff',
  surface: '#ffffff',
  elevated: '#ede9fe',

  textPrimary: '#1e1b4b',
  textSecondary: '#4c1d95',
  textTertiary: '#8b5cf6',
  textInverse: '#ffffff',

  border: '#ddd6fe',
  divider: '#ede9fe',

  hover: 'rgba(79, 70, 229, 0.08)',
  active: 'rgba(79, 70, 229, 0.12)',
  focus: 'rgba(79, 70, 229, 0.2)',
  disabled: '#c4b5fd'
};

// Night Theme - Professional, Dark Mode (Slate/Sky)
export const nightTheme: ColorTheme = {
  primary: '#60a5fa',
  primaryLight: '#93c5fd',
  primaryDark: '#3b82f6',

  secondary: '#38bdf8',
  secondaryLight: '#7dd3fc',
  secondaryDark: '#0ea5e9',

  success: '#4ade80',
  warning: '#fbbf24',
  error: '#f87171',
  info: '#60a5fa',

  background: '#0f172a',
  surface: '#1e293b',
  elevated: '#334155',

  textPrimary: '#f8fafc',
  textSecondary: '#cbd5e1',
  textTertiary: '#64748b',
  textInverse: '#0f172a',

  border: '#334155',
  divider: '#1e293b',

  hover: 'rgba(96, 165, 250, 0.12)',
  active: 'rgba(96, 165, 250, 0.16)',
  focus: 'rgba(96, 165, 250, 0.24)',
  disabled: '#475569'
};

// Get theme based on user preference and time of day
export function getCurrentTheme(): ColorTheme {
  // Respect OS dark mode preference
  if (window.matchMedia?.('(prefers-color-scheme: dark)').matches) {
    return nightTheme;
  }

  const hour = new Date().getHours();

  if (hour >= 5 && hour < 12) return morningTheme;      // 5am - 12pm
  if (hour >= 12 && hour < 17) return afternoonTheme;   // 12pm - 5pm
  if (hour >= 17 && hour < 21) return eveningTheme;     // 5pm - 9pm
  return nightTheme;                                     // 9pm - 5am
}

// ============================================================
// SPACING TOKENS - 8px Grid System
// ============================================================

export const spacing = {
  0: '0',
  0.5: '2px',    // Micro
  1: '4px',      // xs
  2: '8px',      // sm
  3: '12px',
  4: '16px',     // md
  5: '20px',
  6: '24px',     // lg
  8: '32px',     // xl
  10: '40px',
  12: '48px',    // 2xl
  16: '64px',
  20: '80px',
  24: '96px'
} as const;

export type SpacingToken = keyof typeof spacing;

// ============================================================
// TYPOGRAPHY TOKENS - Inter Font System
// Scale: 1.25 (Major Third)
// ============================================================

export interface TypographyScale {
  fontFamily: string;
  fontSize: string;
  fontWeight: number;
  lineHeight: number;
  letterSpacing: string;
}

export const typography = {
  // Font families
  fontFamily: {
    sans: '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
    mono: '"JetBrains Mono", "Fira Code", "Consolas", monospace',
    serif: '"Merriweather", Georgia, serif'
  },

  // Type scale (1.25 ratio)
  scale: {
    '2xs': { fontSize: '0.625rem', lineHeight: 1.4 },    // 10px
    xs: { fontSize: '0.75rem', lineHeight: 1.5 },        // 12px
    sm: { fontSize: '0.875rem', lineHeight: 1.5 },       // 14px
    base: { fontSize: '1rem', lineHeight: 1.6 },         // 16px
    lg: { fontSize: '1.125rem', lineHeight: 1.6 },       // 18px
    xl: { fontSize: '1.25rem', lineHeight: 1.4 },        // 20px
    '2xl': { fontSize: '1.5rem', lineHeight: 1.3 },      // 24px
    '3xl': { fontSize: '1.875rem', lineHeight: 1.2 },    // 30px
    '4xl': { fontSize: '2.25rem', lineHeight: 1.2 },     // 36px
    '5xl': { fontSize: '3rem', lineHeight: 1.1 },        // 48px
  },

  // Font weights
  weight: {
    light: 300,
    normal: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
    extrabold: 800
  },

  // Letter spacing
  tracking: {
    tighter: '-0.05em',
    tight: '-0.025em',
    normal: '0',
    wide: '0.025em',
    wider: '0.05em',
    widest: '0.1em'
  }
} as const;

// ============================================================
// ELEVATION TOKENS - Shadow System
// ============================================================

export const elevation = {
  0: 'none',
  1: '0 1px 2px 0 rgb(0 0 0 / 0.05)',
  2: '0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1)',
  3: '0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)',
  4: '0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)',
  5: '0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)',
  6: '0 25px 50px -12px rgb(0 0 0 / 0.25)'
} as const;

// ============================================================
// MOTION TOKENS - Animation System
// Psychology: 150-300ms feels responsive
// ============================================================

export const motion = {
  // Durations (ms)
  duration: {
    instant: 0,
    fast: 100,
    normal: 150,
    slow: 300,
    slower: 500,
    slowest: 1000
  },

  // Easing curves
  easing: {
    // Standard
    linear: 'linear',
    ease: 'ease',
    easeIn: 'ease-in',
    easeOut: 'ease-out',
    easeInOut: 'ease-in-out',

    // Specialized (Material Design inspired)
    standard: 'cubic-bezier(0.4, 0, 0.2, 1)',
    decelerate: 'cubic-bezier(0, 0, 0.2, 1)',
    accelerate: 'cubic-bezier(0.4, 0, 1, 1)',
    sharp: 'cubic-bezier(0.4, 0, 0.6, 1)',
    bounce: 'cubic-bezier(0.68, -0.55, 0.265, 1.55)'
  },

  // Common transitions
  transition: {
    fast: 'all 100ms cubic-bezier(0.4, 0, 0.2, 1)',
    normal: 'all 150ms cubic-bezier(0.4, 0, 0.2, 1)',
    slow: 'all 300ms cubic-bezier(0.4, 0, 0.2, 1)',
    transform: 'transform 150ms cubic-bezier(0.4, 0, 0.2, 1)',
    opacity: 'opacity 150ms ease-out',
    color: 'color 150ms ease-out, background-color 150ms ease-out'
  }
} as const;

// ============================================================
// BREAKPOINTS - Responsive Design
// ============================================================

export const breakpoints = {
  xs: '320px',    // Small phones
  sm: '640px',    // Large phones
  md: '768px',    // Tablets
  lg: '1024px',   // Laptops
  xl: '1280px',   // Desktops
  '2xl': '1536px' // Large screens
} as const;

// ============================================================
// Z-INDEX SCALE - Layer Management
// ============================================================

export const zIndex = {
  hide: -1,
  base: 0,
  docked: 10,
  dropdown: 1000,
  sticky: 1100,
  banner: 1200,
  overlay: 1300,
  modal: 1400,
  popover: 1500,
  skipLink: 1600,
  toast: 1700,
  tooltip: 1800
} as const;

// ============================================================
// RADIUS TOKENS - Corner Rounding
// ============================================================

export const radius = {
  none: '0',
  sm: '2px',
  base: '4px',
  md: '6px',
  lg: '8px',
  xl: '12px',
  '2xl': '16px',
  '3xl': '24px',
  full: '9999px'
} as const;

// ============================================================
// PERSONA-SPECIFIC OVERRIDES
// ============================================================

export const personaThemes = {
  academic: {
    primary: '#1e3a8a',      // Deep blue - trust, authority
    secondary: '#059669',    // Emerald - growth
    background: '#f8fafc',
    fontFamily: '"Merriweather", Georgia, serif',
    lineHeight: 1.8
  },

  executive: {
    primary: '#1e293b',      // Navy - professional
    secondary: '#d97706',    // Gold - premium
    background: '#ffffff',
    fontFamily: '"Inter", sans-serif',
    lineHeight: 1.5
  },

  conversational: {
    primary: '#ea580c',      // Orange - warm
    secondary: '#ec4899',    // Pink - friendly
    background: '#fff7ed',
    fontFamily: '"Inter", sans-serif',
    lineHeight: 1.6
  }
} as const;

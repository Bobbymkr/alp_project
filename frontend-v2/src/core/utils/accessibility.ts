/**
 * ALP Accessibility Utilities
 * WCAG 2.1 AA Compliance Helpers
 * @version 2.1.0
 */

/**
 * Announce message to screen readers using ARIA live region
 */
export function announceToScreenReader(message: string, priority: 'polite' | 'assertive' = 'polite'): void {
  const announcement = document.createElement('div');
  announcement.setAttribute('role', 'status');
  announcement.setAttribute('aria-live', priority);
  announcement.setAttribute('aria-atomic', 'true');
  announcement.className = 'sr-only';
  announcement.textContent = message;
  
  document.body.appendChild(announcement);
  
  // Remove after announcement is read
  setTimeout(() => {
    document.body.removeChild(announcement);
  }, 1000);
}

/**
 * Create skip link for keyboard navigation
 */
export function createSkipLink(targetId: string, linkText: string = 'Skip to main content'): HTMLAnchorElement {
  const skipLink = document.createElement('a');
  skipLink.href = `#${targetId}`;
  skipLink.textContent = linkText;
  skipLink.className = 'alp-skip-link';
  skipLink.setAttribute('data-testid', 'skip-link');
  
  // Add styles
  const style = document.createElement('style');
  style.textContent = `
    .alp-skip-link {
      position: absolute;
      top: -40px;
      left: 0;
      background: #2563eb;
      color: white;
      padding: 8px 16px;
      text-decoration: none;
      font-weight: 500;
      z-index: 10000;
      border-radius: 0 0 8px 0;
      transition: top 0.2s ease;
    }
    
    .alp-skip-link:focus {
      top: 0;
      outline: 3px solid white;
      outline-offset: 2px;
    }
  `;
  
  if (!document.querySelector('#alp-skip-link-styles')) {
    style.id = 'alp-skip-link-styles';
    document.head.appendChild(style);
  }
  
  // Handle click
  skipLink.addEventListener('click', (e) => {
    e.preventDefault();
    const target = document.getElementById(targetId);
    if (target) {
      target.focus();
      target.setAttribute('tabindex', '-1');
    }
  });
  
  return skipLink;
}

/**
 * Add enhanced focus styles for better visibility
 */
export function addEnhancedFocusStyles(): void {
  const style = document.createElement('style');
  style.id = 'alp-enhanced-focus-styles';
  style.textContent = `
    /* Enhanced focus indicators for WCAG 2.1 AA */
    *:focus-visible {
      outline: 3px solid #2563eb;
      outline-offset: 2px;
      border-radius: 4px;
    }
    
    /* High contrast focus for buttons */
    button:focus-visible,
    [role="button"]:focus-visible {
      outline: 3px solid #2563eb;
      outline-offset: 3px;
      box-shadow: 0 0 0 6px rgba(37, 99, 235, 0.2);
    }
    
    /* Focus for form elements */
    input:focus-visible,
    textarea:focus-visible,
    select:focus-visible {
      outline: 3px solid #2563eb;
      outline-offset: 0;
      border-color: #2563eb;
    }
    
    /* Focus for links */
    a:focus-visible {
      outline: 3px solid #2563eb;
      outline-offset: 4px;
      background: rgba(37, 99, 235, 0.1);
      border-radius: 2px;
    }
    
    /* Screen reader only class */
    .sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      padding: 0;
      margin: -1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
      border: 0;
    }
    
    /* Reduced motion preference */
    @media (prefers-reduced-motion: reduce) {
      *,
      *::before,
      *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
      }
    }
    
    /* High contrast mode support */
    @media (prefers-contrast: high) {
      *:focus-visible {
        outline: 4px solid currentColor;
        outline-offset: 2px;
      }
    }
  `;
  
  if (!document.querySelector('#alp-enhanced-focus-styles')) {
    document.head.appendChild(style);
  }
}

/**
 * Validate color contrast ratio
 * WCAG 2.1 AA requires 4.5:1 for normal text, 3:1 for large text
 */
export function checkContrastRatio(foreground: string, background: string): number {
  const hexToRgb = (hex: string): { r: number; g: number; b: number } | null => {
    const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
    if (!result || !result[1] || !result[2] || !result[3]) return null;

    return {
      r: parseInt(result[1], 16),
      g: parseInt(result[2], 16),
      b: parseInt(result[3], 16)
    };
  };

  const getLuminance = (color: string): number => {
    const rgb = hexToRgb(color);
    if (!rgb) return 0;

    const r = rgb.r / 255;
    const g = rgb.g / 255;
    const b = rgb.b / 255;

    const lr = r <= 0.03928 ? r / 12.92 : Math.pow((r + 0.055) / 1.055, 2.4);
    const lg = g <= 0.03928 ? g / 12.92 : Math.pow((g + 0.055) / 1.055, 2.4);
    const lb = b <= 0.03928 ? b / 12.92 : Math.pow((b + 0.055) / 1.055, 2.4);

    return 0.2126 * lr + 0.7152 * lg + 0.0722 * lb;
  };

  const lum1 = getLuminance(foreground);
  const lum2 = getLuminance(background);
  const brightest = Math.max(lum1, lum2);
  const darkest = Math.min(lum1, lum2);

  return (brightest + 0.05) / (darkest + 0.05);
}

/**
 * Initialize accessibility features
 */
export function initializeAccessibility(): void {
  // Add skip link
  const mainContent = document.getElementById('main-content') || document.getElementById('root');
  if (mainContent && !document.querySelector('.alp-skip-link')) {
    const skipLink = createSkipLink(mainContent.id || 'root');
    document.body.insertBefore(skipLink, document.body.firstChild);
  }
  
  // Add enhanced focus styles
  addEnhancedFocusStyles();
  
  // Announce page load to screen readers
  setTimeout(() => {
    announceToScreenReader('ALP interface loaded. Press question mark for keyboard shortcuts.');
  }, 1000);
  
  console.log('[Accessibility] WCAG 2.1 AA features initialized');
}

/**
 * Make element focusable and trap focus within container
 */
export function trapFocus(container: HTMLElement): void {
  const focusableElements = container.querySelectorAll<HTMLElement>(
    'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
  );

  if (focusableElements.length === 0) return;

  const firstElement = focusableElements[0];
  const lastElement = focusableElements[focusableElements.length - 1];

  if (!firstElement || !lastElement) return;

  firstElement.focus();

  container.addEventListener('keydown', (e) => {
    if (e.key !== 'Tab') return;

    if (e.shiftKey && document.activeElement === firstElement) {
      e.preventDefault();
      lastElement.focus();
    } else if (!e.shiftKey && document.activeElement === lastElement) {
      e.preventDefault();
      firstElement.focus();
    }
  });
}

/**
 * Accessibility configuration options
 */
export interface AccessibilityOptions {
  reducedMotion?: boolean;
  highContrast?: boolean;
  largeText?: boolean;
  screenReaderOptimized?: boolean;
}

/**
 * Apply user accessibility preferences
 */
export function applyAccessibilityPreferences(options: AccessibilityOptions): void {
  const root = document.documentElement;
  
  if (options.reducedMotion) {
    root.classList.add('prefers-reduced-motion');
  }
  
  if (options.highContrast) {
    root.classList.add('prefers-high-contrast');
  }
  
  if (options.largeText) {
    root.style.fontSize = '120%';
  }
  
  if (options.screenReaderOptimized) {
    root.classList.add('screen-reader-optimized');
  }
  
  console.log('[Accessibility] Preferences applied:', options);
}

/**
 * Detect user accessibility preferences
 */
export function detectAccessibilityPreferences(): AccessibilityOptions {
  return {
    reducedMotion: window.matchMedia('(prefers-reduced-motion: reduce)').matches,
    highContrast: window.matchMedia('(prefers-contrast: high)').matches,
    largeText: window.matchMedia('(prefers-reduced-motion: reduce)').matches, // Often paired with accessibility needs
    screenReaderOptimized: 'ontouchstart' in window ? false : true // Rough heuristic
  };
}

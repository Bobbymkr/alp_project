/**
 * ALP Testing Utilities
 * Comprehensive testing helpers for unit, integration, and E2E tests
 * 
 * Features:
 * - Component testing helpers
 * - Store testing utilities
 * - Mock factories
 * - Test data generators
 * - Accessibility testing helpers
 */

import { render } from 'lit';
import type { TemplateResult } from 'lit';

// ============================================================================
// Test Data Factories
// ============================================================================

/**
 * Factory for creating test messages
 */
export function createTestMessage(overrides: Partial<TestMessage> = {}): TestMessage {
  return {
    id: `msg-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
    role: 'user',
    content: 'Test message content',
    timestamp: Date.now(),
    ...overrides
  };
}

interface TestMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: number;
  citations?: TestCitation[];
}

interface TestCitation {
  id: string;
  documentId: string;
  documentName: string;
  text: string;
}

/**
 * Factory for creating test conversations
 */
export function createTestConversation(overrides: Partial<TestConversation> = {}): TestConversation {
  return {
    id: `conv-${Date.now()}`,
    title: 'Test Conversation',
    messages: [],
    createdAt: Date.now(),
    updatedAt: Date.now(),
    ...overrides
  };
}

interface TestConversation {
  id: string;
  title: string;
  messages: TestMessage[];
  createdAt: number;
  updatedAt: number;
}

/**
 * Factory for creating test settings
 */
export function createTestSettings(overrides: Partial<TestSettings> = {}): TestSettings {
  return {
    'ui.theme': 'dark',
    'ui.font_size': 'medium',
    'model.temperature': 0.7,
    'model.max_tokens': 2048,
    ...overrides
  };
}

type TestSettings = Record<string, unknown>;

// ============================================================================
// DOM Testing Helpers
// ============================================================================

/**
 * Render a Lit component and return element + cleanup
 */
export async function renderComponent<T extends HTMLElement>(
  template: TemplateResult
): Promise<{ element: T; container: HTMLElement; cleanup: () => void }> {
  const container = document.createElement('div');
  document.body.appendChild(container);
  
  render(template, container);
  
  // Wait for component to update
  await new Promise(resolve => setTimeout(resolve, 0));
  
  const element = container.firstElementChild as T;
  
  return {
    element,
    container,
    cleanup: () => {
      container.remove();
    }
  };
}

/**
 * Wait for element to be ready
 */
export function waitForElement(selector: string, timeout = 5000): Promise<Element> {
  return new Promise((resolve, reject) => {
    const element = document.querySelector(selector);
    if (element) {
      resolve(element);
      return;
    }

    const observer = new MutationObserver(() => {
      const element = document.querySelector(selector);
      if (element) {
        observer.disconnect();
        resolve(element);
      }
    });

    observer.observe(document.body, {
      childList: true,
      subtree: true
    });

    setTimeout(() => {
      observer.disconnect();
      reject(new Error(`Element ${selector} not found within ${timeout}ms`));
    }, timeout);
  });
}

/**
 * Simulate user events
 */
export function simulateEvent(element: Element, eventType: string, options?: EventInit): void {
  const event = new Event(eventType, { bubbles: true, ...options });
  element.dispatchEvent(event);
}

export function simulateClick(element: Element): void {
  simulateEvent(element, 'click');
}

export function simulateInput(element: HTMLInputElement | HTMLTextAreaElement, value: string): void {
  element.value = value;
  simulateEvent(element, 'input');
}

export function simulateKeyPress(element: Element, key: string): void {
  const event = new KeyboardEvent('keydown', { key, bubbles: true });
  element.dispatchEvent(event);
}

// ============================================================================
// Accessibility Testing Helpers
// ============================================================================

interface A11yViolation {
  rule: string;
  element: string;
  message: string;
}

/**
 * Check basic accessibility rules
 */
export function checkAccessibility(element: HTMLElement): A11yViolation[] {
  const violations: A11yViolation[] = [];

  // Check images have alt text
  const images = element.querySelectorAll('img');
  images.forEach(img => {
    if (!img.hasAttribute('alt')) {
      violations.push({
        rule: 'img-alt',
        element: 'img',
        message: 'Image missing alt text'
      });
    }
  });

  // Check interactive elements have focus styles
  const interactive = element.querySelectorAll('button, a, input, select, textarea');
  interactive.forEach(el => {
    const styles = window.getComputedStyle(el);
    if (styles.outline === 'none' && !el.classList.contains('custom-focus')) {
      violations.push({
        rule: 'focus-visible',
        element: el.tagName.toLowerCase(),
        message: 'Interactive element may lack focus indicator'
      });
    }
  });

  // Check form labels
  const inputs = element.querySelectorAll('input, select, textarea');
  inputs.forEach(input => {
    const id = input.id;
    const ariaLabel = input.getAttribute('aria-label');
    const ariaLabelledBy = input.getAttribute('aria-labelledby');
    const hasLabel = id && element.querySelector(`label[for="${id}"]`);
    
    if (!hasLabel && !ariaLabel && !ariaLabelledBy) {
      violations.push({
        rule: 'label',
        element: input.tagName.toLowerCase(),
        message: 'Form input missing label'
      });
    }
  });

  // Check color contrast (basic check)
  const textElements = element.querySelectorAll('p, span, h1, h2, h3, h4, h5, h6, button, a');
  textElements.forEach(el => {
    const styles = window.getComputedStyle(el);
    const color = styles.color || '';
    const bgColor = styles.backgroundColor || '';
    
    // Very basic check - in production use a proper contrast checker
    if (color.includes('255') && bgColor.includes('255')) {
      violations.push({
        rule: 'color-contrast',
        element: el.tagName.toLowerCase(),
        message: 'Potential insufficient color contrast'
      });
    }
  });

  return violations;
}

/**
 * Test keyboard navigation
 */
export async function testKeyboardNavigation(
  container: HTMLElement,
  expectedOrder: string[]
): Promise<boolean> {
  const focusableElements = Array.from(
    container.querySelectorAll('button, input, select, textarea, a[href], [tabindex]:not([tabindex="-1"])')
  );

  // Test Tab order
  for (let i = 0; i < expectedOrder.length; i++) {
    const element = focusableElements[i] as HTMLElement;
    element.focus();
    
    if (!element.matches(expectedOrder[i] || '')) {
      console.error(`Focus order mismatch at position ${i}`);
      return false;
    }
  }

  return true;
}

// ============================================================================
// Store Testing Helpers
// ============================================================================

/**
 * Create a mock store state
 */
export function createMockStoreState<T>(initialState: T): MockStore<T> {
  let state = { ...initialState };
  const listeners: Set<(state: T) => void> = new Set();

  return {
    getState: () => ({ ...state }),
    setState: (updater: Partial<T> | ((prev: T) => Partial<T>)) => {
      const updates = typeof updater === 'function' ? updater(state) : updater;
      state = { ...state, ...updates };
      listeners.forEach(listener => listener(state));
    },
    subscribe: (listener: (state: T) => void) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    reset: () => {
      state = { ...initialState };
      listeners.forEach(listener => listener(state));
    }
  };
}

interface MockStore<T> {
  getState: () => T;
  setState: (updater: Partial<T> | ((prev: T) => Partial<T>)) => void;
  subscribe: (listener: (state: T) => void) => () => void;
  reset: () => void;
}

// ============================================================================
// Async Testing Helpers
// ============================================================================

/**
 * Wait for a condition to be true
 */
export function waitFor(
  condition: () => boolean,
  timeout = 5000,
  interval = 100
): Promise<void> {
  return new Promise((resolve, reject) => {
    const startTime = Date.now();
    
    const check = () => {
      if (condition()) {
        resolve();
        return;
      }
      
      if (Date.now() - startTime > timeout) {
        reject(new Error('Timeout waiting for condition'));
        return;
      }
      
      setTimeout(check, interval);
    };
    
    check();
  });
}

/**
 * Wait for next animation frame
 */
export function nextFrame(): Promise<void> {
  return new Promise(resolve => requestAnimationFrame(() => resolve()));
}

/**
 * Wait for component to update
 */
export async function waitForUpdate(_element: HTMLElement): Promise<void> {
  await nextFrame();
  await new Promise(resolve => setTimeout(resolve, 0));
}

// ============================================================================
// Mock Service Worker Helpers
// ============================================================================

/**
 * Create a mock fetch response
 */
export function createMockResponse<T>(data: T, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json' }
  });
}

/**
 * Create a mock streaming response
 */
export function createMockStreamResponse(chunks: string[]): Response {
  const stream = new ReadableStream({
    start(controller) {
      chunks.forEach(chunk => {
        controller.enqueue(new TextEncoder().encode(chunk));
      });
      controller.close();
    }
  });

  return new Response(stream, {
    headers: { 'Content-Type': 'text/event-stream' }
  });
}

// ============================================================================
// Snapshot Testing Helpers
// ============================================================================

/**
 * Normalize HTML for snapshot comparison
 */
export function normalizeHTML(html: string): string {
  return html
    .replace(/\s+/g, ' ')
    .replace(/>\s+</g, '><')
    .trim();
}

/**
 * Compare two HTML strings
 */
export function htmlMatches(actual: string, expected: string): boolean {
  return normalizeHTML(actual) === normalizeHTML(expected);
}

// ============================================================================
// Performance Testing Helpers
// ============================================================================

interface PerformanceMetrics {
  renderTime: number;
  updateTime: number;
  memoryUsage?: number;
}

/**
 * Measure component render performance
 */
export async function measureRenderPerformance(
  renderFn: () => void,
  iterations = 100
): Promise<PerformanceMetrics> {
  const times: number[] = [];
  
  // Warmup
  for (let i = 0; i < 10; i++) {
    renderFn();
  }
  
  // Measure
  for (let i = 0; i < iterations; i++) {
    const start = performance.now();
    renderFn();
    times.push(performance.now() - start);
  }
  
  const avg = times.reduce((a, b) => a + b, 0) / times.length;
  
  return {
    renderTime: avg,
    updateTime: avg,
    memoryUsage: (performance as any).memory?.usedJSHeapSize
  };
}

// ============================================================================
// Visual Regression Helpers
// ============================================================================

/**
 * Capture element screenshot data (for visual regression)
 */
export function captureElementData(element: HTMLElement): string {
  const rect = element.getBoundingClientRect();
  const styles = window.getComputedStyle(element);
  
  return JSON.stringify({
    width: rect.width,
    height: rect.height,
    backgroundColor: styles.backgroundColor,
    color: styles.color,
    fontSize: styles.fontSize
  });
}

// ============================================================================
// Export
// ============================================================================

export type {
  TestMessage,
  TestConversation,
  TestSettings,
  MockStore,
  A11yViolation,
  PerformanceMetrics
};

/**
 * ALP Web Component Base Class
 * Foundation for all ALP components with lifecycle, state, and theming
 */

import type { ColorTheme } from '../design-system/tokens/colors';
import { eventBus } from '../core/events/bus';

export interface ComponentProps {
  [key: string]: unknown;
}

export type ComponentEventHandler = (event: CustomEvent) => void;

export abstract class AlpComponent extends HTMLElement {
  protected props: Map<string, unknown> = new Map();
  protected componentConnected = false;
  protected shadow: ShadowRoot;
  protected unsubscribeFns: Array<() => void> = [];
  
  constructor() {
    super();
    this.shadow = this.attachShadow({ mode: 'open', delegatesFocus: true });
    this.initialize();
  }
  
  /**
   * Called when component is created (before connected)
   * Override to set up initial state
   */
  protected initialize(): void {
    // Override in subclass
  }
  
  /**
   * Lifecycle: Component connected to DOM
   */
  connectedCallback(): void {
    this.componentConnected = true;
    this.render();
    this.attachEventListeners();
    this.afterConnect();
  }
  
  /**
   * Lifecycle: Component disconnected from DOM
   */
  disconnectedCallback(): void {
    this.componentConnected = false;
    this.cleanup();
    this.beforeDisconnect();
  }
  
  /**
   * Lifecycle: Called after component connects
   */
  protected afterConnect(): void {
    // Override in subclass
  }
  
  /**
   * Lifecycle: Called before component disconnects
   */
  protected beforeDisconnect(): void {
    // Override in subclass
  }
  
  /**
   * Clean up event listeners and subscriptions
   */
  protected cleanup(): void {
    // Unsubscribe from event bus
    this.unsubscribeFns.forEach(fn => fn());
    this.unsubscribeFns = [];
  }
  
  /**
   * Subscribe to event bus
   */
  protected subscribe(event: string, handler: ComponentEventHandler): void {
    const subscription = eventBus.on(event, handler);
    this.unsubscribeFns.push(subscription.unsubscribe);
  }
  
  /**
   * Set component property and trigger re-render if needed
   */
  setProp(key: string, value: unknown): void {
    const oldValue = this.props.get(key);
    this.props.set(key, value);
    
    if (oldValue !== value && this.componentConnected) {
      this.onPropChange(key, value, oldValue);
    }
  }
  
  /**
   * Get component property
   */
  getProp<T>(key: string, defaultValue?: T): T | undefined {
    return (this.props.get(key) as T) ?? defaultValue;
  }
  
  /**
   * Called when a property changes
   */
  protected onPropChange(_key: string, _newValue: unknown, _oldValue: unknown): void {
    // Override in subclass to handle prop changes
    if (this.componentConnected) {
      this.render();
    }
  }
  
  /**
   * Set multiple properties at once
   */
  setProps(props: Record<string, unknown>): void {
    let shouldRender = false;
    
    for (const [key, value] of Object.entries(props)) {
      const oldValue = this.props.get(key);
      this.props.set(key, value);
      if (oldValue !== value) {
        shouldRender = true;
        this.onPropChange(key, value, oldValue);
      }
    }
    
    if (shouldRender && this.componentConnected) {
      this.render();
    }
  }
  
  /**
   * Emit custom event
   */
  protected emit(eventName: string, detail?: unknown): void {
    const event = new CustomEvent(eventName, {
      detail,
      bubbles: true,
      composed: true
    });
    this.dispatchEvent(event);
  }
  
  /**
   * Main render method - must be implemented by subclass
   */
  protected abstract render(): void;
  
  /**
   * Attach event listeners to DOM elements
   */
  protected attachEventListeners(): void {
    // Override in subclass
  }
  
  /**
   * Query element within shadow DOM
   */
  protected $(selector: string): Element | null {
    return this.shadow.querySelector(selector);
  }
  
  /**
   * Query all elements within shadow DOM
   */
  protected $$(selector: string): NodeListOf<Element> {
    return this.shadow.querySelectorAll(selector);
  }
  
  /**
   * Apply theme to component
   */
  protected applyTheme(theme: ColorTheme): void {
    const style = this.shadow.querySelector('style');
    if (!style) return;
    
    // Update CSS custom properties
    const css = style.textContent || '';
    const updatedCss = css.replace(
      /var\(--color-[a-z-]+\)/g,
      (match) => {
        const varName = match.slice(4, -1);
        const colorValue = this.getColorFromTheme(theme, varName);
        return colorValue || match;
      }
    );
    
    if (css !== updatedCss) {
      style.textContent = updatedCss;
    }
  }
  
  /**
   * Get color value from theme by CSS variable name
   */
  private getColorFromTheme(theme: ColorTheme, varName: string): string | null {
    const colorMap: Record<string, keyof ColorTheme> = {
      '--color-primary': 'primary',
      '--color-primary-light': 'primaryLight',
      '--color-primary-dark': 'primaryDark',
      '--color-secondary': 'secondary',
      '--color-success': 'success',
      '--color-warning': 'warning',
      '--color-error': 'error',
      '--color-info': 'info',
      '--color-background': 'background',
      '--color-surface': 'surface',
      '--color-elevated': 'elevated',
      '--color-text-primary': 'textPrimary',
      '--color-text-secondary': 'textSecondary',
      '--color-text-tertiary': 'textTertiary',
      '--color-text-inverse': 'textInverse',
      '--color-border': 'border',
      '--color-divider': 'divider',
      '--color-hover': 'hover',
      '--color-active': 'active',
      '--color-focus': 'focus',
      '--color-disabled': 'disabled'
    };
    
    const key = colorMap[varName];
    return key ? theme[key] as string : null;
  }
  
  /**
   * Set CSS custom property
   */
  protected setCSSProperty(property: string, value: string): void {
    this.style.setProperty(property, value);
  }
  
  /**
   * Get CSS custom property
   */
  protected getCSSProperty(property: string): string {
    return getComputedStyle(this).getPropertyValue(property).trim();
  }
  
  /**
   * Add CSS to shadow DOM
   */
  protected addStyles(css: string): void {
    let style = this.shadow.querySelector('style');
    if (!style) {
      style = document.createElement('style');
      this.shadow.prepend(style);
    }
    style.textContent = css;
  }
  
  /**
   * Scroll element into view smoothly
   */
  protected scrollToElement(selector: string): void {
    const element = this.shadow.querySelector(selector);
    if (element) {
      (element as HTMLElement).scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
  }
  
  /**
   * Debounce a method
   */
  protected debounce<T extends (...args: unknown[]) => unknown>(
    fn: T,
    delay: number
  ): (...args: Parameters<T>) => void {
    let timeoutId: ReturnType<typeof setTimeout> | null = null;
    
    return (...args: Parameters<T>) => {
      if (timeoutId) {
        clearTimeout(timeoutId);
      }
      timeoutId = setTimeout(() => {
        fn(...args);
      }, delay);
    };
  }
  
  /**
   * Show loading state
   */
  protected showLoading(): void {
    this.setAttribute('loading', '');
  }
  
  /**
   * Hide loading state
   */
  protected hideLoading(): void {
    this.removeAttribute('loading');
  }
  
  /**
   * Set error state
   */
  protected setError(message?: string): void {
    if (message) {
      this.setAttribute('error', message);
    } else {
      this.removeAttribute('error');
    }
  }
}

/**
 * Define component with custom elements registry
 */
export function defineComponent(tagName: string, constructor: CustomElementConstructor): void {
  if (!customElements.get(tagName)) {
    customElements.define(tagName, constructor);
  }
}

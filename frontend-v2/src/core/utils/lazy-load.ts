/**
 * ALP Lazy Loading Utilities
 * Intersection Observer based lazy loading for performance
 * @version 2.0.0
 */

/**
 * Options for lazy loading
 */
export interface LazyLoadOptions {
  root?: Element | null;
  rootMargin?: string;
  threshold?: number | number[];
  triggerOnce?: boolean;
}

/**
 * Callback type for lazy loading
 */
export type LazyLoadCallback = (entry: IntersectionObserverEntry) => void;

/**
 * Lazy loader class using Intersection Observer
 */
class LazyLoaderClass {
  private observer: IntersectionObserver | null = null;
  private callbacks: Map<Element, LazyLoadCallback> = new Map();
  private triggerOnce: Set<Element> = new Set();

  constructor(options: LazyLoadOptions = {}) {
    const defaultOptions: IntersectionObserverInit = {
      root: options.root || null,
      rootMargin: options.rootMargin || '50px',
      threshold: options.threshold || 0
    };

    this.observer = new IntersectionObserver(
      (entries) => this.handleEntries(entries),
      defaultOptions
    );
  }

  /**
   * Handle intersection entries
   */
  private handleEntries(entries: IntersectionObserverEntry[]): void {
    entries.forEach((entry) => {
      const callback = this.callbacks.get(entry.target);
      
      if (callback && entry.isIntersecting) {
        callback(entry);
        
        // Remove from observer if trigger once
        if (this.triggerOnce.has(entry.target)) {
          this.unobserve(entry.target);
        }
      }
    });
  }

  /**
   * Observe an element
   */
  observe(element: Element, callback: LazyLoadCallback, triggerOnce = true): void {
    if (!this.observer) return;
    
    this.callbacks.set(element, callback);
    if (triggerOnce) {
      this.triggerOnce.add(element);
    }
    this.observer.observe(element);
  }

  /**
   * Stop observing an element
   */
  unobserve(element: Element): void {
    if (!this.observer) return;
    
    this.observer.unobserve(element);
    this.callbacks.delete(element);
    this.triggerOnce.delete(element);
  }

  /**
   * Disconnect the observer
   */
  disconnect(): void {
    if (this.observer) {
      this.observer.disconnect();
      this.observer = null;
    }
    this.callbacks.clear();
    this.triggerOnce.clear();
  }
}

// Global lazy loader instance
let globalLazyLoader: LazyLoaderClass | null = null;

/**
 * Get or create global lazy loader
 */
export function getLazyLoader(): LazyLoaderClass {
  if (!globalLazyLoader) {
    globalLazyLoader = new LazyLoaderClass();
  }
  return globalLazyLoader;
}

// Export the LazyLoader class as type
export type LazyLoader = LazyLoaderClass;

/**
 * Lazy load images
 */
export function lazyLoadImage(
  img: HTMLImageElement,
  src: string,
  options: { placeholder?: string; onLoad?: () => void } = {}
): void {
  const loader = getLazyLoader();
  
  // Set placeholder if provided
  if (options.placeholder) {
    img.src = options.placeholder;
  }
  
  img.classList.add('lazy-image', 'loading');
  
  loader.observe(img, () => {
    const newImg = new Image();
    newImg.src = src;
    
    newImg.onload = () => {
      img.src = src;
      img.classList.remove('loading');
      img.classList.add('loaded');
      options.onLoad?.();
    };
    
    newImg.onerror = () => {
      img.classList.remove('loading');
      img.classList.add('error');
    };
  });
}

/**
 * Lazy load component
 */
export function lazyLoadComponent(
  container: HTMLElement,
  loader: () => Promise<void>,
  options: { placeholder?: HTMLElement; threshold?: number } = {}
): void {
  // Show placeholder if provided
  if (options.placeholder) {
    container.appendChild(options.placeholder);
  }
  
  container.classList.add('lazy-component', 'loading');
  
  const observerOptions: LazyLoadOptions = {
    threshold: options.threshold || 0.1,
    triggerOnce: true
  };
  
  const loaderInstance = new LazyLoaderClass(observerOptions);
  
  loaderInstance.observe(container, async () => {
    try {
      await loader();
      container.classList.remove('loading');
      container.classList.add('loaded');
      
      // Remove placeholder
      if (options.placeholder && options.placeholder.parentNode) {
        options.placeholder.remove();
      }
    } catch (error) {
      console.error('Failed to lazy load component:', error);
      container.classList.remove('loading');
      container.classList.add('error');
    }
  });
}

/**
 * Virtual scrolling for long lists
 */
export class VirtualScroller<T> {
  private container: HTMLElement;
  private itemHeight: number;
  private bufferSize: number;
  private items: T[] = [];
  private visibleItems: Map<number, HTMLElement> = new Map();
  private startIndex = 0;
  private endIndex = 0;
  private renderItem: (item: T, index: number) => HTMLElement;
  private onVisibleChange: ((start: number, end: number) => void) | undefined;

  constructor(options: {
    container: HTMLElement;
    itemHeight: number;
    bufferSize?: number;
    renderItem: (item: T, index: number) => HTMLElement;
    onVisibleChange?: ((start: number, end: number) => void) | undefined;
  }) {
    this.container = options.container;
    this.itemHeight = options.itemHeight;
    this.bufferSize = options.bufferSize || 5;
    this.renderItem = options.renderItem;
    this.onVisibleChange = options.onVisibleChange;

    this.setupContainer();
    this.bindEvents();
  }

  /**
   * Setup container styles
   */
  private setupContainer(): void {
    this.container.style.overflowY = 'auto';
    this.container.style.position = 'relative';
  }

  /**
   * Bind scroll events
   */
  private bindEvents(): void {
    let ticking = false;
    
    this.container.addEventListener('scroll', () => {
      if (!ticking) {
        requestAnimationFrame(() => {
          this.updateVisibleItems();
          ticking = false;
        });
        ticking = true;
      }
    });
  }

  /**
   * Set items and refresh
   */
  setItems(items: T[]): void {
    this.items = items;
    this.updateContainerHeight();
    this.updateVisibleItems();
  }

  /**
   * Update container height based on items
   */
  private updateContainerHeight(): void {
    const totalHeight = this.items.length * this.itemHeight;
    const spacer = this.container.querySelector('.virtual-spacer') as HTMLElement;
    
    if (spacer) {
      spacer.style.height = `${totalHeight}px`;
    } else {
      const newSpacer = document.createElement('div');
      newSpacer.className = 'virtual-spacer';
      newSpacer.style.height = `${totalHeight}px`;
      this.container.appendChild(newSpacer);
    }
  }

  /**
   * Update visible items based on scroll position
   */
  private updateVisibleItems(): void {
    const scrollTop = this.container.scrollTop;
    const containerHeight = this.container.clientHeight;
    
    // Calculate visible range with buffer
    const start = Math.max(0, Math.floor(scrollTop / this.itemHeight) - this.bufferSize);
    const end = Math.min(
      this.items.length,
      Math.ceil((scrollTop + containerHeight) / this.itemHeight) + this.bufferSize
    );

    // Remove items that are no longer visible
    for (const [index, element] of this.visibleItems) {
      if (index < start || index >= end) {
        element.remove();
        this.visibleItems.delete(index);
      }
    }

    // Add new visible items
    for (let i = start; i < end; i++) {
      if (!this.visibleItems.has(i) && i < this.items.length) {
        const item = this.items[i];
        if (item === undefined) continue;
        const element = this.renderItem(item, i);
        
        element.style.position = 'absolute';
        element.style.top = `${i * this.itemHeight}px`;
        element.style.left = '0';
        element.style.right = '0';
        element.style.height = `${this.itemHeight}px`;
        element.setAttribute('data-index', i.toString());
        
        this.container.appendChild(element);
        this.visibleItems.set(i, element);
      }
    }

    this.startIndex = start;
    this.endIndex = end;
    this.onVisibleChange?.(start, end);
  }

  /**
   * Scroll to specific item
   */
  scrollToIndex(index: number, behavior: ScrollBehavior = 'smooth'): void {
    const top = index * this.itemHeight;
    this.container.scrollTo({ top, behavior });
  }

  /**
   * Get currently visible range
   */
  getVisibleRange(): { start: number; end: number } {
    return { start: this.startIndex, end: this.endIndex };
  }

  /**
   * Destroy virtual scroller
   */
  destroy(): void {
    this.visibleItems.forEach((element) => element.remove());
    this.visibleItems.clear();
    this.items = [];
  }
}

/**
 * Prefetch component for faster loading
 */
export function prefetchComponent(importFn: () => Promise<unknown>): void {
  // Use requestIdleCallback if available, otherwise setTimeout
  const schedule = window.requestIdleCallback || ((cb) => setTimeout(cb, 1));
  
  schedule(() => {
    importFn().catch(() => {
      // Silently fail prefetch errors
    });
  });
}

/**
 * Create placeholder element for lazy loading
 */
export function createPlaceholder(type: 'image' | 'text' | 'card' = 'text'): HTMLElement {
  const placeholder = document.createElement('div');
  placeholder.className = `placeholder placeholder-${type}`;
  
  const styles = {
    image: 'background: linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%); background-size: 200% 100%; animation: shimmer 1.5s infinite; border-radius: 8px;',
    text: 'background: #e2e8f0; border-radius: 4px; height: 1em; margin-bottom: 0.5em; animation: skeleton 1.5s ease-in-out infinite;',
    card: 'background: #f1f5f9; border-radius: 12px; padding: 16px; border: 1px dashed #cbd5e1;'
  };
  
  placeholder.style.cssText = styles[type];
  
  // Add shimmer animation styles if not present
  if (!document.getElementById('placeholder-styles')) {
    const styleSheet = document.createElement('style');
    styleSheet.id = 'placeholder-styles';
    styleSheet.textContent = `
      @keyframes shimmer {
        0% { background-position: -200% 0; }
        100% { background-position: 200% 0; }
      }
      @keyframes skeleton {
        0%, 100% { opacity: 0.4; }
        50% { opacity: 0.8; }
      }
    `;
    document.head.appendChild(styleSheet);
  }
  
  return placeholder;
}

/**
 * Intersection Observer hook for components
 */
export function useIntersectionObserver(
  element: Element,
  callback: (isIntersecting: boolean, entry: IntersectionObserverEntry) => void,
  options?: IntersectionObserverInit
): () => void {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      callback(entry.isIntersecting, entry);
    });
  }, options);

  observer.observe(element);

  // Return cleanup function
  return () => {
    observer.disconnect();
  };
}

/**
 * Debounced resize observer
 */
export function observeResize(
  element: Element,
  callback: (rect: DOMRectReadOnly) => void,
  debounceMs = 100
): () => void {
  let timeout: ReturnType<typeof setTimeout> | null = null;
  
  const observer = new ResizeObserver((entries) => {
    if (timeout) clearTimeout(timeout);
    
    timeout = setTimeout(() => {
      for (const entry of entries) {
        callback(entry.contentRect);
      }
    }, debounceMs);
  });

  observer.observe(element);

  return () => {
    observer.disconnect();
    if (timeout) clearTimeout(timeout);
  };
}

/**
 * Measure element performance
 */
export function measurePerformance(
  name: string,
  fn: () => void | Promise<void>
): Promise<number> {
  return new Promise((resolve) => {
    const start = performance.now();
    
    const done = () => {
      const duration = performance.now() - start;
      console.log(`[Performance] ${name}: ${duration.toFixed(2)}ms`);
      resolve(duration);
    };
    
    const result = fn();
    
    if (result instanceof Promise) {
      result.then(done);
    } else {
      done();
    }
  });
}

/**
 * Check if element is in viewport
 */
export function isInViewport(element: Element, threshold = 0): boolean {
  const rect = element.getBoundingClientRect();
  const windowHeight = window.innerHeight || document.documentElement.clientHeight;
  const windowWidth = window.innerWidth || document.documentElement.clientWidth;
  
  return (
    rect.top <= windowHeight * (1 - threshold) &&
    rect.bottom >= windowHeight * threshold &&
    rect.left <= windowWidth * (1 - threshold) &&
    rect.right >= windowWidth * threshold
  );
}

// Export VirtualScroller as type alias
export type { VirtualScroller as VirtualScrollerType };

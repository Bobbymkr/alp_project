/**
 * ALP Performance Monitor
 * Web Vitals monitoring and performance optimization
 * 
 * Features:
 * - Core Web Vitals tracking (LCP, FID, CLS)
 * - Custom performance marks
 * - Bundle analysis
 * - Memory monitoring
 * - Frame rate tracking
 */

import { eventBus } from '../events/bus';

// ============================================================================
// Types
// ============================================================================

export interface WebVitalsMetric {
  name: 'LCP' | 'FID' | 'CLS' | 'FCP' | 'TTFB' | 'INP';
  value: number;
  rating: 'good' | 'needs-improvement' | 'poor';
  delta?: number;
  id: string;
  navigationType?: string;
}

export interface PerformanceMark {
  name: string;
  startTime: number;
  duration?: number;
  detail?: Record<string, unknown>;
}

export interface MemoryInfo {
  usedJSHeapSize: number;
  totalJSHeapSize: number;
  jsHeapSizeLimit: number;
}

export interface PerformanceReport {
  webVitals: WebVitalsMetric[];
  marks: PerformanceMark[];
  memory: MemoryInfo | null;
  timestamp: number;
}

// ============================================================================
// Web Vitals Thresholds (per Google's guidelines)
// ============================================================================

const WEB_VITALS_THRESHOLDS = {
  LCP: { good: 2500, poor: 4000 },      // Largest Contentful Paint (ms)
  FID: { good: 100, poor: 300 },         // First Input Delay (ms)
  CLS: { good: 0.1, poor: 0.25 },        // Cumulative Layout Shift
  FCP: { good: 1800, poor: 3000 },       // First Contentful Paint (ms)
  TTFB: { good: 800, poor: 1800 },       // Time to First Byte (ms)
  INP: { good: 200, poor: 500 }          // Interaction to Next Paint (ms)
};

// ============================================================================
// Performance Monitor
// ============================================================================

class PerformanceMonitor {
  private metrics: Map<string, WebVitalsMetric> = new Map();
  private marks: PerformanceMark[] = [];
  private longTasks: PerformanceEntry[] = [];
  private observer: PerformanceObserver | null = null;
  private isMonitoring: boolean = false;

  // ========================================================================
  // Initialization
  // ========================================================================

  start(): void {
    if (this.isMonitoring || typeof window === 'undefined') return;
    
    this.isMonitoring = true;
    this.observeWebVitals();
    this.observeLongTasks();
    this.observeResourceTiming();
    this.startFrameRateMonitoring();
  }

  stop(): void {
    if (this.observer) {
      this.observer.disconnect();
      this.observer = null;
    }
    this.isMonitoring = false;
  }

  // ========================================================================
  // Web Vitals Observation
  // ========================================================================

  private observeWebVitals(): void {
    if (!('PerformanceObserver' in window)) return;

    this.observer = new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        this.processWebVitalEntry(entry);
      }
    });

    // Observe various entry types
    this.observer.observe({ entryTypes: ['web-vitals', 'largest-contentful-paint', 'layout-shift', 'first-input'] });
  }

  private processWebVitalEntry(entry: PerformanceEntry): void {
    const metric: WebVitalsMetric = {
      name: entry.entryType.toUpperCase() as WebVitalsMetric['name'],
      value: entry.startTime,
      rating: this.getRating(entry.entryType, entry.startTime),
      id: entry.name,
      navigationType: (entry as any).navigationType
    };

    this.metrics.set(metric.name, metric);
    this.emit('web-vital', metric);
  }

  private getRating(name: string, value: number): WebVitalsMetric['rating'] {
    const thresholds = WEB_VITALS_THRESHOLDS[name.toUpperCase() as keyof typeof WEB_VITALS_THRESHOLDS];
    if (!thresholds) return 'good';

    if (value <= thresholds.good) return 'good';
    if (value <= thresholds.poor) return 'needs-improvement';
    return 'poor';
  }

  // ========================================================================
  // Long Tasks Observation
  // ========================================================================

  private observeLongTasks(): void {
    if (!('PerformanceObserver' in window)) return;

    const observer = new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (entry.duration > 50) { // Tasks over 50ms block main thread
          this.longTasks.push(entry);
          this.emit('long-task', {
            duration: entry.duration,
            startTime: entry.startTime
          });
        }
      }
    });

    observer.observe({ entryTypes: ['longtask'] });
  }

  // ========================================================================
  // Resource Timing
  // ========================================================================

  private observeResourceTiming(): void {
    if (!('PerformanceObserver' in window)) return;

    const observer = new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        const resourceEntry = entry as PerformanceResourceTiming;
        
        // Report slow resources (>1s)
        if (resourceEntry.duration > 1000) {
          this.emit('slow-resource', {
            name: resourceEntry.name,
            duration: resourceEntry.duration,
            type: resourceEntry.initiatorType
          });
        }
      }
    });

    observer.observe({ entryTypes: ['resource'] });
  }

  // ========================================================================
  // Frame Rate Monitoring
  // ========================================================================

  private frameRateCallbackId: number | null = null;

  private startFrameRateMonitoring(): void {
    let lastTime = performance.now();
    let frames = 0;

    const measureFrameRate = () => {
      const now = performance.now();
      frames++;

      if (now - lastTime >= 1000) {
        const fps = Math.round((frames * 1000) / (now - lastTime));
        
        if (fps < 30) {
          this.emit('low-frame-rate', { fps });
        }

        frames = 0;
        lastTime = now;
      }

      this.frameRateCallbackId = requestAnimationFrame(measureFrameRate);
    };

    this.frameRateCallbackId = requestAnimationFrame(measureFrameRate);
  }

  // ========================================================================
  // Performance Marks
  // ========================================================================

  mark(name: string, detail?: Record<string, unknown>): void {
    if (typeof performance === 'undefined') return;

    performance.mark(name, { detail });
    
    this.marks.push({
      name,
      startTime: performance.now(),
      detail: detail || {}
    });

    this.emit('mark', { name, detail });
  }

  measure(name: string, startMark: string, endMark: string): number | null {
    if (typeof performance === 'undefined') return null;

    try {
      performance.measure(name, startMark, endMark);
      const entries = performance.getEntriesByName(name, 'measure');
      const duration = entries[entries.length - 1]?.duration;
      
      if (duration !== undefined) {
        this.marks.push({
          name,
          startTime: performance.now(),
          duration
        });
        
        this.emit('measure', { name, duration });
        return duration;
      }
    } catch (e) {
      console.warn(`Failed to measure ${name}:`, e);
    }
    
    return null;
  }

  // ========================================================================
  // Memory Monitoring
  // ========================================================================

  getMemoryInfo(): MemoryInfo | null {
    const memory = (performance as any).memory;
    if (!memory) return null;

    return {
      usedJSHeapSize: memory.usedJSHeapSize,
      totalJSHeapSize: memory.totalJSHeapSize,
      jsHeapSizeLimit: memory.jsHeapSizeLimit
    };
  }

  checkMemoryLeak(): void {
    const memory = this.getMemoryInfo();
    if (!memory) return;

    const usageRatio = memory.usedJSHeapSize / memory.jsHeapSizeLimit;
    
    if (usageRatio > 0.8) {
      this.emit('memory-warning', {
        usageRatio,
        usedMB: Math.round(memory.usedJSHeapSize / 1024 / 1024),
        limitMB: Math.round(memory.jsHeapSizeLimit / 1024 / 1024)
      });
    }
  }

  // ========================================================================
  // Performance Budgets
  // ========================================================================

  private budgets: Map<string, number> = new Map();

  setBudget(name: string, maxDuration: number): void {
    this.budgets.set(name, maxDuration);
  }

  checkBudget(name: string, duration: number): boolean {
    const budget = this.budgets.get(name);
    if (!budget) return true;

    const withinBudget = duration <= budget;
    
    if (!withinBudget) {
      this.emit('budget-exceeded', {
        name,
        duration,
        budget,
        overage: duration - budget
      });
    }

    return withinBudget;
  }

  // ========================================================================
  // Reporting
  // ========================================================================

  getReport(): PerformanceReport {
    return {
      webVitals: Array.from(this.metrics.values()),
      marks: [...this.marks],
      memory: this.getMemoryInfo(),
      timestamp: Date.now()
    };
  }

  getMetrics(): WebVitalsMetric[] {
    return Array.from(this.metrics.values());
  }

  getLongTasks(): PerformanceEntry[] {
    return [...this.longTasks];
  }

  // ========================================================================
  // Event Handling
  // ========================================================================

  private emit(event: string, data: unknown): void {
    eventBus.emit(event as any, data);
  }

  onMetric(callback: (metric: WebVitalsMetric) => void): () => void {
    const subscription = eventBus.on('web-vital', (data: any) => {
      callback(data);
    });
    return () => subscription.unsubscribe();
  }

  // ========================================================================
  // Cleanup
  // ========================================================================

  clearMarks(): void {
    this.marks = [];
    if (typeof performance !== 'undefined') {
      performance.clearMarks();
      performance.clearMeasures();
    }
  }

  destroy(): void {
    this.stop();
    if (this.frameRateCallbackId) {
      cancelAnimationFrame(this.frameRateCallbackId);
    }
    this.clearMarks();
    this.metrics.clear();
    this.longTasks = [];
  }
}

// ============================================================================
// Lazy Loading Observer
// ============================================================================

export function setupLazyLoading(): void {
  if (!('IntersectionObserver' in window)) return;

  const imageObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const img = entry.target as HTMLImageElement;
        const src = img.dataset.src;
        
        if (src) {
          img.src = src;
          img.removeAttribute('data-src');
          imageObserver.unobserve(img);
        }
      }
    });
  }, {
    rootMargin: '50px 0px',
    threshold: 0.01
  });

  // Observe all images with data-src
  document.querySelectorAll('img[data-src]').forEach(img => {
    imageObserver.observe(img);
  });
}

// ============================================================================
// Request Idle Callback Polyfill
// ============================================================================

export function requestIdleCallbackPolyfill(
  callback: IdleRequestCallback,
  options?: IdleRequestOptions
): number {
  if ('requestIdleCallback' in window) {
    return requestIdleCallback(callback, options);
  }
  
  // Fallback to setTimeout
  return setTimeout(() => {
    callback({
      didTimeout: false,
      timeRemaining: () => 50
    } as IdleDeadline);
  }, 1) as unknown as number;
}

// ============================================================================
// Singleton Export
// ============================================================================

let performanceMonitor: PerformanceMonitor | null = null;

export function getPerformanceMonitor(): PerformanceMonitor {
  if (!performanceMonitor) {
    performanceMonitor = new PerformanceMonitor();
  }
  return performanceMonitor;
}

export function resetPerformanceMonitor(): void {
  performanceMonitor?.destroy();
  performanceMonitor = null;
}

// Types are already exported at the top

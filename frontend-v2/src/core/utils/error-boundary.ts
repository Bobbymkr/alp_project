/**
 * ALP Core - Error Boundary
 * Error handling utilities for components
 */

export interface ErrorBoundaryOptions {
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
  fallback?: (error: Error) => HTMLElement;
  silent?: boolean;
}

export interface ErrorInfo {
  componentStack?: string | undefined;
  timestamp: string;
}

export class ErrorBoundary {
  private options: ErrorBoundaryOptions;
  private hasError = false;
  private error: Error | null = null;

  constructor(options: ErrorBoundaryOptions = {}) {
    this.options = options;
  }

  /**
   * Wrap a function with error boundary
   */
  wrap<T extends (...args: unknown[]) => unknown>(
    fn: T,
    context?: string
  ): (...args: Parameters<T>) => ReturnType<T> | undefined {
    return (...args: Parameters<T>): ReturnType<T> | undefined => {
      try {
        return fn(...args) as ReturnType<T>;
      } catch (error) {
        this.handleError(error as Error, context);
        return undefined;
      }
    };
  }

  /**
   * Wrap an async function with error boundary
   */
  wrapAsync<T extends (...args: unknown[]) => Promise<unknown>>(
    fn: T,
    context?: string
  ): (...args: Parameters<T>) => Promise<ReturnType<T> | undefined> {
    return async (...args: Parameters<T>): Promise<ReturnType<T> | undefined> => {
      try {
        return await fn(...args) as ReturnType<T>;
      } catch (error) {
        this.handleError(error as Error, context);
        return undefined;
      }
    };
  }

  /**
   * Handle caught error
   */
  private handleError(error: Error, context?: string): void {
    this.hasError = true;
    this.error = error;

    const errorInfo: ErrorInfo = {
      componentStack: context,
      timestamp: new Date().toISOString()
    };

    if (this.options.onError) {
      this.options.onError(error, errorInfo);
    }

    if (!this.options.silent) {
      console.error(`[ErrorBoundary] ${context || 'Unknown'}:`, error);
    }
  }

  /**
   * Check if error has occurred
   */
  getHasError(): boolean {
    return this.hasError;
  }

  /**
   * Get current error
   */
  getError(): Error | null {
    return this.error;
  }

  /**
   * Reset error state
   */
  reset(): void {
    this.hasError = false;
    this.error = null;
  }
}

/**
 * Create a global error handler for uncaught errors
 */
export function setupGlobalErrorHandler(): void {
  window.addEventListener('error', (event) => {
    console.error('[Global Error]', event.error);
    // Could send to error tracking service here
  });

  window.addEventListener('unhandledrejection', (event) => {
    console.error('[Unhandled Promise Rejection]', event.reason);
    // Could send to error tracking service here
  });
}

/**
 * Safe JSON parse with fallback
 */
export function safeJsonParse<T>(json: string, fallback: T): T {
  try {
    return JSON.parse(json) as T;
  } catch {
    return fallback;
  }
}

/**
 * Safe function execution
 */
export function safeExecute<T>(fn: () => T, fallback: T, context?: string): T {
  try {
    return fn();
  } catch (error) {
    console.error(`[SafeExecute] ${context || 'Error'}:`, error);
    return fallback;
  }
}

export default ErrorBoundary;

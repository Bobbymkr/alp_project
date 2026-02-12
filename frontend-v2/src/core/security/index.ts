/**
 * ALP Security Utilities
 * Content Security Policy, XSS prevention, input sanitization
 * 
 * Features:
 * - CSP configuration and validation
 * - XSS prevention utilities
 * - Input sanitization
 * - Secure storage helpers
 * - CSRF protection
 */

// ============================================================================
// Content Security Policy (CSP)
// ============================================================================

export interface CSPDirectives {
  'default-src'?: string[];
  'script-src'?: string[];
  'style-src'?: string[];
  'img-src'?: string[];
  'font-src'?: string[];
  'connect-src'?: string[];
  'media-src'?: string[];
  'object-src'?: string[];
  'frame-src'?: string[];
  'worker-src'?: string[];
  'manifest-src'?: string[];
  'base-uri'?: string[];
  'form-action'?: string[];
  'frame-ancestors'?: string[];
  'upgrade-insecure-requests'?: boolean;
}

/**
 * Default CSP for ALP
 * Strict policy for production use
 */
export const DEFAULT_CSP: CSPDirectives = {
  'default-src': ["'self'"],
  'script-src': ["'self'", "'unsafe-inline'"], // unsafe-inline needed for Lit
  'style-src': ["'self'", "'unsafe-inline'"],
  'img-src': ["'self'", 'data:', 'blob:'],
  'font-src': ["'self'"],
  'connect-src': ["'self'", 'ws:', 'wss:'],
  'media-src': ["'self'"],
  'object-src': ["'none'"],
  'frame-src': ["'none'"],
  'worker-src': ["'self'"],
  'manifest-src': ["'self'"],
  'base-uri': ["'self'"],
  'form-action': ["'self'"],
  'frame-ancestors': ["'none'"],
  'upgrade-insecure-requests': true
};

/**
 * Build CSP string from directives
 */
export function buildCSP(directives: CSPDirectives = DEFAULT_CSP): string {
  const parts: string[] = [];

  for (const [key, value] of Object.entries(directives)) {
    if (key === 'upgrade-insecure-requests' && value === true) {
      parts.push(key);
    } else if (Array.isArray(value)) {
      parts.push(`${key} ${value.join(' ')}`);
    }
  }

  return parts.join('; ');
}

/**
 * Add CSP meta tag to document
 */
export function addCSPMetaTag(csp: string): void {
  if (typeof document === 'undefined') return;

  // Remove existing CSP meta tag
  const existing = document.querySelector('meta[http-equiv="Content-Security-Policy"]');
  if (existing) {
    existing.remove();
  }

  const meta = document.createElement('meta');
  meta.httpEquiv = 'Content-Security-Policy';
  meta.content = csp;
  document.head.appendChild(meta);
}

// ============================================================================
// XSS Prevention
// ============================================================================

/**
 * HTML entity encoder
 * Prevents XSS by encoding special characters
 */
export function encodeHtml(str: string): string {
  const htmlEntities: Record<string, string> = {
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#x27;',
    '/': '&#x2F;',
    '`': '&#x60;',
    '=': '&#x3D;'
  };

  return str.replace(/[&<>"'/`=]/g, char => htmlEntities[char] || char);
}

/**
 * URL sanitizer
 * Prevents javascript: and data: URLs
 */
export function sanitizeUrl(url: string): string {
  const lowerUrl = url.toLowerCase().trim();

  // Block dangerous protocols
  const dangerousProtocols = ['javascript:', 'data:', 'vbscript:', 'file:'];
  for (const protocol of dangerousProtocols) {
    if (lowerUrl.startsWith(protocol)) {
      return '#';
    }
  }

  // Validate relative URLs
  if (lowerUrl.startsWith('/') || lowerUrl.startsWith('./') || lowerUrl.startsWith('../')) {
    return url;
  }

  // Validate absolute URLs
  try {
    const parsed = new URL(url);
    // Only allow http and https
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
      return '#';
    }
    return url;
  } catch {
    // Invalid URL
    return '#';
  }
}

/**
 * CSS sanitizer
 * Prevents CSS injection
 */
export function sanitizeCss(css: string): string {
  // Remove potentially dangerous CSS
  const dangerous = [
    /expression\s*\(/gi,
    /javascript:/gi,
    /behavior:/gi,
    /-moz-binding/gi,
    /@import/gi
  ];

  let sanitized = css;
  for (const pattern of dangerous) {
    sanitized = sanitized.replace(pattern, '');
  }

  return sanitized;
}

// ============================================================================
// Input Validation and Sanitization
// ============================================================================

/**
 * Input sanitizer configuration
 */
export interface SanitizeOptions {
  allowHtml?: boolean;
  allowedTags?: string[];
  allowedAttributes?: string[];
  stripScripts?: boolean;
  stripStyles?: boolean;
}

const defaultOptions: SanitizeOptions = {
  allowHtml: false,
  allowedTags: [],
  allowedAttributes: [],
  stripScripts: true,
  stripStyles: true
};

/**
 * Sanitize user input
 */
export function sanitizeInput(input: string, options: SanitizeOptions = {}): string {
  const opts = { ...defaultOptions, ...options };
  let sanitized = input;

  if (opts.stripScripts) {
    // Remove script tags and content
    sanitized = sanitized.replace(/<script[^>]*>.*?<\/script>/gi, '');
    sanitized = sanitized.replace(/on\w+\s*=/gi, '');
  }

  if (opts.stripStyles) {
    // Remove style tags
    sanitized = sanitized.replace(/<style[^>]*>.*?<\/style>/gi, '');
  }

  if (!opts.allowHtml) {
    // Strip all HTML
    sanitized = sanitized.replace(/<[^>]*>/g, '');
  } else if (opts.allowedTags && opts.allowedTags.length > 0) {
    // Allow only specific tags
    const allowedPattern = new RegExp(`</?(?!${opts.allowedTags.join('|')})[^>]*>`, 'gi');
    sanitized = sanitized.replace(allowedPattern, '');
  }

  // Trim and normalize whitespace
  sanitized = sanitized.trim().replace(/\s+/g, ' ');

  return sanitized;
}

/**
 * Validate email format
 */
export function isValidEmail(email: string): boolean {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email) && email.length <= 254;
}

/**
 * Validate API key format
 */
export function isValidApiKey(key: string): boolean {
  // Alphanumeric with minimum length
  const keyRegex = /^[a-zA-Z0-9_-]{32,128}$/;
  return keyRegex.test(key);
}

/**
 * Rate limiter for user actions
 */
export class RateLimiter {
  private requests: Map<string, number[]> = new Map();
  private readonly maxRequests: number;
  private readonly windowMs: number;

  constructor(maxRequests: number = 10, windowMs: number = 60000) {
    this.maxRequests = maxRequests;
    this.windowMs = windowMs;
  }

  canProceed(key: string): boolean {
    const now = Date.now();
    const userRequests = this.requests.get(key) || [];

    // Remove old requests outside window
    const validRequests = userRequests.filter(time => now - time < this.windowMs);

    if (validRequests.length >= this.maxRequests) {
      return false;
    }

    validRequests.push(now);
    this.requests.set(key, validRequests);
    return true;
  }

  getRemainingRequests(key: string): number {
    const now = Date.now();
    const userRequests = this.requests.get(key) || [];
    const validRequests = userRequests.filter(time => now - time < this.windowMs);
    return Math.max(0, this.maxRequests - validRequests.length);
  }

  getTimeUntilReset(key: string): number {
    const now = Date.now();
    const userRequests = this.requests.get(key) || [];

    if (userRequests.length === 0) return 0;

    const oldestRequest = Math.min(...userRequests);
    return Math.max(0, this.windowMs - (now - oldestRequest));
  }
}

// ============================================================================
// Secure Storage
// ============================================================================

/**
 * Secure localStorage wrapper with encryption hints
 * Note: For true security, use server-side sessions
 */
export class SecureStorage {
  private readonly prefix: string;

  constructor(prefix: string = 'alp', _encryptionKey?: string) {
    this.prefix = prefix;
  }

  private getKey(key: string): string {
    return `${this.prefix}.${key}`;
  }

  set(key: string, value: unknown): void {
    try {
      const serialized = JSON.stringify(value);
      localStorage.setItem(this.getKey(key), serialized);
    } catch (e) {
      console.error('SecureStorage set error:', e);
    }
  }

  get<T>(key: string): T | null {
    try {
      const item = localStorage.getItem(this.getKey(key));
      return item ? JSON.parse(item) : null;
    } catch (e) {
      console.error('SecureStorage get error:', e);
      return null;
    }
  }

  remove(key: string): void {
    localStorage.removeItem(this.getKey(key));
  }

  clear(): void {
    const keysToRemove: string[] = [];
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (key?.startsWith(`${this.prefix}.`)) {
        keysToRemove.push(key);
      }
    }
    keysToRemove.forEach(key => localStorage.removeItem(key));
  }
}

// ============================================================================
// CSRF Protection
// ============================================================================

/**
 * Generate CSRF token
 */
export function generateCSRFToken(): string {
  const array = new Uint8Array(32);
  crypto.getRandomValues(array);
  return Array.from(array, byte => byte.toString(16).padStart(2, '0')).join('');
}

/**
 * Store CSRF token
 */
export function storeCSRFToken(token: string): void {
  sessionStorage.setItem('alp.csrf-token', token);
}

/**
 * Get stored CSRF token
 */
export function getCSRFToken(): string | null {
  return sessionStorage.getItem('alp.csrf-token');
}

/**
 * Validate CSRF token
 */
export function validateCSRFToken(token: string): boolean {
  const stored = getCSRFToken();
  return stored !== null && stored === token;
}

// ============================================================================
// Security Headers Helper
// ============================================================================

export interface SecurityHeaders {
  'Content-Security-Policy'?: string;
  'X-Content-Type-Options'?: string;
  'X-Frame-Options'?: string;
  'X-XSS-Protection'?: string;
  'Referrer-Policy'?: string;
  'Permissions-Policy'?: string;
  'Strict-Transport-Security'?: string;
}

/**
 * Recommended security headers
 */
export const RECOMMENDED_SECURITY_HEADERS: SecurityHeaders = {
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'X-XSS-Protection': '1; mode=block',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
  'Strict-Transport-Security': 'max-age=31536000; includeSubDomains'
};

// ============================================================================
// Trusted Types (if supported)
// ============================================================================

/**
 * Create trusted HTML policy (when Trusted Types API is available)
 */
export function createTrustedTypesPolicy(): void {
  if (typeof window !== 'undefined' && 'trustedTypes' in window) {
    try {
      // @ts-ignore - Trusted Types API might not be in all TypeScript definitions
      window.trustedTypes.createPolicy('default', {
        createHTML: (input: string) => encodeHtml(input),
        createScript: () => '',
        createScriptURL: () => ''
      });
    } catch (e) {
      // Policy might already exist
    }
  }
}

// ============================================================================
// Security Audit
// ============================================================================

export interface SecurityAuditResult {
  secure: boolean;
  issues: string[];
  recommendations: string[];
}

/**
 * Run basic security audit
 */
export function runSecurityAudit(): SecurityAuditResult {
  const issues: string[] = [];
  const recommendations: string[] = [];

  // Check for HTTPS
  if (typeof window !== 'undefined' && window.location.protocol !== 'https:') {
    issues.push('Not using HTTPS');
    recommendations.push('Deploy with HTTPS');
  }

  // Check for CSP
  const cspMeta = document.querySelector('meta[http-equiv="Content-Security-Policy"]');
  if (!cspMeta) {
    issues.push('No Content Security Policy');
    recommendations.push('Add CSP header or meta tag');
  }

  // Check for inline scripts
  const inlineScripts = document.querySelectorAll('script:not([src])');
  if (inlineScripts.length > 0) {
    issues.push(`${inlineScripts.length} inline scripts found`);
    recommendations.push('Move inline scripts to external files');
  }

  // Check for eval usage
  const hasEval = /eval\s*\(/.test(document.documentElement.innerHTML);
  if (hasEval) {
    issues.push('Potential use of eval() detected');
    recommendations.push('Avoid using eval()');
  }

  return {
    secure: issues.length === 0,
    issues,
    recommendations
  };
}

// Types are already exported above

/**
 * ALP Settings Validation Middleware
 * Validation layer for settings operations
 * 
 * Features:
 * - Pre-validation before backend sync
 * - Batch validation with error aggregation
 * - Middleware pattern for interception
 * - Rate limiting
 */

import {
  validateSettingValue,
  canModifySetting,
  type SecurityLevel
} from './schema';
import type { ValidationError, SettingCategory } from './types';

// ============================================================================
// Types
// ============================================================================

export type ValidationContext = {
  path: string;
  value: unknown;
  category: SettingCategory;
  userLevel: SecurityLevel;
  isReauthenticated: boolean;
  timestamp: number;
};

export type ValidationMiddleware = (
  context: ValidationContext,
  next: () => Promise<{ valid: boolean; errors: ValidationError[] }>
) => Promise<{ valid: boolean; errors: ValidationError[] }>;

// ============================================================================
// Validation Chain
// ============================================================================

class ValidationChain {
  private middlewares: ValidationMiddleware[] = [];
  
  /**
   * Add a middleware to the chain
   */
  use(middleware: ValidationMiddleware): this {
    this.middlewares.push(middleware);
    return this;
  }
  
  /**
   * Execute validation through the middleware chain
   */
  async execute(context: ValidationContext): Promise<{ valid: boolean; errors: ValidationError[] }> {
    let index = 0;
    
    const next = async (): Promise<{ valid: boolean; errors: ValidationError[] }> => {
      if (index >= this.middlewares.length) {
        // Final validation
        return this.finalValidation(context);
      }
      
      const middleware = this.middlewares[index++];
      if (!middleware) {
        return this.finalValidation(context);
      }
      return middleware(context, next);
    };
    
    return next();
  }
  
  /**
   * Final validation logic
   */
  private async finalValidation(context: ValidationContext): Promise<{ valid: boolean; errors: ValidationError[] }> {
    const errors: ValidationError[] = [];
    
    // Security check
    const securityCheck = canModifySetting(context.path, context.userLevel);
    
    if (!securityCheck.allowed) {
      errors.push({
        path: context.path,
        message: securityCheck.reason || 'Permission denied',
        code: 'SECURITY_ERROR'
      });
      return { valid: false, errors };
    }
    
    if (securityCheck.requiresReauth && !context.isReauthenticated) {
      errors.push({
        path: context.path,
        message: securityCheck.reason || 'Re-authentication required',
        code: 'REAUTH_REQUIRED'
      });
      return { valid: false, errors };
    }
    
    // Schema validation
    const schemaValidation = validateSettingValue(context.path, context.value);
    
    if (!schemaValidation.valid) {
      errors.push({
        path: context.path,
        message: schemaValidation.error || 'Validation failed',
        code: 'VALIDATION_ERROR',
        value: context.value
      });
    }
    
    return { valid: errors.length === 0, errors };
  }
}

// ============================================================================
// Built-in Middleware
// ============================================================================

/**
 * Rate limiting middleware
 * Prevents too many setting changes in a short period
 */
export function createRateLimitMiddleware(
  maxRequests: number = 10,
  windowMs: number = 60000
): ValidationMiddleware {
  const requests: Map<string, number[]> = new Map();
  
  return async (context, next) => {
    const now = Date.now();
    const userId = 'current_user'; // In real app, get from auth context
    
    // Get user's request history
    let userRequests = requests.get(userId) || [];
    
    // Remove old requests outside window
    userRequests = userRequests.filter(time => now - time < windowMs);
    
    // Check limit
    if (userRequests.length >= maxRequests) {
      return {
        valid: false,
        errors: [{
          path: context.path,
          message: `Rate limit exceeded. Max ${maxRequests} changes per ${windowMs / 1000}s`,
          code: 'RATE_LIMIT_ERROR'
        }]
      };
    }
    
    // Add current request
    userRequests.push(now);
    requests.set(userId, userRequests);
    
    return next();
  };
}

/**
 * Audit logging middleware
 * Logs all setting changes for audit trail
 */
export function createAuditMiddleware(
  logFn: (entry: {
    path: string;
    oldValue: unknown;
    newValue: unknown;
    userLevel: SecurityLevel;
    timestamp: number;
    success: boolean;
  }) => void
): ValidationMiddleware {
  return async (context, next) => {
    // Get old value (would need access to current store state)
    const oldValue = undefined;
    
    const result = await next();
    
    logFn({
      path: context.path,
      oldValue,
      newValue: context.value,
      userLevel: context.userLevel,
      timestamp: context.timestamp,
      success: result.valid
    });
    
    return result;
  };
}

/**
 * Custom validation middleware
 * Allows adding custom validation logic
 */
export function createCustomValidationMiddleware(
  validator: (context: ValidationContext) => { valid: boolean; error?: string }
): ValidationMiddleware {
  return async (context, next) => {
    const customResult = validator(context);
    
    if (!customResult.valid) {
      return {
        valid: false,
        errors: [{
          path: context.path,
          message: customResult.error || 'Custom validation failed',
          code: 'CUSTOM_VALIDATION_ERROR',
          value: context.value
        }]
      };
    }
    
    return next();
  };
}

// ============================================================================
// Validation Functions
// ============================================================================

/**
 * Validate a single setting
 */
export async function validateSetting(
  path: string,
  value: unknown,
  userLevel: SecurityLevel,
  isReauthenticated: boolean = false,
  middlewares: ValidationMiddleware[] = []
): Promise<{ valid: boolean; errors: ValidationError[] }> {
  const chain = new ValidationChain();
  
  // Add custom middlewares
  for (const middleware of middlewares) {
    chain.use(middleware);
  }
  
  const context: ValidationContext = {
    path,
    value,
    category: path.split('.')[0] as SettingCategory,
    userLevel,
    isReauthenticated,
    timestamp: Date.now()
  };
  
  return chain.execute(context);
}

/**
 * Validate multiple settings in batch
 */
export async function validateSettingsBatch(
  changes: Array<{ path: string; value: unknown }>,
  userLevel: SecurityLevel,
  isReauthenticated: boolean = false,
  middlewares: ValidationMiddleware[] = []
): Promise<{
  valid: boolean;
  errors: ValidationError[];
  allowed: Array<{ path: string; value: unknown }>;
}> {
  const errors: ValidationError[] = [];
  const allowed: Array<{ path: string; value: unknown }> = [];
  
  for (const change of changes) {
    const result = await validateSetting(
      change.path,
      change.value,
      userLevel,
      isReauthenticated,
      middlewares
    );
    
    if (result.valid) {
      allowed.push(change);
    } else {
      errors.push(...result.errors);
    }
  }
  
  return {
    valid: errors.length === 0,
    errors,
    allowed
  };
}

// ============================================================================
// Validation Middleware Factory
// ============================================================================

/**
 * Create a complete validation middleware with common presets
 */
export function createValidationMiddleware(options: {
  enableRateLimit?: boolean;
  rateLimitMax?: number;
  rateLimitWindowMs?: number;
  enableAudit?: boolean;
  auditLogger?: (entry: {
    path: string;
    oldValue: unknown;
    newValue: unknown;
    userLevel: SecurityLevel;
    timestamp: number;
    success: boolean;
  }) => void;
  customValidators?: ValidationMiddleware[];
} = {}): ValidationMiddleware {
  return async (context, next) => {
    const chain = new ValidationChain();
    
    // Add rate limiting
    if (options.enableRateLimit) {
      chain.use(createRateLimitMiddleware(
        options.rateLimitMax,
        options.rateLimitWindowMs
      ));
    }
    
    // Add audit logging
    if (options.enableAudit && options.auditLogger) {
      chain.use(createAuditMiddleware(options.auditLogger));
    }
    
    // Add custom validators
    if (options.customValidators) {
      for (const validator of options.customValidators) {
        chain.use(validator);
      }
    }
    
    // Execute chain, then continue to next middleware
    const result = await chain.execute(context);
    if (!result.valid) {
      return result;
    }
    
    return next();
  };
}

// ============================================================================
// Export
// ============================================================================

export { ValidationChain };
export default validateSetting;

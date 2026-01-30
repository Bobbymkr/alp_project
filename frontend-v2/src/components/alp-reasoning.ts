/**
 * ALP Reasoning Steps Component
 * Shows AI reasoning process with timeline visualization
 * Part of Phase 4: Trust & Transparency Layer
 */

import { AlpComponent, defineComponent } from './base';

export type ReasoningStepStatus = 'pending' | 'active' | 'complete' | 'error';

export interface ReasoningStep {
  step: number;
  title: string;
  description: string;
  confidence?: number;
  duration?: number;
  status: ReasoningStepStatus;
}

export interface ReasoningProps {
  steps: ReasoningStep[];
  title?: string;
}

/**
 * Status icon configurations
 */
const STATUS_ICONS = {
  pending: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10" stroke-dasharray="4 4"/></svg>`,
  active: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="spinner"><path d="M12 2v4m0 12v4M4.93 4.93l2.83 2.83m8.48 8.48l2.83 2.83M2 12h4m12 0h4M4.93 19.07l2.83-2.83m8.48-8.48l2.83-2.83"/></svg>`,
  complete: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 13l4 4L19 7"/></svg>`,
  error: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M15 9l-6 6M9 9l6 6"/></svg>`
} as const;

/**
 * Status label mapping
 */
const STATUS_LABELS: Record<ReasoningStepStatus, string> = {
  pending: 'Pending',
  active: 'Processing',
  complete: 'Complete',
  error: 'Error'
} as const;

/**
 * AlpReasoning Component
 * @element alp-reasoning
 * @fires step-complete - When a step completes
 * @fires reasoning-complete - When all steps are complete
 * 
 * @example
 * ```html
 * <alp-reasoning 
 *   title="AI Reasoning Process"
 *   steps='[{"step":1,"title":"Understanding","description":"Analyzing question","status":"complete","duration":120}]'
 * ></alp-reasoning>
 * ```
 */
export class AlpReasoning extends AlpComponent {
  protected initialize(): void {
    this.setProps({
      steps: [],
      title: 'Reasoning Process'
    });
  }

  /**
   * Reasoning steps array
   */
  set steps(value: ReasoningStep[]) {
    this.setProp('steps', value);
  }

  get steps(): ReasoningStep[] {
    return this.getProp<ReasoningStep[]>('steps', [])!;
  }

  /**
   * Panel title
   */
  set title(value: string) {
    this.setProp('title', value);
  }

  get title(): string {
    return this.getProp<string>('title', 'Reasoning Process')!;
  }

  /**
   * Get overall progress percentage
   */
  get progress(): number {
    if (this.steps.length === 0) return 0;
    const completed = this.steps.filter(s => s.status === 'complete').length;
    return Math.round((completed / this.steps.length) * 100);
  }

  /**
   * Check if all steps are complete
   */
  get isComplete(): boolean {
    return this.steps.length > 0 && this.steps.every(s => s.status === 'complete');
  }

  protected render(): void {
    const steps = this.steps;
    const title = this.title;
    const progress = this.progress;

    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          width: 100%;
        }

        .reasoning-panel {
          background: var(--color-surface, #ffffff);
          border: 1px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-lg, 8px);
          padding: var(--spacing-4, 16px);
          box-shadow: var(--elevation-2, 0 1px 3px 0 rgb(0 0 0 / 0.1));
          max-height: 80vh;
          overflow-y: auto;
        }

        .reasoning-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: var(--spacing-4, 16px);
          padding-bottom: var(--spacing-3, 12px);
          border-bottom: 1px solid var(--color-divider, #f1f5f9);
        }

        .reasoning-title {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
          font-size: var(--font-size-base, 1rem);
          font-weight: var(--font-weight-semibold, 600);
          color: var(--color-text-primary, #0f172a);
          margin: 0;
        }

        .reasoning-icon {
          width: 20px;
          height: 20px;
          color: var(--color-primary, #2563eb);
        }

        .reasoning-progress {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
        }

        .progress-bar {
          width: 100px;
          height: 6px;
          background: var(--color-elevated, #f1f5f9);
          border-radius: var(--radius-full, 9999px);
          overflow: hidden;
        }

        .progress-fill {
          height: 100%;
          background: var(--color-primary, #2563eb);
          border-radius: var(--radius-full, 9999px);
          transition: width var(--motion-duration-slow, 300ms) var(--motion-easing-standard, cubic-bezier(0.4, 0, 0.2, 1));
        }

        .progress-text {
          font-size: var(--font-size-xs, 0.75rem);
          font-weight: var(--font-weight-medium, 500);
          color: var(--color-text-secondary, #475569);
          min-width: 32px;
          text-align: right;
        }

        .timeline {
          position: relative;
          padding-left: var(--spacing-8, 32px);
        }

        .timeline::before {
          content: '';
          position: absolute;
          left: 11px;
          top: 0;
          bottom: 0;
          width: 2px;
          background: var(--color-border, #e2e8f0);
        }

        .step {
          position: relative;
          padding-bottom: var(--spacing-4, 16px);
        }

        .step:last-child {
          padding-bottom: 0;
        }

        .step-indicator {
          position: absolute;
          left: -26px;
          top: 0;
          width: 24px;
          height: 24px;
          border-radius: var(--radius-full, 9999px);
          display: flex;
          align-items: center;
          justify-content: center;
          background: var(--color-surface, #ffffff);
          border: 2px solid var(--color-border, #e2e8f0);
          transition: all var(--motion-duration-normal, 150ms) ease;
          z-index: 1;
        }

        .step-indicator--pending {
          border-color: var(--color-text-tertiary, #94a3b8);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .step-indicator--active {
          border-color: var(--color-primary, #2563eb);
          color: var(--color-primary, #2563eb);
          animation: pulse 2s infinite;
        }

        .step-indicator--complete {
          border-color: var(--color-success, #22c55e);
          background: var(--color-success, #22c55e);
          color: white;
        }

        .step-indicator--error {
          border-color: var(--color-error, #ef4444);
          background: var(--color-error, #ef4444);
          color: white;
        }

        .step-indicator svg {
          width: 12px;
          height: 12px;
        }

        .step-indicator .spinner {
          animation: spin 1s linear infinite;
        }

        .step-content {
          background: var(--color-background, #f8fafc);
          border: 1px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-md, 6px);
          padding: var(--spacing-3, 12px);
          transition: all var(--motion-duration-normal, 150ms) ease;
        }

        .step--active .step-content {
          border-color: var(--color-primary, #2563eb);
          box-shadow: 0 0 0 3px var(--color-focus, rgba(37, 99, 235, 0.2));
        }

        .step--error .step-content {
          border-color: var(--color-error, #ef4444);
          background: rgba(239, 68, 68, 0.05);
        }

        .step-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: var(--spacing-1, 4px);
        }

        .step-title {
          font-size: var(--font-size-sm, 0.875rem);
          font-weight: var(--font-weight-semibold, 600);
          color: var(--color-text-primary, #0f172a);
          margin: 0;
        }

        .step-status {
          display: inline-flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          font-size: var(--font-size-xs, 0.75rem);
          font-weight: var(--font-weight-medium, 500);
          padding: var(--spacing-0\.5, 2px) var(--spacing-2, 8px);
          border-radius: var(--radius-full, 9999px);
        }

        .step-status--pending {
          background: var(--color-elevated, #f1f5f9);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .step-status--active {
          background: rgba(37, 99, 235, 0.1);
          color: var(--color-primary, #2563eb);
        }

        .step-status--complete {
          background: rgba(34, 197, 94, 0.1);
          color: var(--color-success, #22c55e);
        }

        .step-status--error {
          background: rgba(239, 68, 68, 0.1);
          color: var(--color-error, #ef4444);
        }

        .step-description {
          font-size: var(--font-size-sm, 0.875rem);
          color: var(--color-text-secondary, #475569);
          margin: var(--spacing-1, 4px) 0 0 0;
          line-height: 1.5;
        }

        .step-meta {
          display: flex;
          align-items: center;
          gap: var(--spacing-3, 12px);
          margin-top: var(--spacing-2, 8px);
          padding-top: var(--spacing-2, 8px);
          border-top: 1px solid var(--color-divider, #f1f5f9);
        }

        .step-meta-item {
          display: flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .step-meta-icon {
          width: 12px;
          height: 12px;
        }

        .step-confidence {
          display: flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
        }

        .confidence-bar {
          width: 40px;
          height: 4px;
          background: var(--color-elevated, #f1f5f9);
          border-radius: var(--radius-full, 9999px);
          overflow: hidden;
        }

        .confidence-fill {
          height: 100%;
          border-radius: var(--radius-full, 9999px);
          transition: width var(--motion-duration-slow, 300ms) ease;
        }

        .empty-state {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          padding: var(--spacing-8, 32px);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .empty-icon {
          width: 48px;
          height: 48px;
          margin-bottom: var(--spacing-3, 12px);
          opacity: 0.5;
        }

        .empty-text {
          font-size: var(--font-size-sm, 0.875rem);
          margin: 0;
        }

        @keyframes pulse {
          0%, 100% {
            box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.4);
          }
          50% {
            box-shadow: 0 0 0 4px rgba(37, 99, 235, 0);
          }
        }

        @keyframes spin {
          from {
            transform: rotate(0deg);
          }
          to {
            transform: rotate(360deg);
          }
        }

        /* Reduced motion */
        @media (prefers-reduced-motion: reduce) {
          .step-indicator--active {
            animation: none;
          }
          
          .spinner {
            animation: none;
          }
          
          .progress-fill,
          .confidence-fill {
            transition: none;
          }
        }
      </style>
      
      <div class="reasoning-panel" role="dialog" aria-label="${title}">
        <div class="reasoning-header">
          <h3 class="reasoning-title">
            <svg class="reasoning-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <path d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"/>
            </svg>
            ${title}
          </h3>
          <div class="reasoning-progress">
            <div class="progress-bar" role="progressbar" aria-valuenow="${progress}" aria-valuemin="0" aria-valuemax="100">
              <div class="progress-fill" style="width: ${progress}%"></div>
            </div>
            <span class="progress-text">${progress}%</span>
          </div>
        </div>
        
        ${steps.length === 0 
          ? `
            <div class="empty-state">
              <svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <path d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"/>
              </svg>
              <p class="empty-text">No reasoning steps available</p>
            </div>
          `
          : `
            <div class="timeline" role="list">
              ${steps.map(step => this.renderStep(step)).join('')}
            </div>
          `
        }
      </div>
    `;
  }

  /**
   * Render individual step
   */
  private renderStep(step: ReasoningStep): string {
    const statusIcon = STATUS_ICONS[step.status];
    const statusLabel = STATUS_LABELS[step.status];
    
    return `
      <div class="step step--${step.status}" role="listitem" aria-label="Step ${step.step}: ${step.title}">
        <div class="step-indicator step-indicator--${step.status}" aria-hidden="true">
          ${statusIcon}
        </div>
        <div class="step-content">
          <div class="step-header">
            <h4 class="step-title">${step.step}. ${step.title}</h4>
            <span class="step-status step-status--${step.status}">${statusLabel}</span>
          </div>
          <p class="step-description">${step.description}</p>
          ${this.renderStepMeta(step)}
        </div>
      </div>
    `;
  }

  /**
   * Render step metadata (duration and confidence)
   */
  private renderStepMeta(step: ReasoningStep): string {
    if (!step.duration && !step.confidence) return '';
    
    let metaHtml = '<div class="step-meta">';
    
    if (step.duration && step.status === 'complete') {
      metaHtml += `
        <span class="step-meta-item">
          <svg class="step-meta-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <circle cx="12" cy="12" r="10"/>
            <path d="M12 6v6l4 2"/>
          </svg>
          ${step.duration}ms
        </span>
      `;
    }
    
    if (step.confidence && step.status === 'complete') {
      const confidenceColor = step.confidence >= 80 
        ? 'var(--color-success, #22c55e)' 
        : step.confidence >= 60 
          ? 'var(--color-warning, #f59e0b)' 
          : 'var(--color-error, #ef4444)';
      
      metaHtml += `
        <span class="step-meta-item step-confidence">
          <svg class="step-meta-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/>
          </svg>
          <span class="confidence-bar" role="progressbar" aria-valuenow="${step.confidence}" aria-valuemin="0" aria-valuemax="100">
            <div class="confidence-fill" style="width: ${step.confidence}%; background: ${confidenceColor}"></div>
          </span>
          ${step.confidence}%
        </span>
      `;
    }
    
    metaHtml += '</div>';
    return metaHtml;
  }

  /**
   * Update a specific step status
   */
  updateStep(stepNumber: number, updates: Partial<ReasoningStep>): void {
    const steps = this.steps.map(step => 
      step.step === stepNumber ? { ...step, ...updates } : step
    );
    this.steps = steps;
    
    // Emit events based on status change
    if (updates.status === 'complete') {
      this.emit('step-complete', { step: stepNumber });
      if (this.isComplete) {
        this.emit('reasoning-complete', { steps: this.steps });
      }
    }
  }

  /**
   * Add a new step
   */
  addStep(step: ReasoningStep): void {
    this.steps = [...this.steps, step];
  }

  /**
   * Reset all steps
   */
  reset(): void {
    this.steps = [];
  }
}

// Register component
defineComponent('alp-reasoning', AlpReasoning);

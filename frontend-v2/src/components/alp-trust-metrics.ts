/**
 * ALP Trust Metrics Component
 * Displays confidence scores with visual progress bars
 * Part of Phase 4: Trust & Transparency Layer
 */

import { AlpComponent, defineComponent } from './base';

export interface TrustMetric {
  label: string;
  value: number;
  description?: string;
}

export interface TrustMetricsProps {
  overall: number;
  sources: number;
  context: number;
  recency: number;
  isExpanded?: boolean;
}

/**
 * Trust score color thresholds
 */
const TRUST_COLORS = {
  high: '#22c55e',    // 80-100%
  medium: '#f59e0b',  // 60-79%
  low: '#ef4444'      // <60%
} as const;

/**
 * Get color based on trust score
 */
function getTrustColor(score: number): string {
  if (score >= 80) return TRUST_COLORS.high;
  if (score >= 60) return TRUST_COLORS.medium;
  return TRUST_COLORS.low;
}

/**
 * Get label for trust level
 */
function getTrustLabel(score: number): string {
  if (score >= 80) return 'High';
  if (score >= 60) return 'Medium';
  return 'Low';
}

/**
 * AlpTrustMetrics Component
 * @element alp-trust-metrics
 * @fires expanded-changed - When details expand/collapse
 * 
 * @example
 * ```html
 * <alp-trust-metrics 
 *   overall="85" 
 *   sources="90" 
 *   context="75" 
 *   recency="80"
 * ></alp-trust-metrics>
 * ```
 */
export class AlpTrustMetrics extends AlpComponent {
  protected initialize(): void {
    this.setProps({
      overall: 0,
      sources: 0,
      context: 0,
      recency: 0,
      isExpanded: false
    });
  }

  /**
   * Overall confidence score (0-100)
   */
  set overall(value: number) {
    this.setProp('overall', Math.max(0, Math.min(100, value)));
  }

  get overall(): number {
    return this.getProp<number>('overall', 0)!;
  }

  /**
   * Source reliability score (0-100)
   */
  set sources(value: number) {
    this.setProp('sources', Math.max(0, Math.min(100, value)));
  }

  get sources(): number {
    return this.getProp<number>('sources', 0)!;
  }

  /**
   * Context match score (0-100)
   */
  set context(value: number) {
    this.setProp('context', Math.max(0, Math.min(100, value)));
  }

  get context(): number {
    return this.getProp<number>('context', 0)!;
  }

  /**
   * Information recency score (0-100)
   */
  set recency(value: number) {
    this.setProp('recency', Math.max(0, Math.min(100, value)));
  }

  get recency(): number {
    return this.getProp<number>('recency', 0)!;
  }

  /**
   * Whether details are expanded
   */
  set isExpanded(value: boolean) {
    this.setProp('isExpanded', value);
  }

  get isExpanded(): boolean {
    return this.getProp<boolean>('isExpanded', false)!;
  }

  protected render(): void {
    const metrics: TrustMetric[] = [
      { label: 'Overall Confidence', value: this.overall, description: 'Combined trust assessment' },
      { label: 'Source Reliability', value: this.sources, description: 'Quality of information sources' },
      { label: 'Context Match', value: this.context, description: 'Relevance to your question' },
      { label: 'Information Recency', value: this.recency, description: 'How current the information is' }
    ];

    const overallColor = getTrustColor(this.overall);
    const overallLabel = getTrustLabel(this.overall);

    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          width: 100%;
        }

        .trust-metrics {
          background: var(--color-surface, #ffffff);
          border: 1px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-lg, 8px);
          padding: var(--spacing-4, 16px);
          box-shadow: var(--elevation-1, 0 1px 2px 0 rgb(0 0 0 / 0.05));
        }

        .trust-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: var(--spacing-4, 16px);
        }

        .trust-title {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
          font-size: var(--font-size-sm, 0.875rem);
          font-weight: var(--font-weight-semibold, 600);
          color: var(--color-text-primary, #0f172a);
          margin: 0;
        }

        .trust-icon {
          width: 16px;
          height: 16px;
          color: ${overallColor};
        }

        .trust-overall {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
        }

        .trust-score {
          font-size: var(--font-size-lg, 1.125rem);
          font-weight: var(--font-weight-bold, 700);
          color: ${overallColor};
        }

        .trust-badge {
          display: inline-flex;
          align-items: center;
          padding: var(--spacing-0\.5, 2px) var(--spacing-2, 8px);
          background: ${overallColor}20;
          border: 1px solid ${overallColor}40;
          border-radius: var(--radius-full, 9999px);
          font-size: var(--font-size-xs, 0.75rem);
          font-weight: var(--font-weight-medium, 500);
          color: ${overallColor};
        }

        .metrics-list {
          display: flex;
          flex-direction: column;
          gap: var(--spacing-3, 12px);
        }

        .metric-item {
          display: flex;
          flex-direction: column;
          gap: var(--spacing-1, 4px);
        }

        .metric-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
        }

        .metric-label {
          font-size: var(--font-size-sm, 0.875rem);
          color: var(--color-text-secondary, #475569);
        }

        .metric-value {
          font-size: var(--font-size-sm, 0.875rem);
          font-weight: var(--font-weight-semibold, 600);
          color: var(--color-text-primary, #0f172a);
        }

        .metric-bar {
          height: 8px;
          background: var(--color-elevated, #f1f5f9);
          border-radius: var(--radius-full, 9999px);
          overflow: hidden;
        }

        .metric-fill {
          height: 100%;
          border-radius: var(--radius-full, 9999px);
          transition: width var(--motion-duration-slow, 300ms) var(--motion-easing-standard, cubic-bezier(0.4, 0, 0.2, 1));
        }

        .details-toggle {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: var(--spacing-1, 4px);
          margin-top: var(--spacing-3, 12px);
          padding: var(--spacing-2, 8px);
          background: transparent;
          border: none;
          border-radius: var(--radius-md, 6px);
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-secondary, #475569);
          cursor: pointer;
          transition: all var(--motion-duration-fast, 100ms) ease;
          width: 100%;
        }

        .details-toggle:hover {
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
          color: var(--color-text-primary, #0f172a);
        }

        .details-toggle:focus {
          outline: 2px solid var(--color-focus, rgba(37, 99, 235, 0.2));
          outline-offset: 2px;
        }

        .details-icon {
          width: 12px;
          height: 12px;
          transition: transform var(--motion-duration-fast, 100ms) ease;
        }

        .details-icon.expanded {
          transform: rotate(180deg);
        }

        .details-content {
          display: none;
          margin-top: var(--spacing-3, 12px);
          padding-top: var(--spacing-3, 12px);
          border-top: 1px solid var(--color-divider, #f1f5f9);
        }

        .details-content.expanded {
          display: block;
          animation: slideDown var(--motion-duration-normal, 150ms) ease-out;
        }

        .detail-item {
          display: flex;
          align-items: flex-start;
          gap: var(--spacing-2, 8px);
          padding: var(--spacing-2, 8px) 0;
        }

        .detail-bullet {
          width: 6px;
          height: 6px;
          border-radius: var(--radius-full, 9999px);
          background: var(--color-text-tertiary, #94a3b8);
          margin-top: 6px;
          flex-shrink: 0;
        }

        .detail-text {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-secondary, #475569);
          line-height: 1.5;
        }

        @keyframes slideDown {
          from {
            opacity: 0;
            transform: translateY(-8px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        /* Reduced motion */
        @media (prefers-reduced-motion: reduce) {
          .metric-fill {
            transition: none;
          }
          
          .details-content.expanded {
            animation: none;
          }
        }
      </style>
      
      <div class="trust-metrics" role="region" aria-label="Trust Metrics">
        <div class="trust-header">
          <h3 class="trust-title">
            <svg class="trust-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <path d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/>
            </svg>
            Trust Score
          </h3>
          <div class="trust-overall">
            <span class="trust-score">${this.overall}%</span>
            <span class="trust-badge">${overallLabel}</span>
          </div>
        </div>
        
        <div class="metrics-list" role="list">
          ${metrics.map(metric => this.renderMetric(metric)).join('')}
        </div>
        
        <button 
          class="details-toggle" 
          id="details-toggle"
          aria-expanded="${this.isExpanded}"
          aria-controls="details-content"
        >
          ${this.isExpanded ? 'Hide Details' : 'View Details'}
          <svg class="details-icon ${this.isExpanded ? 'expanded' : ''}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path d="M19 9l-7 7-7-7"/>
          </svg>
        </button>
        
        <div 
          class="details-content ${this.isExpanded ? 'expanded' : ''}" 
          id="details-content"
          role="region"
          aria-label="Detailed breakdown"
        >
          ${metrics.map(metric => `
            <div class="detail-item">
              <span class="detail-bullet" style="background: ${getTrustColor(metric.value)}"></span>
              <span class="detail-text">
                <strong>${metric.label}:</strong> ${metric.description} (${metric.value}%)
              </span>
            </div>
          `).join('')}
        </div>
      </div>
    `;
  }

  /**
   * Render individual metric bar
   */
  private renderMetric(metric: TrustMetric): string {
    const color = getTrustColor(metric.value);
    
    return `
      <div class="metric-item" role="listitem">
        <div class="metric-header">
          <span class="metric-label">${metric.label}</span>
          <span class="metric-value" style="color: ${color}">${metric.value}%</span>
        </div>
        <div class="metric-bar" role="progressbar" aria-valuenow="${metric.value}" aria-valuemin="0" aria-valuemax="100" aria-label="${metric.label}">
          <div class="metric-fill" style="width: ${metric.value}%; background: ${color}"></div>
        </div>
      </div>
    `;
  }

  protected attachEventListeners(): void {
    const toggle = this.$('#details-toggle');
    if (toggle) {
      toggle.addEventListener('click', () => {
        this.isExpanded = !this.isExpanded;
        this.emit('expanded-changed', { isExpanded: this.isExpanded });
      });
    }
  }
}

// Register component
defineComponent('alp-trust-metrics', AlpTrustMetrics);

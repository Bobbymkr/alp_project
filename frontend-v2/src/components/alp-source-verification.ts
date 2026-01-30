/**
 * ALP Source Verification Component
 * Displays source trust indicators and verification status
 * Part of Phase 4: Trust & Transparency Layer
 */

import { AlpComponent, defineComponent } from './base';

export type VerificationStatus = 'verified' | 'single' | 'contradictory' | 'unverified';

export interface VerifiedSource {
  id: string;
  title: string;
  url?: string;
  reliability: number;
  type?: 'document' | 'web' | 'database' | 'api';
  lastVerified?: string;
}

export interface SourceVerificationProps {
  sources: VerifiedSource[];
  verificationStatus: VerificationStatus;
  showDetails?: boolean;
}

/**
 * Verification status configurations
 */
const VERIFICATION_CONFIG: Record<VerificationStatus, {
  label: string;
  icon: string;
  color: string;
  bgColor: string;
  description: string;
}> = {
  verified: {
    label: 'Verified',
    icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>`,
    color: '#22c55e',
    bgColor: 'rgba(34, 197, 94, 0.1)',
    description: 'Multiple sources confirm this information'
  },
  single: {
    label: 'Single Source',
    icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>`,
    color: '#3b82f6',
    bgColor: 'rgba(59, 130, 246, 0.1)',
    description: 'Information from one reliable source'
  },
  contradictory: {
    label: 'Contradictory',
    icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>`,
    color: '#f59e0b',
    bgColor: 'rgba(245, 158, 11, 0.1)',
    description: 'Sources provide conflicting information'
  },
  unverified: {
    label: 'Unverified',
    icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>`,
    color: '#94a3b8',
    bgColor: 'rgba(148, 163, 184, 0.1)',
    description: 'Could not verify this information'
  }
} as const;

/**
 * Source type icons
 */
const SOURCE_TYPE_ICONS: Record<string, string> = {
  document: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>`,
  web: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z"/></svg>`,
  database: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/></svg>`,
  api: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"/></svg>`,
  default: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"/></svg>`
} as const;

/**
 * Get trust color for reliability score
 */
function getReliabilityColor(score: number): string {
  if (score >= 80) return '#22c55e';
  if (score >= 60) return '#f59e0b';
  return '#ef4444';
}

/**
 * AlpSourceVerification Component
 * @element alp-source-verification
 * @fires source-clicked - When a source is clicked
 * @fires verify-requested - When verification is requested
 * 
 * @example
 * ```html
 * <alp-source-verification 
 *   verification-status="verified"
 *   sources='[{"id":"1","title":"Doc","reliability":95}]'
 * ></alp-source-verification>
 * ```
 */
export class AlpSourceVerification extends AlpComponent {
  protected initialize(): void {
    this.setProps({
      sources: [],
      verificationStatus: 'unverified',
      showDetails: true
    });
  }

  /**
   * Array of verified sources
   */
  set sources(value: VerifiedSource[]) {
    this.setProp('sources', value);
  }

  get sources(): VerifiedSource[] {
    return this.getProp<VerifiedSource[]>('sources', [])!;
  }

  /**
   * Overall verification status
   */
  set verificationStatus(value: VerificationStatus) {
    this.setProp('verificationStatus', value);
  }

  get verificationStatus(): VerificationStatus {
    return this.getProp<VerificationStatus>('verificationStatus', 'unverified')!;
  }

  /**
   * Whether to show detailed source list
   */
  set showDetails(value: boolean) {
    this.setProp('showDetails', value);
  }

  get showDetails(): boolean {
    return this.getProp<boolean>('showDetails', true)!;
  }

  /**
   * Calculate average reliability across all sources
   */
  get averageReliability(): number {
    if (this.sources.length === 0) return 0;
    const total = this.sources.reduce((sum, s) => sum + s.reliability, 0);
    return Math.round(total / this.sources.length);
  }

  protected render(): void {
    const config = VERIFICATION_CONFIG[this.verificationStatus];
    const sources = this.sources;
    
    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          width: 100%;
        }

        .source-verification {
          background: var(--color-surface, #ffffff);
          border: 1px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-lg, 8px);
          padding: var(--spacing-4, 16px);
          box-shadow: var(--elevation-1, 0 1px 2px 0 rgb(0 0 0 / 0.05));
        }

        .verification-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: var(--spacing-3, 12px);
          padding-bottom: var(--spacing-3, 12px);
          border-bottom: 1px solid var(--color-divider, #f1f5f9);
        }

        .verification-badge {
          display: inline-flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
          padding: var(--spacing-1, 4px) var(--spacing-3, 12px);
          background: ${config.bgColor};
          border: 1px solid ${config.color}40;
          border-radius: var(--radius-full, 9999px);
          font-size: var(--font-size-sm, 0.875rem);
          font-weight: var(--font-weight-semibold, 600);
          color: ${config.color};
        }

        .verification-icon {
          width: 16px;
          height: 16px;
        }

        .verification-description {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-secondary, #475569);
          margin: 0;
        }

        .source-stats {
          display: flex;
          align-items: center;
          gap: var(--spacing-4, 16px);
          margin-bottom: var(--spacing-3, 12px);
        }

        .stat-item {
          display: flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-secondary, #475569);
        }

        .stat-value {
          font-weight: var(--font-weight-semibold, 600);
          color: var(--color-text-primary, #0f172a);
        }

        .sources-list {
          display: flex;
          flex-direction: column;
          gap: var(--spacing-2, 8px);
        }

        .source-item {
          display: flex;
          align-items: center;
          gap: var(--spacing-3, 12px);
          padding: var(--spacing-2, 8px) var(--spacing-3, 12px);
          background: var(--color-background, #f8fafc);
          border: 1px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-md, 6px);
          text-decoration: none;
          transition: all var(--motion-duration-fast, 100ms) ease;
          cursor: pointer;
        }

        .source-item:hover {
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
          border-color: var(--color-primary, #2563eb);
          transform: translateX(4px);
        }

        .source-item:focus {
          outline: 2px solid var(--color-focus, rgba(37, 99, 235, 0.2));
          outline-offset: 2px;
        }

        .source-icon {
          width: 20px;
          height: 20px;
          color: var(--color-text-tertiary, #94a3b8);
          flex-shrink: 0;
        }

        .source-info {
          flex: 1;
          min-width: 0;
        }

        .source-title {
          font-size: var(--font-size-sm, 0.875rem);
          font-weight: var(--font-weight-medium, 500);
          color: var(--color-text-primary, #0f172a);
          margin: 0;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }

        .source-meta {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
          margin-top: var(--spacing-0\.5, 2px);
        }

        .source-type {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-tertiary, #94a3b8);
          text-transform: capitalize;
        }

        .source-verified-date {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .source-reliability {
          display: flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          flex-shrink: 0;
        }

        .reliability-indicator {
          width: 8px;
          height: 8px;
          border-radius: var(--radius-full, 9999px);
        }

        .reliability-score {
          font-size: var(--font-size-xs, 0.75rem);
          font-weight: var(--font-weight-semibold, 600);
        }

        .verify-button {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: var(--spacing-2, 8px);
          width: 100%;
          margin-top: var(--spacing-3, 12px);
          padding: var(--spacing-2, 8px) var(--spacing-4, 16px);
          background: transparent;
          border: 1px dashed var(--color-border, #e2e8f0);
          border-radius: var(--radius-md, 6px);
          font-size: var(--font-size-sm, 0.875rem);
          color: var(--color-text-secondary, #475569);
          cursor: pointer;
          transition: all var(--motion-duration-fast, 100ms) ease;
        }

        .verify-button:hover {
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
          border-color: var(--color-primary, #2563eb);
          color: var(--color-primary, #2563eb);
        }

        .verify-button:focus {
          outline: 2px solid var(--color-focus, rgba(37, 99, 235, 0.2));
          outline-offset: 2px;
        }

        .verify-icon {
          width: 16px;
          height: 16px;
        }

        .empty-state {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          padding: var(--spacing-6, 24px);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .empty-icon {
          width: 32px;
          height: 32px;
          margin-bottom: var(--spacing-2, 8px);
          opacity: 0.5;
        }

        .empty-text {
          font-size: var(--font-size-sm, 0.875rem);
          margin: 0;
        }

        /* Reduced motion */
        @media (prefers-reduced-motion: reduce) {
          .source-item:hover {
            transform: none;
          }
        }
      </style>
      
      <div class="source-verification" role="region" aria-label="Source Verification">
        <div class="verification-header">
          <span 
            class="verification-badge" 
            style="background: ${config.bgColor}; border-color: ${config.color}40; color: ${config.color}"
          >
            <span class="verification-icon" aria-hidden="true">
              ${config.icon}
            </span>
            ${config.label}
          </span>
          <p class="verification-description">${config.description}</p>
        </div>
        
        <div class="source-stats">
          <span class="stat-item">
            <span class="stat-value">${sources.length}</span> sources
          </span>
          <span class="stat-item">
            Avg reliability: <span class="stat-value" style="color: ${getReliabilityColor(this.averageReliability)}">${this.averageReliability}%</span>
          </span>
        </div>
        
        ${this.showDetails ? `
          <div class="sources-list" role="list">
            ${sources.length === 0 
              ? `
                <div class="empty-state">
                  <svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                    <path d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                  </svg>
                  <p class="empty-text">No sources available</p>
                </div>
              `
              : sources.map(source => this.renderSource(source)).join('')
            }
          </div>
          
          ${this.verificationStatus !== 'verified' ? `
            <button class="verify-button" id="verify-btn" aria-label="Request source verification">
              <svg class="verify-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
              </svg>
              Verify Sources
            </button>
          ` : ''}
        ` : ''}
      </div>
    `;
  }

  /**
   * Render individual source item
   */
  private renderSource(source: VerifiedSource): string {
    const icon = SOURCE_TYPE_ICONS[source.type || 'default'] || SOURCE_TYPE_ICONS.default;
    const reliabilityColor = getReliabilityColor(source.reliability);
    const typeLabel = source.type || 'source';
    
    const href = source.url ? `href="${source.url}" target="_blank" rel="noopener"` : '';
    const tag = source.url ? 'a' : 'div';
    
    return `
      <${tag} 
        class="source-item" 
        role="listitem"
        data-source-id="${source.id}"
        ${href}
        tabindex="0"
      >
        <span class="source-icon" aria-hidden="true">
          ${icon}
        </span>
        <div class="source-info">
          <p class="source-title">${source.title}</p>
          <div class="source-meta">
            <span class="source-type">${typeLabel}</span>
            ${source.lastVerified ? `
              <span class="source-verified-date">Verified ${this.formatDate(source.lastVerified)}</span>
            ` : ''}
          </div>
        </div>
        <div class="source-reliability" aria-label="Reliability: ${source.reliability}%">
          <span class="reliability-indicator" style="background: ${reliabilityColor}"></span>
          <span class="reliability-score" style="color: ${reliabilityColor}">${source.reliability}%</span>
        </div>
      </${tag}>
    `;
  }

  /**
   * Format date string for display
   */
  private formatDate(dateString: string): string {
    try {
      const date = new Date(dateString);
      const now = new Date();
      const diff = now.getTime() - date.getTime();
      const days = Math.floor(diff / (1000 * 60 * 60 * 24));
      
      if (days === 0) return 'today';
      if (days === 1) return 'yesterday';
      if (days < 7) return `${days} days ago`;
      if (days < 30) return `${Math.floor(days / 7)} weeks ago`;
      return date.toLocaleDateString();
    } catch {
      return dateString;
    }
  }

  protected attachEventListeners(): void {
    // Source click events
    const sourceItems = this.$$('.source-item');
    sourceItems.forEach(item => {
      item.addEventListener('click', (e) => {
        const id = (e.currentTarget as HTMLElement).getAttribute('data-source-id');
        if (id) {
          this.emit('source-clicked', { sourceId: id });
        }
      });
    });

    // Verify button
    const verifyBtn = this.$('#verify-btn');
    if (verifyBtn) {
      verifyBtn.addEventListener('click', () => {
        this.emit('verify-requested', { sources: this.sources });
      });
    }
  }
}

// Register component
defineComponent('alp-source-verification', AlpSourceVerification);

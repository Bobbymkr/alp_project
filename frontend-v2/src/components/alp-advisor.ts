/**
 * ALP Advisory Component
 * Visualizes 3-tier analysis output with progressive disclosure and dynamic confidence grading.
 * Displays "Verified Evidence" (Green), "Inferred Claims" (Blue), and "Unknown Gaps" (Amber).
 */

import { AlpComponent, defineComponent } from './base';
import { encodeHtml } from '../core/security/index';

export interface AdvisoryData {
    claim: string;
    evaluation_tier: 'Evidence Based' | 'Inferred' | 'Unknown';
    conclusion: string;
    evidence: string[];
}

export class AlpAdvisor extends AlpComponent {
    protected initialize(): void {
        this.setProps({
            data: null,
            expanded: false
        });
    }

    set data(value: AdvisoryData | null) {
        this.setProp('data', value);
    }

    get data(): AdvisoryData | null {
        return this.getProp<AdvisoryData | null>('data', null)!;
    }

    set expanded(value: boolean) {
        this.setProp('expanded', value);
    }

    get expanded(): boolean {
        return this.getProp<boolean>('expanded', false)!;
    }

    protected onPropChange(key: string, newValue: unknown, oldValue: unknown): void {
        if (key === 'expanded' && this.componentConnected) {
            this.toggleExpansionUI();
        } else {
            super.onPropChange(key, newValue, oldValue);
        }
    }

    protected bindEvents(): void {
        const headerRow = this.shadow.querySelector('.advisor__header-row');
        if (headerRow) {
            this.attachListener(headerRow, 'click', () => {
                this.expanded = !this.expanded;
            });
        }

        const actionBtn = this.shadow.querySelector('.advisor__action-btn');
        if (actionBtn) {
            this.attachListener(actionBtn, 'click', (e) => {
                e.stopPropagation();
                this.dispatchCustomEvent('advisory-action', { claim: this.data?.claim });
            });
        }
    }

    private toggleExpansionUI(): void {
        const container = this.shadow.querySelector('.advisor__container');
        const toggleIcon = this.shadow.querySelector('.advisor__toggle-icon');
        const content = this.shadow.querySelector('.advisor__content');

        if (container && toggleIcon && content) {
            if (this.expanded) {
                container.classList.add('advisor__container--expanded');
                toggleIcon.classList.add('advisor__toggle-icon--expanded');
                content.classList.add('advisor__content--visible');
            } else {
                container.classList.remove('advisor__container--expanded');
                toggleIcon.classList.remove('advisor__toggle-icon--expanded');
                content.classList.remove('advisor__content--visible');
            }
        }
    }

    protected render(): void {
        const data = this.data;

        if (!data) {
            this.shadow.innerHTML = '';
            return;
        }

        const tierClass = this.getTierClass(data.evaluation_tier);
        const tierIcon = this.getTierIcon(data.evaluation_tier);
        const isUnknown = data.evaluation_tier === 'Unknown';

        this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          width: 100%;
          margin-bottom: var(--spacing-4, 16px);
          font-family: inherit;
        }

        .advisor__container {
          background: var(--color-surface, #ffffff);
          border: 1px solid var(--color-border, #e2e8f0);
          border-left: 4px solid var(--tier-color, #94a3b8);
          border-radius: var(--radius-lg, 8px);
          overflow: hidden;
          transition: all 0.2s ease-in-out;
          box-shadow: 0 1px 2px 0 rgb(0 0 0 / 0.05);
        }

        .advisor__container:hover {
          box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
        }

        .advisor__container--evidence {
          --tier-color: var(--color-success, #22c55e);
          --tier-bg: rgba(34, 197, 94, 0.05);
        }

        .advisor__container--inferred {
          --tier-color: var(--color-info, #3b82f6);
          --tier-bg: rgba(59, 130, 246, 0.05);
          /* Dashed border effect on left side */
          border-left-style: dashed;
        }

        .advisor__container--unknown {
          --tier-color: var(--color-warning, #f59e0b);
          --tier-bg: rgba(245, 158, 11, 0.05);
        }

        .advisor__header-row {
          display: flex;
          align-items: flex-start;
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          background: var(--tier-bg);
          cursor: pointer;
          user-select: none;
        }

        .advisor__icon {
          flex-shrink: 0;
          width: 20px;
          height: 20px;
          color: var(--tier-color);
          margin-right: var(--spacing-3, 12px);
          margin-top: 2px;
        }

        .advisor__header-content {
          flex: 1;
        }

        .advisor__tier-label {
          font-size: 0.75rem;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.05em;
          color: var(--tier-color);
          margin-bottom: 4px;
        }

        .advisor__conclusion {
          font-size: var(--font-size-base, 1rem);
          font-weight: 500;
          color: var(--color-text-primary, #0f172a);
          line-height: 1.4;
          margin: 0;
        }

        .advisor__container--inferred .advisor__conclusion {
          /* Dynamic confidence grading: slightly translucent for inferred */
          color: var(--color-text-secondary, #475569);
          font-weight: 400;
        }

        .advisor__toggle-icon {
          flex-shrink: 0;
          width: 20px;
          height: 20px;
          color: var(--color-text-tertiary, #94a3b8);
          transition: transform 0.2s ease;
          margin-left: var(--spacing-3, 12px);
        }

        .advisor__toggle-icon--expanded {
          transform: rotate(180deg);
        }

        .advisor__content {
          display: none;
          padding: 0 var(--spacing-4, 16px) var(--spacing-4, 16px) 48px;
          border-top: 1px solid transparent;
        }

        .advisor__content--visible {
          display: block;
          animation: slideDown 0.2s ease-out forwards;
        }

        .advisor__claim {
          font-size: var(--font-size-sm, 0.875rem);
          color: var(--color-text-secondary, #475569);
          font-style: italic;
          margin-bottom: var(--spacing-3, 12px);
          padding-left: var(--spacing-2, 8px);
          border-left: 2px solid var(--color-border, #e2e8f0);
        }

        .advisor__evidence-list {
          margin: 0;
          padding-left: var(--spacing-4, 16px);
          font-size: var(--font-size-sm, 0.875rem);
          color: var(--color-text-secondary, #475569);
        }

        .advisor__evidence-item {
          margin-bottom: var(--spacing-2, 8px);
          line-height: 1.5;
        }

        .advisor__action-container {
          margin-top: var(--spacing-3, 12px);
        }

        .advisor__action-btn {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 6px 12px;
          background: var(--tier-color);
          color: white;
          border: none;
          border-radius: var(--radius-md, 6px);
          font-size: 0.75rem;
          font-weight: 600;
          cursor: pointer;
          transition: opacity 0.2s ease;
        }

        .advisor__action-btn:hover {
          opacity: 0.9;
        }

        @keyframes slideDown {
          from {
            opacity: 0;
            transform: translateY(-4px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
      </style>

      <div class="advisor__container ${tierClass} ${this.expanded ? 'advisor__container--expanded' : ''}">
        <div class="advisor__header-row">
          <div class="advisor__icon">${tierIcon}</div>
          <div class="advisor__header-content">
            <div class="advisor__tier-label">${encodeHtml(data.evaluation_tier)}</div>
            <p class="advisor__conclusion">${encodeHtml(data.conclusion)}</p>
          </div>
          <svg class="advisor__toggle-icon ${this.expanded ? 'advisor__toggle-icon--expanded' : ''}" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
          </svg>
        </div>
        
        <div class="advisor__content ${this.expanded ? 'advisor__content--visible' : ''}">
          <div class="advisor__claim">Original Claim: "${encodeHtml(data.claim)}"</div>
          
          <ul class="advisor__evidence-list">
            ${data.evidence.map(item => `
              <li class="advisor__evidence-item">${encodeHtml(item)}</li>
            `).join('')}
          </ul>

          ${isUnknown ? `
            <div class="advisor__action-container">
              <button class="advisor__action-btn">
                <svg width="14" height="14" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
                Autonomous Search & Learn
              </button>
            </div>
          ` : ''}
        </div>
      </div>
    `;

        // We bind events here because innerHTML replaced everything
        this.bindEvents();
    }

    private getTierClass(tier: string): string {
        switch (tier) {
            case 'Evidence Based': return 'advisor__container--evidence';
            case 'Inferred': return 'advisor__container--inferred';
            case 'Unknown': return 'advisor__container--unknown';
            default: return '';
        }
    }

    private getTierIcon(tier: string): string {
        switch (tier) {
            case 'Evidence Based':
                return `<svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>`;
            case 'Inferred':
                return `<svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>`;
            case 'Unknown':
                return `<svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg>`;
            default:
                return `<svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>`;
        }
    }
}

// Register the component
defineComponent('alp-advisor', AlpAdvisor);

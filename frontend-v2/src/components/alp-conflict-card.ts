/**
 * ALP Conflict Card Component
 * Displays opposing arguments (Pro vs Con) with consensus score visualization
 */

import { AlpComponent, defineComponent } from './base';
import type { ConflictData, PerspectiveSource } from '../core/types/perspective';

export interface ConflictCardProps {
  conflict: ConflictData;
  expanded?: boolean;
  showSources?: boolean;
}

export class AlpConflictCard extends AlpComponent {
  private static readonly CONFLICT_THRESHOLD = 0.5;
  private static readonly AGREEMENT_THRESHOLD = 0.8;

  protected initialize(): void {
    this.setProps({
      conflict: null as unknown as ConflictData,
      expanded: false,
      showSources: true,
    });
  }

  set conflict(value: ConflictData) {
    this.setProp('conflict', value);
  }

  get conflict(): ConflictData {
    return this.getProp<ConflictData>('conflict')!;
  }

  set expanded(value: boolean) {
    this.setProp('expanded', value);
  }

  get expanded(): boolean {
    return this.getProp<boolean>('expanded', false)!;
  }

  set showSources(value: boolean) {
    this.setProp('showSources', value);
  }

  get showSources(): boolean {
    return this.getProp<boolean>('showSources', true)!;
  }

  private getConflictStatus(score: number): { label: string; color: string; icon: string } {
    if (score >= AlpConflictCard.AGREEMENT_THRESHOLD) {
      return { label: 'Agreement', color: 'var(--color-success, #22c55e)', icon: '✓' };
    }
    if (score <= AlpConflictCard.CONFLICT_THRESHOLD) {
      return { label: 'Conflict', color: 'var(--color-error, #ef4444)', icon: '⚠' };
    }
    return { label: 'Debate', color: 'var(--color-warning, #f59e0b)', icon: '⚖' };
  }

  private renderSource(source: PerspectiveSource, perspective: 'pro' | 'con'): string {
    const color = perspective === 'pro' ? 'var(--color-success, #22c55e)' : 'var(--color-error, #ef4444)';
    return `
      <div class="source-item">
        <span class="source-badge" style="background: ${color}20; color: ${color};">${perspective}</span>
        <span class="source-file">${source.file}</span>
        <span class="source-page">p.${source.page}</span>
        <span class="source-similarity">${Math.round(source.similarity * 100)}% match</span>
      </div>
    `;
  }

  private toggleExpanded(): void {
    this.expanded = !this.expanded;
    this.emit('toggle', { expanded: this.expanded, conflictId: this.conflict.cluster_id });
  }

  protected attachEventListeners(): void {
    const header = this.$('.conflict-header');
    if (header) {
      header.addEventListener('click', () => this.toggleExpanded());
    }
  }

  protected render(): void {
    const conflict = this.conflict;
    if (!conflict) {
      this.shadow.innerHTML = '<div class="empty">No conflict data</div>';
      return;
    }

    const status = this.getConflictStatus(conflict.consensus_score);
    const consensusPercent = Math.round(conflict.consensus_score * 100);
    const proStrength = conflict.pro_strength || conflict.pro_confidence || 0;
    const conStrength = conflict.con_strength || conflict.con_confidence || 0;
    const expanded = this.expanded;

    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          background: var(--color-surface, #ffffff);
          border-radius: var(--radius-lg, 8px);
          border: 1px solid var(--color-border, #e2e8f0);
          overflow: hidden;
          transition: box-shadow 150ms ease-out;
        }

        :host(:hover) {
          box-shadow: var(--elevation-2, 0 1px 3px 0 rgb(0 0 0 / 0.1));
        }

        .conflict-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          cursor: pointer;
          background: var(--color-background, #f8fafc);
          border-bottom: 1px solid var(--color-border, #e2e8f0);
        }

        .conflict-header:hover {
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
        }

        .conflict-title {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
        }

        .conflict-icon {
          font-size: 1.125rem;
        }

        .conflict-topic {
          font-weight: 600;
          font-size: 0.875rem;
          color: var(--color-text-primary, #0f172a);
        }

        .conflict-status {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
        }

        .status-badge {
          font-size: 0.625rem;
          font-weight: 600;
          text-transform: uppercase;
          letter-spacing: 0.05em;
          padding: 4px 8px;
          border-radius: var(--radius-full, 9999px);
          background: ${status.color}20;
          color: ${status.color};
        }

        .consensus-meter {
          display: flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
        }

        .consensus-bar {
          width: 60px;
          height: 4px;
          background: var(--color-elevated, #f1f5f9);
          border-radius: 2px;
          overflow: hidden;
        }

        .consensus-fill {
          height: 100%;
          background: ${status.color};
          transition: width 300ms ease-out;
        }

        .consensus-value {
          font-size: 0.625rem;
          font-weight: 600;
          color: ${status.color};
          min-width: 2rem;
        }

        .expand-icon {
          font-size: 0.75rem;
          color: var(--color-text-tertiary, #94a3b8);
          transition: transform 150ms ease-out;
        }

        :host([expanded]) .expand-icon {
          transform: rotate(180deg);
        }

        .conflict-body {
          padding: var(--spacing-4, 16px);
          display: none;
          animation: slideDown 150ms ease-out;
        }

        :host([expanded]) .conflict-body {
          display: block;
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

        .arguments-grid {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: var(--spacing-4, 16px);
        }

        .argument-column {
          padding: var(--spacing-3, 12px);
          border-radius: var(--radius-md, 6px);
        }

        .argument-column--pro {
          background: var(--color-success, #22c55e)08;
          border-left: 3px solid var(--color-success, #22c55e);
        }

        .argument-column--con {
          background: var(--color-error, #ef4444)08;
          border-left: 3px solid var(--color-error, #ef4444);
        }

        .argument-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: var(--spacing-2, 8px);
        }

        .argument-label {
          font-weight: 600;
          font-size: 0.75rem;
          text-transform: uppercase;
          letter-spacing: 0.05em;
        }

        .argument-column--pro .argument-label {
          color: var(--color-success, #22c55e);
        }

        .argument-column--con .argument-label {
          color: var(--color-error, #ef4444);
        }

        .argument-strength {
          font-size: 0.625rem;
          color: var(--color-text-tertiary, #94a3b8);
        }

        .chunk-count {
          font-size: 0.75rem;
          color: var(--color-text-secondary, #475569);
          line-height: 1.5;
        }

        .sources-section {
          margin-top: var(--spacing-4, 16px);
          padding-top: var(--spacing-3, 12px);
          border-top: 1px solid var(--color-divider, #f1f5f9);
        }

        .sources-title {
          font-size: 0.75rem;
          font-weight: 600;
          color: var(--color-text-secondary, #475569);
          margin-bottom: var(--spacing-2, 8px);
        }

        .source-item {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
          padding: var(--spacing-1, 4px) 0;
          font-size: 0.75rem;
        }

        .source-badge {
          font-size: 0.5rem;
          font-weight: 600;
          text-transform: uppercase;
          padding: 2px 4px;
          border-radius: var(--radius-sm, 2px);
        }

        .source-file {
          color: var(--color-text-primary, #0f172a);
          flex: 1;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }

        .source-page, .source-similarity {
          color: var(--color-text-tertiary, #94a3b8);
          font-size: 0.625rem;
        }

        .empty {
          padding: var(--spacing-4, 16px);
          text-align: center;
          color: var(--color-text-tertiary, #94a3b8);
          font-size: 0.875rem;
        }

        @media (max-width: 640px) {
          .arguments-grid {
            grid-template-columns: 1fr;
          }
        }
      </style>

      <div class="conflict-header" role="button" tabindex="0" aria-expanded="${expanded}">
        <div class="conflict-title">
          <span class="conflict-icon">${status.icon}</span>
          <span class="conflict-topic">${conflict.topic}</span>
        </div>
        <div class="conflict-status">
          <span class="status-badge">${status.label}</span>
          <div class="consensus-meter">
            <div class="consensus-bar">
              <div class="consensus-fill" style="width: ${consensusPercent}%;"></div>
            </div>
            <span class="consensus-value">${consensusPercent}%</span>
          </div>
          <span class="expand-icon">${expanded ? '▲' : '▼'}</span>
        </div>
      </div>

      <div class="conflict-body">
        <div class="arguments-grid">
          <div class="argument-column argument-column--pro">
            <div class="argument-header">
              <span class="argument-label">Supporting</span>
              <span class="argument-strength">${Math.round(proStrength * 100)}% confidence</span>
            </div>
            <div class="chunk-count">
              ${conflict.pro_chunks?.length || 0} supporting arguments found
            </div>
          </div>
          <div class="argument-column argument-column--con">
            <div class="argument-header">
              <span class="argument-label">Opposing</span>
              <span class="argument-strength">${Math.round(conStrength * 100)}% confidence</span>
            </div>
            <div class="chunk-count">
              ${conflict.con_chunks?.length || 0} opposing arguments found
            </div>
          </div>
        </div>

        ${
          this.showSources && conflict.sources?.length
            ? `
          <div class="sources-section">
            <div class="sources-title">Sources</div>
            ${conflict.sources.map((s) => this.renderSource(s, s.perspective as 'pro' | 'con')).join('')}
          </div>
        `
            : ''
        }
      </div>
    `;

    if (expanded) {
      this.setAttribute('expanded', '');
    } else {
      this.removeAttribute('expanded');
    }
  }
}

defineComponent('alp-conflict-card', AlpConflictCard);
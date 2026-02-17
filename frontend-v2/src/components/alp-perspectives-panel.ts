/**
 * ALP Perspectives Panel Component
 * Sidebar panel displaying all perspectives for a response with filtering and navigation
 */

import { AlpComponent, defineComponent } from './base';
import type {
  PerspectiveChatResponse,
  PerspectiveChunk,
  PerspectiveType,
  ConflictData,
} from '../core/types/perspective';
import { getPerspectiveColor, getPerspectiveLabel } from '../core/types/perspective';

export type PerspectiveFilter = 'all' | 'pro' | 'con' | 'neutral' | 'conflicts';

export interface PerspectivesPanelProps {
  data: PerspectiveChatResponse | null;
  activeFilter: PerspectiveFilter;
  collapsed: boolean;
}

export class AlpPerspectivesPanel extends AlpComponent {
  protected initialize(): void {
    this.setProps({
      data: null,
      activeFilter: 'all',
      collapsed: false,
    });
  }

  set data(value: PerspectiveChatResponse | null) {
    this.setProp('data', value);
  }

  get data(): PerspectiveChatResponse | null {
    return this.getProp<PerspectiveChatResponse | null>('data', null)!;
  }

  set activeFilter(value: PerspectiveFilter) {
    this.setProp('activeFilter', value);
  }

  get activeFilter(): PerspectiveFilter {
    return this.getProp<PerspectiveFilter>('activeFilter', 'all')!;
  }

  set collapsed(value: boolean) {
    this.setProp('collapsed', value);
  }

  get collapsed(): boolean {
    return this.getProp<boolean>('collapsed', false)!;
  }

  private getFilterCounts(): Record<PerspectiveFilter, number> {
    const data = this.data;
    if (!data) {
      return { all: 0, pro: 0, con: 0, neutral: 0, conflicts: 0 };
    }

    const pro = data.perspectives.pro?.length || 0;
    const con = data.perspectives.con?.length || 0;
    const neutral = data.perspectives.neutral?.length || 0;
    const conflicts = data.conflicts?.length || 0;

    return {
      all: pro + con + neutral,
      pro,
      con,
      neutral,
      conflicts,
    };
  }

  private renderFilterTab(filter: PerspectiveFilter, count: number): string {
    const isActive = this.activeFilter === filter;
    return `
      <button class="filter-tab ${isActive ? 'active' : ''}" data-filter="${filter}">
        <span class="filter-label">${filter === 'all' ? 'All' : filter.charAt(0).toUpperCase() + filter.slice(1)}</span>
        <span class="filter-count">${count}</span>
      </button>
    `;
  }

  private renderPerspectiveChunk(chunk: PerspectiveChunk, index: number, type: PerspectiveType): string {
    const color = getPerspectiveColor(type);

    return `
      <div class="perspective-chunk" data-index="${index}">
        <div class="chunk-header">
          <span class="chunk-perspective" style="background: ${color}20; color: ${color};">
            ${getPerspectiveLabel(type)}
          </span>
          <alp-confidence-bar confidence="${chunk.confidence}" size="sm" show-label="false"></alp-confidence-bar>
        </div>
        <div class="chunk-content">${chunk.content.substring(0, 200)}${chunk.content.length > 200 ? '...' : ''}</div>
        <div class="chunk-meta">
          <span class="chunk-source">${chunk.source}</span>
          ${chunk.topics?.length ? `<span class="chunk-topics">${chunk.topics.slice(0, 3).join(', ')}</span>` : ''}
        </div>
      </div>
    `;
  }

  private renderConflicts(conflicts: ConflictData[]): string {
    if (!conflicts.length) {
      return '<div class="empty-state">No conflicts detected</div>';
    }

    return conflicts
      .map(
        (conflict, index) => `
      <alp-conflict-card conflict="${encodeURIComponent(JSON.stringify(conflict))}" data-index="${index}"></alp-conflict-card>
    `
      )
      .join('');
  }

  private handleFilterClick(event: Event): void {
    const target = event.target as HTMLElement;
    const tab = target.closest('.filter-tab') as HTMLElement;
    if (tab) {
      const filter = tab.dataset.filter as PerspectiveFilter;
      this.activeFilter = filter;
      this.emit('filter-change', { filter });
    }
  }

  private handleChunkClick(event: Event): void {
    const target = event.target as HTMLElement;
    const chunk = target.closest('.perspective-chunk') as HTMLElement;
    if (chunk) {
      const index = parseInt(chunk.dataset.index || '0', 10);
      this.emit('chunk-select', { index });
    }
  }

  protected attachEventListeners(): void {
    const filterTabs = this.$$('.filter-tab');
    filterTabs.forEach((tab) => {
      tab.addEventListener('click', (e) => this.handleFilterClick(e));
    });

    const chunks = this.$$('.perspective-chunk');
    chunks.forEach((chunk) => {
      chunk.addEventListener('click', (e) => this.handleChunkClick(e));
    });

    const collapseBtn = this.$('.collapse-btn');
    if (collapseBtn) {
      collapseBtn.addEventListener('click', () => {
        this.collapsed = !this.collapsed;
        this.emit('toggle-collapse', { collapsed: this.collapsed });
      });
    }
  }

  protected render(): void {
    const data = this.data;
    const counts = this.getFilterCounts();
    const collapsed = this.collapsed;

    if (collapsed) {
      this.shadow.innerHTML = `
        <style>
          :host {
            display: flex;
            flex-direction: column;
            background: var(--color-surface, #ffffff);
            border-left: 1px solid var(--color-border, #e2e8f0);
            width: 48px;
            transition: width 200ms ease-out;
          }
          .collapsed-content {
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: var(--spacing-3, 12px) var(--spacing-1, 4px);
            gap: var(--spacing-3, 12px);
          }
          .expand-btn {
            width: 32px;
            height: 32px;
            border-radius: var(--radius-md, 6px);
            border: none;
            background: var(--color-elevated, #f1f5f9);
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--color-text-secondary, #475569);
            transition: background 150ms ease-out;
          }
          .expand-btn:hover {
            background: var(--color-hover, rgba(37, 99, 235, 0.08));
          }
          .icon-pro { color: var(--color-success, #22c55e); }
          .icon-con { color: var(--color-error, #ef4444); }
          .icon-conflict { color: var(--color-warning, #f59e0b); }
        </style>
        <div class="collapsed-content">
          <button class="expand-btn" title="Expand panel">▶</button>
          <span class="icon-pro" title="${counts.pro} Pro">+${counts.pro}</span>
          <span class="icon-con" title="${counts.con} Con">-${counts.con}</span>
          <span class="icon-conflict" title="${counts.conflicts} Conflicts">⚠${counts.conflicts}</span>
        </div>
      `;
      return;
    }

    const hasData = data && (counts.all > 0 || counts.conflicts > 0);

    this.shadow.innerHTML = `
      <style>
        :host {
          display: flex;
          flex-direction: column;
          background: var(--color-surface, #ffffff);
          border-left: 1px solid var(--color-border, #e2e8f0);
          width: 320px;
          height: 100%;
          overflow: hidden;
          transition: width 200ms ease-out;
        }

        .panel-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          border-bottom: 1px solid var(--color-divider, #f1f5f9);
          background: var(--color-background, #f8fafc);
        }

        .panel-title {
          font-weight: 600;
          font-size: 0.875rem;
          color: var(--color-text-primary, #0f172a);
        }

        .collapse-btn {
          width: 24px;
          height: 24px;
          border-radius: var(--radius-sm, 2px);
          border: none;
          background: transparent;
          cursor: pointer;
          color: var(--color-text-tertiary, #94a3b8);
          transition: all 150ms ease-out;
        }

        .collapse-btn:hover {
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
          color: var(--color-text-secondary, #475569);
        }

        .synthesis-section {
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          background: var(--color-background, #f8fafc);
          border-bottom: 1px solid var(--color-divider, #f1f5f9);
        }

        .synthesis-label {
          font-size: 0.625rem;
          font-weight: 600;
          text-transform: uppercase;
          letter-spacing: 0.05em;
          color: var(--color-text-tertiary, #94a3b8);
          margin-bottom: var(--spacing-1, 4px);
        }

        .synthesis-text {
          font-size: 0.8125rem;
          line-height: 1.5;
          color: var(--color-text-primary, #0f172a);
        }

        .dominant-badge {
          display: inline-flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          margin-top: var(--spacing-2, 8px);
          padding: 4px 8px;
          border-radius: var(--radius-full, 9999px);
          font-size: 0.625rem;
          font-weight: 600;
          text-transform: uppercase;
        }

        .confidence-summary {
          display: flex;
          align-items: center;
          gap: var(--spacing-3, 12px);
          padding: var(--spacing-2, 8px) var(--spacing-4, 16px);
          background: var(--color-elevated, #f1f5f9);
          border-bottom: 1px solid var(--color-divider, #f1f5f9);
        }

        .confidence-item {
          display: flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          font-size: 0.75rem;
        }

        .confidence-item--pro { color: var(--color-success, #22c55e); }
        .confidence-item--con { color: var(--color-error, #ef4444); }

        .filter-tabs {
          display: flex;
          padding: var(--spacing-2, 8px) var(--spacing-3, 12px);
          gap: var(--spacing-1, 4px);
          border-bottom: 1px solid var(--color-divider, #f1f5f9);
          overflow-x: auto;
        }

        .filter-tab {
          display: flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          padding: var(--spacing-1, 4px) var(--spacing-2, 8px);
          border-radius: var(--radius-md, 6px);
          border: none;
          background: transparent;
          cursor: pointer;
          font-size: 0.75rem;
          font-weight: 500;
          color: var(--color-text-secondary, #475569);
          transition: all 150ms ease-out;
          white-space: nowrap;
        }

        .filter-tab:hover {
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
        }

        .filter-tab.active {
          background: var(--color-primary, #2563eb);
          color: var(--color-text-inverse, #ffffff);
        }

        .filter-count {
          font-size: 0.625rem;
          opacity: 0.8;
        }

        .filter-tab.active .filter-count {
          opacity: 1;
        }

        .panel-content {
          flex: 1;
          overflow-y: auto;
          padding: var(--spacing-3, 12px);
          display: flex;
          flex-direction: column;
          gap: var(--spacing-3, 12px);
        }

        .perspective-chunk {
          padding: var(--spacing-2, 8px) var(--spacing-3, 12px);
          border-radius: var(--radius-md, 6px);
          background: var(--color-background, #f8fafc);
          border: 1px solid var(--color-border, #e2e8f0);
          cursor: pointer;
          transition: all 150ms ease-out;
        }

        .perspective-chunk:hover {
          border-color: var(--color-primary, #2563eb);
          box-shadow: var(--elevation-1, 0 1px 2px 0 rgb(0 0 0 / 0.05));
        }

        .chunk-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: var(--spacing-1, 4px);
        }

        .chunk-perspective {
          font-size: 0.5rem;
          font-weight: 600;
          text-transform: uppercase;
          letter-spacing: 0.05em;
          padding: 2px 6px;
          border-radius: var(--radius-sm, 2px);
        }

        .chunk-content {
          font-size: 0.8125rem;
          line-height: 1.5;
          color: var(--color-text-primary, #0f172a);
          margin-bottom: var(--spacing-2, 8px);
        }

        .chunk-meta {
          display: flex;
          align-items: center;
          justify-content: space-between;
          font-size: 0.625rem;
          color: var(--color-text-tertiary, #94a3b8);
        }

        .empty-state {
          text-align: center;
          padding: var(--spacing-6, 24px);
          color: var(--color-text-tertiary, #94a3b8);
          font-size: 0.875rem;
        }

        .empty-state-icon {
          font-size: 2rem;
          margin-bottom: var(--spacing-2, 8px);
        }
      </style>

      <div class="panel-header">
        <span class="panel-title">Perspectives</span>
        <button class="collapse-btn" title="Collapse panel">◀</button>
      </div>

      ${
        hasData && data.synthesis
          ? `
        <div class="synthesis-section">
          <div class="synthesis-label">Synthesis</div>
          <div class="synthesis-text">${data.synthesis.substring(0, 150)}${data.synthesis.length > 150 ? '...' : ''}</div>
          <div class="dominant-badge" style="background: ${getPerspectiveColor(data.dominant_perspective)}20; color: ${getPerspectiveColor(data.dominant_perspective)};">
            Dominant: ${getPerspectiveLabel(data.dominant_perspective)}
          </div>
        </div>
        <div class="confidence-summary">
          ${data.confidences.pro ? `<div class="confidence-item confidence-item--pro">Pro: ${Math.round(data.confidences.pro * 100)}%</div>` : ''}
          ${data.confidences.con ? `<div class="confidence-item confidence-item--con">Con: ${Math.round(data.confidences.con * 100)}%</div>` : ''}
        </div>
      `
          : ''
      }

      <div class="filter-tabs">
        ${this.renderFilterTab('all', counts.all)}
        ${this.renderFilterTab('pro', counts.pro)}
        ${this.renderFilterTab('con', counts.con)}
        ${this.renderFilterTab('neutral', counts.neutral)}
        ${this.renderFilterTab('conflicts', counts.conflicts)}
      </div>

      <div class="panel-content">
        ${
          !hasData
            ? `
          <div class="empty-state">
            <div class="empty-state-icon">📊</div>
            <div>No perspectives available</div>
            <div style="font-size: 0.75rem; margin-top: 8px;">Ask a question to see multi-perspective analysis</div>
          </div>
        `
            : ''
        }
        ${
          hasData && this.activeFilter === 'conflicts'
            ? this.renderConflicts(data.conflicts)
            : ''
        }
        ${
          hasData && this.activeFilter !== 'conflicts'
            ? this.renderPerspectives()
            : ''
        }
      </div>
    `;
  }

  private renderPerspectives(): string {
    const data = this.data;
    if (!data) return '';

    const filter = this.activeFilter;
    let html = '';

    const perspectiveTypes: Array<'pro' | 'con' | 'neutral'> = ['pro', 'con', 'neutral'];

    for (const type of perspectiveTypes) {
      if (filter !== 'all' && filter !== type) continue;

      const chunks = data.perspectives[type];
      if (chunks?.length) {
        html += `<div class="perspective-group">
          ${chunks.map((chunk: PerspectiveChunk, index: number) => this.renderPerspectiveChunk(chunk, index, type)).join('')}
        </div>`;
      }
    }

    return html || '<div class="empty-state">No matching perspectives</div>';
  }
}

defineComponent('alp-perspectives-panel', AlpPerspectivesPanel);
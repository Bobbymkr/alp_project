/**
 * ALP Domain Manager Component
 * UI for managing knowledge domains and source approval workflow
 */

import { AlpComponent, defineComponent } from './base';
import { getAPIClient } from '../core/api/client';
import type {
  DomainConfig,
  DomainSource,
  DomainStatus,
  SourceStatus,
  SourceType,
  DomainRequest,
} from '../core/types/perspective';

export interface DomainManagerProps {
  selectedDomain: string | null;
  showRequestForm: boolean;
}

type ViewMode = 'list' | 'detail' | 'request';

export class AlpDomainManager extends AlpComponent {
  private apiClient = getAPIClient();
  private domains: DomainConfig[] = [];
  private selectedDomainConfig: DomainConfig | null = null;
  private viewMode: ViewMode = 'list';
  private isLoading = false;
  private error: string | null = null;

  protected initialize(): void {
    this.setProps({
      selectedDomain: null,
      showRequestForm: false,
    });
  }

  set selectedDomain(value: string | null) {
    this.setProp('selectedDomain', value);
  }

  get selectedDomain(): string | null {
    return this.getProp<string | null>('selectedDomain', null) ?? null;
  }

  set showRequestForm(value: boolean) {
    this.setProp('showRequestForm', value);
  }

  get showRequestForm(): boolean {
    return this.getProp<boolean>('showRequestForm', false) ?? false;
  }

  async connectedCallback(): Promise<void> {
    super.connectedCallback();
    await this.loadDomains();
  }

  private async loadDomains(): Promise<void> {
    this.isLoading = true;
    this.error = null;
    this.render();

    try {
      const response = await this.apiClient.listDomains();
      this.domains = response.domains;
    } catch (e) {
      this.error = e instanceof Error ? e.message : 'Failed to load domains';
    } finally {
      this.isLoading = false;
      this.render();
    }
  }

  private async loadDomainDetail(domainId: string): Promise<void> {
    this.isLoading = true;
    this.error = null;
    this.render();

    try {
      const response = await this.apiClient.getDomainStatus(domainId);
      this.selectedDomainConfig = {
        domain_id: response.domain_id,
        name: response.name,
        description: '',
        status: response.status,
        total_chunks: response.statistics.total_chunks,
        sources: response.sources,
        conflict_clusters: response.statistics.conflict_clusters,
        created_at: '',
      };
      this.viewMode = 'detail';
    } catch (e) {
      this.error = e instanceof Error ? e.message : 'Failed to load domain details';
    } finally {
      this.isLoading = false;
      this.render();
    }
  }

  private async requestNewDomain(request: DomainRequest): Promise<void> {
    this.isLoading = true;
    this.error = null;
    this.render();

    try {
      await this.apiClient.requestDomain(request);
      this.viewMode = 'list';
      this.showRequestForm = false;
      await this.loadDomains();
    } catch (e) {
      this.error = e instanceof Error ? e.message : 'Failed to request domain';
    } finally {
      this.isLoading = false;
      this.render();
    }
  }

  private async approveSource(domainId: string, sourceId: string): Promise<void> {
    this.isLoading = true;
    this.render();

    try {
      await this.apiClient.approveDomainSource(domainId, sourceId);
      await this.loadDomainDetail(domainId);
    } catch (e) {
      this.error = e instanceof Error ? e.message : 'Failed to approve source';
    } finally {
      this.isLoading = false;
      this.render();
    }
  }

  private getStatusColor(status: DomainStatus | SourceStatus): string {
    const colors: Record<string, string> = {
      active: 'var(--color-success, #22c55e)',
      learning: 'var(--color-info, #3b82f6)',
      requested: 'var(--color-warning, #f59e0b)',
      approved: 'var(--color-success, #22c55e)',
      ingested: 'var(--color-success, #22c55e)',
      pending_approval: 'var(--color-warning, #f59e0b)',
      rejected: 'var(--color-error, #ef4444)',
      deprecated: 'var(--color-text-tertiary, #94a3b8)',
      error: 'var(--color-error, #ef4444)',
    };
    return colors[status] || 'var(--color-text-tertiary, #94a3b8)';
  }

  private getSourceTypeIcon(type: SourceType): string {
    const icons: Record<SourceType, string> = {
      arxiv: '📄',
      youtube: '▶',
      youtube_verified: '✅',
      pdf: '📑',
      pdf_academic: '🎓',
      web: '🌐',
      code: '💻',
      audio: '🎵',
      video: '🎬',
      unknown: '❓',
    };
    return icons[type] || '📄';
  }

  private renderDomainCard(domain: DomainConfig): string {
    const statusColor = this.getStatusColor(domain.status);
    return `
      <div class="domain-card" data-domain-id="${domain.domain_id}">
        <div class="domain-header">
          <span class="domain-name">${domain.name}</span>
          <span class="domain-status" style="background: ${statusColor}20; color: ${statusColor};">
            ${domain.status}
          </span>
        </div>
        <div class="domain-stats">
          <div class="stat-item">
            <span class="stat-value">${domain.total_chunks}</span>
            <span class="stat-label">Chunks</span>
          </div>
          <div class="stat-item">
            <span class="stat-value">${domain.sources.length}</span>
            <span class="stat-label">Sources</span>
          </div>
          <div class="stat-item">
            <span class="stat-value">${domain.conflict_clusters}</span>
            <span class="stat-label">Conflicts</span>
          </div>
        </div>
      </div>
    `;
  }

  private renderSourceItem(source: DomainSource): string {
    const statusColor = this.getStatusColor(source.status);
    const canApprove = source.status === 'pending_approval';
    return `
      <div class="source-item" data-source-id="${source.source_id}">
        <div class="source-icon">${this.getSourceTypeIcon(source.source_type)}</div>
        <div class="source-info">
          <div class="source-title">${source.title}</div>
          <div class="source-url">${source.url_or_path}</div>
          <div class="source-meta">
            <span class="source-type">${source.source_type}</span>
            <span class="source-status" style="color: ${statusColor};">${source.status.replace('_', ' ')}</span>
          </div>
        </div>
        <div class="source-actions">
          ${
            canApprove
              ? `
            <button class="btn btn-success btn-sm approve-btn" data-source-id="${source.source_id}">
              Approve
            </button>
          `
              : ''
          }
        </div>
      </div>
    `;
  }

  private handleDomainClick(domainId: string): void {
    this.loadDomainDetail(domainId);
  }

  private handleBackClick(): void {
    this.viewMode = 'list';
    this.selectedDomainConfig = null;
  }

  private handleRequestClick(): void {
    this.showRequestForm = true;
    this.viewMode = 'request';
  }

  private handleFormSubmit(event: Event): void {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const formData = new FormData(form);

    const request: DomainRequest = {
      domain_id: formData.get('domain_id') as string,
      name: formData.get('name') as string,
      description: formData.get('description') as string,
    };

    this.requestNewDomain(request);
  }

  private handleApproveClick(sourceId: string): void {
    if (this.selectedDomainConfig) {
      this.approveSource(this.selectedDomainConfig.domain_id, sourceId);
    }
  }

  protected attachEventListeners(): void {
    const domainCards = this.$$('.domain-card');
    domainCards.forEach((card) => {
      card.addEventListener('click', () => {
        const domainId = (card as HTMLElement).dataset.domainId;
        if (domainId) this.handleDomainClick(domainId);
      });
    });

    const backBtn = this.$('.back-btn');
    if (backBtn) {
      backBtn.addEventListener('click', () => this.handleBackClick());
    }

    const requestBtn = this.$('.request-btn');
    if (requestBtn) {
      requestBtn.addEventListener('click', () => this.handleRequestClick());
    }

    const requestForm = this.$('.request-form');
    if (requestForm) {
      requestForm.addEventListener('submit', (e) => this.handleFormSubmit(e));
    }

    const approveBtns = this.$$('.approve-btn');
    approveBtns.forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const sourceId = (btn as HTMLElement).dataset.sourceId;
        if (sourceId) this.handleApproveClick(sourceId);
      });
    });

    const cancelBtn = this.$('.cancel-btn');
    if (cancelBtn) {
      cancelBtn.addEventListener('click', () => {
        this.showRequestForm = false;
        this.viewMode = 'list';
        this.render();
      });
    }
  }

  protected render(): void {
    if (this.isLoading && this.domains.length === 0) {
      this.shadow.innerHTML = `
        <style>${this.getStyles()}</style>
        <div class="loading">
          <div class="spinner"></div>
          <span>Loading domains...</span>
        </div>
      `;
      return;
    }

    if (this.error && this.domains.length === 0) {
      this.shadow.innerHTML = `
        <style>${this.getStyles()}</style>
        <div class="error-state">
          <div class="error-icon">⚠️</div>
          <div class="error-message">${this.error}</div>
          <button class="btn btn-primary retry-btn">Retry</button>
        </div>
      `;
      return;
    }

    this.shadow.innerHTML = `
      <style>${this.getStyles()}</style>
      ${this.renderContent()}
    `;
  }

  private renderContent(): string {
    if (this.viewMode === 'detail' && this.selectedDomainConfig) {
      return this.renderDetailView();
    }

    if (this.viewMode === 'request') {
      return this.renderRequestForm();
    }

    return this.renderListView();
  }

  private renderListView(): string {
    return `
      <div class="domain-manager">
        <div class="manager-header">
          <h2 class="manager-title">Knowledge Domains</h2>
          <button class="btn btn-primary request-btn">
            + Request Domain
          </button>
        </div>

        <div class="domains-grid">
          ${
            this.domains.length === 0
              ? `
            <div class="empty-state">
              <div class="empty-icon">🌐</div>
              <div class="empty-title">No domains configured</div>
              <div class="empty-description">Request a new domain to start learning</div>
            </div>
          `
              : this.domains.map((d) => this.renderDomainCard(d)).join('')
          }
        </div>

        ${this.isLoading ? '<div class="loading-overlay">Loading...</div>' : ''}
      </div>
    `;
  }

  private renderDetailView(): string {
    const domain = this.selectedDomainConfig!;
    const statusColor = this.getStatusColor(domain.status);

    return `
      <div class="domain-manager">
        <div class="manager-header">
          <button class="btn btn-ghost back-btn">← Back</button>
          <h2 class="manager-title">${domain.name}</h2>
          <span class="domain-status" style="background: ${statusColor}20; color: ${statusColor};">
            ${domain.status}
          </span>
        </div>

        <div class="domain-detail">
          <div class="detail-section">
            <h3 class="section-title">Statistics</h3>
            <div class="stats-grid">
              <div class="stat-card">
                <span class="stat-value">${domain.total_chunks}</span>
                <span class="stat-label">Total Chunks</span>
              </div>
              <div class="stat-card">
                <span class="stat-value">${domain.sources.length}</span>
                <span class="stat-label">Sources</span>
              </div>
              <div class="stat-card">
                <span class="stat-value">${domain.conflict_clusters}</span>
                <span class="stat-label">Conflict Clusters</span>
              </div>
            </div>
          </div>

          <div class="detail-section">
            <h3 class="section-title">Sources</h3>
            <div class="sources-list">
              ${
                domain.sources.length === 0
                  ? '<div class="empty-sources">No sources added yet</div>'
                  : domain.sources.map((s) => this.renderSourceItem(s)).join('')
              }
            </div>
          </div>
        </div>

        ${this.isLoading ? '<div class="loading-overlay">Processing...</div>' : ''}
      </div>
    `;
  }

  private renderRequestForm(): string {
    return `
      <div class="domain-manager">
        <div class="manager-header">
          <button class="btn btn-ghost back-btn">← Back</button>
          <h2 class="manager-title">Request New Domain</h2>
        </div>

        <div class="form-container">
          <form class="request-form">
            <div class="form-group">
              <label class="form-label" for="domain_id">Domain ID</label>
              <input
                type="text"
                id="domain_id"
                name="domain_id"
                class="form-input"
                placeholder="e.g., finance, health, technology"
                required
                pattern="[a-z0-9_-]+"
              />
              <span class="form-hint">Lowercase letters, numbers, underscores</span>
            </div>

            <div class="form-group">
              <label class="form-label" for="name">Display Name</label>
              <input
                type="text"
                id="name"
                name="name"
                class="form-input"
                placeholder="e.g., Finance & Investing"
                required
              />
            </div>

            <div class="form-group">
              <label class="form-label" for="description">Description</label>
              <textarea
                id="description"
                name="description"
                class="form-textarea"
                placeholder="Describe what topics this domain should cover..."
                rows="3"
              ></textarea>
            </div>

            <div class="form-actions">
              <button type="button" class="btn btn-ghost cancel-btn">Cancel</button>
              <button type="submit" class="btn btn-primary" ${this.isLoading ? 'disabled' : ''}>
                ${this.isLoading ? 'Submitting...' : 'Submit Request'}
              </button>
            </div>
          </form>
        </div>
      </div>
    `;
  }

  private getStyles(): string {
    return `
      :host {
        display: block;
        width: 100%;
        height: 100%;
        overflow: auto;
      }

      .domain-manager {
        padding: var(--spacing-4, 16px);
        max-width: 900px;
        margin: 0 auto;
      }

      .manager-header {
        display: flex;
        align-items: center;
        gap: var(--spacing-4, 16px);
        margin-bottom: var(--spacing-6, 24px);
      }

      .manager-title {
        flex: 1;
        font-size: 1.5rem;
        font-weight: 600;
        color: var(--color-text-primary, #0f172a);
        margin: 0;
      }

      .btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: var(--spacing-1, 4px);
        padding: var(--spacing-2, 8px) var(--spacing-4, 16px);
        border-radius: var(--radius-md, 6px);
        font-size: 0.875rem;
        font-weight: 500;
        cursor: pointer;
        transition: all 150ms ease-out;
        border: none;
      }

      .btn-primary {
        background: var(--color-primary, #2563eb);
        color: var(--color-text-inverse, #ffffff);
      }

      .btn-primary:hover {
        background: var(--color-primary-dark, #1d4ed8);
      }

      .btn-primary:disabled {
        opacity: 0.6;
        cursor: not-allowed;
      }

      .btn-ghost {
        background: transparent;
        color: var(--color-text-secondary, #475569);
      }

      .btn-ghost:hover {
        background: var(--color-hover, rgba(37, 99, 235, 0.08));
      }

      .btn-success {
        background: var(--color-success, #22c55e);
        color: var(--color-text-inverse, #ffffff);
      }

      .btn-sm {
        padding: var(--spacing-1, 4px) var(--spacing-2, 8px);
        font-size: 0.75rem;
      }

      .domains-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
        gap: var(--spacing-4, 16px);
      }

      .domain-card {
        padding: var(--spacing-4, 16px);
        background: var(--color-surface, #ffffff);
        border: 1px solid var(--color-border, #e2e8f0);
        border-radius: var(--radius-lg, 8px);
        cursor: pointer;
        transition: all 150ms ease-out;
      }

      .domain-card:hover {
        border-color: var(--color-primary, #2563eb);
        box-shadow: var(--elevation-2, 0 1px 3px 0 rgb(0 0 0 / 0.1));
      }

      .domain-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: var(--spacing-3, 12px);
      }

      .domain-name {
        font-weight: 600;
        color: var(--color-text-primary, #0f172a);
      }

      .domain-status {
        font-size: 0.625rem;
        font-weight: 600;
        text-transform: uppercase;
        padding: 4px 8px;
        border-radius: var(--radius-full, 9999px);
      }

      .domain-stats {
        display: flex;
        gap: var(--spacing-4, 16px);
      }

      .stat-item {
        display: flex;
        flex-direction: column;
      }

      .stat-value {
        font-size: 1.25rem;
        font-weight: 700;
        color: var(--color-text-primary, #0f172a);
      }

      .stat-label {
        font-size: 0.625rem;
        color: var(--color-text-tertiary, #94a3b8);
        text-transform: uppercase;
      }

      .empty-state {
        grid-column: 1 / -1;
        text-align: center;
        padding: var(--spacing-8, 32px);
      }

      .empty-icon {
        font-size: 3rem;
        margin-bottom: var(--spacing-2, 8px);
      }

      .empty-title {
        font-size: 1.125rem;
        font-weight: 600;
        color: var(--color-text-primary, #0f172a);
        margin-bottom: var(--spacing-1, 4px);
      }

      .empty-description {
        font-size: 0.875rem;
        color: var(--color-text-secondary, #475569);
      }

      .loading {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: var(--spacing-8, 32px);
        gap: var(--spacing-3, 12px);
        color: var(--color-text-secondary, #475569);
      }

      .spinner {
        width: 32px;
        height: 32px;
        border: 3px solid var(--color-border, #e2e8f0);
        border-top-color: var(--color-primary, #2563eb);
        border-radius: 50%;
        animation: spin 0.8s linear infinite;
      }

      @keyframes spin {
        to { transform: rotate(360deg); }
      }

      .error-state {
        display: flex;
        flex-direction: column;
        align-items: center;
        padding: var(--spacing-8, 32px);
        gap: var(--spacing-3, 12px);
      }

      .error-icon {
        font-size: 2rem;
      }

      .error-message {
        color: var(--color-error, #ef4444);
        font-size: 0.875rem;
      }

      .loading-overlay {
        position: fixed;
        inset: 0;
        background: rgba(255, 255, 255, 0.8);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.875rem;
        color: var(--color-text-secondary, #475569);
      }

      .detail-section {
        margin-bottom: var(--spacing-6, 24px);
      }

      .section-title {
        font-size: 0.875rem;
        font-weight: 600;
        color: var(--color-text-secondary, #475569);
        margin-bottom: var(--spacing-3, 12px);
        text-transform: uppercase;
        letter-spacing: 0.05em;
      }

      .stats-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: var(--spacing-3, 12px);
      }

      .stat-card {
        background: var(--color-elevated, #f1f5f9);
        padding: var(--spacing-4, 16px);
        border-radius: var(--radius-md, 6px);
        text-align: center;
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
        padding: var(--spacing-3, 12px);
        background: var(--color-surface, #ffffff);
        border: 1px solid var(--color-border, #e2e8f0);
        border-radius: var(--radius-md, 6px);
      }

      .source-icon {
        font-size: 1.5rem;
      }

      .source-info {
        flex: 1;
        min-width: 0;
      }

      .source-title {
        font-weight: 500;
        color: var(--color-text-primary, #0f172a);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }

      .source-url {
        font-size: 0.75rem;
        color: var(--color-text-tertiary, #94a3b8);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }

      .source-meta {
        display: flex;
        gap: var(--spacing-2, 8px);
        margin-top: var(--spacing-1, 4px);
      }

      .source-type {
        font-size: 0.625rem;
        text-transform: uppercase;
        color: var(--color-text-secondary, #475569);
      }

      .source-status {
        font-size: 0.625rem;
        text-transform: uppercase;
        font-weight: 500;
      }

      .empty-sources {
        text-align: center;
        padding: var(--spacing-6, 24px);
        color: var(--color-text-tertiary, #94a3b8);
      }

      .form-container {
        max-width: 500px;
      }

      .form-group {
        margin-bottom: var(--spacing-4, 16px);
      }

      .form-label {
        display: block;
        font-size: 0.875rem;
        font-weight: 500;
        color: var(--color-text-primary, #0f172a);
        margin-bottom: var(--spacing-1, 4px);
      }

      .form-input,
      .form-textarea {
        width: 100%;
        padding: var(--spacing-2, 8px) var(--spacing-3, 12px);
        border: 1px solid var(--color-border, #e2e8f0);
        border-radius: var(--radius-md, 6px);
        font-size: 0.875rem;
        background: var(--color-surface, #ffffff);
        color: var(--color-text-primary, #0f172a);
        transition: border-color 150ms ease-out;
      }

      .form-input:focus,
      .form-textarea:focus {
        outline: none;
        border-color: var(--color-primary, #2563eb);
        box-shadow: 0 0 0 3px var(--color-focus, rgba(37, 99, 235, 0.2));
      }

      .form-hint {
        display: block;
        font-size: 0.75rem;
        color: var(--color-text-tertiary, #94a3b8);
        margin-top: var(--spacing-1, 4px);
      }

      .form-actions {
        display: flex;
        gap: var(--spacing-2, 8px);
        justify-content: flex-end;
        margin-top: var(--spacing-6, 24px);
      }
    `;
  }
}

defineComponent('alp-domain-manager', AlpDomainManager);

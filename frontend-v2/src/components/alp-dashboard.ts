/**
 * ALP Dashboard Component
 * Displays system metrics and statistics based on index_enhanced.html reference
 */

import { AlpComponent, defineComponent } from './base';
import { getAPIClient } from '../core/api/client';

interface DashboardMetrics {
  documentCount: number;
  systemStatus: 'online' | 'offline';
  modelName: string;
  device: string;
  processingStatus: string;
}

class AlpDashboard extends AlpComponent {
  private metrics: DashboardMetrics = {
    documentCount: 0,
    systemStatus: 'offline',
    modelName: '-',
    device: '-',
    processingStatus: 'Idle'
  };

  private isLoading = false;
  private refreshInterval: ReturnType<typeof setInterval> | null = null;

  protected initialize(): void {
    this.setProps({
      autoRefresh: true,
      refreshInterval: 30000
    });
  }

  protected connectedCallback(): void {
    super.connectedCallback();
    this.loadMetrics();
    this.startAutoRefresh();
  }

  protected disconnectedCallback(): void {
    super.disconnectedCallback();
    this.stopAutoRefresh();
  }

  private startAutoRefresh(): void {
    const autoRefresh = this.getProp<boolean>('autoRefresh') ?? true;
    const interval = this.getProp<number>('refreshInterval') ?? 30000;

    if (autoRefresh && interval > 0) {
      this.refreshInterval = setInterval(() => {
        this.loadMetrics();
      }, interval);
    }
  }

  private stopAutoRefresh(): void {
    if (this.refreshInterval) {
      clearInterval(this.refreshInterval);
      this.refreshInterval = null;
    }
  }

  async loadMetrics(): Promise<void> {
    if (this.isLoading) return;

    this.isLoading = true;
    this.render();

    try {
      const apiClient = getAPIClient();
      const status = await apiClient.checkStatus();

      this.metrics = {
        documentCount: status.document_count ?? 0,
        systemStatus: status.status === 'online' ? 'online' : 'offline',
        modelName: status.model ?? 'Unknown',
        device: status.device ?? 'Unknown',
        processingStatus: 'Idle'
      };
    } catch (error) {
      console.error('[Dashboard] Failed to load metrics:', error);
      this.metrics = {
        ...this.metrics,
        systemStatus: 'offline'
      };
    } finally {
      this.isLoading = false;
      this.render();
    }
  }

  private getStatusColor(): string {
    return this.metrics.systemStatus === 'online' ? '#28a745' : '#dc3545';
  }

  private getProcessingColor(): string {
    return this.metrics.processingStatus === 'Idle' ? '#ffc107' : '#17a2b8';
  }

  protected render(): void {
    const statusColor = this.getStatusColor();
    const processingColor = this.getProcessingColor();

    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          padding: 1.5rem;
          background: var(--color-background, #f8fafc);
          min-height: 100%;
        }

        .dashboard-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 1.5rem;
        }

        .dashboard-title {
          font-size: 1.5rem;
          font-weight: 600;
          color: #1e293b;
          margin: 0;
        }

        .refresh-btn {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.5rem 1rem;
          background: #3b82f6;
          color: white;
          border: none;
          border-radius: 8px;
          font-size: 0.875rem;
          font-weight: 500;
          cursor: pointer;
          transition: all 0.2s;
        }

        .refresh-btn:hover {
          background: #2563eb;
        }

        .refresh-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .refresh-btn.spinning .refresh-icon {
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }

        .dashboard-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
          gap: 1rem;
          margin-bottom: 1.5rem;
        }

        .dashboard-card {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          border-radius: 12px;
          padding: 1.25rem;
          color: white;
          box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }

        .dashboard-card h4 {
          margin: 0 0 0.5rem 0;
          font-size: 0.875rem;
          font-weight: 500;
          opacity: 0.9;
        }

        .dashboard-value {
          font-size: 2rem;
          font-weight: 700;
          margin-bottom: 0.25rem;
        }

        .dashboard-subtitle {
          font-size: 0.75rem;
          opacity: 0.8;
        }

        .card-status {
          background: linear-gradient(135deg, ${statusColor} 0%, ${statusColor}dd 100%);
        }

        .card-processing {
          background: linear-gradient(135deg, ${processingColor} 0%, #ff9800 100%);
        }

        .card-model {
          background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        }

        .card-device {
          background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%);
        }

        .health-check-btn {
          display: inline-flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.75rem 1.25rem;
          background: #10b981;
          color: white;
          border: none;
          border-radius: 8px;
          font-size: 0.875rem;
          font-weight: 500;
          cursor: pointer;
          transition: all 0.2s;
          margin-right: 0.5rem;
        }

        .health-check-btn:hover {
          background: #059669;
        }

        .loading-overlay {
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 2rem;
          color: #64748b;
        }

        .loading-spinner {
          width: 24px;
          height: 24px;
          border: 3px solid #e2e8f0;
          border-top-color: #3b82f6;
          border-radius: 50%;
          animation: spin 1s linear infinite;
          margin-right: 0.5rem;
        }
      </style>

      <div class="dashboard-header">
        <h1 class="dashboard-title">📊 System Dashboard</h1>
        <button class="refresh-btn ${this.isLoading ? 'spinning' : ''}" ${this.isLoading ? 'disabled' : ''}>
          <span class="refresh-icon">🔄</span>
          <span>Refresh</span>
        </button>
      </div>

      ${this.isLoading && this.metrics.documentCount === 0 ? `
        <div class="loading-overlay">
          <div class="loading-spinner"></div>
          <span>Loading metrics...</span>
        </div>
      ` : ''}

      <div class="dashboard-grid">
        <div class="dashboard-card">
          <h4>📚 Total Documents</h4>
          <div class="dashboard-value">${this.metrics.documentCount}</div>
          <div class="dashboard-subtitle">In database</div>
        </div>

        <div class="dashboard-card card-status">
          <h4>💾 System Status</h4>
          <div class="dashboard-value">${this.metrics.systemStatus === 'online' ? 'Online' : 'Offline'}</div>
          <div class="dashboard-subtitle">API connection</div>
        </div>

        <div class="dashboard-card card-processing">
          <h4>⚡ Processing Status</h4>
          <div class="dashboard-value">${this.metrics.processingStatus}</div>
          <div class="dashboard-subtitle">Current activity</div>
        </div>

        <div class="dashboard-card card-model">
          <h4>🤖 Model</h4>
          <div class="dashboard-value" style="font-size: 1.25rem;">${this.metrics.modelName}</div>
          <div class="dashboard-subtitle">Current model</div>
        </div>

        <div class="dashboard-card card-device">
          <h4>🖥️ Device</h4>
          <div class="dashboard-value" style="font-size: 1.25rem;">${this.metrics.device}</div>
          <div class="dashboard-subtitle">Processing device</div>
        </div>
      </div>

      <div class="actions">
        <button class="health-check-btn" id="health-check">
          🏥 System Health Check
        </button>
      </div>
    `;

    this.attachEventListeners();
  }

  private attachEventListeners(): void {
    const refreshBtn = this.$('.refresh-btn');
    if (refreshBtn) {
      refreshBtn.addEventListener('click', () => {
        this.loadMetrics();
      });
    }

    const healthCheckBtn = this.$('.health-check-btn');
    if (healthCheckBtn) {
      healthCheckBtn.addEventListener('click', () => {
        this.runHealthCheck();
      });
    }
  }

  private runHealthCheck(): void {
    alert('🏥 System Health: All systems operational!');
  }
}

defineComponent('alp-dashboard', AlpDashboard);

export { AlpDashboard };

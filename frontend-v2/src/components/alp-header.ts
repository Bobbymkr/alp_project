/**
 * ALP Header Component
 * Top navigation bar with hamburger menu, brand, status indicator, and settings
 */

import { AlpComponent, defineComponent } from './base';
import { navigationStore, type SystemStatus } from '../core/state/navigation-store';
import { store } from '../core/state/store';

export interface HeaderProps {
  title: string;
  showMenu: boolean;
  showStatus: boolean;
  showSettings: boolean;
}

class AlpHeader extends AlpComponent {
  private systemStatus: SystemStatus = {
    online: false,
    documentCount: 0,
    processing: false,
    failedDocuments: 0,
    lastUpdate: new Date().toISOString()
  };

  protected initialize(): void {
    this.setProps({
      title: 'ALP',
      showMenu: true,
      showStatus: true,
      showSettings: true
    });
  }

  /**
   * Override to prevent full re-render on status updates.
   * Only re-render for structural changes (showMenu, showSettings).
   */
  protected onPropChange(key: string, _newValue: unknown, _oldValue: unknown): void {
    if (!this.componentConnected) return;

    // Title can be updated in-place
    if (key === 'title') {
      const brandText = this.$('.brand-text');
      if (brandText) {
        brandText.textContent = _newValue as string;
        return;
      }
    }

    // Structural changes require full re-render
    this.render();
    this.attachEventListeners();
  }

  protected render(): void {
    const { title, showMenu, showStatus, showSettings } = this.getProps();

    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          width: 100%;
        }

        .header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 12px 16px;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: white;
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
          position: relative;
          z-index: 100;
        }

        .left-section {
          display: flex;
          align-items: center;
          gap: 12px;
        }

        .menu-btn {
          width: 44px;
          height: 44px;
          display: flex;
          align-items: center;
          justify-content: center;
          background: rgba(255, 255, 255, 0.15);
          border: none;
          border-radius: 8px;
          cursor: pointer;
          color: white;
          font-size: 20px;
          transition: all 0.2s ease;
          touch-action: manipulation;
        }

        .menu-btn:hover {
          background: rgba(255, 255, 255, 0.25);
        }

        .menu-btn:active {
          transform: scale(0.95);
        }

        .brand {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 18px;
          font-weight: 600;
        }

        .brand-icon {
          font-size: 22px;
        }

        .right-section {
          display: flex;
          align-items: center;
          gap: 12px;
        }

        .status-indicator {
          display: flex;
          align-items: center;
          gap: 6px;
          padding: 6px 12px;
          background: rgba(255, 255, 255, 0.15);
          border-radius: 20px;
          font-size: 13px;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .status-indicator:hover {
          background: rgba(255, 255, 255, 0.25);
        }

        .status-dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          transition: all 0.3s ease;
        }

        .status-dot.online {
          background: #4ade80;
          box-shadow: 0 0 8px #4ade80;
        }

        .status-dot.offline {
          background: #ef4444;
        }

        .status-dot.processing {
          background: #fbbf24;
          animation: pulse 1.5s ease-in-out infinite;
        }

        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.5; }
        }

        .status-text {
          font-weight: 500;
        }

        .settings-btn {
          width: 44px;
          height: 44px;
          display: flex;
          align-items: center;
          justify-content: center;
          background: rgba(255, 255, 255, 0.15);
          border: none;
          border-radius: 8px;
          cursor: pointer;
          color: white;
          font-size: 20px;
          transition: all 0.2s ease;
          touch-action: manipulation;
        }

        .settings-btn:hover {
          background: rgba(255, 255, 255, 0.25);
          transform: rotate(30deg);
        }

        .settings-btn:active {
          transform: rotate(30deg) scale(0.95);
        }

        @media (max-width: 640px) {
          .header {
            padding: 10px 12px;
          }

          .brand-text {
            display: none;
          }

          .status-indicator {
            padding: 4px 8px;
            font-size: 12px;
          }

          .status-text {
            display: none;
          }
        }
      </style>

      <header class="header" role="banner">
        <div class="left-section">
          ${showMenu ? `
            <button class="menu-btn" data-testid="menu-toggle" aria-label="Open menu" title="Open menu (Ctrl+K)">
              <span>☰</span>
            </button>
          ` : ''}
          <div class="brand">
            <span class="brand-icon">🤖</span>
            <span class="brand-text">${title}</span>
          </div>
        </div>

        <div class="right-section">
          ${showStatus ? `
            <div class="status-indicator" role="status" aria-live="polite" title="System status">
              <span class="status-dot ${this.getStatusClass()}"></span>
              <span class="status-text">${this.getStatusText()}</span>
            </div>
          ` : ''}
          ${showSettings ? `
            <button class="settings-btn" aria-label="Open settings" title="Settings (Ctrl+Shift+S)">
              <span>⚙️</span>
            </button>
          ` : ''}
        </div>
      </header>
    `;
  }

  private getProps(): HeaderProps {
    return {
      title: this.getProp<string>('title') ?? 'ALP',
      showMenu: this.getProp<boolean>('showMenu') ?? true,
      showStatus: this.getProp<boolean>('showStatus') ?? true,
      showSettings: this.getProp<boolean>('showSettings') ?? true
    };
  }

  private getStatusClass(): string {
    if (!this.systemStatus) return 'offline';
    if (this.systemStatus.processing) return 'processing';
    return this.systemStatus.online ? 'online' : 'offline';
  }

  private getStatusText(): string {
    if (!this.systemStatus) return 'Offline';
    if (this.systemStatus.processing) return 'Processing';
    return this.systemStatus.online ? 'Online' : 'Offline';
  }

  protected attachEventListeners(): void {
    // Menu button
    const menuBtn = this.$('.menu-btn');
    if (menuBtn) {
      menuBtn.addEventListener('click', () => {
        navigationStore.toggleMenu();
      });
    }

    // Settings button
    const settingsBtn = this.$('.settings-btn');
    if (settingsBtn) {
      settingsBtn.addEventListener('click', () => {
        navigationStore.openModal('settings');
      });
    }

    // Subscribe to system status updates
    this.subscribe('systemStatusUpdated', (event: CustomEvent) => {
      const data = event.detail as Partial<SystemStatus>;
      this.systemStatus = { ...this.systemStatus, ...data };
      this.updateStatusIndicator();
    });
  }

  private updateStatusIndicator(): void {
    const dot = this.$('.status-dot');
    const text = this.$('.status-text');

    if (dot) {
      dot.className = `status-dot ${this.getStatusClass()}`;
    }

    if (text) {
      text.textContent = this.getStatusText();
    }
  }

  protected afterConnect(): void {
    // Check system status on mount
    this.checkSystemStatus();
  }

  private async checkSystemStatus(): Promise<void> {
    try {
      const apiUrl = store.get('apiUrl');
      const apiKey = store.get('apiKey');

      const response = await fetch(`${apiUrl}/health`, {
        headers: apiKey ? { 'X-API-Key': apiKey } : {}
      });

      this.systemStatus.online = response.ok;
      this.systemStatus.lastUpdate = new Date().toISOString();
      this.updateStatusIndicator();
    } catch {
      this.systemStatus.online = false;
      this.updateStatusIndicator();
    }
  }
}

// Define the component
defineComponent('alp-header', AlpHeader);

export default AlpHeader;

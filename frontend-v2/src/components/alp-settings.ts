/**
 * ALP Settings Component
 * Configuration panel based on index_enhanced.html reference
 */

import { AlpComponent, defineComponent } from './base';
import { store } from '../core/state/store';
import { getAPIClient } from '../core/api/client';
import { getWebSocketManager } from '../core/websocket-manager';

interface AppSettings {
  apiUrl: string;
  apiKey: string;
  timeout: number;
  autoSaveChat: boolean;
  showSources: boolean;
  useMarkdown: boolean;
  useContext: boolean;
  animations: boolean;
  notifications: boolean;
}

class AlpSettings extends AlpComponent {
  private settings: AppSettings = {
    apiUrl: 'http://localhost:8000',
    apiKey: '',
    timeout: 300,
    autoSaveChat: true,
    showSources: true,
    useMarkdown: true,
    useContext: true,
    animations: true,
    notifications: true
  };

  private isSaving = false;
  private saveMessage = '';

  protected initialize(): void {
    // Defer loading settings until the component is initialized by constructor
  }

  connectedCallback(): void {
    this.loadSettings(); // update this.settings before rendering
    super.connectedCallback(); // super.connectedCallback() calls render() and attachEventListeners()
  }

  private loadSettings(): void {
    this.settings.apiUrl = store.get('apiUrl') as string || 'http://localhost:8000';
    this.settings.apiKey = store.get('apiKey') as string || '';
    // Note: Do not call this.render() here anymore, because super.connectedCallback() handles it.
  }

  private async saveSettings(): Promise<void> {
    this.isSaving = true;
    this.saveMessage = '';
    this.render();

    try {
      store.set('apiUrl', this.settings.apiUrl);
      store.set('apiKey', this.settings.apiKey);
      
      try {
        const apiClient = getAPIClient();
        apiClient.updateConfig({ 
          baseUrl: this.settings.apiUrl,
          apiKey: this.settings.apiKey 
        });
        
        const wsManager = getWebSocketManager();
        wsManager.updateConfig({ 
          url: this.settings.apiUrl.replace(/^http/, 'ws') + '/ws/status',
          apiKey: this.settings.apiKey 
        });
        wsManager.disconnect();
        wsManager.connect();
      } catch (err) {
        console.warn('Could not update live API configurations:', err);
      }

      this.saveMessage = 'Settings saved successfully!';
    } catch (error) {
      this.saveMessage = 'Failed to save settings';
    } finally {
      this.isSaving = false;
      this.render();

      setTimeout(() => {
        this.saveMessage = '';
        this.render();
      }, 3000);
    }
  }

  protected render(): void {
    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          padding: 1.5rem;
          background: var(--color-background, #f8fafc);
          min-height: 100%;
        }

        .settings-header {
          margin-bottom: 1.5rem;
        }

        .settings-title {
          font-size: 1.5rem;
          font-weight: 600;
          color: #1e293b;
          margin: 0 0 0.5rem 0;
        }

        .settings-subtitle {
          color: #64748b;
          font-size: 0.875rem;
        }

        .settings-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
          gap: 1.5rem;
        }

        .settings-group {
          background: white;
          border-radius: 12px;
          padding: 1.25rem;
          box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
        }

        .group-title {
          font-size: 1rem;
          font-weight: 600;
          color: #1e293b;
          margin: 0 0 1rem 0;
          display: flex;
          align-items: center;
          gap: 0.5rem;
        }

        .setting-item {
          margin-bottom: 1rem;
        }

        .setting-item:last-child {
          margin-bottom: 0;
        }

        .setting-label {
          display: block;
          font-size: 0.875rem;
          font-weight: 500;
          color: #374151;
          margin-bottom: 0.375rem;
        }

        .setting-input {
          width: 100%;
          padding: 0.5rem 0.75rem;
          border: 1px solid #d1d5db;
          border-radius: 6px;
          font-size: 0.875rem;
          transition: border-color 0.2s, box-shadow 0.2s;
        }

        .setting-input:focus {
          outline: none;
          border-color: #3b82f6;
          box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
        }

        .setting-checkbox {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          cursor: pointer;
        }

        .setting-checkbox input {
          width: 16px;
          height: 16px;
          cursor: pointer;
        }

        .setting-checkbox span {
          font-size: 0.875rem;
          color: #374151;
        }

        .save-btn {
          display: inline-flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.625rem 1.25rem;
          background: #3b82f6;
          color: white;
          border: none;
          border-radius: 8px;
          font-size: 0.875rem;
          font-weight: 500;
          cursor: pointer;
          transition: all 0.2s;
          margin-top: 1rem;
        }

        .save-btn:hover {
          background: #2563eb;
        }

        .save-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .save-message {
          margin-top: 0.75rem;
          padding: 0.5rem 0.75rem;
          border-radius: 6px;
          font-size: 0.875rem;
        }

        .save-message.success {
          background: #d1fae5;
          color: #065f46;
        }

        .save-message.error {
          background: #fee2e2;
          color: #991b1b;
        }
      </style>

      <div class="settings-header">
        <h1 class="settings-title">⚙️ Settings & Configuration</h1>
        <p class="settings-subtitle">Manage your ALP preferences and API settings</p>
      </div>

      <div class="settings-grid">
        <div class="settings-group">
          <h3 class="group-title">🔌 API Configuration</h3>
          
          <div class="setting-item">
            <label class="setting-label">API URL:</label>
            <input 
              type="text" 
              class="setting-input" 
              id="apiUrl" 
              value="${this.settings.apiUrl}"
              placeholder="http://localhost:8000"
            >
          </div>
          
          <div class="setting-item">
            <label class="setting-label">API Key (optional):</label>
            <input 
              type="password" 
              class="setting-input" 
              id="apiKey" 
              value="${this.settings.apiKey}"
              placeholder="Enter API key if required"
            >
          </div>
          
          <div class="setting-item">
            <label class="setting-label">Request Timeout (seconds):</label>
            <input 
              type="number" 
              class="setting-input" 
              id="timeout" 
              value="${this.settings.timeout}"
              min="30"
              max="600"
            >
          </div>
          
          <button class="save-btn" id="saveApiSettings">
            💾 Save API Settings
          </button>
          
          ${this.saveMessage ? `
            <div class="save-message ${this.saveMessage.includes('success') ? 'success' : 'error'}">
              ${this.saveMessage}
            </div>
          ` : ''}
        </div>

        <div class="settings-group">
          <h3 class="group-title">💬 Chat Settings</h3>
          
          <div class="setting-item">
            <label class="setting-checkbox">
              <input type="checkbox" id="autoSaveChat" ${this.settings.autoSaveChat ? 'checked' : ''}>
              <span>Auto-save chat history</span>
            </label>
          </div>
          
          <div class="setting-item">
            <label class="setting-checkbox">
              <input type="checkbox" id="showSources" ${this.settings.showSources ? 'checked' : ''}>
              <span>Show document sources in responses</span>
            </label>
          </div>
          
          <div class="setting-item">
            <label class="setting-checkbox">
              <input type="checkbox" id="useMarkdown" ${this.settings.useMarkdown ? 'checked' : ''}>
              <span>Enable markdown formatting</span>
            </label>
          </div>
          
          <div class="setting-item">
            <label class="setting-checkbox">
              <input type="checkbox" id="useContext" ${this.settings.useContext ? 'checked' : ''}>
              <span>Use conversation context</span>
            </label>
          </div>
        </div>

        <div class="settings-group">
          <h3 class="group-title">🎨 Display Settings</h3>
          
          <div class="setting-item">
            <label class="setting-checkbox">
              <input type="checkbox" id="animations" ${this.settings.animations ? 'checked' : ''}>
              <span>Enable animations</span>
            </label>
          </div>
          
          <div class="setting-item">
            <label class="setting-checkbox">
              <input type="checkbox" id="notifications" ${this.settings.notifications ? 'checked' : ''}>
              <span>Show notifications</span>
            </label>
          </div>
        </div>
      </div>
    `;

    this.attachEventListeners();
  }

  protected attachEventListeners(): void {
    const apiUrlInput = this.$('#apiUrl') as HTMLInputElement;
    const apiKeyInput = this.$('#apiKey') as HTMLInputElement;
    const timeoutInput = this.$('#timeout') as HTMLInputElement;
    const saveBtn = this.$('#saveApiSettings') as HTMLButtonElement;

    if (apiUrlInput) {
      apiUrlInput.addEventListener('change', () => {
        this.settings.apiUrl = apiUrlInput.value;
      });
    }

    if (apiKeyInput) {
      apiKeyInput.addEventListener('change', () => {
        this.settings.apiKey = apiKeyInput.value;
      });
    }

    if (timeoutInput) {
      timeoutInput.addEventListener('change', () => {
        this.settings.timeout = parseInt(timeoutInput.value) || 300;
      });
    }

    if (saveBtn) {
      saveBtn.addEventListener('click', () => {
        this.saveSettings();
      });
    }

    const checkboxes = ['autoSaveChat', 'showSources', 'useMarkdown', 'useContext', 'animations', 'notifications'];
    checkboxes.forEach(id => {
      const checkbox = this.$(`#${id}`) as HTMLInputElement;
      if (checkbox) {
        checkbox.addEventListener('change', () => {
          (this.settings as any)[id] = checkbox.checked;
        });
      }
    });
  }
}

defineComponent('alp-settings', AlpSettings);

export { AlpSettings };

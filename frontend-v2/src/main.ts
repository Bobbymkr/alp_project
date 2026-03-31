/**
 * ALP Frontend - Main Entry Point
 * Phase 3: Universal Ingestion - YouTube and file upload interface
 */

// Core imports
import { createAPIClient, getAPIClient } from './core/api/client';
import { store } from './core/state/store';
import { eventBus } from './core/events/bus';
import { getWebSocketManager } from './core/websocket-manager';
import { getCurrentTheme } from './design-system/tokens/colors';
import { initializeAccessibility } from './core/utils/accessibility';
import { navigationStore, type ViewType } from './core/state/navigation-store';

// Import design system
import type { ColorTheme } from './design-system/tokens/colors';

// Import chat components (registers custom elements)
import { AlpChat } from './components/alp-chat';
import { AlpInput } from './components/alp-input';
import { AlpMessage } from './components/alp-message';
import type { ChatMessage, MessageSource } from './components/alp-chat';

// Import universal ingestion components (registers custom elements)
import { AlpYouTubeInput } from './components/alp-youtube-input';
import { AlpUniversalIngest } from './components/alp-universal-ingest';

// Import multi-perspective components (registers custom elements)
import { AlpConfidenceBar } from './components/alp-confidence-bar';
import { AlpConflictCard } from './components/alp-conflict-card';
import { AlpPerspectivesPanel } from './components/alp-perspectives-panel';
import { AlpDomainManager } from './components/alp-domain-manager';
import { AlpGraphView } from './components/alp-graph-view';
import { AlpDashboard } from './components/alp-dashboard';
import { AlpSettings } from './components/alp-settings';
import { AlpMaintenance } from './components/alp-maintenance';
import AlpHeader from './components/alp-header';
import { AlpMenu } from './components/alp-menu';
import { defineComponent } from './components/base';

// Re-export components for external use
export { AlpChat, AlpInput, AlpMessage, AlpYouTubeInput, AlpUniversalIngest, AlpConfidenceBar, AlpConflictCard, AlpPerspectivesPanel, AlpDomainManager, AlpGraphView };
export type { ChatMessage, MessageSource };

// Re-export perspective types
export type {
  PerspectiveChatResponse,
  PerspectiveChunk,
  ConflictData,
  DomainConfig,
  PerspectiveType,
  DomainSource,
  DomainRequest,
} from './core/types/perspective';

// Application configuration
// SECURITY: API key MUST be set via VITE_API_KEY environment variable
// Create a .env file in the frontend-v2 directory with:
//   VITE_API_KEY=sk-alp-your-secure-key-here
//   VITE_API_URL=http://localhost:8000
// NEVER commit .env files to version control
const APP_CONFIG = {
  name: 'ALP - Autonomous Learning Partner',
  version: '2.0.0',
  apiUrl: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  apiKey: import.meta.env.VITE_API_KEY || '',  // Must be set via .env file
};

// Chat state
let chatComponent: AlpChat | null = null;
let inputComponent: AlpInput | null = null;
let universalIngestComponent: AlpUniversalIngest | null = null;
let headerComponent: AlpHeader | null = null;
let menuComponent: AlpMenu | null = null;

// View containers
let mainGrid: HTMLElement | null = null;
let chatViewContainer: HTMLElement | null = null;
let dashboardViewContainer: HTMLElement | null = null;
let settingsViewContainer: HTMLElement | null = null;
let maintenanceViewContainer: HTMLElement | null = null;

/**
 * Initialize the application
 */
function initializeApp(): void {
  // Explicitly register custom elements before use
  defineComponent('alp-header', AlpHeader);
  defineComponent('alp-menu', AlpMenu);
  defineComponent('alp-dashboard', AlpDashboard);
  defineComponent('alp-settings', AlpSettings);
  defineComponent('alp-maintenance', AlpMaintenance);
  // Web components registered via decorators internally should be fine or defined in their files


  // Initialize API client
  createAPIClient({
    baseUrl: APP_CONFIG.apiUrl,
    apiKey: APP_CONFIG.apiKey,
  });

  // Set API config in store for other components
  store.set('apiUrl', APP_CONFIG.apiUrl);
  store.set('apiKey', APP_CONFIG.apiKey);

  // Update WebSocket manager with API key
  const wsManager = getWebSocketManager();
  wsManager.updateConfig?.({ apiKey: APP_CONFIG.apiKey });

  // Apply initial theme (respect prefers-color-scheme)
  applyTheme(getCurrentTheme());

  // Initialize accessibility (skip links, focus styles, reduced motion)
  initializeAccessibility();

  // Setup offline/online detection
  setupConnectivityMonitor();

  // Subscribe to theme changes
  store.onEvent('THEME_CHANGED', (event) => {
    const theme = getThemeForTime(event.payload);
    applyTheme(theme);
  });

  // Create and setup chat layout
  createChatLayout();

  // Hide loading screen
  const loadingScreen = document.getElementById('loading-screen');
  if (loadingScreen) {
    loadingScreen.style.opacity = '0';
    setTimeout(() => {
      loadingScreen.style.display = 'none';
    }, 300);
  }

  console.log('Application initialized successfully');
}

/**
 * Create the main chat layout
 */
function createChatLayout(): void {
  const appContainer = document.getElementById('app');
  if (!appContainer) {
    console.error('App container not found');
    return;
  }

  // Create header component
  headerComponent = document.createElement('alp-header') as AlpHeader;
  headerComponent.setAttribute('title', 'ALP');
  headerComponent.setAttribute('show-menu', 'true');
  headerComponent.setAttribute('show-status', 'true');
  headerComponent.setAttribute('show-settings', 'true');
  headerComponent.style.display = 'block';
  headerComponent.style.width = '100%';

  // Create menu component
  menuComponent = document.createElement('alp-menu') as AlpMenu;

  // Create main app grid (view container)
  mainGrid = document.createElement('div');
  mainGrid.id = 'main-view-container';
  mainGrid.style.cssText = `
    display: block;
    height: calc(100vh - 64px);
    width: 100%;
    max-width: 1800px;
    margin: 0 auto;
    padding: 1.5rem;
    background: var(--color-background, #f8fafc);
  `;

  // Create view containers
  chatViewContainer = document.createElement('div');
  chatViewContainer.id = 'chat-view';
  chatViewContainer.style.cssText = 'display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; height: 100%; width: 100%;';

  // Create Dashboard component
  const dashboardComponent = document.createElement('alp-dashboard') as AlpDashboard;
  dashboardViewContainer = document.createElement('div');
  dashboardViewContainer.id = 'dashboard-view';
  dashboardViewContainer.style.cssText = 'display: none; height: 100%; width: 100%; overflow: auto;';
  dashboardViewContainer.appendChild(dashboardComponent);

  // Create Settings component
  const settingsComponent = document.createElement('alp-settings') as AlpSettings;
  settingsViewContainer = document.createElement('div');
  settingsViewContainer.id = 'settings-view';
  settingsViewContainer.style.cssText = 'display: none; height: 100%; width: 100%; overflow: auto;';
  settingsViewContainer.appendChild(settingsComponent);

  // Create Maintenance component
  const maintenanceComponent = document.createElement('alp-maintenance') as AlpMaintenance;
  maintenanceViewContainer = document.createElement('div');
  maintenanceViewContainer.id = 'maintenance-view';
  maintenanceViewContainer.style.cssText = 'display: none; height: 100%; width: 100%; overflow: auto;';
  maintenanceViewContainer.appendChild(maintenanceComponent);

  // Create Universal Graph View
  const graphComponent = document.createElement('alp-graph-view') as any;

  // Create chat wrapper
  const chatWrapper = document.createElement('div');
  chatWrapper.className = 'alp-chat-wrapper';
  chatWrapper.style.cssText = `
    display: flex;
    flex-direction: column;
    height: 100%;
    width: 100%;
  `;

  // Create chat component
  chatComponent = document.createElement('alp-chat') as AlpChat;
  chatComponent.title = 'ALP Assistant';
  chatComponent.style.flex = '1';
  chatComponent.style.minHeight = '0';
  chatComponent.style.marginBottom = '1rem';

  // Update domain based on document count
  updateDomainFromDocuments();

  // Create input component
  inputComponent = document.createElement('alp-input') as AlpInput;
  inputComponent.placeholder = 'Type your message... (Ctrl+Enter to send)';
  inputComponent.style.flexShrink = '0';

  // Create universal ingest modal component
  universalIngestComponent = document.createElement('alp-universal-ingest') as AlpUniversalIngest;

  // Wire up events
  setupChatEvents();
  setupUniversalIngestEvents();
  setupNavigationEvents();

  // Assemble layout - add chat view with graph
  chatWrapper.appendChild(chatComponent);
  chatWrapper.appendChild(inputComponent);

  // Add views to main grid
  mainGrid.appendChild(chatViewContainer);
  mainGrid.appendChild(dashboardViewContainer);
  mainGrid.appendChild(settingsViewContainer);
  mainGrid.appendChild(maintenanceViewContainer);

  // Add chat + graph to chat view container
  chatViewContainer.appendChild(chatWrapper);
  chatViewContainer.appendChild(graphComponent);

  appContainer.appendChild(headerComponent!);
  appContainer.appendChild(menuComponent!);
  appContainer.appendChild(mainGrid);
  appContainer.appendChild(universalIngestComponent);

  // Set initial view
  switchToView(navigationStore.currentView);

  // Focus input
  setTimeout(() => inputComponent?.focus(), 100);
}

/**
 * Switch between views based on navigation
 */
function switchToView(view: ViewType): void {
  if (!chatViewContainer || !dashboardViewContainer || !settingsViewContainer || !maintenanceViewContainer) {
    return;
  }

  // Hide all views first
  chatViewContainer.style.display = 'none';
  dashboardViewContainer.style.display = 'none';
  settingsViewContainer.style.display = 'none';
  maintenanceViewContainer.style.display = 'none';

  // Show the requested view
  switch (view) {
    case 'chat':
      chatViewContainer.style.display = 'grid';
      // Focus input when switching to chat
      setTimeout(() => inputComponent?.focus(), 100);
      break;
    case 'dashboard':
      dashboardViewContainer.style.display = 'block';
      break;
    case 'settings':
      settingsViewContainer.style.display = 'block';
      break;
    case 'maintenance':
      maintenanceViewContainer.style.display = 'block';
      break;
  }

  console.log(`[Navigation] Switched to view: ${view}`);
}

/**
 * Setup navigation event listeners
 */
function setupNavigationEvents(): void {
  // Subscribe to view changes from navigation store
  navigationStore.subscribe('viewChanged', (data: unknown) => {
    const navData = data as { view: ViewType; prevView: ViewType };
    switchToView(navData.view);
  });

  console.log('[Navigation] Navigation events setup complete');
}

/**
 * Setup event listeners between components
 */
function setupChatEvents(): void {
  if (!chatComponent || !inputComponent) return;

  // Handle input submit
  inputComponent.addEventListener('submit', (event: Event) => {
    const customEvent = event as CustomEvent<{ text: string; timestamp: string }>;
    const { text, timestamp } = customEvent.detail;

    // Add user message to chat
    const userMessage: ChatMessage = {
      id: generateMessageId(),
      content: text,
      type: 'user',
      timestamp
    };
    chatComponent!.addMessage(userMessage);

    inputComponent!.isLoading = true;
    chatComponent!.isLoading = true;

    handleUserMessage(text);
  });

  // Handle chat events
  chatComponent.addEventListener('message-added', (event: Event) => {
    const customEvent = event as CustomEvent;
    console.log('Message added:', customEvent.detail);
  });

  chatComponent.addEventListener('scroll-to-bottom', () => {
    // Chat has scrolled to bottom
  });
}

/**
 * Setup universal ingest component event listeners
 */
function setupUniversalIngestEvents(): void {
  if (!inputComponent || !universalIngestComponent) {
    return;
  }

  // Handle universal ingest button click
  inputComponent.addEventListener('universal-ingest', () => {
    if (universalIngestComponent && typeof universalIngestComponent.open === 'function') {
      universalIngestComponent.open();
    }
  });

  // Handle ingest complete
  universalIngestComponent.addEventListener('ingest-complete', (event: Event) => {
    const customEvent = event as CustomEvent<{
      type: string;
      result: { status: string; message: string; chunksCreated: number };
      success: boolean;
    }>;
    const { type, result, success } = customEvent.detail;

    if (success) {
      // Show success notification
      showNotification('success', `Successfully ingested ${type} content! Created ${result.chunksCreated} chunks.`);

      // Refresh document list
      refreshDocumentList();

      // Add system message to chat
      if (chatComponent) {
        const systemMessage: ChatMessage = {
          id: generateMessageId(),
          content: `📥 Added new content from ${type}. You can now ask questions about it!`,
          type: 'assistant',
          timestamp: new Date().toISOString()
        };
        chatComponent.addMessage(systemMessage);
      }
    } else {
      showNotification('error', `Failed to ingest ${type} content: ${result.message}`);
    }
  });

  // Handle modal close
  universalIngestComponent.addEventListener('close', () => {
    console.log('Universal ingest modal closed');
  });
}

/**
 * Show notification toast
 */
function showNotification(type: 'success' | 'error' | 'info', message: string): void {
  // Create notification element
  const notification = document.createElement('div');
  notification.style.cssText = `
    position: fixed;
    bottom: 20px;
    right: 20px;
    padding: 16px 20px;
    background: ${type === 'success' ? 'var(--color-success, #22c55e)' : type === 'error' ? 'var(--color-error, #ef4444)' : 'var(--color-info, #3b82f6)'};
    color: white;
    border-radius: 8px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    z-index: 9999;
    animation: slideIn 0.3s ease;
    font-family: var(--font-sans, 'Inter', sans-serif);
    font-size: 14px;
    max-width: 400px;
  `;
  notification.textContent = message;

  // Add animation styles if not present
  if (!document.getElementById('notification-styles')) {
    const styles = document.createElement('style');
    styles.id = 'notification-styles';
    styles.textContent = `
      @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
      }
    `;
    document.head.appendChild(styles);
  }

  document.body.appendChild(notification);

  // Remove after delay
  setTimeout(() => {
    notification.style.animation = 'slideIn 0.3s ease reverse';
    setTimeout(() => notification.remove(), 300);
  }, 4000);
}

/**
 * Update domain display based on document count
 * Shows "Active Knowledge Base" when documents exist, "No Knowledge" when empty
 */
async function updateDomainFromDocuments(): Promise<void> {
  if (!chatComponent) return;

  try {
    const apiClient = getAPIClient();
    const response = await apiClient.listDocuments();
    const docCount = response.total_count;

    if (docCount > 0) {
      chatComponent.domain = 'Active Knowledge Base';
    } else {
      chatComponent.domain = 'No Knowledge';
    }

    store.set('documents', response.documents);
    eventBus.emit('DOCUMENTS_UPDATED', response.documents);
  } catch (error) {
    console.warn('Failed to fetch document count, using fallback:', error);
    chatComponent.domain = 'System Ready';
  }
}

/**
 * Refresh the document list
 */
async function refreshDocumentList(): Promise<void> {
  try {
    eventBus.emit('LOADING_STARTED');

    const apiClient = getAPIClient();
    const response = await apiClient.listDocuments();
    store.set('documents', response.documents);

    console.log(`Document list refreshed: ${response.total_count} documents`);

    // Update domain display based on document count
    if (chatComponent) {
      if (response.total_count > 0) {
        chatComponent.domain = 'Active Knowledge Base';
      } else {
        chatComponent.domain = 'No Knowledge';
      }
    }

    eventBus.emit('LOADING_COMPLETE');
    eventBus.emit('DOCUMENTS_UPDATED', response.documents);
  } catch (error) {
    console.error('Failed to refresh document list:', error);
    eventBus.emit('ERROR_OCCURRED', `Failed to refresh documents: ${(error as Error).message}`);
    eventBus.emit('LOADING_COMPLETE');
  }
}

/**
 * Simulate an assistant response (placeholder for API integration)
 */
async function handleUserMessage(text: string) {
  try {
    const apiClient = getAPIClient();
    const response = await apiClient.sendMessage(text);

    const assistantMessage: ChatMessage = {
      id: generateMessageId(),
      content: response.answer,
      type: 'assistant',
      timestamp: new Date().toISOString(),
      sources: response.sources.map(src => ({
        id: `${src.file}-${src.page}`,
        title: src.file,
        relevance: src.relevance
      }))
    };

    chatComponent?.addMessage(assistantMessage);
  } catch (error) {
    console.error('Failed to get assistant response:', error);

    // Store failed message for retry
    lastFailedMessage = text;

    const errorMessage: ChatMessage = {
      id: generateMessageId(),
      content: `⚠️ Failed to get a response: ${(error as Error).message}. Click the retry button below or try again.`,
      type: 'assistant',
      timestamp: new Date().toISOString()
    };
    chatComponent?.addMessage(errorMessage);
    showNotification('error', 'Message failed. Check your connection and try again.');
  } finally {
    inputComponent!.isLoading = false;
    chatComponent!.isLoading = false;
  }
}

/**
 * Generate unique message ID
 */
function generateMessageId(): string {
  return `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * Apply theme to document
 */
function applyTheme(theme: ColorTheme): void {
  const root = document.documentElement;

  // Set CSS custom properties
  root.style.setProperty('--color-primary', theme.primary);
  root.style.setProperty('--color-primary-light', theme.primaryLight);
  root.style.setProperty('--color-primary-dark', theme.primaryDark);
  root.style.setProperty('--color-secondary', theme.secondary);
  root.style.setProperty('--color-success', theme.success);
  root.style.setProperty('--color-warning', theme.warning);
  root.style.setProperty('--color-error', theme.error);
  root.style.setProperty('--color-info', theme.info);
  root.style.setProperty('--color-background', theme.background);
  root.style.setProperty('--color-surface', theme.surface);
  root.style.setProperty('--color-elevated', theme.elevated);
  root.style.setProperty('--color-text-primary', theme.textPrimary);
  root.style.setProperty('--color-text-secondary', theme.textSecondary);
  root.style.setProperty('--color-text-tertiary', theme.textTertiary);
  root.style.setProperty('--color-text-inverse', theme.textInverse);
  root.style.setProperty('--color-border', theme.border);
  root.style.setProperty('--color-divider', theme.divider);
  root.style.setProperty('--color-hover', theme.hover);
  root.style.setProperty('--color-active', theme.active);
  root.style.setProperty('--color-focus', theme.focus);
  root.style.setProperty('--color-disabled', theme.disabled);
}

/**
 * Get theme based on time string
 */
function getThemeForTime(_time: string): ColorTheme {
  return getCurrentTheme();
}

/**
 * Validate application health
 */
function validateApp(): { valid: boolean; errors: string[] } {
  const errors: string[] = [];

  // Check API client
  try {
    const apiClient = createAPIClient({ baseUrl: APP_CONFIG.apiUrl });
    if (!apiClient) {
      errors.push('API client failed to initialize');
    }
  } catch (error) {
    errors.push(`API client error: ${(error as Error).message}`);
  }

  // Check state store
  try {
    const state = store.getState();
    if (!state) {
      errors.push('State store failed to initialize');
    }
  } catch (error) {
    errors.push(`State store error: ${(error as Error).message}`);
  }

  // Check event bus
  try {
    const testListener = eventBus.on('test', () => { });
    testListener.unsubscribe();
  } catch (error) {
    errors.push(`Event bus error: ${(error as Error).message}`);
  }

  // Check components are registered
  if (!customElements.get('alp-chat')) {
    errors.push('AlpChat component not registered');
  }
  if (!customElements.get('alp-input')) {
    errors.push('AlpInput component not registered');
  }
  if (!customElements.get('alp-message')) {
    errors.push('AlpMessage component not registered');
  }
  if (!customElements.get('alp-youtube-input')) {
    errors.push('AlpYouTubeInput component not registered');
  }
  if (!customElements.get('alp-universal-ingest')) {
    errors.push('AlpUniversalIngest component not registered');
  }

  return {
    valid: errors.length === 0,
    errors
  };
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initializeApp);
} else {
  initializeApp();
}

// Export for testing
export { APP_CONFIG, validateApp, applyTheme, createChatLayout, generateMessageId };

// --- Offline/Online Detection ---
let offlineBanner: HTMLElement | null = null;
let lastFailedMessage: string | null = null;

/**
 * Retry the last failed message
 */
function retryLastMessage(): void {
  if (lastFailedMessage && chatComponent && inputComponent) {
    const text = lastFailedMessage;
    lastFailedMessage = null;
    inputComponent.isLoading = true;
    chatComponent.isLoading = true;
    handleUserMessage(text);
  }
}

// Make retry available globally for the error message retry button
(window as unknown as Record<string, unknown>).__alpRetryLastMessage = retryLastMessage;

function setupConnectivityMonitor(): void {
  const updateOnlineStatus = () => {
    if (navigator.onLine) {
      removeOfflineBanner();
      eventBus.emit('systemStatusUpdated', { online: true });
    } else {
      showOfflineBanner();
      eventBus.emit('systemStatusUpdated', { online: false });
    }
  };

  window.addEventListener('online', updateOnlineStatus);
  window.addEventListener('offline', updateOnlineStatus);

  // Check initial state
  if (!navigator.onLine) {
    showOfflineBanner();
  }
}

function showOfflineBanner(): void {
  if (offlineBanner) return;

  offlineBanner = document.createElement('div');
  offlineBanner.id = 'offline-banner';
  offlineBanner.setAttribute('role', 'alert');
  offlineBanner.setAttribute('aria-live', 'assertive');
  offlineBanner.style.cssText = `
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    padding: 8px 16px;
    background: var(--color-warning, #f59e0b);
    color: #000;
    text-align: center;
    font-family: var(--font-sans, 'Inter', sans-serif);
    font-size: 13px;
    font-weight: 500;
    z-index: 10000;
    animation: slideDown 0.3s ease;
  `;
  offlineBanner.textContent = '⚡ You are offline. Messages will fail until connectivity is restored.';

  // Add slide-down animation if not present
  if (!document.getElementById('offline-styles')) {
    const styles = document.createElement('style');
    styles.id = 'offline-styles';
    styles.textContent = `
      @keyframes slideDown {
        from { transform: translateY(-100%); }
        to { transform: translateY(0); }
      }
    `;
    document.head.appendChild(styles);
  }

  document.body.prepend(offlineBanner);
}

function removeOfflineBanner(): void {
  if (offlineBanner) {
    offlineBanner.remove();
    offlineBanner = null;
  }
}

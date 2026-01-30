/**
 * ALP Frontend - Main Entry Point
 * Phase 4: Trust & Transparency Layer - Confidence scores and reasoning
 */

// Core imports
import { createAPIClient } from './core/api/client';
import { store } from './core/state/store';
import { eventBus } from './core/events/bus';
import { getCurrentTheme, morningTheme } from './design-system/tokens/colors';

// Import design system
import type { ColorTheme } from './design-system/tokens/colors';

// Import chat components (registers custom elements)
import { AlpChat } from './components/alp-chat';
import { AlpInput } from './components/alp-input';
import { AlpMessage } from './components/alp-message';
import type { ChatMessage, MessageSource } from './components/alp-chat';

// Import trust & transparency components (Phase 4)
import { AlpTrustMetrics } from './components/alp-trust-metrics';
import { AlpReasoning } from './components/alp-reasoning';
import { AlpSourceVerification } from './components/alp-source-verification';
import type { TrustMetric } from './components/alp-trust-metrics';
import type { ReasoningStep } from './components/alp-reasoning';
import type { VerifiedSource } from './components/alp-source-verification';

// Import universal ingestion components (registers custom elements)
import { AlpYouTubeInput } from './components/alp-youtube-input';
import { AlpUniversalIngest } from './components/alp-universal-ingest';

// Re-export components for external use
export { 
  AlpChat, AlpInput, AlpMessage, 
  AlpTrustMetrics, AlpReasoning, AlpSourceVerification,
  AlpYouTubeInput, AlpUniversalIngest 
};
export type { ChatMessage, MessageSource, ReasoningStep, TrustMetric, VerifiedSource };

// Application configuration
const APP_CONFIG = {
  name: 'ALP - Autonomous Learning Partner',
  version: '2.0.0',
  apiUrl: 'http://localhost:8000',
  apiKey: 'sk-alp-prod-secure-default',
};

// Chat state
let chatComponent: AlpChat | null = null;
let inputComponent: AlpInput | null = null;
let universalIngestComponent: AlpUniversalIngest | null = null;

/**
 * Initialize the application
 */
function initializeApp(): void {
  console.log(`${APP_CONFIG.name} v${APP_CONFIG.version}`);
  console.log('Phase 4: Trust & Transparency Layer initialized');

  // Initialize API client
  createAPIClient({
    baseUrl: APP_CONFIG.apiUrl,
    apiKey: APP_CONFIG.apiKey,
  });

  // Apply initial theme
  applyTheme(getCurrentTheme());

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

  // Create chat wrapper
  const chatWrapper = document.createElement('div');
  chatWrapper.className = 'alp-chat-wrapper';
  chatWrapper.style.cssText = `
    display: flex;
    flex-direction: column;
    height: 100vh;
    width: 100%;
    max-width: 1200px;
    margin: 0 auto;
    background: var(--color-background, #f8fafc);
  `;

  // Create trust layer toggle button
  const trustToggle = document.createElement('button');
  trustToggle.id = 'trust-toggle';
  trustToggle.textContent = '🔒 Trust Layer: OFF';
  trustToggle.style.cssText = `
    position: fixed;
    top: 16px;
    right: 16px;
    padding: 8px 16px;
    background: var(--color-surface, #ffffff);
    border: 1px solid var(--color-border, #e2e8f0);
    border-radius: 8px;
    font-family: var(--font-sans, 'Inter', sans-serif);
    font-size: 14px;
    cursor: pointer;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    z-index: 100;
    transition: all 0.2s ease;
  `;
  
  // Trust layer state
  let trustLayerEnabled = false;

  // Create chat component
  chatComponent = document.createElement('alp-chat') as AlpChat;
  chatComponent.title = 'ALP Assistant';
  chatComponent.style.flex = '1';
  chatComponent.style.minHeight = '0';
  // Enable trust layer by default (can be toggled)
  chatComponent.showTrustLayer = trustLayerEnabled;

  // Create input component
  inputComponent = document.createElement('alp-input') as AlpInput;
  inputComponent.placeholder = 'Type your message... (Ctrl+Enter to send)';
  inputComponent.style.flexShrink = '0';

  // Create universal ingest modal component
  universalIngestComponent = document.createElement('alp-universal-ingest') as AlpUniversalIngest;

  // Trust toggle event handler
  trustToggle.addEventListener('click', () => {
    trustLayerEnabled = !trustLayerEnabled;
    if (chatComponent) {
      chatComponent.showTrustLayer = trustLayerEnabled;
    }
    trustToggle.textContent = trustLayerEnabled ? '🔓 Trust Layer: ON' : '🔒 Trust Layer: OFF';
    trustToggle.style.background = trustLayerEnabled ? 'var(--color-success, #22c55e)' : 'var(--color-surface, #ffffff)';
    trustToggle.style.color = trustLayerEnabled ? 'white' : 'inherit';
    showNotification('info', `Trust layer ${trustLayerEnabled ? 'enabled' : 'disabled'}`);
  });

  // Wire up events
  setupChatEvents();
  setupUniversalIngestEvents();

  // Assemble layout
  chatWrapper.appendChild(chatComponent);
  chatWrapper.appendChild(inputComponent);
  appContainer.appendChild(chatWrapper);
  appContainer.appendChild(universalIngestComponent);
  document.body.appendChild(trustToggle);

  // Focus input
  setTimeout(() => inputComponent?.focus(), 100);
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

    // Show loading state
    inputComponent!.isLoading = true;
    chatComponent!.isLoading = true;

    // Simulate assistant response (replace with actual API call)
    simulateAssistantResponse();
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
  if (!inputComponent || !universalIngestComponent) return;

  // Handle universal ingest button click
  inputComponent.addEventListener('universal-ingest', () => {
    universalIngestComponent?.open();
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
 * Refresh the document list
 */
async function refreshDocumentList(): Promise<void> {
  try {
    eventBus.emit('LOADING_STARTED');
    
    // TODO: Implement actual document list refresh
    // const apiClient = getAPIClient();
    // const documents = await apiClient.listDocuments();
    // store.setDocuments(documents.documents);
    
    console.log('Document list refresh triggered');
    
    eventBus.emit('LOADING_COMPLETE');
  } catch (error) {
    console.error('Failed to refresh document list:', error);
    eventBus.emit('ERROR_OCCURRED', `Failed to refresh documents: ${(error as Error).message}`);
  }
}

/**
 * Simulate an assistant response (placeholder for API integration)
 */
// Sample reasoning steps for demonstration
const sampleReasoningSteps: ReasoningStep[] = [
  { step: 1, title: 'Query Understanding', description: 'Analyzing the user\'s question to identify intent and key concepts', confidence: 95, duration: 120, status: 'complete' },
  { step: 2, title: 'Context Retrieval', description: 'Searching knowledge base for relevant documents', confidence: 88, duration: 340, status: 'complete' },
  { step: 3, title: 'Source Verification', description: 'Cross-referencing information across multiple sources', confidence: 92, duration: 280, status: 'complete' },
  { step: 4, title: 'Answer Synthesis', description: 'Combining retrieved information into coherent response', confidence: 85, duration: 450, status: 'complete' }
];

// Sample verified sources for demonstration
const sampleVerifiedSources: VerifiedSource[] = [
  { id: '1', title: 'ALP Documentation', url: 'https://docs.alp.dev', reliability: 95, type: 'document', lastVerified: new Date().toISOString() },
  { id: '2', title: 'Knowledge Base v2', reliability: 88, type: 'database', lastVerified: new Date(Date.now() - 86400000).toISOString() },
  { id: '3', title: 'API Reference', url: 'https://api.alp.dev', reliability: 92, type: 'api', lastVerified: new Date().toISOString() }
];

function simulateAssistantResponse(): void {
  setTimeout(() => {
    if (!chatComponent || !inputComponent) return;

    // Calculate dynamic confidence based on available sources
    const baseConfidence = 85;
    const sourceBonus = sampleVerifiedSources.length * 2;
    const confidence = Math.min(98, baseConfidence + sourceBonus);

    const response: ChatMessage = {
      id: generateMessageId(),
      content: 'I received your message! This is a placeholder response with **Phase 4 Trust & Transparency** features enabled.\n\nWhen the trust layer is active, you can:\n- View confidence scores on each response\n- Click "Reasoning" to see the AI\'s thought process\n- Check source reliability and verification status\n- See trust metrics at the top of the conversation',
      type: 'assistant',
      timestamp: new Date().toISOString(),
      sources: sampleVerifiedSources
        .filter(s => s.url) // Only include sources with URLs
        .map(s => ({ id: s.id, title: s.title, url: s.url!, relevance: s.reliability / 100 })),
      confidence: confidence,
      reasoningSteps: sampleReasoningSteps
    };

    chatComponent.addMessage(response);
    inputComponent.isLoading = false;
    chatComponent.isLoading = false;
  }, 1500);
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
  // Return morning theme as default for now
  // Full implementation in Phase 2
  return morningTheme;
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
    const testListener = eventBus.on('test', () => {});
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

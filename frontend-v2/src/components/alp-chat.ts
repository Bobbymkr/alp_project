/**
 * ALP Chat Component
 * Main chat container managing message list, scrolling, and loading states
 */

import { AlpComponent, defineComponent } from './base';
import { AlpMessage } from './alp-message';
import type { MessageSource } from './alp-message';

export interface ChatMessage {
  id: string;
  content: string;
  type: 'user' | 'assistant';
  timestamp: string;
  sources?: MessageSource[];
  confidence?: number;
  reasoningSteps?: import('./alp-reasoning').ReasoningStep[];
}

// Re-export MessageSource for convenience
export type { MessageSource };

export interface ChatProps {
  messages: ChatMessage[];
  isLoading: boolean;
  title?: string;
  showTrustLayer?: boolean;
}

/**
 * AlpChat Component
 * @element alp-chat
 * @fires message-added - When a new message is added
 * @fires scroll-to-bottom - When chat scrolls to bottom
 */
export class AlpChat extends AlpComponent {
  private messageContainer: HTMLElement | null = null;
  private scrollTimeout: ReturnType<typeof setTimeout> | null = null;
  private currentReasoning: import('./alp-reasoning').ReasoningStep[] | null = null;

  protected initialize(): void {
    this.setProps({
      messages: [],
      isLoading: false,
      title: 'Chat',
      showTrustLayer: false
    });
  }

  /**
   * Set chat messages
   */
  set messages(value: ChatMessage[]) {
    this.setProp('messages', value);
  }

  get messages(): ChatMessage[] {
    return this.getProp<ChatMessage[]>('messages', [])!;
  }

  /**
   * Set loading state
   */
  set isLoading(value: boolean) {
    this.setProp('isLoading', value);
  }

  get isLoading(): boolean {
    return this.getProp<boolean>('isLoading', false)!;
  }

  /**
   * Set chat title
   */
  set title(value: string) {
    this.setProp('title', value);
  }

  get title(): string {
    return this.getProp<string>('title', 'Chat')!;
  }

  /**
   * Show trust layer with metrics and reasoning
   */
  set showTrustLayer(value: boolean) {
    this.setProp('showTrustLayer', value);
  }

  get showTrustLayer(): boolean {
    return this.getProp<boolean>('showTrustLayer', false)!;
  }

  /**
   * Calculate overall conversation confidence from all assistant messages
   */
  get overallConfidence(): number {
    const assistantMessages = this.messages.filter(m => m.type === 'assistant' && m.confidence);
    if (assistantMessages.length === 0) return 0;
    const total = assistantMessages.reduce((sum, m) => sum + (m.confidence || 0), 0);
    return Math.round(total / assistantMessages.length);
  }

  protected render(): void {
    const messages = this.messages;
    const isLoading = this.isLoading;
    const title = this.title;
    const showTrustLayer = this.showTrustLayer;
    const overallConfidence = this.overallConfidence;

    this.shadow.innerHTML = `
      <style>
        :host {
          display: flex;
          flex-direction: column;
          height: 100%;
          width: 100%;
          overflow: hidden;
          background: var(--color-background, #f8fafc);
          border-radius: var(--radius-lg, 8px);
          box-shadow: var(--elevation-2, 0 1px 3px 0 rgb(0 0 0 / 0.1));
        }

        .chat__header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          background: var(--color-surface, #ffffff);
          border-bottom: 1px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-lg, 8px) var(--radius-lg, 8px) 0 0;
          flex-shrink: 0;
        }

        .chat__title {
          font-size: var(--font-size-lg, 1.125rem);
          font-weight: var(--font-weight-semibold, 600);
          color: var(--color-text-primary, #0f172a);
          margin: 0;
        }

        .chat__status {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
          font-size: var(--font-size-sm, 0.875rem);
          color: var(--color-text-secondary, #475569);
        }

        .chat__status-indicator {
          width: 8px;
          height: 8px;
          border-radius: var(--radius-full, 9999px);
          background: var(--color-success, #22c55e);
          animation: pulse 2s infinite;
        }

        .chat__status-indicator--loading {
          background: var(--color-warning, #f59e0b);
          animation: pulse 1s infinite;
        }

        .chat__trust-panel {
          flex-shrink: 0;
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          background: var(--color-surface, #ffffff);
          border-bottom: 1px solid var(--color-border, #e2e8f0);
        }

        .chat__container {
          flex: 1;
          overflow-y: auto;
          overflow-x: hidden;
          padding: var(--spacing-4, 16px);
          display: flex;
          flex-direction: column;
          scroll-behavior: smooth;
        }

        .chat__container::-webkit-scrollbar {
          width: 6px;
        }

        .chat__container::-webkit-scrollbar-track {
          background: transparent;
        }

        .chat__container::-webkit-scrollbar-thumb {
          background: var(--color-border, #e2e8f0);
          border-radius: var(--radius-full, 9999px);
        }

        .chat__container::-webkit-scrollbar-thumb:hover {
          background: var(--color-text-tertiary, #94a3b8);
        }

        .chat__empty {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          height: 100%;
          text-align: center;
          padding: var(--spacing-8, 32px);
          color: var(--color-text-secondary, #475569);
        }

        .chat__empty-icon {
          width: 48px;
          height: 48px;
          margin-bottom: var(--spacing-4, 16px);
          opacity: 0.5;
        }

        .chat__empty-text {
          font-size: var(--font-size-base, 1rem);
          margin: 0;
        }

        .chat__loading-container {
          display: flex;
          justify-content: flex-start;
          margin-top: var(--spacing-2, 8px);
        }

        .chat__scroll-button {
          position: absolute;
          bottom: var(--spacing-4, 16px);
          right: var(--spacing-4, 16px);
          width: 40px;
          height: 40px;
          border-radius: var(--radius-full, 9999px);
          background: var(--color-surface, #ffffff);
          border: 1px solid var(--color-border, #e2e8f0);
          box-shadow: var(--elevation-2, 0 1px 3px 0 rgb(0 0 0 / 0.1));
          cursor: pointer;
          display: flex;
          align-items: center;
          justify-content: center;
          opacity: 0;
          transition: opacity var(--motion-duration-normal, 150ms) ease;
          z-index: 10;
        }

        .chat__scroll-button.visible {
          opacity: 1;
        }

        .chat__scroll-button:hover {
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
        }

        @keyframes pulse {
          0%, 100% {
            opacity: 1;
          }
          50% {
            opacity: 0.5;
          }
        }

        .chat__reasoning-modal {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          z-index: var(--z-index-modal, 1400);
          display: flex;
          align-items: center;
          justify-content: center;
          padding: var(--spacing-4, 16px);
        }

        .chat__reasoning-backdrop {
          position: absolute;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: rgba(0, 0, 0, 0.5);
          backdrop-filter: blur(4px);
        }

        .chat__reasoning-panel {
          position: relative;
          width: 100%;
          max-width: 600px;
          max-height: 80vh;
          background: var(--color-surface, #ffffff);
          border-radius: var(--radius-lg, 8px);
          box-shadow: var(--elevation-5, 0 20px 25px -5px rgb(0 0 0 / 0.1));
          overflow: hidden;
          z-index: 1;
        }

        .chat__reasoning-close {
          position: absolute;
          top: var(--spacing-3, 12px);
          right: var(--spacing-3, 12px);
          width: 32px;
          height: 32px;
          border-radius: var(--radius-full, 9999px);
          background: var(--color-elevated, #f1f5f9);
          border: none;
          cursor: pointer;
          display: flex;
          align-items: center;
          justify-content: center;
          z-index: 2;
          transition: all var(--motion-duration-fast, 100ms) ease;
        }

        .chat__reasoning-close:hover {
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
        }

        .chat__reasoning-close svg {
          width: 16px;
          height: 16px;
          color: var(--color-text-secondary, #475569);
        }
      </style>
      <div class="chat__header">
        <h2 class="chat__title">${title}</h2>
        <div class="chat__status">
          <span class="chat__status-indicator ${isLoading ? 'chat__status-indicator--loading' : ''}"></span>
          <span>${isLoading ? 'Thinking...' : 'Online'}</span>
        </div>
      </div>
      ${showTrustLayer && messages.length > 0 ? `
        <div class="chat__trust-panel" id="trust-panel">
          <alp-trust-metrics 
            overall="${overallConfidence}" 
            sources="${this.calculateSourceScore()}" 
            context="${this.calculateContextScore()}" 
            recency="${this.calculateRecencyScore()}"
          ></alp-trust-metrics>
        </div>
      ` : ''}
      <div class="chat__container" id="message-container">
        ${messages.length === 0 
          ? `<div class="chat__empty">
              <svg class="chat__empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
              </svg>
              <p class="chat__empty-text">Start a conversation...</p>
            </div>`
          : ''
        }
      </div>
      ${showTrustLayer ? `
        <div class="chat__reasoning-modal" id="reasoning-modal" style="display: none;">
          <div class="chat__reasoning-backdrop"></div>
          <div class="chat__reasoning-panel" id="reasoning-panel-content">
            <button class="chat__reasoning-close" id="close-reasoning" aria-label="Close reasoning panel">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M6 18L18 6M6 6l12 12"/>
              </svg>
            </button>
            <alp-reasoning id="reasoning-component" title="Reasoning Process"></alp-reasoning>
          </div>
        </div>
      ` : ''}
    `;

    // Store reference to container
    this.messageContainer = this.shadow.getElementById('message-container');

    // Render all messages
    this.renderMessages();
    
    // Render reasoning if available
    if (showTrustLayer && this.currentReasoning) {
      this.renderReasoning(this.currentReasoning);
    }
  }

  /**
   * Render all messages into the container
   */
  private renderMessages(): void {
    if (!this.messageContainer) return;

    // Clear existing messages (keep empty state if needed)
    const emptyState = this.messageContainer.querySelector('.chat__empty');
    if (emptyState && this.messages.length > 0) {
      emptyState.remove();
    }

    // Add all messages
    this.messages.forEach(message => {
      const messageEl = document.createElement('alp-message') as AlpMessage;
      messageEl.id = message.id;
      messageEl.content = message.content;
      messageEl.type = message.type;
      messageEl.timestamp = message.timestamp;
      if (message.sources) {
        messageEl.sources = message.sources;
      }
      // Add trust features for assistant messages
      if (message.type === 'assistant' && this.showTrustLayer) {
        messageEl.confidence = message.confidence || 0;
        messageEl.showReasoningButton = !!message.reasoningSteps;
        
        // Listen for reasoning request
        messageEl.addEventListener('show-reasoning', (e) => this.handleShowReasoning(e as CustomEvent));
      }
      this.messageContainer!.appendChild(messageEl);
    });

    // Add loading indicator if needed
    if (this.isLoading && this.messages.length > 0) {
      const loadingEl = document.createElement('alp-message') as AlpMessage;
      loadingEl.type = 'assistant';
      loadingEl.isLoading = true;
      loadingEl.content = '';
      this.messageContainer.appendChild(loadingEl);
    }

    // Scroll to bottom
    this.scrollToBottom();
  }

  /**
   * Add a new message to the chat
   */
  addMessage(message: ChatMessage): void {
    const messages = [...this.messages, message];
    this.messages = messages;
    this.emit('message-added', { message });
  }

  /**
   * Clear all messages
   */
  clearMessages(): void {
    this.messages = [];
    this.render();
  }

  /**
   * Update the last assistant message (for streaming)
   */
  updateLastMessage(content: string, sources?: MessageSource[]): void {
    const messages = this.messages;
    const lastMessage = messages[messages.length - 1];
    
    if (lastMessage && lastMessage.type === 'assistant') {
      lastMessage.content = content;
      if (sources) {
        lastMessage.sources = sources;
      }
      this.messages = [...messages];
    }
  }

  /**
   * Scroll to the bottom of the chat
   */
  scrollToBottom(): void {
    if (this.scrollTimeout) {
      clearTimeout(this.scrollTimeout);
    }

    this.scrollTimeout = setTimeout(() => {
      if (this.messageContainer) {
        this.messageContainer.scrollTop = this.messageContainer.scrollHeight;
        this.emit('scroll-to-bottom', {});
      }
    }, 50);
  }

  protected attachEventListeners(): void {
    // Listen for scroll events to show/hide scroll button
    if (this.messageContainer) {
      this.messageContainer.addEventListener('scroll', () => {
        // Could implement scroll button visibility here
      });
    }

    // Listen for close reasoning button
    if (this.showTrustLayer) {
      const closeBtn = this.$('#close-reasoning');
      if (closeBtn) {
        closeBtn.addEventListener('click', () => this.hideReasoning());
      }

      // Close on backdrop click
      const backdrop = this.$('.chat__reasoning-backdrop');
      if (backdrop) {
        backdrop.addEventListener('click', () => this.hideReasoning());
      }
    }
  }

  protected beforeDisconnect(): void {
    if (this.scrollTimeout) {
      clearTimeout(this.scrollTimeout);
    }
  }

  /**
   * Calculate source reliability score based on message sources
   */
  private calculateSourceScore(): number {
    const assistantMessages = this.messages.filter(m => m.type === 'assistant' && m.sources && m.sources.length > 0);
    if (assistantMessages.length === 0) return 0;
    
    // Average based on number of sources per message
    const avgSources = assistantMessages.reduce((sum, m) => sum + (m.sources?.length || 0), 0) / assistantMessages.length;
    // Score: more sources = higher score, max at 5 sources
    return Math.min(100, Math.round((avgSources / 5) * 100));
  }

  /**
   * Calculate context match score (placeholder - would use actual context matching)
   */
  private calculateContextScore(): number {
    // Placeholder: use confidence as proxy for context match
    return Math.round(this.overallConfidence * 0.9);
  }

  /**
   * Calculate recency score (placeholder - would use actual timestamp analysis)
   */
  private calculateRecencyScore(): number {
    // Placeholder: assume recent data
    return 85;
  }

  /**
   * Render reasoning steps in the panel
   */
  private renderReasoning(steps: import('./alp-reasoning').ReasoningStep[]): void {
    const reasoningComponent = this.shadow.getElementById('reasoning-component') as import('./alp-reasoning').AlpReasoning | null;
    if (reasoningComponent) {
      reasoningComponent.steps = steps;
    }
    this.currentReasoning = steps;
  }

  /**
   * Show reasoning modal
   */
  showReasoning(steps?: import('./alp-reasoning').ReasoningStep[]): void {
    if (!this.showTrustLayer) return;
    
    if (steps) {
      this.renderReasoning(steps);
    }
    
    const modal = this.shadow.getElementById('reasoning-modal');
    if (modal) {
      modal.style.display = 'block';
    }
  }

  /**
   * Hide reasoning modal
   */
  hideReasoning(): void {
    const modal = this.shadow.getElementById('reasoning-modal');
    if (modal) {
      modal.style.display = 'none';
    }
  }

  /**
   * Handle show-reasoning event from a message
   */
  private handleShowReasoning(event: CustomEvent): void {
    const messageId = event.detail?.messageId;
    const message = this.messages.find(m => m.id === messageId);
    
    if (message?.reasoningSteps) {
      this.showReasoning(message.reasoningSteps);
    } else {
      // Show default reasoning for the last assistant message
      const lastAssistant = [...this.messages].reverse().find(m => m.type === 'assistant');
      if (lastAssistant?.reasoningSteps) {
        this.showReasoning(lastAssistant.reasoningSteps);
      }
    }
    
    this.emit('reasoning-requested', { messageId, message });
  }
}

// Register component
defineComponent('alp-chat', AlpChat);

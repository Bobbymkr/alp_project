/**
 * ALP Chat Component
 * Main chat container managing message list, scrolling, and loading states
 * Uses differential rendering: only appends new messages, never re-renders all
 */

import { AlpComponent, defineComponent } from './base';
import { AlpMessage } from './alp-message';
import type { MessageSource } from './alp-message';
import { encodeHtml } from '../core/security/index';
// Import the Advisory component for element registration
import './alp-advisor';
import type { AdvisoryData } from './alp-advisor';

export interface ChatMessage {
  id: string;
  content: string;
  type: 'user' | 'assistant';
  timestamp: string;
  sources?: MessageSource[];
  advisoryData?: AdvisoryData;
}

// Re-export MessageSource for convenience
export type { MessageSource };

export interface ChatProps {
  messages: ChatMessage[];
  isLoading: boolean;
  title?: string;
  domain?: string;
  readinessScore?: number;
  nodeCount?: number;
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
  private renderedMessageCount = 0;
  private loadingIndicator: HTMLElement | null = null;

  protected initialize(): void {
    this.setProps({
      messages: [],
      isLoading: false,
      title: 'Mission Control',
      domain: 'Artificial Intelligence',
      readinessScore: 0,
      nodeCount: 0
    });
  }

  get domain(): string { return this.getProp<string>('domain', 'None')!; }
  set domain(value: string) { this.setProp('domain', value); }

  get readinessScore(): number { return this.getProp<number>('readinessScore', 0)!; }
  set readinessScore(value: number) { this.setProp('readinessScore', value); }

  get nodeCount(): number { return this.getProp<number>('nodeCount', 0)!; }
  set nodeCount(value: number) { this.setProp('nodeCount', value); }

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
   * Override onPropChange for targeted DOM updates instead of full re-render.
   * This prevents destroying existing message elements on every prop change.
   */
  protected onPropChange(key: string, _newValue: unknown, _oldValue: unknown): void {
    if (!this.componentConnected || !this.messageContainer) return;

    switch (key) {
      case 'messages':
        this.syncMessages();
        break;
      case 'isLoading':
        this.updateLoadingState();
        this.updateStatusIndicator();
        break;
      case 'title':
      case 'domain':
      case 'readinessScore':
      case 'nodeCount':
        this.updateDashboard();
        break;
    }
  }

  private updateDashboard(): void {
    this.updateTitle();
    const dashboardEl = this.shadow.querySelector('.chat__dashboard');
    if (dashboardEl) {
      dashboardEl.innerHTML = this.getDashboardHTML();
    }
  }

  private getDashboardHTML(): string {
    return `
      <div class="chat__metric">
        <span class="chat__metric-pulse"></span>
        <span class="chat__metric-label">DOMAIN</span>
        <span class="chat__metric-value">${encodeHtml(this.domain)}</span>
      </div>
      <div class="chat__metric">
        <span class="chat__metric-label">READINESS</span>
        <span class="chat__metric-value">${this.readinessScore}%</span>
      </div>
      <div class="chat__metric">
        <span class="chat__metric-label">NODES</span>
        <span class="chat__metric-value">${this.nodeCount.toLocaleString()}</span>
      </div>
    `;
  }

  protected render(): void {
    const title = encodeHtml(this.title);
    const isLoading = this.isLoading;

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

        .chat__dashboard {
          display: flex;
          align-items: center;
          gap: var(--spacing-5, 24px);
          padding: var(--spacing-2, 8px) var(--spacing-4, 16px);
          background: linear-gradient(90deg, var(--color-surface, #ffffff), var(--color-background, #f8fafc));
          border-bottom: 1px solid var(--color-border, #e2e8f0);
          font-size: var(--font-size-sm, 0.875rem);
          flex-shrink: 0;
        }

        .chat__metric {
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .chat__metric-label {
          color: var(--color-text-tertiary, #94a3b8);
          font-weight: 600;
          text-transform: uppercase;
          letter-spacing: 0.05em;
          font-size: 0.7rem;
        }

        .chat__metric-value {
          color: var(--color-text-primary, #0f172a);
          font-weight: 600;
          font-family: var(--font-mono, monospace);
        }

        .chat__metric-pulse {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: var(--color-success, #22c55e);
          box-shadow: 0 0 8px var(--color-success, #22c55e);
          animation: pulse-breathing 3s ease-in-out infinite;
        }

        @keyframes pulse-breathing {
          0%, 100% { transform: scale(0.9); opacity: 0.7; }
          50% { transform: scale(1.1); opacity: 1; box-shadow: 0 0 12px var(--color-success); }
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
      </style>
      <div class="chat__header">
        <h2 class="chat__title" id="chat-title">${title}</h2>
        <div class="chat__status">
          <span class="chat__status-indicator ${isLoading ? 'chat__status-indicator--loading' : ''}" id="status-dot"></span>
          <span id="status-text">${isLoading ? 'Thinking...' : 'Online'}</span>
        </div>
      </div>
      <div class="chat__dashboard">
        ${this.getDashboardHTML()}
      </div>
      <div class="chat__container" id="message-container">
        <div class="chat__empty" id="empty-state">
          <svg class="chat__empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
          </svg>
          <p class="chat__empty-text">Start a conversation...</p>
        </div>
      </div>
    `;

    // Store references
    this.messageContainer = this.shadow.getElementById('message-container');
    this.renderedMessageCount = 0;
    this.loadingIndicator = null;

    // Render initial messages differentially
    this.syncMessages();
  }

  /**
   * Sync rendered messages with data — only append new ones
   */
  private syncMessages(): void {
    if (!this.messageContainer) return;

    const messages = this.messages;

    // Hide/show empty state
    const emptyState = this.shadow.getElementById('empty-state');
    if (emptyState) {
      emptyState.style.display = messages.length === 0 ? '' : 'none';
    }

    // Remove loading indicator before syncing
    this.removeLoadingIndicator();

    // If messages were cleared or reduced, rebuild
    if (messages.length < this.renderedMessageCount) {
      const existingMessages = this.messageContainer.querySelectorAll('alp-message');
      existingMessages.forEach(el => el.remove());
      this.renderedMessageCount = 0;
    }

    // Append only NEW messages (differential)
    for (let i = this.renderedMessageCount; i < messages.length; i++) {
      const message = messages[i];
      if (!message) continue;

      if (message.advisoryData) {
        // Render optional accompanying text
        if (message.content && message.content.trim().length > 0) {
          const messageEl = document.createElement('alp-message') as AlpMessage;
          messageEl.content = message.content;
          messageEl.type = message.type;
          messageEl.timestamp = message.timestamp;
          this.messageContainer.appendChild(messageEl);
        }

        // Render the Advisory UI Web Component!
        const advisorEl = document.createElement('alp-advisor') as any;
        advisorEl.data = message.advisoryData;
        this.messageContainer.appendChild(advisorEl);
      } else {
        const messageEl = document.createElement('alp-message') as AlpMessage;
        messageEl.content = message.content;
        messageEl.type = message.type;
        messageEl.timestamp = message.timestamp;
        if (message.sources) {
          messageEl.sources = message.sources;
        }
        this.messageContainer.appendChild(messageEl);
      }
    }

    this.renderedMessageCount = messages.length;

    // Update last message content (for streaming updates)
    if (messages.length > 0) {
      const lastMsg = messages[messages.length - 1];
      const allRendered = this.messageContainer.querySelectorAll('alp-message');
      const lastRendered = allRendered[allRendered.length - 1] as AlpMessage | undefined;
      if (lastRendered && lastMsg) {
        lastRendered.content = lastMsg.content;
        if (lastMsg.sources) {
          lastRendered.sources = lastMsg.sources;
        }
      }
    }

    // Re-add loading if needed
    this.updateLoadingState();
    this.scrollToBottom();
  }

  /**
   * Update loading indicator without re-rendering messages
   */
  private updateLoadingState(): void {
    if (!this.messageContainer) return;

    if (this.isLoading && this.messages.length > 0) {
      if (!this.loadingIndicator) {
        this.loadingIndicator = document.createElement('alp-message') as AlpMessage;
        (this.loadingIndicator as AlpMessage).type = 'assistant';
        (this.loadingIndicator as AlpMessage).isLoading = true;
        (this.loadingIndicator as AlpMessage).content = '';
        this.loadingIndicator.setAttribute('data-loading', 'true');
        this.messageContainer.appendChild(this.loadingIndicator);
        this.scrollToBottom();
      }
    } else {
      this.removeLoadingIndicator();
    }
  }

  private removeLoadingIndicator(): void {
    if (this.loadingIndicator && this.loadingIndicator.parentNode) {
      this.loadingIndicator.remove();
      this.loadingIndicator = null;
    }
  }

  /**
   * Update status indicator without re-rendering
   */
  private updateStatusIndicator(): void {
    const dot = this.shadow.getElementById('status-dot');
    const text = this.shadow.getElementById('status-text');
    if (dot) {
      dot.className = `chat__status-indicator ${this.isLoading ? 'chat__status-indicator--loading' : ''}`;
    }
    if (text) {
      text.textContent = this.isLoading ? 'Thinking...' : 'Online';
    }
  }

  /**
   * Update title without re-rendering
   */
  private updateTitle(): void {
    const titleEl = this.shadow.getElementById('chat-title');
    if (titleEl) {
      titleEl.textContent = this.title;
    }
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
    if (this.messageContainer) {
      this.messageContainer.addEventListener('scroll', () => {
        // Could implement scroll button visibility here
      });
    }
  }

  protected beforeDisconnect(): void {
    if (this.scrollTimeout) {
      clearTimeout(this.scrollTimeout);
    }
  }
}

// Register component
defineComponent('alp-chat', AlpChat);

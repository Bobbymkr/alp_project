/**
 * ALP Chat View Component
 * Main chat interface with streaming, citations, and history
 * 
 * Features:
 * - Message list with virtual scrolling
 * - Streaming text animation
 * - Citation display and navigation
 * - Message editing and deletion
 * - Auto-scroll to bottom
 */

import { LitElement, html, css } from 'lit';
import { property, state } from 'lit/decorators.js';
import { classMap } from 'lit/directives/class-map.js';
import { when } from 'lit/directives/when.js';
import { repeat } from 'lit/directives/repeat.js';
import { unsafeHTML } from 'lit/directives/unsafe-html.js';

import { getChatStore, type Message, type Citation, type Conversation } from '../core/chat/store';

// ============================================================================
// Chat View Component
// ============================================================================

export class ChatView extends LitElement {
  static styles = css`
    :host {
      display: flex;
      flex-direction: column;
      height: 100%;
      background: #f8fafc;
    }

    /* Header */
    .chat-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 12px 20px;
      background: white;
      border-bottom: 1px solid #e2e8f0;
      flex-shrink: 0;
    }

    .chat-title {
      font-size: 16px;
      font-weight: 600;
      color: #1e293b;
    }

    .chat-actions {
      display: flex;
      gap: 8px;
    }

    .btn-icon {
      width: 36px;
      height: 36px;
      border: none;
      background: transparent;
      border-radius: 8px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 18px;
      transition: all 0.2s;
    }

    .btn-icon:hover {
      background: #f1f5f9;
    }

    /* Messages Container */
    .messages-container {
      flex: 1;
      overflow-y: auto;
      padding: 20px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    /* Message */
    .message {
      display: flex;
      gap: 12px;
      max-width: 85%;
    }

    .message.user {
      align-self: flex-end;
      flex-direction: row-reverse;
    }

    .message.assistant {
      align-self: flex-start;
    }

    .message-avatar {
      width: 36px;
      height: 36px;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 16px;
      flex-shrink: 0;
    }

    .message.user .message-avatar {
      background: #3b82f6;
    }

    .message.assistant .message-avatar {
      background: #10b981;
    }

    .message-content-wrapper {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }

    .message-bubble {
      padding: 12px 16px;
      border-radius: 16px;
      font-size: 15px;
      line-height: 1.5;
      position: relative;
    }

    .message.user .message-bubble {
      background: #3b82f6;
      color: white;
      border-bottom-right-radius: 4px;
    }

    .message.assistant .message-bubble {
      background: white;
      color: #1e293b;
      border: 1px solid #e2e8f0;
      border-bottom-left-radius: 4px;
    }

    .message.streaming .message-bubble::after {
      content: '▋';
      animation: blink 1s infinite;
      margin-left: 2px;
    }

    @keyframes blink {
      0%, 50% { opacity: 1; }
      51%, 100% { opacity: 0; }
    }

    .message-actions {
      display: flex;
      gap: 8px;
      opacity: 0;
      transition: opacity 0.2s;
    }

    .message:hover .message-actions {
      opacity: 1;
    }

    .message-action-btn {
      padding: 4px 8px;
      border: none;
      background: transparent;
      color: #64748b;
      font-size: 12px;
      cursor: pointer;
      border-radius: 4px;
      transition: all 0.2s;
    }

    .message-action-btn:hover {
      background: #f1f5f9;
      color: #334155;
    }

    /* Citations */
    .citations {
      margin-top: 12px;
      padding-top: 12px;
      border-top: 1px solid #e2e8f0;
    }

    .citations-title {
      font-size: 12px;
      font-weight: 600;
      color: #64748b;
      margin-bottom: 8px;
    }

    .citation-item {
      display: flex;
      align-items: flex-start;
      gap: 8px;
      padding: 8px;
      background: #f8fafc;
      border-radius: 8px;
      margin-bottom: 8px;
      font-size: 13px;
      cursor: pointer;
      transition: all 0.2s;
    }

    .citation-item:hover {
      background: #f1f5f9;
    }

    .citation-number {
      width: 20px;
      height: 20px;
      background: #3b82f6;
      color: white;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 11px;
      font-weight: 600;
      flex-shrink: 0;
    }

    .citation-text {
      flex: 1;
      color: #475569;
      line-height: 1.4;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .citation-source {
      color: #64748b;
      font-size: 11px;
      margin-top: 2px;
    }

    /* Input Area */
    .input-area {
      padding: 16px 20px;
      background: white;
      border-top: 1px solid #e2e8f0;
      flex-shrink: 0;
    }

    .input-container {
      display: flex;
      gap: 12px;
      align-items: flex-end;
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      padding: 12px;
    }

    .input-container:focus-within {
      border-color: #3b82f6;
      box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
    }

    .message-input {
      flex: 1;
      border: none;
      background: transparent;
      font-size: 15px;
      line-height: 1.5;
      resize: none;
      min-height: 24px;
      max-height: 200px;
      outline: none;
      font-family: inherit;
    }

    .input-actions {
      display: flex;
      gap: 8px;
    }

    .send-btn {
      width: 36px;
      height: 36px;
      border: none;
      background: #3b82f6;
      color: white;
      border-radius: 8px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 18px;
      transition: all 0.2s;
    }

    .send-btn:hover:not(:disabled) {
      background: #2563eb;
    }

    .send-btn:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }

    /* Empty State */
    .empty-state {
      flex: 1;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 16px;
      color: #64748b;
      text-align: center;
      padding: 40px;
    }

    .empty-icon {
      font-size: 48px;
      opacity: 0.5;
    }

    .empty-title {
      font-size: 20px;
      font-weight: 600;
      color: #334155;
    }

    .empty-subtitle {
      font-size: 14px;
      max-width: 400px;
    }

    /* Loading Indicator */
    .loading-indicator {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 12px 16px;
      color: #64748b;
      font-size: 14px;
    }

    .loading-dots {
      display: flex;
      gap: 4px;
    }

    .loading-dot {
      width: 8px;
      height: 8px;
      background: #94a3b8;
      border-radius: 50%;
      animation: bounce 1.4s infinite ease-in-out;
    }

    .loading-dot:nth-child(1) { animation-delay: 0s; }
    .loading-dot:nth-child(2) { animation-delay: 0.2s; }
    .loading-dot:nth-child(3) { animation-delay: 0.4s; }

    @keyframes bounce {
      0%, 80%, 100% { transform: scale(0); }
      40% { transform: scale(1); }
    }

    /* Scroll to bottom button */
    .scroll-bottom-btn {
      position: absolute;
      bottom: 100px;
      right: 24px;
      width: 40px;
      height: 40px;
      border: none;
      background: white;
      border-radius: 50%;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 20px;
      transition: all 0.2s;
      z-index: 10;
    }

    .scroll-bottom-btn:hover {
      transform: translateY(-2px);
      box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
    }
  `;

  @property({ type: String })
  conversationId: string | null = null;

  @state()
  private messages: Message[] = [];

  @state()
  private isLoading: boolean = false;

  @state()
  private isStreaming: boolean = false;

  @state()
  private inputValue: string = '';

  @state()
  private conversation: Conversation | null = null;

  @state()
  private showScrollButton: boolean = false;

  private chatStore = getChatStore();
  private messagesContainer!: HTMLElement;
  private unsubscribe: (() => void) | null = null;

  connectedCallback() {
    super.connectedCallback();
    this.loadConversation();
    this.subscribeToChanges();
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    if (this.unsubscribe) {
      this.unsubscribe();
    }
  }

  updated(changedProperties: Map<string, unknown>) {
    if (changedProperties.has('conversationId')) {
      this.loadConversation();
    }

    // Auto-scroll to bottom when new messages arrive
    if (changedProperties.has('messages') && this.messagesContainer) {
      const isAtBottom = this.isScrolledToBottom();
      if (isAtBottom || this.isStreaming) {
        this.scrollToBottom();
      } else {
        this.showScrollButton = true;
      }
    }
  }

  private loadConversation() {
    if (this.conversationId) {
      this.conversation = this.chatStore.getConversation(this.conversationId);
    } else {
      this.conversation = this.chatStore.getCurrentConversation();
    }

    if (this.conversation) {
      this.messages = this.conversation.messages;
    } else {
      this.messages = [];
    }

    // Scroll to bottom after loading
    setTimeout(() => this.scrollToBottom(), 0);
  }

  private subscribeToChanges() {
    this.unsubscribe = this.chatStore.onMessage(() => {
      this.loadConversation();
    });
  }

  private isScrolledToBottom(): boolean {
    if (!this.messagesContainer) return true;
    const threshold = 100;
    return (
      this.messagesContainer.scrollHeight -
      this.messagesContainer.scrollTop -
      this.messagesContainer.clientHeight <
      threshold
    );
  }

  private scrollToBottom() {
    if (this.messagesContainer) {
      this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
      this.showScrollButton = false;
    }
  }

  private async sendMessage() {
    const content = this.inputValue.trim();
    if (!content || this.isLoading) return;

    this.inputValue = '';
    this.isLoading = true;
    this.isStreaming = true;

    const options: { conversationId?: string } = {};
    if (this.conversation?.id) {
      options.conversationId = this.conversation.id;
    }
    await this.chatStore.sendMessage(content, options);

    this.isLoading = false;
    this.isStreaming = false;
  }

  private handleInput(e: InputEvent) {
    const target = e.target as HTMLTextAreaElement;
    this.inputValue = target.value;

    // Auto-resize
    target.style.height = 'auto';
    target.style.height = Math.min(target.scrollHeight, 200) + 'px';
  }

  private handleKeyDown(e: KeyboardEvent) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      this.sendMessage();
    }
  }

  private copyMessage(content: string) {
    navigator.clipboard.writeText(content);
  }

  private renderMessage(message: Message) {
    const isUser = message.role === 'user';
    const classes = {
      message: true,
      user: isUser,
      assistant: !isUser,
      streaming: message.isStreaming || false
    };

    return html`
      <div class="${classMap(classes)}" data-message-id="${message.id}">
        <div class="message-avatar">
          ${isUser ? '👤' : '🤖'}
        </div>
        <div class="message-content-wrapper">
          <div class="message-bubble">
            ${unsafeHTML(this.formatContent(message.content))}
            
            ${when(
              message.citations && message.citations.length > 0,
              () => this.renderCitations(message.citations!)
            )}
          </div>
          
          ${when(
            !message.isStreaming,
            () => html`
              <div class="message-actions">
                <button 
                  class="message-action-btn"
                  @click="${() => this.copyMessage(message.content)}"
                >
                  Copy
                </button>
                ${when(
                  isUser,
                  () => html`
                    <button 
                      class="message-action-btn"
                      @click="${() => this.editMessage(message)}"
                    >
                      Edit
                    </button>
                  `
                )}
              </div>
            `
          )}
        </div>
      </div>
    `;
  }

  private renderCitations(citations: Citation[]) {
    return html`
      <div class="citations">
        <div class="citations-title">Sources</div>
        ${citations.map((citation, index) => html`
          <div class="citation-item" @click="${() => this.openCitation(citation)}">
            <div class="citation-number">${index + 1}</div>
            <div>
              <div class="citation-text">${citation.text}</div>
              <div class="citation-source">
                ${citation.documentName}${citation.page ? `, page ${citation.page}` : ''}
              </div>
            </div>
          </div>
        `)}
      </div>
    `;
  }

  private formatContent(content: string): string {
    // Simple markdown-like formatting
    return content
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/`(.*?)`/g, '<code style="background:#f1f5f9;padding:2px 4px;border-radius:4px;font-family:monospace;">$1</code>')
      .replace(/\n/g, '<br>');
  }

  private editMessage(message: Message) {
    // TODO: Implement message editing
    console.log('Edit message:', message.id);
  }

  private openCitation(citation: Citation) {
    // TODO: Open document viewer with citation
    console.log('Open citation:', citation);
  }

  private createNewConversation() {
    this.chatStore.createConversation();
    this.loadConversation();
  }

  render() {
    return html`
      <div class="chat-header">
        <div class="chat-title">
          ${this.conversation?.title || 'New Chat'}
        </div>
        <div class="chat-actions">
          <button class="btn-icon" @click="${this.createNewConversation}" title="New Chat">
            ➕
          </button>
        </div>
      </div>

      ${when(
        this.messages.length === 0,
        () => html`
          <div class="empty-state">
            <div class="empty-icon">💬</div>
            <div class="empty-title">Start a conversation</div>
            <div class="empty-subtitle">
              Ask me anything about your documents. I'll search through them and provide answers with citations.
            </div>
          </div>
        `,
        () => html`
          <div 
            class="messages-container"
            ${(el: HTMLElement) => { this.messagesContainer = el; }}
          >
            ${repeat(
              this.messages,
              (m) => m.id,
              (m) => this.renderMessage(m)
            )}
            
            ${when(
              this.isLoading && !this.isStreaming,
              () => html`
                <div class="loading-indicator">
                  <div class="loading-dots">
                    <div class="loading-dot"></div>
                    <div class="loading-dot"></div>
                    <div class="loading-dot"></div>
                  </div>
                  <span>Thinking...</span>
                </div>
              `
            )}
          </div>

          ${when(
            this.showScrollButton,
            () => html`
              <button class="scroll-bottom-btn" @click="${this.scrollToBottom}">
                ⬇️
              </button>
            `
          )}
        `
      )}

      <div class="input-area">
        <div class="input-container">
          <textarea
            class="message-input"
            placeholder="Type your message..."
            rows="1"
            .value="${this.inputValue}"
            ?disabled="${this.isLoading}"
            @input="${this.handleInput}"
            @keydown="${this.handleKeyDown}"
          ></textarea>
          <div class="input-actions">
            <button 
              class="send-btn"
              ?disabled="${!this.inputValue.trim() || this.isLoading}"
              @click="${this.sendMessage}"
            >
              ➤
            </button>
          </div>
        </div>
      </div>
    `;
  }
}

// ============================================================================
// Define Custom Element
// ============================================================================

customElements.define('alp-chat-view', ChatView);

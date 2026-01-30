/**
 * @fileoverview AlpChat Component - Main chat container with persona support
 * 
 * Features:
 * - Listens for persona changes from service
 * - Applies persona CSS variables to container
 * - Adjusts layout based on persona.layout settings
 * - Shows citations differently per persona
 * - Message history management
 */

import { LitElement, html, css } from 'lit';
import { customElement, state, property } from 'lit/decorators.js';
import { personaService } from '../core/services/persona.js';
import { PersonaConfig } from '../personas/config.js';
import './alp-message.js';
import './alp-input.js';

/** Interface for chat messages */
interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: string[];
  timestamp: Date;
}

/**
 * Main chat container component
 * @element alp-chat
 * @fires message-sent - Fired when user sends a message
 * @fires message-received - Fired when assistant responds
 */
@customElement('alp-chat')
export class AlpChat extends LitElement {
  
  /** Array of chat messages */
  @state()
  private messages: ChatMessage[] = [];
  
  /** Current persona configuration */
  @state()
  private currentPersona: PersonaConfig = personaService.getCurrentPersona();
  
  /** Whether chat is loading/processing */
  @property({ type: Boolean })
  loading = false;
  
  /** Persona service unsubscribe function */
  private unsubscribe?: () => void;
  
  static styles = css`
    :host {
      display: flex;
      flex-direction: column;
      height: 100%;
      max-height: 100vh;
      background: var(--persona-background, #ffffff);
      font-family: var(--persona-font, system-ui);
      line-height: var(--persona-line-height, 1.5);
    }
    
    .chat-header {
      padding: 16px 20px;
      background: var(--persona-primary, #333);
      color: white;
      border-bottom: 3px solid var(--persona-secondary, #666);
    }
    
    .chat-header h2 {
      margin: 0;
      font-size: 18px;
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    
    .persona-indicator {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 14px;
      opacity: 0.9;
      margin-top: 4px;
    }
    
    .messages-container {
      flex: 1;
      overflow-y: auto;
      padding: 20px;
      display: flex;
      flex-direction: column;
      gap: var(--persona-compact, 0) ? 12px : 20px;
    }
    
    .messages-container.compact {
      gap: 12px;
      padding: 12px 16px;
    }
    
    .welcome-message {
      text-align: center;
      padding: 40px 20px;
      color: #666;
    }
    
    .welcome-message h3 {
      color: var(--persona-primary, #333);
      margin-bottom: 12px;
    }
    
    .citations-panel {
      background: #f8f9fa;
      border-top: 1px solid #e0e0e0;
      padding: 16px 20px;
      max-height: 200px;
      overflow-y: auto;
    }
    
    .citations-panel h4 {
      margin: 0 0 12px 0;
      font-size: 14px;
      color: var(--persona-primary, #333);
    }
    
    .citation-item {
      font-size: 13px;
      color: #555;
      margin-bottom: 8px;
      padding-left: 16px;
      position: relative;
    }
    
    .citation-item::before {
      content: '[' attr(data-index) ']';
      position: absolute;
      left: 0;
      color: var(--persona-primary, #666);
      font-weight: 600;
    }
    
    .input-container {
      padding: 16px 20px;
      background: white;
      border-top: 1px solid #e0e0e0;
    }
    
    /* Academic specific styles */
    :host([data-persona="academic"]) .messages-container {
      gap: 24px;
    }
    
    /* Executive specific styles */
    :host([data-persona="executive"]) .messages-container {
      gap: 8px;
    }
    
    /* Conversational specific styles */
    :host([data-persona="conversational"]) .welcome-message {
      background: linear-gradient(135deg, #FFF8E1 0%, #FFECB3 100%);
      border-radius: 16px;
      margin: 20px;
    }
  `;
  
  connectedCallback(): void {
    super.connectedCallback();
    
    // Subscribe to persona changes
    this.unsubscribe = personaService.subscribe((persona) => {
      this.currentPersona = persona;
      this.applyPersonaStyles();
    });
    
    // Apply initial styles
    this.applyPersonaStyles();
  }
  
  disconnectedCallback(): void {
    super.disconnectedCallback();
    
    if (this.unsubscribe) {
      this.unsubscribe();
    }
  }
  
  /**
   * Apply persona-specific styles to the component
   * @private
   */
  private applyPersonaStyles(): void {
    // Set data attribute for CSS selectors
    this.setAttribute('data-persona', this.currentPersona.id);
    
    // Apply CSS variables to host
    const { colors, typography } = this.currentPersona;
    this.style.setProperty('--persona-primary', colors.primary);
    this.style.setProperty('--persona-secondary', colors.secondary);
    this.style.setProperty('--persona-background', colors.background);
    this.style.setProperty('--persona-font', typography.fontFamily);
    this.style.setProperty('--persona-line-height', String(typography.lineHeight));
    this.style.setProperty('--persona-compact', this.currentPersona.layout.compactMode ? '1' : '0');
  }
  
  /**
   * Add a new message to the chat
   * @param message - The message to add
   */
  public addMessage(message: ChatMessage): void {
    this.messages = [...this.messages, message];
    this.scrollToBottom();
  }
  
  /**
   * Clear all messages from the chat
   */
  public clearMessages(): void {
    this.messages = [];
  }
  
  /**
   * Handle user message submission
   * @param content - The message content
   */
  private handleUserMessage(content: string): void {
    // Auto-detect persona on first user message
    if (this.messages.length === 0) {
      const wasChanged = personaService.autoDetectAndSet(content, 0.3);
      if (wasChanged) {
        this.currentPersona = personaService.getCurrentPersona();
        this.applyPersonaStyles();
      }
    }
    
    const userMessage: ChatMessage = {
      id: `msg-${Date.now()}`,
      role: 'user',
      content,
      timestamp: new Date()
    };
    
    this.addMessage(userMessage);
    
    this.dispatchEvent(new CustomEvent('message-sent', {
      detail: { message: userMessage },
      bubbles: true,
      composed: true
    }));
  }
  
  /**
   * Scroll messages container to bottom
   * @private
   */
  private scrollToBottom(): void {
    setTimeout(() => {
      const container = this.shadowRoot?.querySelector('.messages-container');
      if (container) {
        container.scrollTop = container.scrollHeight;
      }
    }, 0);
  }
  
  /**
   * Get all citations from assistant messages
   * @private
   */
  private getAllCitations(): Array<{ index: number; text: string }> {
    const citations: Array<{ index: number; text: string }> = [];
    let index = 1;
    
    this.messages.forEach(msg => {
      if (msg.role === 'assistant' && msg.citations) {
        msg.citations.forEach(citation => {
          citations.push({ index, text: citation });
          index++;
        });
      }
    });
    
    return citations;
  }
  
  render() {
    const { layout, name, icon } = this.currentPersona;
    const allCitations = this.getAllCitations();
    const showCitationsPanel = layout.showCitations && allCitations.length > 0;
    
    return html`
      <div class="chat-header">
        <h2>ALP Chat</h2>
        <div class="persona-indicator">
          <span>${icon}</span>
          <span>${name} Mode</span>
        </div>
      </div>
      
      <div class="messages-container ${layout.compactMode ? 'compact' : ''}">
        ${this.messages.length === 0 ? html`
          <div class="welcome-message">
            <h3>Welcome to ALP</h3>
            <p>Start a conversation. The persona will adapt to your style.</p>
          </div>
        ` : html`
          ${this.messages.map(msg => html`
            <alp-message
              .message=${msg}
              .persona=${this.currentPersona}
              ?compact=${layout.compactMode}
            ></alp-message>
          `)}
        `}
        
        ${this.loading ? html`
          <alp-message
            .message=${{ 
              id: 'loading', 
              role: 'assistant', 
              content: 'Thinking...', 
              timestamp: new Date() 
            }}
            .persona=${this.currentPersona}
            ?loading=${true}
          ></alp-message>
        ` : null}
      </div>
      
      ${showCitationsPanel ? html`
        <div class="citations-panel">
          <h4>References</h4>
          ${allCitations.map(citation => html`
            <div class="citation-item" data-index="${citation.index}">
              ${citation.text}
            </div>
          `)}
        </div>
      ` : null}
      
      <div class="input-container">
        <alp-input
          .persona=${this.currentPersona}
          ?disabled=${this.loading}
          @submit="${(e: CustomEvent) => this.handleUserMessage(e.detail.content)}"
        ></alp-input>
      </div>
    `;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'alp-chat': AlpChat;
  }
}

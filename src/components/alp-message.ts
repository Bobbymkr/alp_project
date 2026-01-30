/**
 * @fileoverview AlpMessage Component - Chat message with persona-aware styling
 * 
 * Features:
 * - Different styling for academic, executive, and conversational personas
 * - Academic: Formal, citation-heavy, structured
 * - Executive: Bullet points, minimal, summary-first
 * - Conversational: Friendly, emoji support, casual
 */

import { LitElement, html, css } from 'lit';
import { customElement, property } from 'lit/decorators.js';
import { PersonaConfig } from '../../personas/config.js';

/** Interface for chat message data */
interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: string[];
  timestamp: Date;
}

/**
 * Individual chat message component
 * @element alp-message
 */
@customElement('alp-message')
export class AlpMessage extends LitElement {
  
  /** Message data object */
  @property({ type: Object })
  message!: ChatMessage;
  
  /** Current persona configuration for styling */
  @property({ type: Object })
  persona!: PersonaConfig;
  
  /** Whether to use compact layout */
  @property({ type: Boolean })
  compact = false;
  
  /** Whether message is loading placeholder */
  @property({ type: Boolean })
  loading = false;
  
  static styles = css`
    :host {
      display: block;
    }
    
    .message {
      display: flex;
      gap: 12px;
      padding: 12px;
      border-radius: 12px;
      max-width: 85%;
    }
    
    .message.user {
      margin-left: auto;
      background: var(--persona-primary, #666);
      color: white;
    }
    
    .message.assistant {
      margin-right: auto;
      background: var(--persona-background, #f5f5f5);
      border: 1px solid #e0e0e0;
    }
    
    .avatar {
      width: 36px;
      height: 36px;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      font-size: 18px;
      background: var(--persona-secondary, #999);
    }
    
    .message.user .avatar {
      background: rgba(255, 255, 255, 0.3);
    }
    
    .content {
      flex: 1;
      min-width: 0;
    }
    
    .content-text {
      font-family: var(--persona-font, system-ui);
      line-height: var(--persona-line-height, 1.5);
      font-size: 14px;
      white-space: pre-wrap;
      word-wrap: break-word;
    }
    
    .message.user .content-text {
      color: white;
    }
    
    .timestamp {
      font-size: 11px;
      color: #999;
      margin-top: 4px;
    }
    
    .message.user .timestamp {
      color: rgba(255, 255, 255, 0.7);
    }
    
    /* Loading animation */
    .loading-dots {
      display: flex;
      gap: 4px;
      padding: 8px 0;
    }
    
    .loading-dots span {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--persona-primary, #666);
      animation: bounce 1.4s infinite ease-in-out both;
    }
    
    .loading-dots span:nth-child(1) { animation-delay: -0.32s; }
    .loading-dots span:nth-child(2) { animation-delay: -0.16s; }
    
    @keyframes bounce {
      0%, 80%, 100% { transform: scale(0); }
      40% { transform: scale(1); }
    }
    
    /* Academic specific styles */
    :host([data-persona="academic"]) .message.assistant {
      font-family: var(--persona-font, "Merriweather", Georgia, serif);
      border-left: 4px solid var(--persona-primary, #1565C0);
    }
    
    :host([data-persona="academic"]) .content-text {
      text-align: justify;
    }
    
    /* Executive specific styles */
    :host([data-persona="executive"]) .message {
      padding: 8px 12px;
    }
    
    :host([data-persona="executive"]) .content-text {
      font-size: 13px;
    }
    
    :host([data-persona="executive"]) .content-text ::slotted(ul),
    :host([data-persona="executive"]) .content-text ::slotted(li) {
      margin: 4px 0;
    }
    
    /* Conversational specific styles */
    :host([data-persona="conversational"]) .message.assistant {
      border-radius: 18px 18px 18px 4px;
    }
    
    :host([data-persona="conversational"]) .message.user {
      border-radius: 18px 18px 4px 18px;
    }
    
    /* Citations */
    .citations {
      margin-top: 12px;
      padding-top: 12px;
      border-top: 1px solid rgba(0, 0, 0, 0.1);
      font-size: 12px;
    }
    
    .citation-link {
      color: var(--persona-primary, #666);
      text-decoration: none;
      margin-right: 8px;
    }
    
    .citation-link:hover {
      text-decoration: underline;
    }
    
    /* Compact mode */
    :host([compact]) .message {
      padding: 8px;
      max-width: 95%;
    }
    
    :host([compact]) .avatar {
      width: 28px;
      height: 28px;
      font-size: 14px;
    }
  `;
  
  /**
   * Format message content based on persona
   * @private
   */
  private formatContent(content: string): string {
    if (!this.persona || this.loading) {
      return content;
    }
    
    switch (this.persona.id) {
      case 'academic':
        return this.formatAcademicContent(content);
      case 'executive':
        return this.formatExecutiveContent(content);
      case 'conversational':
        return this.formatConversationalContent(content);
      default:
        return content;
    }
  }
  
  /**
   * Format content for academic persona
   * @private
   */
  private formatAcademicContent(content: string): string {
    // Add proper citation formatting if citations exist
    if (this.message.citations && this.message.citations.length > 0) {
      let index = 1;
      this.message.citations.forEach(() => {
        content = content.replace(
          new RegExp(`\\[${index}\\]`, 'g'),
          `<sup>[${index}]</sup>`
        );
        index++;
      });
    }
    
    return content;
  }
  
  /**
   * Format content for executive persona
   * @private
   */
  private formatExecutiveContent(content: string): string {
    // Convert bullet points to proper HTML if not already
    if (!content.includes('<ul>') && !content.includes('<li>')) {
      const lines = content.split('\n');
      let inList = false;
      let formatted = '';
      
      lines.forEach(line => {
        const trimmed = line.trim();
        if (trimmed.startsWith('•') || trimmed.startsWith('-') || trimmed.startsWith('*')) {
          if (!inList) {
            formatted += '<ul>';
            inList = true;
          }
          formatted += `<li>${trimmed.substring(1).trim()}</li>`;
        } else {
          if (inList) {
            formatted += '</ul>';
            inList = false;
          }
          formatted += line + '\n';
        }
      });
      
      if (inList) {
        formatted += '</ul>';
      }
      
      return formatted;
    }
    
    return content;
  }
  
  /**
   * Format content for conversational persona
   * @private
   */
  private formatConversationalContent(content: string): string {
    // Keep it friendly, no special formatting needed
    return content;
  }
  
  /**
   * Render citations section
   * @private
   */
  private renderCitations(): unknown {
    if (!this.message.citations || this.message.citations.length === 0) {
      return null;
    }
    
    if (!this.persona.layout.showCitations) {
      return null;
    }
    
    return html`
      <div class="citations">
        ${this.message.citations.map((citation, index) => html`
          <a 
            class="citation-link" 
            href="#citation-${this.message.id}-${index}"
            title="${citation}"
          >
            [${index + 1}]
          </a>
        `)}
      </div>
    `;
  }
  
  render() {
    const isUser = this.message.role === 'user';
    const formattedContent = this.formatContent(this.message.content);
    const timeString = this.message.timestamp.toLocaleTimeString([], { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
    
    // Set data attribute for CSS selectors
    if (this.persona) {
      this.setAttribute('data-persona', this.persona.id);
    }
    
    return html`
      <div class="message ${isUser ? 'user' : 'assistant'}">
        <div class="avatar">
          ${isUser ? '👤' : (this.persona?.icon || '🤖')}
        </div>
        <div class="content">
          ${this.loading ? html`
            <div class="loading-dots">
              <span></span>
              <span></span>
              <span></span>
            </div>
          ` : html`
            <div class="content-text" .innerHTML="${formattedContent}"></div>
            ${this.renderCitations()}
          `}
          <div class="timestamp">${timeString}</div>
        </div>
      </div>
    `;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'alp-message': AlpMessage;
  }
}

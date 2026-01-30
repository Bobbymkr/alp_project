/**
 * @fileoverview AlpInput Component - Message input with persona-aware styling
 * 
 * Features:
 * - Dynamic placeholder text based on persona
 * - Persona-specific styling
 * - Auto-resize textarea
 * - Keyboard shortcuts (Enter to send, Shift+Enter for newline)
 * - Submit event emission
 */

import { LitElement, html, css } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';
import { PersonaConfig } from '../../personas/config.js';

/**
 * Message input component
 * @element alp-input
 * @fires submit - Fired when user submits a message
 */
@customElement('alp-input')
export class AlpInput extends LitElement {
  
  /** Current persona configuration for styling and placeholder */
  @property({ type: Object })
  persona!: PersonaConfig;
  
  /** Whether input is disabled */
  @property({ type: Boolean })
  disabled = false;
  
  /** Current input value */
  @state()
  private value = '';
  
  /** Placeholder text based on persona */
  private getPlaceholder(): string {
    if (!this.persona) {
      return 'Type a message...';
    }
    
    switch (this.persona.id) {
      case 'academic':
        return 'Ask a research question or discuss academic topics...';
      case 'executive':
        return 'What do you need summarized or decided?';
      case 'conversational':
        return 'Hey! What can I help you with? 💬';
      default:
        return 'Type a message...';
    }
  }
  
  static styles = css`
    :host {
      display: block;
    }
    
    .input-container {
      display: flex;
      gap: 12px;
      align-items: flex-end;
      padding: 12px;
      background: var(--persona-background, white);
      border: 2px solid var(--persona-secondary, #e0e0e0);
      border-radius: 16px;
      transition: border-color 0.2s ease;
    }
    
    .input-container:focus-within {
      border-color: var(--persona-primary, #666);
      box-shadow: 0 0 0 3px var(--persona-secondary, rgba(0,0,0,0.1));
    }
    
    textarea {
      flex: 1;
      border: none;
      background: transparent;
      resize: none;
      font-family: var(--persona-font, system-ui);
      font-size: 14px;
      line-height: var(--persona-line-height, 1.5);
      min-height: 24px;
      max-height: 200px;
      padding: 0;
      outline: none;
    }
    
    textarea::placeholder {
      color: #999;
      font-style: italic;
    }
    
    textarea:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
    
    .send-button {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 40px;
      height: 40px;
      border-radius: 50%;
      border: none;
      background: var(--persona-primary, #666);
      color: white;
      cursor: pointer;
      transition: all 0.2s ease;
      flex-shrink: 0;
    }
    
    .send-button:hover:not(:disabled) {
      background: var(--persona-secondary, #999);
      transform: scale(1.05);
    }
    
    .send-button:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
    
    .send-button:focus-visible {
      outline: 3px solid var(--persona-secondary, #999);
      outline-offset: 2px;
    }
    
    .send-button svg {
      width: 20px;
      height: 20px;
    }
    
    /* Academic specific styles */
    :host([data-persona="academic"]) .input-container {
      border-radius: 8px;
      font-family: "Merriweather", Georgia, serif;
    }
    
    /* Executive specific styles */
    :host([data-persona="executive"]) .input-container {
      border-radius: 4px;
      padding: 8px 12px;
    }
    
    :host([data-persona="executive"]) textarea {
      font-size: 13px;
    }
    
    :host([data-persona="executive"]) .send-button {
      width: 36px;
      height: 36px;
    }
    
    /* Conversational specific styles */
    :host([data-persona="conversational"]) .input-container {
      border-radius: 24px;
      background: #FFF8E1;
    }
    
    /* Character count */
    .char-count {
      font-size: 11px;
      color: #999;
      text-align: right;
      margin-top: 4px;
      padding-right: 52px;
    }
    
    .char-count.warning {
      color: #ff9800;
    }
    
    .char-count.error {
      color: #f44336;
    }
  `;
  
  /**
   * Handle input changes
   * @private
   */
  private handleInput(e: Event): void {
    const target = e.target as HTMLTextAreaElement;
    this.value = target.value;
    
    // Auto-resize
    target.style.height = 'auto';
    target.style.height = Math.min(target.scrollHeight, 200) + 'px';
    
    this.requestUpdate();
  }
  
  /**
   * Handle keyboard events
   * @private
   */
  private handleKeydown(e: KeyboardEvent): void {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      this.submit();
    }
  }
  
  /**
   * Submit the current message
   * @private
   */
  private submit(): void {
    if (this.disabled || !this.value.trim()) {
      return;
    }
    
    const content = this.value.trim();
    
    // Dispatch submit event
    this.dispatchEvent(new CustomEvent('submit', {
      detail: { content },
      bubbles: true,
      composed: true
    }));
    
    // Clear input
    this.value = '';
    
    // Reset textarea height
    const textarea = this.shadowRoot?.querySelector('textarea');
    if (textarea) {
      textarea.style.height = 'auto';
    }
  }
  
  render() {
    const charCount = this.value.length;
    const maxChars = 2000;
    const charCountClass = charCount > maxChars * 0.9 ? 'error' : 
                          charCount > maxChars * 0.8 ? 'warning' : '';
    
    // Set data attribute for CSS selectors
    if (this.persona) {
      this.setAttribute('data-persona', this.persona.id);
    }
    
    return html`
      <div class="input-container">
        <textarea
          .value="${this.value}"
          placeholder="${this.getPlaceholder()}"
          ?disabled="${this.disabled}"
          rows="1"
          @input="${this.handleInput}"
          @keydown="${this.handleKeydown}"
          aria-label="Message input"
        ></textarea>
        
        <button 
          class="send-button"
          ?disabled="${this.disabled || !this.value.trim()}"
          @click="${this.submit}"
          aria-label="Send message"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"/>
          </svg>
        </button>
      </div>
      
      ${charCount > 0 ? html`
        <div class="char-count ${charCountClass}">
          ${charCount}/${maxChars}
        </div>
      ` : null}
    `;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'alp-input': AlpInput;
  }
}

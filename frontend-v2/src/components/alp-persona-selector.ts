/**
 * @fileoverview AlpPersonaSelector Component - Dropdown selector for choosing chat personas
 * 
 * Features:
 * - Button showing current persona icon
 * - Dropdown with all 3 personas
 * - Preview cards with colors and descriptions
 * - Checkmark on active selection
 * - Emits 'persona-change' event
 * - Accessible keyboard navigation
 */

import { LitElement, html, css } from 'lit';
import { customElement, state, property } from 'lit/decorators.js';
import { getAllPersonas, personas } from '../personas/config.js';
import type { PersonaId } from '../personas/config.js';
import { personaService } from '../core/services/persona.js';

/**
 * Persona selector dropdown component
 * @element alp-persona-selector
 * @fires persona-change - Fired when a new persona is selected
 */
@customElement('alp-persona-selector')
export class AlpPersonaSelector extends LitElement {
  
  /** Current selected persona ID */
  @state()
  private selectedPersonaId: PersonaId = personaService.getCurrentPersonaId();
  
  /** Whether dropdown is open */
  @state()
  private isOpen = false;
  
  /** Position of the dropdown relative to the button */
  @property({ type: String })
  position = 'bottom';
  
  /** All available personas */
  private allPersonas = getAllPersonas();
  
  /** Unsubscribe function for persona service */
  private unsubscribe?: () => void;
  
  private getDropdownPositionStyles(): string {
    const pos = this.position as 'bottom' | 'top' | 'left' | 'right';
    switch (pos) {
      case 'top':
        return 'bottom: 100%; margin-bottom: 8px;';
      case 'left':
        return 'right: 100%; margin-right: 8px; top: 0;';
      case 'right':
        return 'left: 100%; margin-left: 8px; top: 0;';
      case 'bottom':
      default:
        return 'top: 100%; margin-top: 8px;';
    }
  }
  
  static styles = css`
    :host {
      display: inline-block;
      position: relative;
    }
    
    .selector-button {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 8px 16px;
      background: var(--persona-background, #ffffff);
      border: 2px solid var(--persona-primary, #666);
      border-radius: 8px;
      cursor: pointer;
      font-family: var(--persona-font, system-ui);
      font-size: 14px;
      font-weight: 500;
      color: var(--persona-primary, #333);
      transition: all 0.2s ease;
      min-width: 140px;
      justify-content: space-between;
    }
    
    .selector-button:hover {
      background: var(--persona-primary, #666);
      color: white;
    }
    
    .selector-button:focus-visible {
      outline: 3px solid var(--persona-secondary, #999);
      outline-offset: 2px;
    }
    
    .selector-button .icon {
      font-size: 18px;
    }
    
    .selector-button .chevron {
      font-size: 12px;
      transition: transform 0.2s ease;
    }
    
    .selector-button[aria-expanded="true"] .chevron {
      transform: rotate(180deg);
    }
    
    .dropdown {
      position: absolute;
      background: white;
      border: 1px solid #e0e0e0;
      border-radius: 12px;
      box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
      padding: 8px;
      min-width: 280px;
      z-index: 1000;
      opacity: 0;
      visibility: hidden;
      transform: translateY(-8px);
      transition: all 0.2s ease;
    }
    
    .dropdown.open {
      opacity: 1;
      visibility: visible;
      transform: translateY(0);
    }
    
    .dropdown-header {
      padding: 8px 12px;
      font-size: 12px;
      font-weight: 600;
      color: #666;
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }
    
    .persona-option {
      display: flex;
      align-items: flex-start;
      gap: 12px;
      padding: 12px;
      border-radius: 8px;
      cursor: pointer;
      transition: background 0.15s ease;
      border: 2px solid transparent;
    }
    
    .persona-option:hover {
      background: #f5f5f5;
    }
    
    .persona-option:focus-visible {
      outline: none;
      border-color: #666;
      background: #f0f0f0;
    }
    
    .persona-option.active {
      border-color: var(--option-primary, #666);
      background: var(--option-bg, #f5f5f5);
    }
    
    .persona-icon {
      width: 40px;
      height: 40px;
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 20px;
      flex-shrink: 0;
    }
    
    .persona-info {
      flex: 1;
      min-width: 0;
    }
    
    .persona-name {
      font-weight: 600;
      font-size: 14px;
      color: #333;
      margin-bottom: 4px;
      display: flex;
      align-items: center;
      gap: 6px;
    }
    
    .persona-description {
      font-size: 12px;
      color: #666;
      line-height: 1.4;
    }
    
    .checkmark {
      color: var(--option-primary, #666);
      font-size: 16px;
      margin-left: auto;
    }
    
    .persona-option:not(.active) .checkmark {
      opacity: 0;
    }
    
    @media (max-width: 480px) {
      .dropdown {
        position: fixed;
        left: 16px;
        right: 16px;
        top: auto;
        bottom: 16px;
        min-width: auto;
      }
    }
  `;
  
  connectedCallback(): void {
    super.connectedCallback();
    
    // Subscribe to persona service changes
    this.unsubscribe = personaService.subscribe((persona) => {
      this.selectedPersonaId = persona.id;
    });
    
    // Close dropdown when clicking outside
    document.addEventListener('click', this.handleOutsideClick);
    document.addEventListener('keydown', this.handleKeydown);
  }
  
  disconnectedCallback(): void {
    super.disconnectedCallback();
    
    if (this.unsubscribe) {
      this.unsubscribe();
    }
    
    document.removeEventListener('click', this.handleOutsideClick);
    document.removeEventListener('keydown', this.handleKeydown);
  }
  
  private handleOutsideClick = (event: MouseEvent): void => {
    if (!this.contains(event.target as Node)) {
      this.isOpen = false;
    }
  };
  
  private handleKeydown = (event: KeyboardEvent): void => {
    if (event.key === 'Escape' && this.isOpen) {
      this.isOpen = false;
    }
  };
  
  private toggleDropdown(): void {
    this.isOpen = !this.isOpen;
  }
  
  private selectPersona(personaId: PersonaId): void {
    if (personaId === this.selectedPersonaId) {
      this.isOpen = false;
      return;
    }
    
    try {
      const newPersona = personaService.setPersona(personaId);
      this.selectedPersonaId = newPersona.id;
      this.isOpen = false;
      
      // Dispatch custom event
      this.dispatchEvent(new CustomEvent('persona-change', {
        detail: { 
          persona: newPersona,
          previousId: this.selectedPersonaId 
        },
        bubbles: true,
        composed: true
      }));
    } catch (error) {
      console.error('[AlpPersonaSelector] Failed to set persona:', error);
    }
  }
  
  render() {
    const currentPersona = personas[this.selectedPersonaId];
    
    return html`
      <button 
        class="selector-button"
        @click=${this.toggleDropdown}
        aria-haspopup="listbox"
        aria-expanded="${this.isOpen}"
        aria-label="Select chat persona. Current: ${currentPersona.name}"
      >
        <span class="icon">${currentPersona.icon}</span>
        <span>${currentPersona.name}</span>
        <span class="chevron">▼</span>
      </button>
      
      <div 
        class="dropdown ${this.isOpen ? 'open' : ''}"
        role="listbox"
        aria-label="Available personas"
        style="${this.getDropdownPositionStyles()}"
      >
        <div class="dropdown-header">Choose Persona</div>
        
        ${this.allPersonas.map(persona => html`
          <div
            class="persona-option ${this.selectedPersonaId === persona.id ? 'active' : ''}"
            role="option"
            aria-selected="${this.selectedPersonaId === persona.id}"
            style="
              --option-primary: ${persona.colors.primary};
              --option-bg: ${persona.colors.background};
            "
            @click=${() => this.selectPersona(persona.id)}
            tabindex="0"
            @keydown=${(e: KeyboardEvent) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                this.selectPersona(persona.id);
              }
            }}
          >
            <div 
              class="persona-icon"
              style="
                background: ${persona.colors.background};
                border: 2px solid ${persona.colors.primary};
              "
            >
              ${persona.icon}
            </div>
            <div class="persona-info">
              <div class="persona-name">
                ${persona.name}
                ${this.selectedPersonaId === persona.id ? html`
                  <span class="checkmark">✓</span>
                ` : null}
              </div>
              <div class="persona-description">${persona.description}</div>
            </div>
          </div>
        `)}
      </div>
    `;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'alp-persona-selector': AlpPersonaSelector;
  }
}

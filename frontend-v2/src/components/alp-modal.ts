/**
 * ALP Modal System
 * Accessible, animated modal component with focus management
 * 
 * Features:
 * - Focus trap within modal
 * - Keyboard navigation (Escape, Tab)
 * - Backdrop click to close
 * - Enter/exit animations
 * - Stacking support for nested modals
 * - ARIA compliant
 */

import { LitElement, html, css, nothing } from 'lit';
import { property, state } from 'lit/decorators.js';


// ============================================================================
// Types
// ============================================================================

export interface ModalOptions {
  title?: string;
  size?: 'small' | 'medium' | 'large' | 'fullscreen';
  closable?: boolean;
  backdropClosable?: boolean;
  escapeClosable?: boolean;
  animation?: 'fade' | 'slide' | 'zoom';
  animationDuration?: number;
}

export type ModalSize = 'small' | 'medium' | 'large' | 'fullscreen';
export type ModalAnimation = 'fade' | 'slide' | 'zoom';

// ============================================================================
// Focus Trap Utility
// ============================================================================

class FocusTrap {
  private element: HTMLElement;
  private previousActiveElement: Element | null = null;
  private focusableSelectors = [
    'button:not([disabled])',
    'input:not([disabled])',
    'select:not([disabled])',
    'textarea:not([disabled])',
    'a[href]',
    '[tabindex]:not([tabindex="-1"])'
  ].join(', ');

  constructor(element: HTMLElement) {
    this.element = element;
  }

  activate(): void {
    this.previousActiveElement = document.activeElement;
    this.trapFocus();
  }

  deactivate(): void {
    if (this.previousActiveElement instanceof HTMLElement) {
      this.previousActiveElement.focus();
    }
  }

  private trapFocus(): void {
    const focusableElements = this.getFocusableElements();
    
    if (focusableElements.length === 0) return;

    // Focus first element
    const firstElement = focusableElements[0];
    if (firstElement) {
      firstElement.focus();
    }

    // Add event listener for Tab key
    this.element.addEventListener('keydown', this.handleKeyDown);
  }

  private handleKeyDown = (event: KeyboardEvent): void => {
    if (event.key !== 'Tab') return;

    const focusableElements = this.getFocusableElements();
    if (focusableElements.length === 0) return;
    
    const firstElement = focusableElements[0];
    const lastElement = focusableElements[focusableElements.length - 1];

    // Shift + Tab on first element -> focus last
    if (event.shiftKey && document.activeElement === firstElement && lastElement) {
      event.preventDefault();
      lastElement.focus();
    }
    // Tab on last element -> focus first
    else if (!event.shiftKey && document.activeElement === lastElement && firstElement) {
      event.preventDefault();
      firstElement.focus();
    }
  };

  private getFocusableElements(): HTMLElement[] {
    return Array.from(this.element.querySelectorAll(this.focusableSelectors));
  }
}

// ============================================================================
// Modal Manager (Singleton)
// ============================================================================

class ModalManager {
  private static instance: ModalManager;
  private modals: Set<ModalContainer> = new Set();
  private overlay: HTMLElement | null = null;

  static getInstance(): ModalManager {
    if (!ModalManager.instance) {
      ModalManager.instance = new ModalManager();
    }
    return ModalManager.instance;
  }

  register(modal: ModalContainer): void {
    this.modals.add(modal);
    this.updateOverlay();
  }

  unregister(modal: ModalContainer): void {
    this.modals.delete(modal);
    this.updateOverlay();
  }

  private updateOverlay(): void {
    if (this.modals.size > 0 && !this.overlay) {
      this.createOverlay();
    } else if (this.modals.size === 0 && this.overlay) {
      this.removeOverlay();
    }
  }

  private createOverlay(): void {
    this.overlay = document.createElement('div');
    this.overlay.className = 'modal-overlay';
    this.overlay.style.cssText = `
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      background: rgba(0, 0, 0, 0.5);
      z-index: 9998;
      transition: opacity 0.2s ease-out;
    `;
    document.body.appendChild(this.overlay);
    
    // Prevent body scroll
    document.body.style.overflow = 'hidden';
  }

  private removeOverlay(): void {
    if (this.overlay) {
      this.overlay.style.opacity = '0';
      setTimeout(() => {
        this.overlay?.remove();
        this.overlay = null;
      }, 200);
    }
    
    // Restore body scroll
    document.body.style.overflow = '';
  }

  get topModal(): ModalContainer | undefined {
    return Array.from(this.modals).pop();
  }
}

// ============================================================================
// Modal Container Component
// ============================================================================

export class ModalContainer extends LitElement {
  static styles = css`
    :host {
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      z-index: 9999;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 20px;
      pointer-events: none;
    }

    .modal-backdrop {
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      background: rgba(0, 0, 0, 0.5);
      backdrop-filter: blur(2px);
      pointer-events: auto;
      transition: opacity 0.2s ease-out;
    }

    .modal-content {
      position: relative;
      background: white;
      border-radius: 12px;
      box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
      max-height: 90vh;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      pointer-events: auto;
      transition: transform 0.2s ease-out, opacity 0.2s ease-out;
    }

    /* Sizes */
    .modal-content.size-small {
      width: 100%;
      max-width: 400px;
    }

    .modal-content.size-medium {
      width: 100%;
      max-width: 600px;
    }

    .modal-content.size-large {
      width: 100%;
      max-width: 900px;
    }

    .modal-content.size-fullscreen {
      width: 100%;
      height: 100%;
      max-width: none;
      max-height: none;
      border-radius: 0;
    }

    /* Header */
    .modal-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 16px 20px;
      border-bottom: 1px solid #e5e7eb;
      flex-shrink: 0;
    }

    .modal-title {
      font-size: 18px;
      font-weight: 600;
      color: #111827;
      margin: 0;
    }

    .modal-close {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 32px;
      height: 32px;
      border: none;
      background: transparent;
      border-radius: 6px;
      cursor: pointer;
      color: #6b7280;
      transition: all 0.15s;
      font-size: 20px;
    }

    .modal-close:hover {
      background: #f3f4f6;
      color: #111827;
    }

    .modal-close:focus {
      outline: none;
      box-shadow: 0 0 0 2px #3b82f6;
    }

    /* Body */
    .modal-body {
      padding: 20px;
      overflow-y: auto;
      flex: 1;
      min-height: 0;
    }

    /* Footer */
    .modal-footer {
      display: flex;
      gap: 12px;
      justify-content: flex-end;
      padding: 16px 20px;
      border-top: 1px solid #e5e7eb;
      flex-shrink: 0;
    }

    /* Animations - Fade */
    :host(.animating-in) .modal-backdrop,
    :host(.animating-out) .modal-backdrop {
      opacity: 0;
    }

    :host(.animating-in.animation-fade) .modal-content,
    :host(.animating-out.animation-fade) .modal-content {
      opacity: 0;
      transform: scale(0.95);
    }

    /* Animations - Slide */
    :host(.animating-in.animation-slide) .modal-content,
    :host(.animating-out.animation-slide) .modal-content {
      opacity: 0;
      transform: translateY(-20px);
    }

    /* Animations - Zoom */
    :host(.animating-in.animation-zoom) .modal-content,
    :host(.animating-out.animation-zoom) .modal-content {
      opacity: 0;
      transform: scale(0.8);
    }

    /* Mobile */
    @media (max-width: 640px) {
      :host {
        padding: 0;
        align-items: flex-end;
      }

      .modal-content {
        border-radius: 12px 12px 0 0;
        max-height: 90vh;
      }

      .modal-content.size-small,
      .modal-content.size-medium,
      .modal-content.size-large {
        max-width: 100%;
      }
    }
  `;

  @property({ type: String })
  title: string = '';

  @property({ type: String })
  size: ModalSize = 'medium';

  @property({ type: Boolean })
  open: boolean = false;

  @property({ type: Boolean, attribute: 'closable' })
  closable: boolean = true;

  @property({ type: Boolean, attribute: 'backdrop-closable' })
  backdropClosable: boolean = true;

  @property({ type: Boolean, attribute: 'escape-closable' })
  escapeClosable: boolean = true;

  @property({ type: String })
  animation: ModalAnimation = 'fade';

  @state()
  private isAnimating: boolean = false;



  private focusTrap: FocusTrap | null = null;
  private modalManager = ModalManager.getInstance();

  connectedCallback() {
    super.connectedCallback();
    this.addEventListener('keydown', this.handleKeyDown);
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    this.removeEventListener('keydown', this.handleKeyDown);
    if (this.open) {
      this.modalManager.unregister(this);
    }
  }

  updated(changedProperties: Map<string, unknown>) {
    if (changedProperties.has('open')) {
      if (this.open) {
        this.openModal();
      } else {
        this.closeModal();
      }
    }
  }

  private async openModal(): Promise<void> {
    this.isAnimating = true;
    this.classList.add('animating-in', `animation-${this.animation}`);
    
    this.modalManager.register(this);

    // Wait for render
    await this.updateComplete;

    // Setup focus trap
    if (this.shadowRoot) {
      const content = this.shadowRoot.querySelector('.modal-content') as HTMLElement;
      if (content) {
        this.focusTrap = new FocusTrap(content);
        this.focusTrap.activate();
      }
    }

    // Trigger animation
    requestAnimationFrame(() => {
      this.classList.remove('animating-in');
      this.isAnimating = false;
    });

    this.dispatchEvent(new CustomEvent('modal-opened', { bubbles: true, composed: true }));
  }

  private async closeModal(): Promise<void> {
    if (this.isAnimating) return;

    this.isAnimating = true;
    this.classList.add('animating-out', `animation-${this.animation}`);

    // Deactivate focus trap
    this.focusTrap?.deactivate();
    this.focusTrap = null;

    // Wait for animation
    await new Promise(resolve => setTimeout(resolve, 200));

    this.classList.remove('animating-out', `animation-${this.animation}`);
    this.isAnimating = false;
    this.modalManager.unregister(this);

    this.dispatchEvent(new CustomEvent('modal-closed', { bubbles: true, composed: true }));
  }

  private handleKeyDown = (event: KeyboardEvent): void => {
    if (event.key === 'Escape' && this.escapeClosable && this.open) {
      this.requestClose();
    }
  };

  private handleBackdropClick(event: MouseEvent): void {
    if (event.target === event.currentTarget && this.backdropClosable) {
      this.requestClose();
    }
  }

  private requestClose(): void {
    if (!this.closable) return;

    const cancelEvent = new CustomEvent('modal-close-request', {
      bubbles: true,
      composed: true,
      cancelable: true
    });

    this.dispatchEvent(cancelEvent);

    if (!cancelEvent.defaultPrevented) {
      this.open = false;
    }
  }

  close(): void {
    this.open = false;
  }

  render() {
    if (!this.open && !this.isAnimating) {
      return nothing;
    }

    return html`
      <div 
        class="modal-backdrop"
        @click="${this.handleBackdropClick}"
        role="presentation"
      ></div>
      
      <div
        class="modal-content size-${this.size}"
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-title"
      >
        ${this.title || this.closable
          ? html`
            <div class="modal-header">
              ${this.title
                ? html`<h2 id="modal-title" class="modal-title">${this.title}</h2>`
                : html`<div></div>`
              }
              ${this.closable
                ? html`
                  <button
                    class="modal-close"
                    aria-label="Close modal"
                    @click="${() => this.requestClose()}"
                  >
                    ×
                  </button>
                `
                : nothing
              }
            </div>
          `
          : nothing
        }
        
        <div class="modal-body">
          <slot></slot>
        </div>
        
        <div class="modal-footer">
          <slot name="footer"></slot>
        </div>
      </div>
    `;
  }
}

// ============================================================================
// Modal API Helper
// ============================================================================

export interface ModalInstance {
  element: ModalContainer;
  close: () => void;
  onClose: (callback: () => void) => void;
}

export function createModal(options: ModalOptions & { content: HTMLElement | string }): ModalInstance {
  const modal = document.createElement('alp-modal-container') as ModalContainer;
  
  // Set properties
  if (options.title) modal.title = options.title;
  if (options.size) modal.size = options.size;
  if (options.closable !== undefined) modal.closable = options.closable;
  if (options.backdropClosable !== undefined) modal.backdropClosable = options.backdropClosable;
  if (options.escapeClosable !== undefined) modal.escapeClosable = options.escapeClosable;
  if (options.animation) modal.animation = options.animation;

  // Set content
  if (typeof options.content === 'string') {
    modal.innerHTML = options.content;
  } else {
    modal.appendChild(options.content);
  }

  // Add to DOM
  document.body.appendChild(modal);

  // Open
  modal.open = true;

  const instance: ModalInstance = {
    element: modal,
    close: () => {
      modal.open = false;
    },
    onClose: (callback) => {
      modal.addEventListener('modal-closed', callback, { once: true });
    }
  };

  // Auto-remove from DOM when closed
  modal.addEventListener('modal-closed', () => {
    setTimeout(() => modal.remove(), 100);
  }, { once: true });

  return instance;
}

// ============================================================================
// Define Custom Element
// ============================================================================

customElements.define('alp-modal-container', ModalContainer);

// ============================================================================
// Exports
// ============================================================================

export { FocusTrap, ModalManager };

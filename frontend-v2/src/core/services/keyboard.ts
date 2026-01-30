/**
 * ALP Keyboard Shortcuts System
 * Provides global keyboard navigation and shortcuts
 * @version 2.0.0
 */

export interface KeyboardShortcut {
  key: string;
  ctrl?: boolean;
  shift?: boolean;
  alt?: boolean;
  meta?: boolean;
  description: string;
  action: () => void;
  preventDefault?: boolean;
  scope?: 'global' | 'input' | 'chat';
}

export interface ShortcutHelpItem {
  keys: string[];
  description: string;
  scope: string;
}

/**
 * Keyboard shortcuts manager
 */
export class KeyboardShortcuts {
  private shortcuts: Map<string, KeyboardShortcut> = new Map();
  private isHelpModalOpen = false;
  private modalElement: HTMLElement | null = null;
  private inputFocused = false;
  private chatFocused = false;
  private messageNavigationIndex = -1;

  constructor() {
    this.bindEvents();
    this.registerDefaultShortcuts();
  }

  /**
   * Bind global keyboard events
   */
  private bindEvents(): void {
    // Track focus state
    document.addEventListener('focusin', (e) => {
      const target = e.target as HTMLElement;
      this.inputFocused = target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable;
      this.chatFocused = target.closest('alp-chat') !== null;
    });

    document.addEventListener('focusout', () => {
      setTimeout(() => {
        const activeElement = document.activeElement as HTMLElement;
        this.inputFocused = activeElement?.tagName === 'INPUT' || activeElement?.tagName === 'TEXTAREA' || activeElement?.isContentEditable;
        this.chatFocused = activeElement?.closest('alp-chat') !== null;
      }, 0);
    });

    // Handle keyboard events
    document.addEventListener('keydown', (e) => this.handleKeyDown(e));
  }

  /**
   * Handle keyboard events
   */
  private handleKeyDown(event: KeyboardEvent): void {
    const keyCombo = this.getKeyCombo(event);
    const shortcut = this.shortcuts.get(keyCombo);

    if (!shortcut) {
      // Handle special cases
      this.handleSpecialKeys(event);
      return;
    }

    // Check scope
    if (shortcut.scope === 'input' && !this.inputFocused) return;
    if (shortcut.scope === 'chat' && !this.chatFocused) return;

    // Execute shortcut
    if (shortcut.preventDefault !== false) {
      event.preventDefault();
    }

    shortcut.action();
  }

  /**
   * Get key combination string
   */
  private getKeyCombo(event: KeyboardEvent): string {
    const parts: string[] = [];
    if (event.ctrlKey) parts.push('ctrl');
    if (event.shiftKey) parts.push('shift');
    if (event.altKey) parts.push('alt');
    if (event.metaKey) parts.push('meta');
    parts.push(event.key.toLowerCase());
    return parts.join('+');
  }

  /**
   * Handle special key combinations not in shortcuts map
   */
  private handleSpecialKeys(event: KeyboardEvent): void {
    // Escape: Close any modal
    if (event.key === 'Escape' && !this.inputFocused) {
      this.closeAllModals();
      return;
    }

    // ?: Show keyboard help (when not typing)
    if (event.key === '?' && !event.ctrlKey && !event.altKey && !event.metaKey && !this.inputFocused) {
      event.preventDefault();
      this.toggleHelpModal();
      return;
    }

    // Arrow keys: Navigate messages when in chat
    if (this.chatFocused || this.isInChatViewport()) {
      this.handleMessageNavigation(event);
    }
  }

  /**
   * Check if user is viewing chat area
   */
  private isInChatViewport(): boolean {
    const chat = document.querySelector('alp-chat');
    if (!chat) return false;
    
    const rect = chat.getBoundingClientRect();
    return rect.top < window.innerHeight && rect.bottom > 0;
  }

  /**
   * Navigate through messages with arrow keys
   */
  private handleMessageNavigation(event: KeyboardEvent): void {
    const messages = document.querySelectorAll('alp-message');
    if (messages.length === 0) return;

    if (event.key === 'ArrowUp') {
      event.preventDefault();
      this.messageNavigationIndex = Math.max(0, this.messageNavigationIndex - 1);
      const msg = messages[this.messageNavigationIndex];
      if (msg) this.focusMessage(msg);
    } else if (event.key === 'ArrowDown') {
      event.preventDefault();
      this.messageNavigationIndex = Math.min(messages.length - 1, this.messageNavigationIndex + 1);
      const msg = messages[this.messageNavigationIndex];
      if (msg) this.focusMessage(msg);
    } else if (event.key === 'Home') {
      event.preventDefault();
      this.messageNavigationIndex = 0;
      const msg = messages[0];
      if (msg) this.focusMessage(msg);
    } else if (event.key === 'End') {
      event.preventDefault();
      this.messageNavigationIndex = messages.length - 1;
      const msg = messages[messages.length - 1];
      if (msg) this.focusMessage(msg);
    }
  }

  /**
   * Focus and scroll to a message
   */
  private focusMessage(message: Element): void {
    message.scrollIntoView({ behavior: 'smooth', block: 'center' });
    (message as HTMLElement).focus();
    message.classList.add('keyboard-focused');
    
    // Remove focus from other messages
    document.querySelectorAll('alp-message.keyboard-focused').forEach((el) => {
      if (el !== message) {
        el.classList.remove('keyboard-focused');
      }
    });
  }

  /**
   * Close all open modals
   */
  private closeAllModals(): void {
    // Close help modal
    if (this.isHelpModalOpen) {
      this.closeHelpModal();
      return;
    }

    // Close other modals
    document.querySelectorAll('[role="dialog"], .modal, .overlay').forEach((modal) => {
      (modal as HTMLElement).style.display = 'none';
      modal.classList.remove('open');
    });

    // Dispatch close event
    window.dispatchEvent(new CustomEvent('alp-close-modals'));
  }

  /**
   * Register default keyboard shortcuts
   */
  private registerDefaultShortcuts(): void {
    // Ctrl+K: Quick command palette
    this.register({
      key: 'k',
      ctrl: true,
      description: 'Open command palette',
      action: () => this.openCommandPalette(),
      scope: 'global'
    });

    // Ctrl+N: New conversation
    this.register({
      key: 'n',
      ctrl: true,
      description: 'Start new conversation',
      action: () => this.newConversation(),
      scope: 'global'
    });

    // Ctrl+/: Toggle persona selector
    this.register({
      key: '/',
      ctrl: true,
      description: 'Toggle persona selector',
      action: () => this.togglePersonaSelector(),
      scope: 'global'
    });

    // Ctrl+Enter: Submit message (handled by input component)
    this.register({
      key: 'enter',
      ctrl: true,
      description: 'Submit message',
      action: () => this.submitMessage(),
      scope: 'input'
    });

    // Ctrl+F: Focus search/find
    this.register({
      key: 'f',
      ctrl: true,
      description: 'Focus search',
      action: () => this.focusSearch(),
      scope: 'global'
    });

    // Ctrl+Shift+N: New chat (alternate)
    this.register({
      key: 'n',
      ctrl: true,
      shift: true,
      description: 'New chat (alternate)',
      action: () => this.newConversation(),
      scope: 'global'
    });

    // Alt+ArrowUp: Navigate to previous message
    this.register({
      key: 'arrowup',
      alt: true,
      description: 'Previous message',
      action: () => this.navigateMessage(-1),
      scope: 'chat'
    });

    // Alt+ArrowDown: Navigate to next message
    this.register({
      key: 'arrowdown',
      alt: true,
      description: 'Next message',
      action: () => this.navigateMessage(1),
      scope: 'chat'
    });

    // Ctrl+D: Toggle dark mode (placeholder)
    this.register({
      key: 'd',
      ctrl: true,
      description: 'Toggle dark mode',
      action: () => this.toggleDarkMode(),
      scope: 'global'
    });

    // Ctrl+H: Show chat history
    this.register({
      key: 'h',
      ctrl: true,
      description: 'Show chat history',
      action: () => this.showChatHistory(),
      scope: 'global'
    });
  }

  /**
   * Register a keyboard shortcut
   */
  register(shortcut: KeyboardShortcut): void {
    const key = this.buildKey(shortcut);
    this.shortcuts.set(key, shortcut);
  }

  /**
   * Unregister a keyboard shortcut
   */
  unregister(key: string, ctrl = false, shift = false, alt = false, meta = false): void {
    const keyCombo = this.buildKey({ key, ctrl, shift, alt, meta, description: '', action: () => {} });
    this.shortcuts.delete(keyCombo);
  }

  /**
   * Build key string from shortcut
   */
  private buildKey(shortcut: KeyboardShortcut): string {
    const parts: string[] = [];
    if (shortcut.ctrl) parts.push('ctrl');
    if (shortcut.shift) parts.push('shift');
    if (shortcut.alt) parts.push('alt');
    if (shortcut.meta) parts.push('meta');
    parts.push(shortcut.key.toLowerCase());
    return parts.join('+');
  }

  /**
   * Open command palette
   */
  private openCommandPalette(): void {
    window.dispatchEvent(new CustomEvent('alp-open-command-palette'));
    console.log('[Keyboard] Opening command palette');
  }

  /**
   * Start new conversation
   */
  private newConversation(): void {
    if (confirm('Start a new conversation? Current conversation will be cleared.')) {
      window.dispatchEvent(new CustomEvent('alp-new-conversation'));
      console.log('[Keyboard] Starting new conversation');
    }
  }

  /**
   * Toggle persona selector
   */
  private togglePersonaSelector(): void {
    window.dispatchEvent(new CustomEvent('alp-toggle-persona-selector'));
    console.log('[Keyboard] Toggling persona selector');
  }

  /**
   * Submit message from input
   */
  private submitMessage(): void {
    const input = document.querySelector('alp-input');
    if (input) {
      input.dispatchEvent(new CustomEvent('submit-requested', { bubbles: true }));
    }
  }

  /**
   * Focus search input
   */
  private focusSearch(): void {
    const searchInput = document.querySelector('[role="search"] input, input[type="search"]');
    if (searchInput) {
      (searchInput as HTMLElement).focus();
    }
  }

  /**
   * Navigate between messages
   */
  private navigateMessage(direction: number): void {
    const messages = document.querySelectorAll('alp-message');
    if (messages.length === 0) return;

    this.messageNavigationIndex += direction;
    this.messageNavigationIndex = Math.max(0, Math.min(messages.length - 1, this.messageNavigationIndex));
    
    const msg = messages[this.messageNavigationIndex];
    if (msg) this.focusMessage(msg);
  }

  /**
   * Toggle dark mode
   */
  private toggleDarkMode(): void {
    window.dispatchEvent(new CustomEvent('alp-toggle-theme'));
    console.log('[Keyboard] Toggling dark mode');
  }

  /**
   * Show chat history
   */
  private showChatHistory(): void {
    window.dispatchEvent(new CustomEvent('alp-show-chat-history'));
    console.log('[Keyboard] Showing chat history');
  }

  /**
   * Toggle help modal
   */
  toggleHelpModal(): void {
    if (this.isHelpModalOpen) {
      this.closeHelpModal();
    } else {
      this.openHelpModal();
    }
  }

  /**
   * Open help modal with all shortcuts
   */
  openHelpModal(): void {
    if (this.modalElement) return;

    this.modalElement = document.createElement('div');
    this.modalElement.className = 'keyboard-help-modal';
    this.modalElement.setAttribute('role', 'dialog');
    this.modalElement.setAttribute('aria-label', 'Keyboard shortcuts');
    this.modalElement.innerHTML = this.getHelpModalHTML();

    // Add styles
    const styles = document.createElement('style');
    styles.textContent = this.getHelpModalStyles();
    this.modalElement.appendChild(styles);

    // Close on backdrop click
    this.modalElement.addEventListener('click', (e) => {
      if (e.target === this.modalElement) {
        this.closeHelpModal();
      }
    });

    document.body.appendChild(this.modalElement);
    this.isHelpModalOpen = true;

    // Focus trap
    this.trapFocus(this.modalElement);
  }

  /**
   * Close help modal
   */
  closeHelpModal(): void {
    if (this.modalElement) {
      this.modalElement.remove();
      this.modalElement = null;
    }
    this.isHelpModalOpen = false;
  }

  /**
   * Get help modal HTML
   */
  private getHelpModalHTML(): string {
    const shortcuts: ShortcutHelpItem[] = [
      { keys: ['Ctrl + K'], description: 'Open command palette', scope: 'Global' },
      { keys: ['Ctrl + N'], description: 'New conversation', scope: 'Global' },
      { keys: ['Ctrl + /'], description: 'Toggle persona selector', scope: 'Global' },
      { keys: ['Ctrl + Enter'], description: 'Submit message', scope: 'Input' },
      { keys: ['Escape'], description: 'Close any modal', scope: 'Global' },
      { keys: ['?'], description: 'Show keyboard help', scope: 'Global' },
      { keys: ['↑ / ↓'], description: 'Navigate messages', scope: 'Chat' },
      { keys: ['Home / End'], description: 'First / last message', scope: 'Chat' },
      { keys: ['Ctrl + F'], description: 'Focus search', scope: 'Global' },
      { keys: ['Ctrl + H'], description: 'Show chat history', scope: 'Global' },
      { keys: ['Ctrl + D'], description: 'Toggle dark mode', scope: 'Global' },
      { keys: ['Alt + ↑ / ↓'], description: 'Previous / next message', scope: 'Chat' },
    ];

    const grouped = this.groupByScope(shortcuts);

    return `
      <div class="keyboard-help-content">
        <div class="keyboard-help-header">
          <h2>⌨️ Keyboard Shortcuts</h2>
          <button class="keyboard-help-close" aria-label="Close">×</button>
        </div>
        <div class="keyboard-help-body">
          ${Object.entries(grouped).map(([scope, items]) => `
            <div class="keyboard-help-section">
              <h3>${scope}</h3>
              <div class="keyboard-help-list">
                ${items.map(item => `
                  <div class="keyboard-help-item">
                    <div class="keyboard-help-keys">
                      ${item.keys.map(k => `<kbd>${k}</kbd>`).join('')}
                    </div>
                    <span class="keyboard-help-desc">${item.description}</span>
                  </div>
                `).join('')}
              </div>
            </div>
          `).join('')}
        </div>
        <div class="keyboard-help-footer">
          <p>Press <kbd>?</kbd> anytime to show this help</p>
        </div>
      </div>
    `;
  }

  /**
   * Group shortcuts by scope
   */
  private groupByScope(shortcuts: ShortcutHelpItem[]): Record<string, ShortcutHelpItem[]> {
    const grouped: Record<string, ShortcutHelpItem[]> = {};
    
    for (const item of shortcuts) {
      const scope = item.scope;
      if (!grouped[scope]) {
        grouped[scope] = [];
      }
      // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
      grouped[scope]!.push(item);
    }
    
    return grouped;
  }

  /**
   * Get help modal styles
   */
  private getHelpModalStyles(): string {
    return `
      .keyboard-help-modal {
        position: fixed;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        background: rgba(0, 0, 0, 0.5);
        backdrop-filter: blur(4px);
        z-index: 9999;
        animation: fadeIn 0.2s ease;
      }

      .keyboard-help-content {
        background: white;
        border-radius: 12px;
        box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        max-width: 600px;
        width: 90%;
        max-height: 80vh;
        overflow: hidden;
        animation: slideUp 0.3s ease;
      }

      .keyboard-help-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 20px 24px;
        border-bottom: 1px solid #e2e8f0;
      }

      .keyboard-help-header h2 {
        margin: 0;
        font-size: 20px;
        font-weight: 600;
        color: #0f172a;
      }

      .keyboard-help-close {
        width: 32px;
        height: 32px;
        border: none;
        background: #f1f5f9;
        border-radius: 8px;
        font-size: 24px;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: all 0.2s;
      }

      .keyboard-help-close:hover {
        background: #e2e8f0;
      }

      .keyboard-help-body {
        padding: 24px;
        overflow-y: auto;
        max-height: calc(80vh - 140px);
      }

      .keyboard-help-section {
        margin-bottom: 24px;
      }

      .keyboard-help-section:last-child {
        margin-bottom: 0;
      }

      .keyboard-help-section h3 {
        margin: 0 0 12px 0;
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        color: #64748b;
      }

      .keyboard-help-list {
        display: flex;
        flex-direction: column;
        gap: 8px;
      }

      .keyboard-help-item {
        display: flex;
        align-items: center;
        gap: 16px;
        padding: 8px 12px;
        border-radius: 8px;
        transition: background 0.15s;
      }

      .keyboard-help-item:hover {
        background: #f8fafc;
      }

      .keyboard-help-keys {
        display: flex;
        gap: 4px;
        flex-shrink: 0;
        min-width: 140px;
      }

      kbd {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 4px 8px;
        font-family: inherit;
        font-size: 13px;
        font-weight: 500;
        color: #334155;
        background: #f1f5f9;
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        box-shadow: 0 2px 0 #cbd5e1;
        min-width: 28px;
        height: 28px;
      }

      .keyboard-help-desc {
        color: #475569;
        font-size: 14px;
      }

      .keyboard-help-footer {
        padding: 16px 24px;
        border-top: 1px solid #e2e8f0;
        text-align: center;
      }

      .keyboard-help-footer p {
        margin: 0;
        font-size: 13px;
        color: #64748b;
      }

      @keyframes fadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
      }

      @keyframes slideUp {
        from { 
          opacity: 0;
          transform: translateY(20px) scale(0.95);
        }
        to { 
          opacity: 1;
          transform: translateY(0) scale(1);
        }
      }

      @media (max-width: 480px) {
        .keyboard-help-content {
          width: 95%;
          max-height: 90vh;
        }

        .keyboard-help-keys {
          min-width: 100px;
        }

        kbd {
          font-size: 12px;
          padding: 3px 6px;
          min-width: 24px;
          height: 24px;
        }
      }
    `;
  }

  /**
   * Trap focus within modal
   */
  private trapFocus(element: HTMLElement): void {
    const focusableElements = element.querySelectorAll(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );
    
    if (focusableElements.length === 0) return;

    const firstElement = focusableElements[0] as HTMLElement;
    const lastElement = focusableElements[focusableElements.length - 1] as HTMLElement;

    firstElement.focus();

    element.addEventListener('keydown', (e) => {
      if (e.key !== 'Tab') return;

      if (e.shiftKey && document.activeElement === firstElement) {
        e.preventDefault();
        lastElement.focus();
      } else if (!e.shiftKey && document.activeElement === lastElement) {
        e.preventDefault();
        firstElement.focus();
      }
    });
  }

  /**
   * Get all registered shortcuts
   */
  getAllShortcuts(): KeyboardShortcut[] {
    return Array.from(this.shortcuts.values());
  }

  /**
   * Check if shortcut is registered
   */
  isRegistered(key: string, ctrl = false, shift = false, alt = false, meta = false): boolean {
    const keyCombo = this.buildKey({ key, ctrl, shift, alt, meta, description: '', action: () => {} });
    return this.shortcuts.has(keyCombo);
  }

  /**
   * Destroy the keyboard shortcuts manager
   */
  destroy(): void {
    this.closeHelpModal();
    this.shortcuts.clear();
  }
}

// Export singleton instance
export const keyboardShortcuts = new KeyboardShortcuts();
export default keyboardShortcuts;

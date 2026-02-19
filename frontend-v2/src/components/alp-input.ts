/**
 * ALP Input Component
 * Text input area with submit button and keyboard shortcuts
 * Emits submit event with message text
 */

import { AlpComponent, defineComponent } from './base';

export interface InputProps {
  placeholder: string;
  isLoading: boolean;
  disabled: boolean;
  maxLength?: number;
  rows: number;
}

export interface InputSubmitEvent {
  text: string;
  timestamp: string;
}

export interface InputUniversalIngestEvent {
  timestamp: string;
}

/**
 * AlpInput Component
 * @element alp-input
 * @fires submit - When user submits a message (detail: { text, timestamp })
 * @fires input - When text changes (detail: { text })
 */
export class AlpInput extends AlpComponent {
  private textarea: HTMLTextAreaElement | null = null;
  private submitButton: HTMLButtonElement | null = null;
  private universalButton: HTMLButtonElement | null = null;

  protected initialize(): void {
    this.setProps({
      placeholder: 'Type your message...',
      isLoading: false,
      disabled: false,
      rows: 1,
      maxLength: undefined
    });
  }

  /**
   * Set placeholder text
   */
  set placeholder(value: string) {
    this.setProp('placeholder', value);
  }

  get placeholder(): string {
    return this.getProp<string>('placeholder', 'Type your message...')!;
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
   * Set disabled state
   */
  set disabled(value: boolean) {
    this.setProp('disabled', value);
  }

  get disabled(): boolean {
    return this.getProp<boolean>('disabled', false)!;
  }

  /**
   * Set max length
   */
  set maxLength(value: number | undefined) {
    this.setProp('maxLength', value);
  }

  get maxLength(): number | undefined {
    return this.getProp<number>('maxLength');
  }

  /**
   * Set number of rows
   */
  set rows(value: number) {
    this.setProp('rows', value);
  }

  get rows(): number {
    return this.getProp<number>('rows', 1)!;
  }

  /**
   * Get current text value
   */
  get value(): string {
    return this.textarea?.value || '';
  }

  /**
   * Override onPropChange to update DOM in-place instead of full re-render.
   * This preserves the user's typed text, cursor position, and focus.
   */
  protected onPropChange(key: string, _newValue: unknown, _oldValue: unknown): void {
    if (!this.componentConnected || !this.textarea || !this.submitButton) return;

    switch (key) {
      case 'isLoading':
      case 'disabled': {
        const shouldDisable = this.disabled || this.isLoading;
        this.textarea.disabled = shouldDisable;
        if (this.universalButton) {
          this.universalButton.disabled = shouldDisable;
        }

        // Update submit button state
        this.updateSubmitButton();

        // Update wrapper class
        const wrapper = this.shadow.querySelector('.input__wrapper');
        if (wrapper) {
          wrapper.classList.toggle('input__wrapper--disabled', shouldDisable);
        }

        // Update submit button loading appearance
        if (this.submitButton) {
          this.submitButton.classList.toggle('input__submit--loading', this.isLoading);
          // Swap icon between send and spinner
          const iconContainer = this.submitButton.querySelector('.input__submit-icon');
          if (iconContainer) {
            if (this.isLoading) {
              iconContainer.innerHTML = '<path d="M12 2v4m0 12v4M4.93 4.93l2.83 2.83m8.48 8.48l2.83 2.83M2 12h4m12 0h4M4.93 19.07l2.83-2.83m8.48-8.48l2.83-2.83"></path>';
            } else {
              iconContainer.innerHTML = '<path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"></path>';
            }
          }
        }
        break;
      }
      case 'placeholder':
        if (this.textarea) {
          this.textarea.placeholder = this.placeholder;
        }
        break;
      case 'rows':
        if (this.textarea) {
          this.textarea.rows = this.rows;
        }
        break;
      default:
        // For any unhandled prop, fall back to full re-render
        this.render();
        break;
    }
  }

  protected render(): void {
    const placeholder = this.placeholder;
    const isLoading = this.isLoading;
    const disabled = this.disabled;
    const maxLength = this.maxLength;
    const rows = this.rows;

    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          width: 100%;
        }

        .input__container {
          display: flex;
          align-items: flex-end;
          gap: var(--spacing-2, 8px);
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          background: var(--color-surface, #ffffff);
          border-top: 1px solid var(--color-border, #e2e8f0);
          border-radius: 0 0 var(--radius-lg, 8px) var(--radius-lg, 8px);
        }

        .input__wrapper {
          flex: 1;
          position: relative;
          display: flex;
          align-items: center;
          background: var(--color-background, #f8fafc);
          border: 1px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-lg, 8px);
          transition: border-color var(--motion-duration-fast, 100ms) ease,
                      box-shadow var(--motion-duration-fast, 100ms) ease;
        }

        .input__wrapper:focus-within {
          border-color: var(--color-primary, #2563eb);
          box-shadow: 0 0 0 3px var(--color-focus, rgba(37, 99, 235, 0.2));
        }

        .input__wrapper--disabled {
          background: var(--color-disabled, #cbd5e1);
          cursor: not-allowed;
        }

        .input__textarea {
          flex: 1;
          width: 100%;
          min-height: 44px;
          max-height: 200px;
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          border: none;
          background: transparent;
          font-family: var(--font-sans, 'Inter', sans-serif);
          font-size: var(--font-size-base, 1rem);
          line-height: var(--line-height-base, 1.6);
          color: var(--color-text-primary, #0f172a);
          resize: none;
          outline: none;
        }

        .input__textarea::placeholder {
          color: var(--color-text-tertiary, #94a3b8);
        }

        .input__textarea:disabled {
          cursor: not-allowed;
          color: var(--color-text-secondary, #475569);
        }

        .input__char-count {
          position: absolute;
          right: var(--spacing-3, 12px);
          bottom: var(--spacing-1, 4px);
          font-size: var(--font-size-2xs, 0.625rem);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .input__submit {
          display: flex;
          align-items: center;
          justify-content: center;
          width: 44px;
          height: 44px;
          padding: 0;
          background: var(--color-primary, #2563eb);
          color: var(--color-text-inverse, #ffffff);
          border: none;
          border-radius: var(--radius-lg, 8px);
          cursor: pointer;
          transition: background var(--motion-duration-fast, 100ms) ease,
                      transform var(--motion-duration-fast, 100ms) ease;
          flex-shrink: 0;
        }

        .input__submit:hover:not(:disabled) {
          background: var(--color-primary-dark, #1d4ed8);
        }

        .input__submit:active:not(:disabled) {
          transform: scale(0.95);
        }

        .input__submit:disabled {
          background: var(--color-disabled, #cbd5e1);
          cursor: not-allowed;
        }

        .input__submit-icon {
          width: 20px;
          height: 20px;
        }

        .input__submit--loading .input__submit-icon {
          animation: spin 1s linear infinite;
        }

        .input__universal {
          display: flex;
          align-items: center;
          justify-content: center;
          width: 44px;
          height: 44px;
          padding: 0;
          background: var(--color-surface, #ffffff);
          color: var(--color-primary, #2563eb);
          border: 2px solid var(--color-primary, #2563eb);
          border-radius: var(--radius-lg, 8px);
          cursor: pointer;
          transition: background var(--motion-duration-fast, 100ms) ease,
                      transform var(--motion-duration-fast, 100ms) ease,
                      color var(--motion-duration-fast, 100ms) ease;
          flex-shrink: 0;
        }

        .input__universal:hover:not(:disabled) {
          background: var(--color-primary, #2563eb);
          color: var(--color-text-inverse, #ffffff);
        }

        .input__universal:active:not(:disabled) {
          transform: scale(0.95);
        }

        .input__universal:disabled {
          background: var(--color-disabled, #cbd5e1);
          border-color: var(--color-disabled, #cbd5e1);
          color: var(--color-text-tertiary, #94a3b8);
          cursor: not-allowed;
        }

        .input__universal-icon {
          width: 20px;
          height: 20px;
        }

        .input__hint {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-tertiary, #94a3b8);
          margin-top: var(--spacing-1, 4px);
          text-align: center;
        }

        .input__hint kbd {
          display: inline-block;
          padding: var(--spacing-0.5, 2px) var(--spacing-1, 4px);
          background: var(--color-elevated, #f1f5f9);
          border: 1px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-sm, 2px);
          font-family: var(--font-mono, monospace);
          font-size: 0.875em;
        }

        @keyframes spin {
          from {
            transform: rotate(0deg);
          }
          to {
            transform: rotate(360deg);
          }
        }
      </style>
      <div class="input__container">
        <div class="input__wrapper ${disabled || isLoading ? 'input__wrapper--disabled' : ''}">
          <textarea
            id="message-input"
            class="input__textarea"
            placeholder="${placeholder}"
            rows="${rows}"
            ${disabled || isLoading ? 'disabled' : ''}
            ${maxLength ? `maxlength="${maxLength}"` : ''}
          ></textarea>
          ${maxLength ? `<span class="input__char-count" id="char-count">0/${maxLength}</span>` : ''}
        </div>
        <button
          id="universal-button"
          class="input__universal"
          ${disabled || isLoading ? 'disabled' : ''}
          aria-label="Add content from YouTube or files"
          title="Add content from YouTube or files"
        >
          <svg class="input__universal-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 5v14M5 12h14"></path>
          </svg>
        </button>
        <button
          id="submit-button"
          class="input__submit ${isLoading ? 'input__submit--loading' : ''}"
          ${disabled || isLoading || !this.value ? 'disabled' : ''}
          aria-label="Send message"
        >
          ${isLoading
        ? `<svg class="input__submit-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 2v4m0 12v4M4.93 4.93l2.83 2.83m8.48 8.48l2.83 2.83M2 12h4m12 0h4M4.93 19.07l2.83-2.83m8.48-8.48l2.83-2.83"></path>
              </svg>`
        : `<svg class="input__submit-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"></path>
              </svg>`
      }
        </button>
      </div>
      <div class="input__hint">
        Press <kbd>Ctrl</kbd> + <kbd>Enter</kbd> to send
      </div>
    `;

    // Store references
    this.textarea = this.shadow.getElementById('message-input') as HTMLTextAreaElement;
    this.submitButton = this.shadow.getElementById('submit-button') as HTMLButtonElement;
    this.universalButton = this.shadow.getElementById('universal-button') as HTMLButtonElement;
  }

  protected attachEventListeners(): void {
    if (!this.textarea || !this.submitButton || !this.universalButton) return;

    // Textarea input event
    this.textarea.addEventListener('input', () => {
      this.autoResize();
      this.updateCharCount();
      this.updateSubmitButton();
      this.emit('input', { text: this.value });
    });

    // Keydown for Ctrl+Enter
    this.textarea.addEventListener('keydown', (e: KeyboardEvent) => {
      if (e.ctrlKey && e.key === 'Enter') {
        e.preventDefault();
        this.submit();
      }
    });

    // Submit button click
    this.submitButton.addEventListener('click', (e: MouseEvent) => {
      e.preventDefault();
      this.submit();
    });

    // Universal button click
    this.universalButton.addEventListener('click', (e: MouseEvent) => {
      e.preventDefault();
      this.openUniversalIngest();
    });
  }

  /**
   * Open universal ingest modal
   */
  private openUniversalIngest(): void {
    const eventData: InputUniversalIngestEvent = {
      timestamp: new Date().toISOString()
    };
    this.emit('universal-ingest', eventData);
  }

  /**
   * Auto-resize textarea based on content
   */
  private autoResize(): void {
    if (!this.textarea) return;

    this.textarea.style.height = 'auto';
    const newHeight = Math.min(this.textarea.scrollHeight, 200);
    this.textarea.style.height = `${newHeight}px`;
  }

  /**
   * Update character count display
   */
  private updateCharCount(): void {
    if (!this.maxLength) return;

    const charCount = this.shadow.getElementById('char-count');
    if (charCount) {
      const current = this.value.length;
      charCount.textContent = `${current}/${this.maxLength}`;

      if (current >= this.maxLength) {
        charCount.style.color = 'var(--color-error, #ef4444)';
      } else if (current >= this.maxLength * 0.9) {
        charCount.style.color = 'var(--color-warning, #f59e0b)';
      } else {
        charCount.style.color = 'var(--color-text-tertiary, #94a3b8)';
      }
    }
  }

  /**
   * Update submit button disabled state
   */
  private updateSubmitButton(): void {
    if (!this.submitButton) return;

    const hasValue = this.value.trim().length > 0;
    const shouldDisable = this.disabled || this.isLoading || !hasValue;
    this.submitButton.disabled = shouldDisable;
  }

  /**
   * Submit the current value
   */
  private submit(): void {
    const text = this.value.trim();
    if (!text || this.isLoading || this.disabled) return;

    const eventData: InputSubmitEvent = {
      text,
      timestamp: new Date().toISOString()
    };

    this.emit('submit', eventData);

    // Clear input
    if (this.textarea) {
      this.textarea.value = '';
      this.textarea.style.height = 'auto';
      this.updateCharCount();
      this.updateSubmitButton();
    }
  }

  /**
   * Focus the input
   */
  focus(): void {
    this.textarea?.focus();
  }

  /**
   * Clear the input
   */
  clear(): void {
    if (this.textarea) {
      this.textarea.value = '';
      this.textarea.style.height = 'auto';
      this.updateCharCount();
      this.updateSubmitButton();
    }
  }

  /**
   * Set input value programmatically
   */
  setValue(value: string): void {
    if (this.textarea) {
      this.textarea.value = value;
      this.autoResize();
      this.updateCharCount();
      this.updateSubmitButton();
    }
  }
}

// Register component
defineComponent('alp-input', AlpInput);

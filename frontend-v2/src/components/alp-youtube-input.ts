/**
 * ALP YouTube Input Component
 * Input field for YouTube URLs with real-time validation and preview
 * Emits 'process' event with video ID when valid
 * @element alp-youtube-input
 * @fires process - When user clicks process (detail: { videoId, url })
 * @fires validate - When validation state changes (detail: { isValid, videoId })
 */

import { AlpComponent, defineComponent } from './base';
import { parseYouTubeUrl, getYouTubeThumbnail } from '../core/utils/youtube';

export interface YouTubeInputProps {
  placeholder: string;
  isLoading: boolean;
  disabled: boolean;
  showPreview: boolean;
  videoTitle: string;
}

export interface YouTubeProcessEvent {
  videoId: string;
  url: string;
  timestamp: string;
}

export interface YouTubeValidateEvent {
  isValid: boolean;
  videoId: string | null;
}

export class AlpYouTubeInput extends AlpComponent {
  private input: HTMLInputElement | null = null;
  private processButton: HTMLButtonElement | null = null;
  private currentVideoId: string | null = null;

  protected initialize(): void {
    this.setProps({
      placeholder: 'Paste YouTube URL here...',
      isLoading: false,
      disabled: false,
      showPreview: true,
      videoTitle: ''
    });
  }

  /**
   * Set placeholder text
   */
  set placeholder(value: string) {
    this.setProp('placeholder', value);
  }

  get placeholder(): string {
    return this.getProp<string>('placeholder', 'Paste YouTube URL here...')!;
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
   * Toggle thumbnail preview display
   */
  set showPreview(value: boolean) {
    this.setProp('showPreview', value);
  }

  get showPreview(): boolean {
    return this.getProp<boolean>('showPreview', true)!;
  }

  /**
   * Set video title (for mock/future API integration)
   */
  set videoTitle(value: string) {
    this.setProp('videoTitle', value);
  }

  get videoTitle(): string {
    return this.getProp<string>('videoTitle', '')!;
  }

  /**
   * Get current input value
   */
  get value(): string {
    return this.input?.value || '';
  }

  protected onPropChange(_key: string, _newValue: unknown, _oldValue: unknown): void {
    if (!this.componentConnected) return;

    this.render();
    this.attachEventListeners();
  }

  protected render(): void {
    const placeholder = this.placeholder;
    const isLoading = this.isLoading;
    const disabled = this.disabled;
    const showPreview = this.showPreview;
    const videoTitle = this.videoTitle;
    const isValid = this.currentVideoId !== null;

    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          width: 100%;
        }

        .youtube-input__container {
          display: flex;
          flex-direction: column;
          gap: var(--spacing-3, 12px);
        }

        .youtube-input__wrapper {
          position: relative;
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
        }

        .youtube-input__field {
          flex: 1;
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          padding-right: 40px;
          background: var(--color-surface, #ffffff);
          border: 2px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-lg, 8px);
          font-family: var(--font-sans, 'Inter', sans-serif);
          font-size: var(--font-size-base, 1rem);
          color: var(--color-text-primary, #0f172a);
          transition: border-color var(--motion-duration-fast, 100ms) ease,
                      box-shadow var(--motion-duration-fast, 100ms) ease;
          outline: none;
        }

        .youtube-input__field:focus {
          border-color: var(--color-primary, #2563eb);
          box-shadow: 0 0 0 3px var(--color-focus, rgba(37, 99, 235, 0.2));
        }

        .youtube-input__field--valid {
          border-color: var(--color-success, #22c55e);
          background: var(--color-success-bg, rgba(34, 197, 94, 0.05));
        }

        .youtube-input__field--invalid {
          border-color: var(--color-error, #ef4444);
        }

        .youtube-input__field:disabled {
          background: var(--color-disabled, #cbd5e1);
          cursor: not-allowed;
        }

        .youtube-input__validation-icon {
          position: absolute;
          right: calc(var(--spacing-3, 12px) + 80px);
          width: 20px;
          height: 20px;
          display: flex;
          align-items: center;
          justify-content: center;
          transition: opacity var(--motion-duration-fast, 100ms) ease;
        }

        .youtube-input__validation-icon svg {
          width: 100%;
          height: 100%;
        }

        .youtube-input__validation-icon--valid {
          color: var(--color-success, #22c55e);
        }

        .youtube-input__validation-icon--invalid {
          color: var(--color-error, #ef4444);
        }

        .youtube-input__process {
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          background: var(--color-primary, #2563eb);
          color: var(--color-text-inverse, #ffffff);
          border: none;
          border-radius: var(--radius-lg, 8px);
          font-family: var(--font-sans, 'Inter', sans-serif);
          font-size: var(--font-size-sm, 0.875rem);
          font-weight: var(--font-weight-medium, 500);
          cursor: pointer;
          transition: background var(--motion-duration-fast, 100ms) ease,
                      transform var(--motion-duration-fast, 100ms) ease,
                      opacity var(--motion-duration-fast, 100ms) ease;
          white-space: nowrap;
          min-width: 80px;
        }

        .youtube-input__process:hover:not(:disabled) {
          background: var(--color-primary-dark, #1d4ed8);
        }

        .youtube-input__process:active:not(:disabled) {
          transform: scale(0.98);
        }

        .youtube-input__process:disabled {
          background: var(--color-disabled, #cbd5e1);
          cursor: not-allowed;
          opacity: 0.6;
        }

        .youtube-input__process--loading {
          position: relative;
          color: transparent;
        }

        .youtube-input__process--loading::after {
          content: '';
          position: absolute;
          top: 50%;
          left: 50%;
          width: 16px;
          height: 16px;
          margin-top: -8px;
          margin-left: -8px;
          border: 2px solid transparent;
          border-top-color: currentColor;
          border-radius: 50%;
          animation: spin 0.8s linear infinite;
          color: var(--color-text-inverse, #ffffff);
        }

        @keyframes spin {
          to {
            transform: rotate(360deg);
          }
        }

        .youtube-input__preview {
          display: flex;
          gap: var(--spacing-3, 12px);
          padding: var(--spacing-3, 12px);
          background: var(--color-background, #f8fafc);
          border-radius: var(--radius-lg, 8px);
          border: 1px solid var(--color-border, #e2e8f0);
          animation: fadeIn var(--motion-duration-normal, 150ms) ease;
        }

        @keyframes fadeIn {
          from {
            opacity: 0;
            transform: translateY(-4px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        .youtube-input__thumbnail {
          width: 120px;
          height: 68px;
          border-radius: var(--radius-md, 6px);
          object-fit: cover;
          background: var(--color-surface, #ffffff);
        }

        .youtube-input__thumbnail--placeholder {
          display: flex;
          align-items: center;
          justify-content: center;
          background: var(--color-border, #e2e8f0);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .youtube-input__info {
          flex: 1;
          display: flex;
          flex-direction: column;
          justify-content: center;
          gap: var(--spacing-1, 4px);
          min-width: 0;
        }

        .youtube-input__info-title {
          font-size: var(--font-size-sm, 0.875rem);
          font-weight: var(--font-weight-medium, 500);
          color: var(--color-text-primary, #0f172a);
          line-height: 1.4;
          display: -webkit-box;
          -webkit-line-clamp: 2;
          -webkit-box-orient: vertical;
          overflow: hidden;
        }

        .youtube-input__info-meta {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .youtube-input__hint {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-tertiary, #94a3b8);
          margin-top: var(--spacing-1, 4px);
        }

        .youtube-input__error {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-error, #ef4444);
          margin-top: var(--spacing-1, 4px);
        }

        .hidden {
          display: none !important;
        }
      </style>
      <div class="youtube-input__container">
        <div class="youtube-input__wrapper">
          <input
            type="text"
            id="youtube-url-input"
            class="youtube-input__field ${isValid ? 'youtube-input__field--valid' : ''}"
            placeholder="${placeholder}"
            value="${this.value}"
            ${disabled || isLoading ? 'disabled' : ''}
          />
          ${isValid && !isLoading ? `
            <div class="youtube-input__validation-icon youtube-input__validation-icon--valid">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M20 6L9 17l-5-5"></path>
              </svg>
            </div>
          ` : ''}
          <button
            id="process-button"
            class="youtube-input__process ${isLoading ? 'youtube-input__process--loading' : ''}"
            ${disabled || isLoading || !isValid ? 'disabled' : ''}
          >
            ${isLoading ? '' : 'Process'}
          </button>
        </div>
        
        ${showPreview && isValid && this.currentVideoId ? `
          <div class="youtube-input__preview" id="preview-container">
            <img 
              src="${getYouTubeThumbnail(this.currentVideoId, 'medium')}" 
              alt="Video thumbnail"
              class="youtube-input__thumbnail"
              id="thumbnail"
              onerror="this.style.display='none'"
            />
            <div class="youtube-input__info">
              <div class="youtube-input__info-title" id="video-title">${videoTitle || 'YouTube Video'}</div>
              <div class="youtube-input__info-meta">Video ID: ${this.currentVideoId}</div>
            </div>
          </div>
        ` : ''}
        
        <div class="youtube-input__hint">
          Supported formats: youtube.com/watch?v=..., youtu.be/..., youtube.com/shorts/...
        </div>
      </div>
    `;

    // Store references
    this.input = this.shadow.getElementById('youtube-url-input') as HTMLInputElement;
    this.processButton = this.shadow.getElementById('process-button') as HTMLButtonElement;
  }

  protected attachEventListeners(): void {
    if (!this.input || !this.processButton) return;

    // Input event for real-time validation
    this.input.addEventListener('input', () => {
      this.validateInput();
    });

    // Process button click
    this.processButton.addEventListener('click', (e: MouseEvent) => {
      e.preventDefault();
      this.processVideo();
    });

    // Enter key to process (when valid)
    this.input.addEventListener('keydown', (e: KeyboardEvent) => {
      if (e.key === 'Enter' && this.currentVideoId) {
        e.preventDefault();
        this.processVideo();
      }
    });
  }

  /**
   * Validate the current input value
   */
  private validateInput(): void {
    const url = this.value.trim();
    const videoId = parseYouTubeUrl(url);
    const wasValid = this.currentVideoId !== null;
    const isValid = videoId !== null;

    this.currentVideoId = videoId;

    // Update UI
    if (this.input) {
      this.input.classList.remove('youtube-input__field--valid', 'youtube-input__field--invalid');
      if (url && isValid) {
        this.input.classList.add('youtube-input__field--valid');
      } else if (url && !isValid) {
        this.input.classList.add('youtube-input__field--invalid');
      }
    }

    // Re-render to show/hide preview and validation icon
    if (wasValid !== isValid) {
      this.render();
      this.attachEventListeners();
      // Restore focus
      setTimeout(() => {
        const newInput = this.shadow.getElementById('youtube-url-input') as HTMLInputElement;
        if (newInput) {
          newInput.focus();
          newInput.value = url;
          newInput.setSelectionRange(url.length, url.length);
        }
      }, 0);
    }

    // Emit validation event
    const eventData: YouTubeValidateEvent = {
      isValid,
      videoId
    };
    this.emit('validate', eventData);
  }

  /**
   * Process the valid YouTube video
   */
  private processVideo(): void {
    if (!this.currentVideoId || this.isLoading || this.disabled) return;

    const eventData: YouTubeProcessEvent = {
      videoId: this.currentVideoId,
      url: this.value.trim(),
      timestamp: new Date().toISOString()
    };

    this.emit('process', eventData);
  }

  /**
   * Set input value programmatically
   */
  setValue(value: string): void {
    if (this.input) {
      this.input.value = value;
      this.validateInput();
    }
  }

  /**
   * Clear the input
   */
  clear(): void {
    this.currentVideoId = null;
    if (this.input) {
      this.input.value = '';
      this.input.classList.remove('youtube-input__field--valid', 'youtube-input__field--invalid');
    }
    this.render();
  }

  /**
   * Get current video ID
   */
  getVideoId(): string | null {
    return this.currentVideoId;
  }

  /**
   * Focus the input
   */
  focus(): void {
    this.input?.focus();
  }
}

// Register component
defineComponent('alp-youtube-input', AlpYouTubeInput);

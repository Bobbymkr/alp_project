/**
 * ALP Message Component
 * Individual message bubble for chat interface
 * Supports user and assistant message types with sources
 */

import { AlpComponent, defineComponent } from './base';
import { renderMarkdown } from '../core/utils/markdown';

export interface MessageSource {
  id: string;
  title: string;
  url?: string;
  relevance?: number;
}

export interface MessageProps {
  content: string;
  type: 'user' | 'assistant';
  timestamp?: string;
  sources?: MessageSource[];
  isLoading?: boolean;
  confidence?: number;
  showReasoningButton?: boolean;
}

/**
 * AlpMessage Component
 * @element alp-message
 * @fires message-rendered - When message content is rendered
 * @fires show-reasoning - When reasoning button is clicked
 */
export class AlpMessage extends AlpComponent {
  private static readonly DEFAULT_TIMESTAMP = new Date().toISOString();

  protected initialize(): void {
    this.setProps({
      content: '',
      type: 'assistant',
      timestamp: AlpMessage.DEFAULT_TIMESTAMP,
      sources: [],
      isLoading: false,
      confidence: 0,
      showReasoningButton: false
    });
  }

  /**
   * Set message content
   */
  set content(value: string) {
    this.setProp('content', value);
  }

  get content(): string {
    return this.getProp<string>('content', '')!;
  }

  /**
   * Set message type (user or assistant)
   */
  set type(value: 'user' | 'assistant') {
    this.setProp('type', value);
  }

  get type(): 'user' | 'assistant' {
    return this.getProp<'user' | 'assistant'>('type', 'assistant')!;
  }

  /**
   * Set message timestamp
   */
  set timestamp(value: string) {
    this.setProp('timestamp', value);
  }

  get timestamp(): string {
    return this.getProp<string>('timestamp', AlpMessage.DEFAULT_TIMESTAMP)!;
  }

  /**
   * Set message sources
   */
  set sources(value: MessageSource[]) {
    this.setProp('sources', value);
  }

  get sources(): MessageSource[] {
    return this.getProp<MessageSource[]>('sources', [])!;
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
   * Set confidence score (0-100)
   */
  set confidence(value: number) {
    this.setProp('confidence', Math.max(0, Math.min(100, value)));
  }

  get confidence(): number {
    return this.getProp<number>('confidence', 0)!;
  }

  /**
   * Show reasoning toggle button
   */
  set showReasoningButton(value: boolean) {
    this.setProp('showReasoningButton', value);
  }

  get showReasoningButton(): boolean {
    return this.getProp<boolean>('showReasoningButton', false)!;
  }

  protected render(): void {
    const type = this.type;
    const content = this.content;
    const timestamp = this.formatTimestamp(this.timestamp);
    const sources = this.sources;
    const isLoading = this.isLoading;
    const confidence = this.confidence;
    const showReasoningButton = this.showReasoningButton;

    const isUser = type === 'user';
    const alignmentClass = isUser ? 'message--user' : 'message--assistant';
    const showTrustFeatures = !isUser && confidence > 0;

    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          width: 100%;
        }

        .message {
          display: flex;
          flex-direction: column;
          max-width: 80%;
          margin: var(--spacing-2, 8px) 0;
          animation: fadeIn var(--motion-duration-normal, 150ms) var(--motion-easing-standard, cubic-bezier(0.4, 0, 0.2, 1));
        }

        .message--user {
          align-self: flex-end;
          align-items: flex-end;
        }

        .message--assistant {
          align-self: flex-start;
          align-items: flex-start;
        }

        .message__bubble {
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          border-radius: var(--radius-lg, 8px);
          font-size: var(--font-size-base, 1rem);
          line-height: var(--line-height-base, 1.6);
          word-wrap: break-word;
          max-width: 100%;
        }

        .message--user .message__bubble {
          background: var(--color-primary, #2563eb);
          color: var(--color-text-inverse, #ffffff);
          border-bottom-right-radius: var(--radius-sm, 2px);
        }

        .message--assistant .message__bubble {
          background: var(--color-surface, #ffffff);
          color: var(--color-text-primary, #0f172a);
          border: 1px solid var(--color-border, #e2e8f0);
          border-bottom-left-radius: var(--radius-sm, 2px);
          box-shadow: var(--elevation-1, 0 1px 2px 0 rgb(0 0 0 / 0.05));
        }

        .message__content {
          margin: 0;
        }

        .message__content :deep(pre) {
          background: var(--color-elevated, #f1f5f9);
          padding: var(--spacing-3, 12px);
          border-radius: var(--radius-md, 6px);
          overflow-x: auto;
          margin: var(--spacing-2, 8px) 0;
        }

        .message__content :deep(code) {
          font-family: var(--font-mono, 'JetBrains Mono', monospace);
          font-size: 0.875em;
        }

        .message__content :deep(.inline-code) {
          background: var(--color-elevated, #f1f5f9);
          padding: 2px 6px;
          border-radius: var(--radius-sm, 2px);
          color: var(--color-primary-dark, #1d4ed8);
        }

        .message--user .message__content :deep(.inline-code) {
          background: rgba(255, 255, 255, 0.2);
          color: var(--color-text-inverse, #ffffff);
        }

        .message__meta {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
          margin-top: var(--spacing-1, 4px);
          padding: 0 var(--spacing-2, 8px);
        }

        .message__timestamp {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .message__trust {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
        }

        .message__confidence-badge {
          display: inline-flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          padding: var(--spacing-0\.5, 2px) var(--spacing-2, 8px);
          border-radius: var(--radius-full, 9999px);
          font-size: var(--font-size-xs, 0.75rem);
          font-weight: var(--font-weight-medium, 500);
          transition: all var(--motion-duration-fast, 100ms) ease;
        }

        .message__confidence-badge--high {
          background: rgba(34, 197, 94, 0.1);
          color: #22c55e;
          border: 1px solid rgba(34, 197, 94, 0.2);
        }

        .message__confidence-badge--medium {
          background: rgba(245, 158, 11, 0.1);
          color: #f59e0b;
          border: 1px solid rgba(245, 158, 11, 0.2);
        }

        .message__confidence-badge--low {
          background: rgba(239, 68, 68, 0.1);
          color: #ef4444;
          border: 1px solid rgba(239, 68, 68, 0.2);
        }

        .message__confidence-icon {
          width: 12px;
          height: 12px;
        }

        .message__reasoning-toggle {
          display: inline-flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          padding: var(--spacing-0\.5, 2px) var(--spacing-2, 8px);
          background: transparent;
          border: 1px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-md, 6px);
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-secondary, #475569);
          cursor: pointer;
          transition: all var(--motion-duration-fast, 100ms) ease;
        }

        .message__reasoning-toggle:hover {
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
          border-color: var(--color-primary, #2563eb);
          color: var(--color-primary, #2563eb);
        }

        .message__reasoning-toggle:focus {
          outline: 2px solid var(--color-focus, rgba(37, 99, 235, 0.2));
          outline-offset: 2px;
        }

        .message__reasoning-icon {
          width: 12px;
          height: 12px;
        }

        .message__sources {
          display: flex;
          flex-wrap: wrap;
          gap: var(--spacing-1, 4px);
          margin-top: var(--spacing-2, 8px);
        }

        .message__source-badge {
          display: inline-flex;
          align-items: center;
          padding: var(--spacing-0\.5, 2px) var(--spacing-2, 8px);
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
          border: 1px solid var(--color-border, #e2e8f0);
          border-radius: var(--radius-full, 9999px);
          font-size: var(--font-size-2xs, 0.625rem);
          color: var(--color-text-secondary, #475569);
          text-decoration: none;
          transition: background var(--motion-duration-fast, 100ms) ease;
        }

        .message__source-badge:hover {
          background: var(--color-active, rgba(37, 99, 235, 0.12));
        }

        .message__loading {
          display: flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          padding: var(--spacing-2, 8px) 0;
        }

        .message__loading-dot {
          width: 6px;
          height: 6px;
          background: var(--color-text-tertiary, #94a3b8);
          border-radius: var(--radius-full, 9999px);
          animation: bounce 1.4s infinite ease-in-out both;
        }

        .message__loading-dot:nth-child(1) {
          animation-delay: -0.32s;
        }

        .message__loading-dot:nth-child(2) {
          animation-delay: -0.16s;
        }

        @keyframes fadeIn {
          from {
            opacity: 0;
            transform: translateY(8px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        @keyframes bounce {
          0%, 80%, 100% {
            transform: scale(0);
          }
          40% {
            transform: scale(1);
          }
        }
      </style>
      <div class="message ${alignmentClass}">
        <div class="message__bubble">
          ${isLoading 
            ? `<div class="message__loading">
                <span class="message__loading-dot"></span>
                <span class="message__loading-dot"></span>
                <span class="message__loading-dot"></span>
              </div>`
            : `<div class="message__content">${renderMarkdown(content)}</div>`
          }
        </div>
        <div class="message__meta">
          <span class="message__timestamp">${timestamp}</span>
          ${showTrustFeatures ? this.renderTrustFeatures(confidence, showReasoningButton) : ''}
        </div>
        ${sources.length > 0 ? this.renderSources(sources) : ''}
      </div>
    `;

    this.emit('message-rendered', { type, content, timestamp, confidence });
  }

  /**
   * Render trust features (confidence badge and reasoning button)
   */
  private renderTrustFeatures(confidence: number, showReasoningButton: boolean): string {
    const getConfidenceClass = (score: number): string => {
      if (score >= 80) return 'high';
      if (score >= 60) return 'medium';
      return 'low';
    };

    const confidenceClass = getConfidenceClass(confidence);
    
    return `
      <div class="message__trust">
        <span class="message__confidence-badge message__confidence-badge--${confidenceClass}" aria-label="Confidence: ${confidence}%">
          <svg class="message__confidence-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
          ${confidence}%
        </span>
        ${showReasoningButton ? `
          <button class="message__reasoning-toggle" id="reasoning-toggle" aria-label="Show reasoning process">
            <svg class="message__reasoning-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <path d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"/>
            </svg>
            Reasoning
          </button>
        ` : ''}
      </div>
    `;
  }

  /**
   * Render sources as badges
   */
  private renderSources(sources: MessageSource[]): string {
    const badges = sources.map(source => {
      const relevance = source.relevance 
        ? `<span class="message__source-relevance">${Math.round(source.relevance * 100)}%</span>`
        : '';
      
      if (source.url) {
        return `<a href="${source.url}" class="message__source-badge" target="_blank" rel="noopener">
          ${source.title} ${relevance}
        </a>`;
      }
      
      return `<span class="message__source-badge">${source.title} ${relevance}</span>`;
    }).join('');

    return `<div class="message__sources">${badges}</div>`;
  }

  /**
   * Format timestamp for display
   */
  private formatTimestamp(timestamp: string): string {
    try {
      const date = new Date(timestamp);
      return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } catch {
      return '';
    }
  }

  protected attachEventListeners(): void {
    // Handle reasoning toggle button click
    const reasoningToggle = this.$('#reasoning-toggle');
    if (reasoningToggle) {
      reasoningToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        this.emit('show-reasoning', { 
          messageId: this.getAttribute('id'),
          confidence: this.confidence 
        });
      });
    }
  }
}

// Register component
defineComponent('alp-message', AlpMessage);

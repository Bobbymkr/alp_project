/**
 * ALP Message Component
 * Individual message bubble for chat interface
 * Supports user and assistant message types with sources
 */

import { AlpComponent, defineComponent } from './base';
import { renderMarkdown } from '../core/utils/markdown';
import { encodeHtml, sanitizeUrl } from '../core/security/index';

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
}

/**
 * AlpMessage Component
 * @element alp-message
 * @fires message-rendered - When message content is rendered
 */
export class AlpMessage extends AlpComponent {
  private static readonly DEFAULT_TIMESTAMP = new Date().toISOString();

  protected initialize(): void {
    this.setProps({
      content: '',
      type: 'assistant',
      timestamp: AlpMessage.DEFAULT_TIMESTAMP,
      sources: [],
      isLoading: false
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

  protected render(): void {
    const type = this.type;
    const content = this.content;
    const timestamp = this.formatTimestamp(this.timestamp);
    const sources = this.sources;
    const isLoading = this.isLoading;

    const isUser = type === 'user';
    const alignmentClass = isUser ? 'message--user' : 'message--assistant';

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

        .message__sources {
          display: flex;
          flex-wrap: wrap;
          gap: var(--spacing-1, 4px);
          margin-top: var(--spacing-2, 8px);
        }

        .message__source-badge {
          display: inline-flex;
          align-items: center;
          padding: var(--spacing-0.5, 2px) var(--spacing-2, 8px);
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
        </div>
        ${sources.length > 0 ? this.renderSources(sources) : ''}
      </div>
    `;

    this.emit('message-rendered', { type, content, timestamp });
  }

  /**
   * Render sources as badges
   */
  private renderSources(sources: MessageSource[]): string {
    const badges = sources.map(source => {
      const safeTitle = encodeHtml(source.title);
      const relevance = source.relevance
        ? `<span class="message__source-relevance">${Math.round(source.relevance * 100)}%</span>`
        : '';

      if (source.url) {
        const safeUrl = sanitizeUrl(source.url);
        return `<a href="${safeUrl}" class="message__source-badge" target="_blank" rel="noopener">
          ${safeTitle} ${relevance}
        </a>`;
      }

      return `<span class="message__source-badge">${safeTitle} ${relevance}</span>`;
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
}

// Register component
defineComponent('alp-message', AlpMessage);

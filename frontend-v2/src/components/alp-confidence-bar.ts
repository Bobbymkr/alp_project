/**
 * ALP Confidence Bar Component
 * Visual confidence indicator with breakdown of contributing factors
 * Formula: vector_similarity*0.25 + source_authority*0.30 + extraction_quality*0.25 + perspective_clarity*0.20
 */

import { AlpComponent, defineComponent } from './base';
import type { ConfidenceBreakdown } from '../core/types/perspective';
import { getConfidenceLevel, CONFIDENCE_WEIGHTS } from '../core/types/perspective';

export interface ConfidenceBarProps {
  confidence: number;
  breakdown?: ConfidenceBreakdown;
  size?: 'sm' | 'md' | 'lg';
  showLabel?: boolean;
  showBreakdown?: boolean;
  animated?: boolean;
}

export class AlpConfidenceBar extends AlpComponent {
  protected initialize(): void {
    this.setProps({
      confidence: 0,
      size: 'md',
      showLabel: true,
      showBreakdown: false,
      animated: true,
    });
  }

  set confidence(value: number) {
    this.setProp('confidence', Math.max(0, Math.min(1, value)));
  }

  get confidence(): number {
    return this.getProp<number>('confidence', 0)!;
  }

  set breakdown(value: ConfidenceBreakdown | undefined) {
    this.setProp('breakdown', value);
  }

  get breakdown(): ConfidenceBreakdown | undefined {
    return this.getProp<ConfidenceBreakdown>('breakdown');
  }

  set size(value: 'sm' | 'md' | 'lg') {
    this.setProp('size', value);
  }

  get size(): 'sm' | 'md' | 'lg' {
    return this.getProp<'sm' | 'md' | 'lg'>('size', 'md')!;
  }

  set showLabel(value: boolean) {
    this.setProp('showLabel', value);
  }

  get showLabel(): boolean {
    return this.getProp<boolean>('showLabel', true)!;
  }

  set showBreakdown(value: boolean) {
    this.setProp('showBreakdown', value);
  }

  get showBreakdown(): boolean {
    return this.getProp<boolean>('showBreakdown', false)!;
  }

  set animated(value: boolean) {
    this.setProp('animated', value);
  }

  get animated(): boolean {
    return this.getProp<boolean>('animated', true)!;
  }

  private getConfidenceColor(level: 'high' | 'medium' | 'low'): string {
    const colors = {
      high: 'var(--color-success, #22c55e)',
      medium: 'var(--color-warning, #f59e0b)',
      low: 'var(--color-error, #ef4444)',
    };
    return colors[level];
  }

  private getSizeStyles(): { height: string; fontSize: string; radius: string } {
    const sizes = {
      sm: { height: '4px', fontSize: '0.625rem', radius: '2px' },
      md: { height: '8px', fontSize: '0.75rem', radius: '4px' },
      lg: { height: '12px', fontSize: '0.875rem', radius: '6px' },
    };
    return sizes[this.size];
  }

  protected render(): void {
    const confidence = this.confidence;
    const breakdown = this.breakdown;
    const sizeStyles = this.getSizeStyles();
    const level = getConfidenceLevel(confidence);
    const color = this.getConfidenceColor(level);
    const percentage = Math.round(confidence * 100);

    const animationStyle = this.animated
      ? `transition: width 500ms cubic-bezier(0.4, 0, 0.2, 1);`
      : '';

    let breakdownHtml = '';
    if (this.showBreakdown && breakdown) {
      const segments = [
        { name: 'Similarity', value: breakdown.vector_similarity, weight: CONFIDENCE_WEIGHTS.vector_similarity },
        { name: 'Authority', value: breakdown.source_authority, weight: CONFIDENCE_WEIGHTS.source_authority },
        { name: 'Quality', value: breakdown.extraction_quality, weight: CONFIDENCE_WEIGHTS.extraction_quality },
        { name: 'Clarity', value: breakdown.perspective_clarity, weight: CONFIDENCE_WEIGHTS.perspective_clarity },
      ];

      breakdownHtml = `
        <div class="confidence-breakdown">
          ${segments
            .map((seg) => {
              return `
              <div class="breakdown-segment" style="width: ${seg.weight * 100}%;">
                <div class="segment-bar" style="width: ${seg.value * 100}%; background: ${color};"></div>
                <span class="segment-label">${seg.name}</span>
              </div>
            `;
            })
            .join('')}
        </div>
      `;
    }

    this.shadow.innerHTML = `
      <style>
        :host {
          display: flex;
          flex-direction: column;
          gap: var(--spacing-1, 4px);
          width: 100%;
        }

        .confidence-container {
          display: flex;
          align-items: center;
          gap: var(--spacing-2, 8px);
        }

        .confidence-bar {
          flex: 1;
          height: ${sizeStyles.height};
          background: var(--color-elevated, #f1f5f9);
          border-radius: ${sizeStyles.radius};
          overflow: hidden;
          position: relative;
        }

        .confidence-fill {
          height: 100%;
          background: ${color};
          border-radius: ${sizeStyles.radius};
          ${animationStyle}
          box-shadow: 0 0 8px ${color}40;
        }

        .confidence-label {
          font-size: ${sizeStyles.fontSize};
          font-weight: 600;
          color: ${color};
          min-width: 2.5rem;
          text-align: right;
          font-family: var(--font-mono, monospace);
        }

        .confidence-level {
          font-size: ${sizeStyles.fontSize};
          text-transform: uppercase;
          letter-spacing: 0.05em;
          font-weight: 500;
          padding: 2px 6px;
          border-radius: var(--radius-sm, 2px);
          background: ${color}20;
          color: ${color};
        }

        .confidence-breakdown {
          display: flex;
          gap: 2px;
          margin-top: var(--spacing-1, 4px);
        }

        .breakdown-segment {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 2px;
        }

        .segment-bar {
          height: 3px;
          border-radius: 1px;
          width: 100%;
          transition: width 300ms ease-out;
        }

        .segment-label {
          font-size: 0.5rem;
          color: var(--color-text-tertiary, #94a3b8);
          text-transform: uppercase;
          letter-spacing: 0.05em;
        }

        @media (prefers-reduced-motion: reduce) {
          .confidence-fill,
          .segment-bar {
            transition: none;
          }
        }
      </style>

      <div class="confidence-container">
        <div class="confidence-bar" role="progressbar" aria-valuenow="${percentage}" aria-valuemin="0" aria-valuemax="100" aria-label="Confidence score">
          <div class="confidence-fill" style="width: ${percentage}%;"></div>
        </div>
        ${
          this.showLabel
            ? `<span class="confidence-label">${percentage}%</span>`
            : `<span class="confidence-level">${level}</span>`
        }
      </div>
      ${breakdownHtml}
    `;
  }
}

defineComponent('alp-confidence-bar', AlpConfidenceBar);

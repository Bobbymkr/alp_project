/**
 * ALP Settings UI Components
 * Reusable components for settings forms and validation
 * 
 * Features:
 * - SettingsForm: Complete settings form with validation
 * - SettingField: Individual setting input with validation
 * - ValidationErrorDisplay: Error message display
 * - SecurityLevelBadge: Visual indicator of security requirements
 */

import { LitElement, html, css, nothing } from 'lit';
import { property, state } from 'lit/decorators.js';
import { classMap } from 'lit/directives/class-map.js';
import { when } from 'lit/directives/when.js';
import { repeat } from 'lit/directives/repeat.js';

import {
  getSettingMetadata,
  validateSettingValue,
  canModifySetting,
  getUIGroups,
  type SettingMetadata,
  type SecurityLevel
} from './schema';
import { getSettingsStore } from './store';
import type { ValidationError, SettingCategory } from './types';

// ============================================================================
// Security Level Badge Component
// ============================================================================

export class SecurityLevelBadge extends LitElement {
  static styles = css`
    :host {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 2px 8px;
      border-radius: 12px;
      font-size: 11px;
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }
    
    :host([level="user"]) {
      background: #dcfce7;
      color: #166534;
    }
    
    :host([level="power_user"]) {
      background: #dbeafe;
      color: #1e40af;
    }
    
    :host([level="admin"]) {
      background: #fee2e2;
      color: #991b1b;
    }
    
    .icon {
      width: 12px;
      height: 12px;
    }
  `;
  
  @property({ type: String })
  level: SecurityLevel = 'user';
  
  render() {
    const icons: Record<SecurityLevel, string> = {
      user: '👤',
      power_user: '⚡',
      admin: '🔐'
    };
    
    return html`
      <span class="icon">${icons[this.level]}</span>
      <span>${this.level.replace('_', ' ')}</span>
    `;
  }
}

// ============================================================================
// Validation Error Display Component
// ============================================================================

export class ValidationErrorDisplay extends LitElement {
  static styles = css`
    :host {
      display: block;
    }
    
    .error-list {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    
    .error-item {
      display: flex;
      align-items: flex-start;
      gap: 8px;
      padding: 10px 12px;
      background: #fef2f2;
      border: 1px solid #fecaca;
      border-radius: 6px;
      color: #991b1b;
      font-size: 13px;
    }
    
    .error-item[data-code="SECURITY_ERROR"] {
      background: #fef3c7;
      border-color: #fcd34d;
      color: #92400e;
    }
    
    .error-item[data-code="REAUTH_REQUIRED"] {
      background: #e0e7ff;
      border-color: #a5b4fc;
      color: #3730a3;
    }
    
    .error-icon {
      flex-shrink: 0;
      width: 16px;
      height: 16px;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    
    .error-message {
      flex: 1;
      line-height: 1.4;
    }
    
    .error-path {
      font-family: monospace;
      font-size: 11px;
      color: #7f1d1d;
      opacity: 0.8;
      margin-top: 2px;
    }
  `;
  
  @property({ type: Array })
  errors: ValidationError[] = [];
  
  @property({ type: Boolean })
  showPath: boolean = false;
  
  private getErrorIcon(code: string): string {
    switch (code) {
      case 'SECURITY_ERROR':
        return '🔒';
      case 'REAUTH_REQUIRED':
        return '🔑';
      case 'VALIDATION_ERROR':
        return '⚠️';
      case 'RATE_LIMIT_ERROR':
        return '⏱️';
      default:
        return '❌';
    }
  }
  
  render() {
    if (this.errors.length === 0) {
      return nothing;
    }
    
    return html`
      <div class="error-list">
        ${repeat(
          this.errors,
          (error, index) => `${error.path}-${index}`,
          (error) => html`
            <div class="error-item" data-code="${error.code}">
              <span class="error-icon">${this.getErrorIcon(error.code)}</span>
              <div>
                <div class="error-message">${error.message}</div>
                ${when(
                  this.showPath,
                  () => html`<div class="error-path">${error.path}</div>`
                )}
              </div>
            </div>
          `
        )}
      </div>
    `;
  }
}

// ============================================================================
// Setting Field Component
// ============================================================================

export interface SettingFieldProps {
  path: string;
  value?: unknown;
  disabled?: boolean;
  showSecurityBadge?: boolean;
  showHelp?: boolean;
}

export class SettingField extends LitElement {
  static styles = css`
    :host {
      display: block;
    }
    
    .field {
      display: flex;
      flex-direction: column;
      gap: 6px;
      padding: 12px;
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      transition: all 0.2s;
    }
    
    .field:hover {
      border-color: #cbd5e1;
    }
    
    .field.has-error {
      border-color: #fca5a5;
      background: #fef2f2;
    }
    
    .field.disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }
    
    .field-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    
    .field-label {
      display: flex;
      align-items: center;
      gap: 6px;
      font-weight: 500;
      color: #1e293b;
      font-size: 14px;
    }
    
    .field-icon {
      font-size: 16px;
    }
    
    .field-security {
      flex-shrink: 0;
    }
    
    .field-help {
      font-size: 12px;
      color: #64748b;
      line-height: 1.4;
    }
    
    .field-input {
      margin-top: 4px;
    }
    
    /* Slider */
    input[type="range"] {
      width: 100%;
      height: 6px;
      -webkit-appearance: none;
      appearance: none;
      background: #e2e8f0;
      border-radius: 3px;
      outline: none;
      cursor: pointer;
    }
    
    input[type="range"]::-webkit-slider-thumb {
      -webkit-appearance: none;
      appearance: none;
      width: 18px;
      height: 18px;
      background: #3b82f6;
      border-radius: 50%;
      cursor: pointer;
      transition: all 0.2s;
    }
    
    input[type="range"]::-webkit-slider-thumb:hover {
      background: #2563eb;
      transform: scale(1.1);
    }
    
    input[type="range"]:disabled {
      cursor: not-allowed;
    }
    
    input[type="range"]:disabled::-webkit-slider-thumb {
      background: #94a3b8;
    }
    
    .slider-value {
      text-align: center;
      font-size: 13px;
      font-weight: 500;
      color: #475569;
      margin-top: 4px;
    }
    
    /* Toggle */
    .toggle {
      position: relative;
      display: inline-flex;
      align-items: center;
      gap: 12px;
      cursor: pointer;
    }
    
    .toggle.disabled {
      cursor: not-allowed;
    }
    
    .toggle-input {
      position: absolute;
      opacity: 0;
      width: 0;
      height: 0;
    }
    
    .toggle-track {
      width: 44px;
      height: 24px;
      background: #e2e8f0;
      border-radius: 12px;
      position: relative;
      transition: background 0.2s;
    }
    
    .toggle-input:checked + .toggle-track {
      background: #3b82f6;
    }
    
    .toggle-thumb {
      position: absolute;
      top: 2px;
      left: 2px;
      width: 20px;
      height: 20px;
      background: white;
      border-radius: 50%;
      transition: transform 0.2s;
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
    }
    
    .toggle-input:checked + .toggle-track .toggle-thumb {
      transform: translateX(20px);
    }
    
    .toggle-input:disabled + .toggle-track {
      background: #cbd5e1;
    }
    
    .toggle-label {
      font-size: 13px;
      color: #475569;
    }
    
    /* Select */
    select {
      width: 100%;
      padding: 8px 12px;
      border: 1px solid #d1d5db;
      border-radius: 6px;
      background: white;
      font-size: 14px;
      color: #1f2937;
      cursor: pointer;
      transition: all 0.2s;
    }
    
    select:hover:not(:disabled) {
      border-color: #9ca3af;
    }
    
    select:focus {
      outline: none;
      border-color: #3b82f6;
      box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
    }
    
    select:disabled {
      background: #f3f4f6;
      cursor: not-allowed;
      opacity: 0.7;
    }
    
    /* Text input */
    input[type="text"],
    input[type="number"],
    input[type="password"] {
      width: 100%;
      padding: 8px 12px;
      border: 1px solid #d1d5db;
      border-radius: 6px;
      font-size: 14px;
      color: #1f2937;
      transition: all 0.2s;
      box-sizing: border-box;
    }
    
    input[type="text"]:hover:not(:disabled),
    input[type="number"]:hover:not(:disabled),
    input[type="password"]:hover:not(:disabled) {
      border-color: #9ca3af;
    }
    
    input[type="text"]:focus,
    input[type="number"]:focus,
    input[type="password"]:focus {
      outline: none;
      border-color: #3b82f6;
      box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
    }
    
    input[type="text"]:disabled,
    input[type="number"]:disabled,
    input[type="password"]:disabled {
      background: #f3f4f6;
      cursor: not-allowed;
      opacity: 0.7;
    }
    
    /* Array input */
    .array-input {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    
    .array-item {
      display: flex;
      gap: 8px;
      align-items: center;
    }
    
    .array-item input {
      flex: 1;
    }
    
    .array-remove {
      padding: 6px 10px;
      background: #fee2e2;
      border: 1px solid #fecaca;
      border-radius: 4px;
      color: #dc2626;
      font-size: 12px;
      cursor: pointer;
      transition: all 0.2s;
    }
    
    .array-remove:hover {
      background: #fecaca;
    }
    
    .array-add {
      padding: 8px 12px;
      background: #dbeafe;
      border: 1px solid #bfdbfe;
      border-radius: 6px;
      color: #2563eb;
      font-size: 13px;
      cursor: pointer;
      transition: all 0.2s;
    }
    
    .array-add:hover {
      background: #bfdbfe;
    }
    
    .field-errors {
      margin-top: 8px;
    }
  `;
  
  @property({ type: String })
  path: string = '';
  
  @property({ type: Object })
  value: unknown = undefined;
  
  @property({ type: Boolean })
  disabled: boolean = false;
  
  @property({ type: Boolean, attribute: 'show-security-badge' })
  showSecurityBadge: boolean = true;
  
  @property({ type: Boolean, attribute: 'show-help' })
  showHelp: boolean = true;
  
  @state()
  private errors: ValidationError[] = [];
  
  @state()
  private metadata: SettingMetadata | undefined;
  
  @state()
  private canModify: boolean = false;
  
  @state()
  private needsReauth: boolean = false;
  
  private store = getSettingsStore();
  
  connectedCallback() {
    super.connectedCallback();
    this.loadMetadata();
    this.checkPermissions();
    this.validate();
  }
  
  updated(changedProperties: Map<string, unknown>) {
    if (changedProperties.has('path')) {
      this.loadMetadata();
      this.checkPermissions();
    }
    if (changedProperties.has('value')) {
      this.validate();
    }
  }
  
  private loadMetadata() {
    this.metadata = getSettingMetadata(this.path);
    if (this.value === undefined && this.metadata) {
      this.value = this.metadata.defaultValue;
    }
  }
  
  private checkPermissions() {
    const store = getSettingsStore();
    const state = store.getState();
    const check = canModifySetting(this.path, state.userLevel);
    this.canModify = check.allowed;
    this.needsReauth = check.requiresReauth && !state.isReauthenticated;
    
    if (!this.canModify || this.needsReauth) {
      this.disabled = true;
    }
  }
  
  private validate() {
    if (this.value !== undefined) {
      const result = validateSettingValue(this.path, this.value);
      this.errors = result.valid ? [] : [{
        path: this.path,
        message: result.error || 'Validation failed',
        code: 'VALIDATION_ERROR',
        value: this.value
      }];
    }
  }
  
  private handleChange(newValue: unknown) {
    this.value = newValue;
    this.validate();
    
    if (this.errors.length === 0) {
      const result = this.store.set(this.path, newValue);
      if (!result.success) {
        this.errors = result.errors;
      }
    }
    
    this.dispatchEvent(new CustomEvent('change', {
      detail: { path: this.path, value: newValue, errors: this.errors },
      bubbles: true,
      composed: true
    }));
  }
  
  private renderInput() {
    if (!this.metadata) return nothing;
    
    const component = this.metadata.uiComponent || 'text';
    
    switch (component) {
      case 'slider':
        return this.renderSlider();
      case 'toggle':
        return this.renderToggle();
      case 'dropdown':
        return this.renderDropdown();
      case 'number':
        return this.renderNumber();
      case 'array':
        return this.renderArray();
      default:
        return this.renderText();
    }
  }
  
  private renderSlider() {
    const value = (this.value as number) ?? this.metadata?.defaultValue ?? 0;
    const min = this.metadata?.min ?? 0;
    const max = this.metadata?.max ?? 100;
    const step = this.metadata?.type === 'int' ? 1 : 0.1;
    
    return html`
      <div class="field-input">
        <input
          type="range"
          .value="${value}"
          .min="${min}"
          .max="${max}"
          .step="${step}"
          ?disabled="${this.disabled}"
          @input="${(e: InputEvent) => this.handleChange((e.target as HTMLInputElement).valueAsNumber)}"
        />
        <div class="slider-value">${value}</div>
      </div>
    `;
  }
  
  private renderToggle() {
    const checked = (this.value as boolean) ?? this.metadata?.defaultValue ?? false;
    
    return html`
      <div class="field-input">
        <label class="toggle ${classMap({ disabled: this.disabled })}">
          <input
            type="checkbox"
            class="toggle-input"
            .checked="${checked}"
            ?disabled="${this.disabled}"
            @change="${(e: Event) => this.handleChange((e.target as HTMLInputElement).checked)}"
          />
          <div class="toggle-track">
            <div class="toggle-thumb"></div>
          </div>
          <span class="toggle-label">${checked ? 'On' : 'Off'}</span>
        </label>
      </div>
    `;
  }
  
  private renderDropdown() {
    const value = (this.value as string) ?? this.metadata?.defaultValue ?? '';
    const options = this.metadata?.enumValues || [];
    
    return html`
      <div class="field-input">
        <select
          .value="${value}"
          ?disabled="${this.disabled}"
          @change="${(e: Event) => this.handleChange((e.target as HTMLSelectElement).value)}"
        >
          ${options.map((opt: string) => html`
            <option value="${opt}" ?selected="${opt === value}">${opt}</option>
          `)}
        </select>
      </div>
    `;
  }
  
  private renderNumber() {
    const value = (this.value as number) ?? this.metadata?.defaultValue ?? 0;
    const min = this.metadata?.min;
    const max = this.metadata?.max;
    
    return html`
      <div class="field-input">
        <input
          type="number"
          .value="${value}"
          .min="${min ?? ''}"
          .max="${max ?? ''}"
          ?disabled="${this.disabled}"
          @change="${(e: Event) => this.handleChange((e.target as HTMLInputElement).valueAsNumber)}"
        />
      </div>
    `;
  }
  
  private renderText() {
    const value = (this.value as string) ?? this.metadata?.defaultValue ?? '';
    const isPassword = this.path.includes('api_key') || this.path.includes('password');
    
    return html`
      <div class="field-input">
        <input
          type="${isPassword ? 'password' : 'text'}"
          .value="${value}"
          .placeholder="${this.metadata?.placeholder || ''}"
          ?disabled="${this.disabled}"
          @change="${(e: Event) => this.handleChange((e.target as HTMLInputElement).value)}"
        />
      </div>
    `;
  }
  
  private renderArray() {
    const value = (this.value as string[]) ?? this.metadata?.defaultValue ?? [];
    
    return html`
      <div class="field-input">
        <div class="array-input">
          ${repeat(
            value,
            (item, index) => `${item}-${index}`,
            (item, index) => html`
              <div class="array-item">
                <input
                  type="text"
                  .value="${item}"
                  ?disabled="${this.disabled}"
                  @change="${(e: Event) => {
                    const newValue = [...value];
                    newValue[index] = (e.target as HTMLInputElement).value;
                    this.handleChange(newValue);
                  }}"
                />
                <button
                  class="array-remove"
                  ?disabled="${this.disabled}"
                  @click="${() => {
                    const newValue = value.filter((_, i) => i !== index);
                    this.handleChange(newValue);
                  }}"
                >
                  Remove
                </button>
              </div>
            `
          )}
          <button
            class="array-add"
            ?disabled="${this.disabled}"
            @click="${() => {
              const newValue = [...value, ''];
              this.handleChange(newValue);
            }}"
          >
            + Add Item
          </button>
        </div>
      </div>
    `;
  }
  
  render() {
    if (!this.metadata) {
      return html`<div>Unknown setting: ${this.path}</div>`;
    }
    
    const classes = {
      field: true,
      'has-error': this.errors.length > 0,
      disabled: this.disabled
    };
    
    return html`
      <div class="${classMap(classes)}">
        <div class="field-header">
          <label class="field-label">
            <span class="field-icon">${this.metadata.icon}</span>
            <span>${this.metadata.label}</span>
          </label>
          ${when(
            this.showSecurityBadge,
            () => html`
              <alp-security-level-badge
                class="field-security"
                level="${this.metadata!.securityLevel}"
              ></alp-security-level-badge>
            `
          )}
        </div>
        
        ${when(
          this.showHelp && this.metadata.helpText,
          () => html`<div class="field-help">${this.metadata!.helpText}</div>`
        )}
        
        ${this.renderInput()}
        
        ${when(
          this.errors.length > 0,
          () => html`
            <alp-validation-error-display
              class="field-errors"
              .errors="${this.errors}"
            ></alp-validation-error-display>
          `
        )}
      </div>
    `;
  }
}

// ============================================================================
// Settings Form Component
// ============================================================================

export interface SettingsFormProps {
  category?: SettingCategory;
  showGroups?: boolean;
  showSecurityBadges?: boolean;
  showHelp?: boolean;
}

export class SettingsForm extends LitElement {
  static styles = css`
    :host {
      display: block;
    }
    
    .form {
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    
    .form-group {
      background: white;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      overflow: hidden;
    }
    
    .group-header {
      padding: 12px 16px;
      background: #f8fafc;
      border-bottom: 1px solid #e2e8f0;
      font-weight: 600;
      color: #334155;
      font-size: 14px;
      text-transform: capitalize;
    }
    
    .group-fields {
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    
    .form-actions {
      display: flex;
      gap: 12px;
      justify-content: flex-end;
      padding-top: 16px;
      border-top: 1px solid #e2e8f0;
      margin-top: 8px;
    }
    
    .btn {
      padding: 10px 20px;
      border-radius: 8px;
      font-size: 14px;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.2s;
      border: none;
    }
    
    .btn-primary {
      background: #3b82f6;
      color: white;
    }
    
    .btn-primary:hover:not(:disabled) {
      background: #2563eb;
    }
    
    .btn-secondary {
      background: #f1f5f9;
      color: #475569;
    }
    
    .btn-secondary:hover:not(:disabled) {
      background: #e2e8f0;
    }
    
    .btn:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
    
    .status-bar {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 10px 16px;
      background: #f0fdf4;
      border: 1px solid #bbf7d0;
      border-radius: 8px;
      color: #166534;
      font-size: 13px;
      margin-bottom: 16px;
    }
    
    .status-bar.syncing {
      background: #eff6ff;
      border-color: #bfdbfe;
      color: #1e40af;
    }
    
    .status-bar.error {
      background: #fef2f2;
      border-color: #fecaca;
      color: #991b1b;
    }
  `;
  
  @property({ type: String })
  category: SettingCategory = 'ui';
  
  @property({ type: Boolean, attribute: 'show-groups' })
  showGroups: boolean = true;
  
  @property({ type: Boolean, attribute: 'show-security-badges' })
  showSecurityBadges: boolean = true;
  
  @property({ type: Boolean, attribute: 'show-help' })
  showHelp: boolean = true;
  
  @state()
  private groups: Record<string, string[]> = {};
  
  @state()
  private isSyncing: boolean = false;
  
  @state()
  private hasErrors: boolean = false;
  
  @state()
  private hasUnsavedChanges: boolean = false;
  
  private store = getSettingsStore();
  
  connectedCallback() {
    super.connectedCallback();
    this.loadGroups();
    this.subscribeToChanges();
  }
  
  updated(changedProperties: Map<string, unknown>) {
    if (changedProperties.has('category')) {
      this.loadGroups();
    }
  }
  
  private loadGroups() {
    this.groups = getUIGroups(this.category);
  }
  
  private subscribeToChanges() {
    // Track store changes
    const unsubscribe = this.store.onChange(() => {
      this.hasUnsavedChanges = this.store.hasUnsavedChanges();
      this.hasErrors = this.store.hasErrors();
    });
    
    // Cleanup on disconnect
    this.addEventListener('disconnected', () => {
      unsubscribe();
    });
  }
  
  private handleReset() {
    const reset = this.store.resetCategoryToDefaults(this.category);
    this.dispatchEvent(new CustomEvent('reset', {
      detail: { category: this.category, reset },
      bubbles: true,
      composed: true
    }));
  }
  
  private async handleSave() {
    this.isSyncing = true;
    const success = await this.store.syncToBackend();
    this.isSyncing = false;
    
    this.dispatchEvent(new CustomEvent('save', {
      detail: { success, category: this.category },
      bubbles: true,
      composed: true
    }));
  }
  
  private renderStatus() {
    if (this.isSyncing) {
      return html`
        <div class="status-bar syncing">
          <span>⏳</span>
          <span>Syncing changes...</span>
        </div>
      `;
    }
    
    if (this.hasErrors) {
      return html`
        <div class="status-bar error">
          <span>❌</span>
          <span>Please fix validation errors before saving</span>
        </div>
      `;
    }
    
    if (this.hasUnsavedChanges) {
      return html`
        <div class="status-bar">
          <span>✏️</span>
          <span>You have unsaved changes</span>
        </div>
      `;
    }
    
    return html`
      <div class="status-bar">
        <span>✅</span>
        <span>All changes saved</span>
      </div>
    `;
  }
  
  private renderFields(paths: string[]) {
    return paths.map(path => html`
      <alp-setting-field
        path="${path}"
        .value="${this.store.get(path)}"
        ?show-security-badge="${this.showSecurityBadges}"
        ?show-help="${this.showHelp}"
      ></alp-setting-field>
    `);
  }
  
  render() {
    const groupEntries = Object.entries(this.groups);
    
    return html`
      <div class="form">
        ${this.renderStatus()}
        
        ${when(
          this.showGroups && groupEntries.length > 0,
          () => html`
            ${groupEntries.map(([groupName, paths]) => html`
              <div class="form-group">
                <div class="group-header">
                  ${groupName.split('.')[1]?.replace('_', ' ') || groupName}
                </div>
                <div class="group-fields">
                  ${this.renderFields(paths)}
                </div>
              </div>
            `)}
          `,
          () => html`
            <div class="form-group">
              <div class="group-fields">
                ${this.renderFields(Object.values(this.groups).flat())}
              </div>
            </div>
          `
        )}
        
        <div class="form-actions">
          <button 
            class="btn btn-secondary"
            ?disabled="${this.isSyncing}"
            @click="${this.handleReset}"
          >
            Reset to Defaults
          </button>
          <button 
            class="btn btn-primary"
            ?disabled="${this.isSyncing || this.hasErrors || !this.hasUnsavedChanges}"
            @click="${this.handleSave}"
          >
            ${this.isSyncing ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </div>
    `;
  }
}

// ============================================================================
// Define Custom Elements
// ============================================================================

customElements.define('alp-security-level-badge', SecurityLevelBadge);
customElements.define('alp-validation-error-display', ValidationErrorDisplay);
customElements.define('alp-setting-field', SettingField);
customElements.define('alp-settings-form', SettingsForm);

// ============================================================================
// Export Types
// ============================================================================

// Types are already exported above

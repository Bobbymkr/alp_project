/**
 * ALP Universal Ingest Component
 * Modal dialog for ingesting content from YouTube URLs or file uploads
 * Supports drag-and-drop for files with progress indication
 * @element alp-universal-ingest
 * @fires ingest-complete - When ingestion completes (detail: { type, result, success })
 * @fires close - When modal is closed
 */

import { AlpComponent, defineComponent } from './base';
import { getAPIClient } from '../core/api/client';
import { encodeHtml } from '../core/security/index';
import type { UniversalIngestResult, SourceType } from '../core/types';

type IngestTab = 'youtube' | 'upload';

export interface UniversalIngestProps {
  isOpen: boolean;
  isProcessing: boolean;
  progress: number;
  currentTab: IngestTab;
}

export interface IngestCompleteEvent {
  type: SourceType;
  result: UniversalIngestResult;
  success: boolean;
  timestamp: string;
}

export interface FileUploadInfo {
  file: File;
  id: string;
  progress: number;
  status: 'pending' | 'uploading' | 'processing' | 'complete' | 'error';
  error?: string;
}

const SUPPORTED_FILE_TYPES = [
  { ext: '.pdf', mime: 'application/pdf', icon: '📄', label: 'PDF' },
  { ext: '.mp3', mime: 'audio/mpeg', icon: '🎵', label: 'MP3' },
  { ext: '.mp4', mime: 'video/mp4', icon: '🎬', label: 'MP4' },
  { ext: '.wav', mime: 'audio/wav', icon: '🔊', label: 'WAV' },
  { ext: '.m4a', mime: 'audio/m4a', icon: '🎵', label: 'M4A' }
];

export class AlpUniversalIngest extends AlpComponent {
  private tabYoutube: HTMLElement | null = null;
  private tabUpload: HTMLElement | null = null;
  private youtubePanel: HTMLElement | null = null;
  private uploadPanel: HTMLElement | null = null;
  private dropZone: HTMLElement | null = null;
  private youtubeInput: HTMLElement | null = null;
  private progressBar: HTMLElement | null = null;
  private progressText: HTMLElement | null = null;
  private fileList: HTMLElement | null = null;

  private files: FileUploadInfo[] = [];
  private dragCounter = 0;
  private boundEscapeHandler: ((e: KeyboardEvent) => void) | null = null;
  private boundDragHandlers: Array<{ event: string; handler: (e: Event) => void }> = [];

  protected initialize(): void {
    this.setProps({
      isOpen: false,
      isProcessing: false,
      progress: 0,
      currentTab: 'youtube'
    });
  }

  /**
   * Open/close the modal
   */
  set isOpen(value: boolean) {
    this.setProp('isOpen', value);
    if (value) {
      this.setAttribute('open', '');
      document.body.style.overflow = 'hidden';
    } else {
      this.removeAttribute('open');
      document.body.style.overflow = '';
    }
  }

  get isOpen(): boolean {
    return this.getProp<boolean>('isOpen', false)!;
  }

  /**
   * Set processing state
   */
  set isProcessing(value: boolean) {
    this.setProp('isProcessing', value);
  }

  get isProcessing(): boolean {
    return this.getProp<boolean>('isProcessing', false)!;
  }

  /**
   * Set progress percentage
   */
  set progress(value: number) {
    this.setProp('progress', Math.max(0, Math.min(100, value)));
  }

  get progress(): number {
    return this.getProp<number>('progress', 0)!;
  }

  /**
   * Set current tab
   */
  set currentTab(value: IngestTab) {
    this.setProp('currentTab', value);
  }

  get currentTab(): IngestTab {
    return this.getProp<IngestTab>('currentTab', 'youtube')!;
  }

  protected onPropChange(key: string, newValue: unknown, _oldValue: unknown): void {
    if (!this.componentConnected) return;

    switch (key) {
      case 'isOpen':
        this.style.display = newValue ? 'block' : 'none';
        if (newValue) {
          this.setAttribute('open', '');
          document.body.style.overflow = 'hidden';
        } else {
          this.removeAttribute('open');
          document.body.style.overflow = '';
        }
        break;
      case 'isProcessing':
        if (this.progressBar) {
          this.progressBar.style.display = newValue ? 'block' : 'none';
        }
        if (this.progressText) {
          this.progressText.textContent = newValue ? `Processing... ${Math.round(this.progress)}%` : '';
        }
        break;
      case 'progress':
        this.updateProgressBar();
        break;
      case 'currentTab':
        if (this.tabYoutube && this.tabUpload && this.youtubePanel && this.uploadPanel) {
          if (newValue === 'youtube') {
            this.tabYoutube.classList.add('ingest__tab--active');
            this.tabUpload.classList.remove('ingest__tab--active');
            this.youtubePanel.classList.add('ingest__panel--active');
            this.uploadPanel.classList.remove('ingest__panel--active');
          } else {
            this.tabYoutube.classList.remove('ingest__tab--active');
            this.tabUpload.classList.add('ingest__tab--active');
            this.youtubePanel.classList.remove('ingest__panel--active');
            this.uploadPanel.classList.add('ingest__panel--active');
          }
        }
        break;
      default:
        this.render();
        break;
    }
  }

  protected render(): void {
    const isOpen = this.isOpen;
    const isProcessing = this.isProcessing;
    const progress = this.progress;
    const currentTab = this.currentTab;

    this.shadow.innerHTML = `
      <style>
        :host {
          display: ${isOpen ? 'block' : 'none'};
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          z-index: var(--z-index-modal, 9999);
          pointer-events: ${isOpen ? 'auto' : 'none'};
        }

        .ingest__backdrop {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: rgba(0, 0, 0, 0.5);
          backdrop-filter: blur(4px);
          animation: fadeIn var(--motion-duration-fast, 100ms) ease;
          pointer-events: auto;
        }

        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }

        @keyframes slideUp {
          from { 
            opacity: 0;
            transform: translate(-50%, -48%);
          }
          to { 
            opacity: 1;
            transform: translate(-50%, -50%);
          }
        }

        .ingest__modal {
          position: fixed;
          top: 50%;
          left: 50%;
          transform: translate(-50%, -50%);
          width: 90%;
          max-width: 600px;
          max-height: 80vh;
          background: var(--color-surface, #ffffff);
          border-radius: var(--radius-xl, 12px);
          box-shadow: var(--elevation-6, 0 25px 50px -12px rgb(0 0 0 / 0.25));
          display: flex;
          flex-direction: column;
          overflow: hidden;
          animation: slideUp var(--motion-duration-normal, 150ms) ease;
          pointer-events: auto;
          z-index: 10000;
        }

        .ingest__header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: var(--spacing-4, 16px) var(--spacing-5, 20px);
          border-bottom: 1px solid var(--color-border, #e2e8f0);
        }

        .ingest__title {
          font-size: var(--font-size-lg, 1.125rem);
          font-weight: var(--font-weight-semibold, 600);
          color: var(--color-text-primary, #0f172a);
          margin: 0;
        }

        .ingest__close {
          display: flex;
          align-items: center;
          justify-content: center;
          width: 32px;
          height: 32px;
          padding: 0;
          background: transparent;
          border: none;
          border-radius: var(--radius-md, 6px);
          cursor: pointer;
          color: var(--color-text-tertiary, #94a3b8);
          transition: background var(--motion-duration-fast, 100ms) ease,
                      color var(--motion-duration-fast, 100ms) ease;
        }

        .ingest__close:hover {
          background: var(--color-hover, rgba(37, 99, 235, 0.08));
          color: var(--color-text-primary, #0f172a);
        }

        .ingest__close svg {
          width: 20px;
          height: 20px;
        }

        .ingest__tabs {
          display: flex;
          padding: 0 var(--spacing-5, 20px);
          border-bottom: 1px solid var(--color-border, #e2e8f0);
          gap: var(--spacing-1, 4px);
        }

        .ingest__tab {
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          background: none;
          border: none;
          border-bottom: 2px solid transparent;
          font-family: var(--font-sans, 'Inter', sans-serif);
          font-size: var(--font-size-sm, 0.875rem);
          font-weight: var(--font-weight-medium, 500);
          color: var(--color-text-secondary, #475569);
          cursor: pointer;
          transition: color var(--motion-duration-fast, 100ms) ease,
                      border-color var(--motion-duration-fast, 100ms) ease;
          pointer-events: auto;
        }

        .ingest__tab:hover {
          color: var(--color-text-primary, #0f172a);
          pointer-events: auto;
        }

        .ingest__tab--active {
          color: var(--color-primary, #2563eb);
          border-bottom-color: var(--color-primary, #2563eb);
          pointer-events: auto;
        }

        .ingest__content {
          flex: 1;
          overflow-y: auto;
          padding: var(--spacing-5, 20px);
        }

        .ingest__panel {
          display: none;
        }

        .ingest__panel--active {
          display: block;
          animation: fadeIn var(--motion-duration-fast, 100ms) ease;
        }

        .ingest__dropzone {
          border: 2px dashed var(--color-border, #e2e8f0);
          border-radius: var(--radius-lg, 8px);
          padding: var(--spacing-8, 32px) var(--spacing-6, 24px);
          text-align: center;
          transition: border-color var(--motion-duration-fast, 100ms) ease,
                      background var(--motion-duration-fast, 100ms) ease;
          cursor: pointer;
        }

        .ingest__dropzone:hover {
          border-color: var(--color-primary, #2563eb);
        }

        .ingest__dropzone--dragover {
          border-color: var(--color-primary, #2563eb);
          background: var(--color-focus, rgba(37, 99, 235, 0.1));
        }

        .ingest__dropzone-icon {
          font-size: 48px;
          margin-bottom: var(--spacing-3, 12px);
        }

        .ingest__dropzone-text {
          font-size: var(--font-size-base, 1rem);
          font-weight: var(--font-weight-medium, 500);
          color: var(--color-text-primary, #0f172a);
          margin-bottom: var(--spacing-1, 4px);
        }

        .ingest__dropzone-hint {
          font-size: var(--font-size-sm, 0.875rem);
          color: var(--color-text-tertiary, #94a3b8);
          margin-bottom: var(--spacing-3, 12px);
        }

        .ingest__file-types {
          display: flex;
          justify-content: center;
          gap: var(--spacing-2, 8px);
          flex-wrap: wrap;
        }

        .ingest__file-type {
          display: flex;
          align-items: center;
          gap: var(--spacing-1, 4px);
          padding: var(--spacing-1, 4px) var(--spacing-2, 8px);
          background: var(--color-background, #f8fafc);
          border-radius: var(--radius-md, 6px);
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-secondary, #475569);
        }

        .ingest__file-list {
          margin-top: var(--spacing-4, 16px);
          display: flex;
          flex-direction: column;
          gap: var(--spacing-2, 8px);
        }

        .ingest__file-item {
          display: flex;
          align-items: center;
          gap: var(--spacing-3, 12px);
          padding: var(--spacing-3, 12px);
          background: var(--color-background, #f8fafc);
          border-radius: var(--radius-md, 6px);
          border: 1px solid var(--color-border, #e2e8f0);
        }

        .ingest__file-icon {
          font-size: 24px;
          flex-shrink: 0;
        }

        .ingest__file-info {
          flex: 1;
          min-width: 0;
        }

        .ingest__file-name {
          font-size: var(--font-size-sm, 0.875rem);
          font-weight: var(--font-weight-medium, 500);
          color: var(--color-text-primary, #0f172a);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }

        .ingest__file-meta {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .ingest__file-status {
          font-size: var(--font-size-xs, 0.75rem);
          padding: var(--spacing-0\.5, 2px) var(--spacing-2, 8px);
          border-radius: var(--radius-full, 9999px);
          flex-shrink: 0;
        }

        .ingest__file-status--pending {
          background: var(--color-background, #f8fafc);
          color: var(--color-text-tertiary, #94a3b8);
        }

        .ingest__file-status--uploading {
          background: var(--color-info, #3b82f6);
          color: var(--color-text-inverse, #ffffff);
        }

        .ingest__file-status--processing {
          background: var(--color-warning, #f59e0b);
          color: var(--color-text-inverse, #ffffff);
        }

        .ingest__file-status--complete {
          background: var(--color-success, #22c55e);
          color: var(--color-text-inverse, #ffffff);
        }

        .ingest__file-status--error {
          background: var(--color-error, #ef4444);
          color: var(--color-text-inverse, #ffffff);
        }

        .ingest__progress {
          position: fixed;
          bottom: var(--spacing-4, 16px);
          left: 50%;
          transform: translateX(-50%);
          width: calc(100% - var(--spacing-8, 32px));
          max-width: 300px;
          background: var(--color-surface, #ffffff);
          border-radius: var(--radius-lg, 8px);
          padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
          box-shadow: var(--elevation-4, 0 10px 15px -3px rgb(0 0 0 / 0.1));
          display: ${isProcessing ? 'block' : 'none'};
          z-index: var(--z-index-toast, 1700);
        }

        .ingest__progress-bar {
          height: 4px;
          background: var(--color-border, #e2e8f0);
          border-radius: var(--radius-full, 9999px);
          overflow: hidden;
          margin-bottom: var(--spacing-2, 8px);
        }

        .ingest__progress-fill {
          height: 100%;
          background: var(--color-primary, #2563eb);
          border-radius: var(--radius-full, 9999px);
          transition: width var(--motion-duration-normal, 150ms) ease;
          width: ${progress}%;
        }

        .ingest__progress-text {
          font-size: var(--font-size-xs, 0.75rem);
          color: var(--color-text-secondary, #475569);
          text-align: center;
        }

        .hidden-file-input {
          display: none;
        }

        .ingest__error {
          margin-top: var(--spacing-3, 12px);
          padding: var(--spacing-3, 12px);
          background: rgba(239, 68, 68, 0.1);
          border: 1px solid var(--color-error, #ef4444);
          border-radius: var(--radius-md, 6px);
          color: var(--color-error, #ef4444);
          font-size: var(--font-size-sm, 0.875rem);
        }

        .ingest__youtube-container {
          display: flex;
          flex-direction: column;
          gap: var(--spacing-3, 12px);
        }

        @media (max-width: 640px) {
          .ingest__modal {
            width: 95%;
            max-height: 90vh;
          }
        }
      </style>

      <div class="ingest__backdrop" id="backdrop"></div>
      
      <div class="ingest__modal">
        <div class="ingest__header">
          <h2 class="ingest__title">Add Content</h2>
          <button class="ingest__close" id="close-button" aria-label="Close">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M18 6L6 18M6 6l12 12"></path>
            </svg>
          </button>
        </div>

        <div class="ingest__tabs">
          <button 
            class="ingest__tab ${currentTab === 'youtube' ? 'ingest__tab--active' : ''}" 
            id="tab-youtube"
            data-tab="youtube"
          >
            YouTube URL
          </button>
          <button 
            class="ingest__tab ${currentTab === 'upload' ? 'ingest__tab--active' : ''}" 
            id="tab-upload"
            data-tab="upload"
          >
            Upload Files
          </button>
        </div>

        <div class="ingest__content">
          <div class="ingest__panel ${currentTab === 'youtube' ? 'ingest__panel--active' : ''}" id="panel-youtube">
            <div class="ingest__youtube-container">
              <alp-youtube-input id="youtube-input"></alp-youtube-input>
            </div>
          </div>

          <div class="ingest__panel ${currentTab === 'upload' ? 'ingest__panel--active' : ''}" id="panel-upload">
            <div 
              class="ingest__dropzone" 
              id="drop-zone"
              role="button"
              tabindex="0"
            >
              <div class="ingest__dropzone-icon">📁</div>
              <div class="ingest__dropzone-text">Drop files here or click to browse</div>
              <div class="ingest__dropzone-hint">Maximum file size: 100MB</div>
              <div class="ingest__file-types">
                ${SUPPORTED_FILE_TYPES.map(type => `
                  <div class="ingest__file-type">
                    <span>${type.icon}</span>
                    <span>${type.label}</span>
                  </div>
                `).join('')}
              </div>
            </div>
            <input 
              type="file" 
              id="file-input" 
              class="hidden-file-input"
              accept="${SUPPORTED_FILE_TYPES.map(t => t.mime).join(',')}"
              multiple
            />
            <div class="ingest__file-list" id="file-list"></div>
          </div>
        </div>
      </div>

      <div class="ingest__progress" id="progress-bar">
        <div class="ingest__progress-bar">
          <div class="ingest__progress-fill" id="progress-fill"></div>
        </div>
        <div class="ingest__progress-text" id="progress-text">
          ${isProcessing ? `Processing... ${Math.round(progress)}%` : ''}
        </div>
      </div>
    `;

    // Store references
    this.tabYoutube = this.shadow.getElementById('tab-youtube');
    this.tabUpload = this.shadow.getElementById('tab-upload');
    this.youtubePanel = this.shadow.getElementById('panel-youtube');
    this.uploadPanel = this.shadow.getElementById('panel-upload');
    this.dropZone = this.shadow.getElementById('drop-zone');
    this.youtubeInput = this.shadow.getElementById('youtube-input');
    this.progressBar = this.shadow.getElementById('progress-bar');
    this.progressText = this.shadow.getElementById('progress-text');
    this.fileList = this.shadow.getElementById('file-list');

    // Render file list if files exist
    this.renderFileList();
  }

  protected attachEventListeners(): void {
    // Store references
    this.tabYoutube = this.shadow.getElementById('tab-youtube');
    this.tabUpload = this.shadow.getElementById('tab-upload');
    this.youtubePanel = this.shadow.getElementById('panel-youtube');
    this.uploadPanel = this.shadow.getElementById('panel-upload');
    this.dropZone = this.shadow.getElementById('drop-zone');
    this.youtubeInput = this.shadow.getElementById('youtube-input');
    this.progressBar = this.shadow.getElementById('progress-bar');
    this.progressText = this.shadow.getElementById('progress-text');
    this.fileList = this.shadow.getElementById('file-list');

    // Handle all clicks in shadow DOM using event delegation
    this.shadow.addEventListener('click', (e: Event) => {
      const target = e.target as HTMLElement;

      // Check for close button
      if (target.id === 'close-button' || target.closest('#close-button')) {
        e.preventDefault();
        e.stopPropagation();
        this.close();
        return;
      }

      // Check for upload tab
      if (target.id === 'tab-upload' || target.closest('#tab-upload')) {
        e.preventDefault();
        e.stopPropagation();
        this.switchTab('upload');
        return;
      }

      // Check for YouTube tab
      if (target.id === 'tab-youtube' || target.closest('#tab-youtube')) {
        e.preventDefault();
        e.stopPropagation();
        this.switchTab('youtube');
        return;
      }

      // Check for backdrop
      if (target.id === 'backdrop' || target.closest('#backdrop')) {
        e.preventDefault();
        e.stopPropagation();
        this.close();
        return;
      }

      // Check for drop zone click - trigger file input
      if (target.id === 'drop-zone' || target.closest('#drop-zone')) {
        e.preventDefault();
        e.stopPropagation();
        const fileInput = this.shadow.getElementById('file-input') as HTMLInputElement;
        if (fileInput) {
          fileInput.click();
        }
        return;
      }
    });

    // Handle file input change using event delegation
    this.shadow.addEventListener('change', (e: Event) => {
      const target = e.target as HTMLElement;
      if (target.id === 'file-input') {
        const fileInput = target as HTMLInputElement;
        const files = fileInput.files;
        if (files && files.length > 0) {
          this.handleFiles(Array.from(files));
        }
      }
    });

    // YouTube input processing
    if (this.youtubeInput) {
      this.youtubeInput.addEventListener('process', (e: Event) => {
        const customEvent = e as CustomEvent<{ videoId: string; url: string }>;
        this.processYouTube(customEvent.detail.videoId, customEvent.detail.url);
      });
    }

    // File drop zone (drag & drop only - click is handled by event delegation)
    this.setupDragAndDrop();

    // Keyboard shortcut: Escape to close
    this.boundEscapeHandler = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && this.isOpen) {
        this.close();
      }
    };
    document.addEventListener('keydown', this.boundEscapeHandler);
  }

  /**
   * Setup drag and drop handlers
   */
  private setupDragAndDrop(): void {
    if (!this.dropZone) return;

    // Prevent default drag behaviors on document
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
      const handler = (e: Event) => {
        if (this.isOpen) {
          e.preventDefault();
          e.stopPropagation();
        }
      };
      this.boundDragHandlers.push({ event: eventName, handler });
      document.addEventListener(eventName, handler);
    });

    // Drop zone events - use fresh element references
    const dropZone = this.shadow.getElementById('drop-zone');
    if (!dropZone) return;

    // Keyboard accessibility for drop zone
    dropZone.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        const fileInput = this.shadow.getElementById('file-input') as HTMLInputElement;
        fileInput?.click();
      }
    });

    dropZone.addEventListener('dragenter', (e) => {
      e.preventDefault();
      this.dragCounter++;
      dropZone.classList.add('ingest__dropzone--dragover');
    });

    dropZone.addEventListener('dragleave', (e) => {
      e.preventDefault();
      this.dragCounter--;
      if (this.dragCounter === 0) {
        dropZone.classList.remove('ingest__dropzone--dragover');
      }
    });

    dropZone.addEventListener('dragover', (e) => {
      e.preventDefault();
    });

    dropZone.addEventListener('drop', (e) => {
      e.preventDefault();
      this.dragCounter = 0;
      dropZone.classList.remove('ingest__dropzone--dragover');

      const files = e.dataTransfer?.files;
      if (files) {
        this.handleFiles(Array.from(files));
      }
    });
  }

  /**
   * Switch between tabs
   */
  private switchTab(tab: IngestTab): void {
    this.currentTab = tab;

    // Update tab button styles without full re-render
    if (this.tabYoutube && this.tabUpload) {
      if (tab === 'youtube') {
        this.tabYoutube.classList.add('ingest__tab--active');
        this.tabUpload.classList.remove('ingest__tab--active');
      } else {
        this.tabYoutube.classList.remove('ingest__tab--active');
        this.tabUpload.classList.add('ingest__tab--active');
      }
    }

    // Update panel visibility without full re-render
    if (this.youtubePanel && this.uploadPanel) {
      if (tab === 'youtube') {
        this.youtubePanel.classList.add('ingest__panel--active');
        this.uploadPanel.classList.remove('ingest__panel--active');
      } else {
        this.youtubePanel.classList.remove('ingest__panel--active');
        this.uploadPanel.classList.add('ingest__panel--active');
      }
    }
  }

  /**
   * Close the modal
   */
  close(): void {
    this.isOpen = false;
    this.emit('close', {});

    // Reset state
    this.files = [];
    this.progress = 0;
    this.isProcessing = false;

    // Clear YouTube input
    const youtubeComponent = this.shadow.querySelector('alp-youtube-input') as HTMLElement & { clear: () => void } | null;
    if (youtubeComponent && typeof youtubeComponent.clear === 'function') {
      youtubeComponent.clear();
    }
  }

  /**
   * Open the modal
   */
  open(): void {
    this.isOpen = true;
    this.currentTab = 'youtube';
    this.files = [];
    this.progress = 0;
    this.isProcessing = false;

    // Force focus to modal for keyboard events
    setTimeout(() => {
      const input = this.shadow.querySelector('#youtube-url-input') as HTMLInputElement;
      if (input && this.currentTab === 'youtube') {
        input?.focus();
      }
    }, 100);
  }

  /**
   * Process YouTube video
   */
  private async processYouTube(_videoId: string, url: string): Promise<void> {
    if (this.isProcessing) {
      return;
    }

    this.isProcessing = true;
    this.progress = 0;

    // Simulate progress
    const progressInterval = setInterval(() => {
      if (this.progress < 90) {
        this.progress += Math.random() * 15;
        this.updateProgressBar();
      }
    }, 500);

    try {
      const apiClient = getAPIClient();
      const result = await apiClient.ingestMedia({
        source: url,
        useVision: false,
        topic: 'YouTube Video'
      });

      clearInterval(progressInterval);
      this.progress = 100;
      this.updateProgressBar();

      const eventData: IngestCompleteEvent = {
        type: 'youtube',
        result,
        success: result.status === 'success',
        timestamp: new Date().toISOString()
      };

      this.emit('ingest-complete', eventData);

      // Close after short delay
      setTimeout(() => this.close(), 500);

    } catch (error) {
      clearInterval(progressInterval);
      this.showError(`Failed to process YouTube video: ${(error as Error).message}`);
      this.isProcessing = false;
    }
  }

  /**
   * Handle file uploads
   */
  private handleFiles(files: File[]): void {
    const validFiles = files.filter(file => this.isValidFileType(file));

    if (validFiles.length === 0) {
      this.showError('No valid files selected. Supported types: PDF, MP3, MP4, WAV, M4A');
      return;
    }

    // Add files to list
    validFiles.forEach(file => {
      const fileInfo: FileUploadInfo = {
        file,
        id: `file_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
        progress: 0,
        status: 'pending'
      };
      this.files.push(fileInfo);
    });

    this.renderFileList();
    this.processFiles();
  }

  /**
   * Check if file type is supported
   */
  private isValidFileType(file: File): boolean {
    return SUPPORTED_FILE_TYPES.some(type =>
      file.name.toLowerCase().endsWith(type.ext) || file.type === type.mime
    );
  }

  /**
   * Get file icon based on extension
   */
  private getFileIcon(fileName: string): string {
    const ext = fileName.toLowerCase().slice(fileName.lastIndexOf('.'));
    const type = SUPPORTED_FILE_TYPES.find(t => t.ext === ext);
    return type?.icon || '📄';
  }

  /**
   * Render file list
   */
  private renderFileList(): void {
    if (!this.fileList || !this.files || this.files.length === 0) {
      return;
    }

    this.fileList.innerHTML = this.files.map(fileInfo => `
      <div class="ingest__file-item">
        <div class="ingest__file-icon">${this.getFileIcon(fileInfo.file.name)}</div>
        <div class="ingest__file-info">
          <div class="ingest__file-name">${encodeHtml(fileInfo.file.name)}</div>
          <div class="ingest__file-meta">${this.formatFileSize(fileInfo.file.size)}</div>
        </div>
        <div class="ingest__file-status ingest__file-status--${fileInfo.status}">
          ${fileInfo.status === 'uploading' ? `${Math.round(fileInfo.progress)}%` : fileInfo.status}
        </div>
      </div>
    `).join('');
  }

  /**
   * Format file size for display
   */
  private formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  /**
   * Process uploaded files
   */
  private async processFiles(): Promise<void> {
    this.isProcessing = true;

    for (const fileInfo of this.files) {
      if (fileInfo.status !== 'pending') continue;

      fileInfo.status = 'uploading';
      this.renderFileList();

      try {
        const apiClient = getAPIClient();
        const result = await apiClient.uploadFile(fileInfo.file, (progress: number) => {
          fileInfo.progress = progress;
          fileInfo.status = 'uploading';
          this.renderFileList();
        });

        fileInfo.status = 'processing';
        this.renderFileList();

        // Process the uploaded file
        const ingestResult = await apiClient.ingestMedia({
          source: result.file_path,
          useVision: false,
          topic: fileInfo.file.name
        });

        fileInfo.status = 'complete';
        this.renderFileList();

        const eventData: IngestCompleteEvent = {
          type: this.getSourceType(fileInfo.file.name),
          result: ingestResult,
          success: ingestResult.status === 'success',
          timestamp: new Date().toISOString()
        };

        this.emit('ingest-complete', eventData);

      } catch (error) {
        fileInfo.status = 'error';
        fileInfo.error = (error as Error).message;
        this.renderFileList();
      }
    }

    this.isProcessing = false;

    // Close if all successful
    const allComplete = this.files.every(f => f.status === 'complete');
    if (allComplete) {
      setTimeout(() => this.close(), 500);
    }
  }

  /**
   * Get source type from file extension
   */
  private getSourceType(fileName: string): SourceType {
    const ext = fileName.toLowerCase().slice(fileName.lastIndexOf('.'));
    switch (ext) {
      case '.pdf': return 'pdf';
      case '.mp3':
      case '.wav':
      case '.m4a': return 'audio';
      case '.mp4': return 'video';
      default: return 'unknown';
    }
  }

  /**
   * Update progress bar
   */
  private updateProgressBar(): void {
    if (this.progressBar && this.progressText) {
      const fill = this.progressBar.querySelector('.ingest__progress-fill') as HTMLElement;
      if (fill) {
        fill.style.width = `${this.progress}%`;
      }
      this.progressText.textContent = `Processing... ${Math.round(this.progress)}%`;
    }
  }

  /**
   * Show error message
   */
  private showError(message: string): void {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'ingest__error';
    errorDiv.textContent = message;

    const activePanel = this.currentTab === 'youtube' ? this.youtubePanel : this.uploadPanel;
    activePanel?.appendChild(errorDiv);

    setTimeout(() => errorDiv.remove(), 5000);
  }

  /**
   * Reset component state
   */
  reset(): void {
    this.files = [];
    this.progress = 0;
    this.isProcessing = false;
    this.currentTab = 'youtube';
    this.renderFileList();
  }

  protected beforeDisconnect(): void {
    if (this.boundEscapeHandler) {
      document.removeEventListener('keydown', this.boundEscapeHandler);
      this.boundEscapeHandler = null;
    }
    for (const { event, handler } of this.boundDragHandlers) {
      document.removeEventListener(event, handler);
    }
    this.boundDragHandlers = [];
  }
}

// Register component
defineComponent('alp-universal-ingest', AlpUniversalIngest);

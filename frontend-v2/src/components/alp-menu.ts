/**
 * ALP Menu Component
 * Slide-out menu with touch gestures, mobile support, and tutorial mode
 */

import { AlpComponent, defineComponent } from './base';
import { navigationStore, type MenuItem, type ViewType } from '../core/state/navigation-store';

interface TouchState {
  startX: number;
  startY: number;
  startTime: number;
  currentX: number;
  currentY: number;
  isDragging: boolean;
  dragDirection: 'horizontal' | 'vertical' | null;
}

interface TutorialStep {
  target: string;
  title: string;
  description: string;
  position: 'top' | 'bottom' | 'left' | 'right';
}

class AlpMenu extends AlpComponent {
  private touchState: TouchState = {
    startX: 0,
    startY: 0,
    startTime: 0,
    currentX: 0,
    currentY: 0,
    isDragging: false,
    dragDirection: null
  };
  private isMobile = false;
  private swipeThreshold = 50;
  private swipeVelocityThreshold = 0.5;
  private currentTutorialStep = 0;
  private delegatedListenersAttached = false;
  private boundKeydownHandler: ((e: KeyboardEvent) => void) | null = null;
  private boundEdgeTouchHandler: ((e: TouchEvent) => void) | null = null;
  private boundResizeHandler: (() => void) | null = null;

  protected initialize(): void {
    this.setProps({
      menuWidth: 280,
      animationDuration: 200,
      isOpen: false
    });
  }

  protected render(): void {
    const menuItems = navigationStore.menuItems;
    const currentView = navigationStore.currentView;

    this.shadow.innerHTML = `
      <style>
        :host {
          display: block;
          position: fixed;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          pointer-events: none;
          z-index: 1000;
        }

        :host(.open) {
          pointer-events: auto;
        }

        /* Backdrop for mobile */
        .backdrop {
          position: absolute;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          background: rgba(0, 0, 0, 0.5);
          opacity: 0;
          transition: opacity 0.2s ease-out;
          pointer-events: none;
        }

        :host(.mobile.open) .backdrop {
          opacity: 1;
          pointer-events: auto;
        }

        /* Menu Panel */
        .menu-panel {
          position: absolute;
          top: 0;
          left: 0;
          width: 280px;
          height: 100%;
          background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
          box-shadow: 4px 0 20px rgba(0, 0, 0, 0.15);
          transform: translateX(-100%);
          transition: transform 0.2s cubic-bezier(0.4, 0, 0.2, 1);
          display: flex;
          flex-direction: column;
          overflow: hidden;
        }

        :host(.open) .menu-panel {
          transform: translateX(0);
        }

        /* Menu Header */
        .menu-header {
          padding: 20px 16px;
          border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        }

        .menu-title {
          color: white;
          font-size: 20px;
          font-weight: 600;
          margin: 0 0 4px 0;
        }

        .menu-subtitle {
          color: rgba(255, 255, 255, 0.7);
          font-size: 13px;
        }

        /* Close Button */
        .close-btn {
          position: absolute;
          top: 12px;
          right: 12px;
          width: 44px;
          height: 44px;
          display: flex;
          align-items: center;
          justify-content: center;
          background: rgba(255, 255, 255, 0.15);
          border: none;
          border-radius: 8px;
          color: white;
          font-size: 20px;
          cursor: pointer;
          transition: all 0.2s ease;
          touch-action: manipulation;
          pointer-events: auto;
          z-index: 10;
        }

        .close-btn:hover {
          background: rgba(255, 255, 255, 0.25);
        }

        .close-btn:active {
          transform: scale(0.95);
        }

        /* Menu Items */
        .menu-items {
          flex: 1;
          overflow-y: auto;
          padding: 8px 0;
          -webkit-overflow-scrolling: touch;
        }

        .menu-item {
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 14px 16px;
          margin: 4px 12px;
          border-radius: 12px;
          cursor: pointer;
          transition: all 0.15s ease;
          touch-action: manipulation;
          min-height: 44px;
        }

        .menu-item:hover {
          background: rgba(255, 255, 255, 0.1);
        }

        .menu-item:active {
          transform: scale(0.98);
        }

        .menu-item.active {
          background: rgba(255, 255, 255, 0.2);
        }

        .menu-item-icon {
          font-size: 22px;
          width: 28px;
          text-align: center;
        }

        .menu-item-content {
          flex: 1;
        }

        .menu-item-label {
          color: white;
          font-size: 15px;
          font-weight: 500;
        }

        .menu-item-description {
          color: rgba(255, 255, 255, 0.6);
          font-size: 12px;
          margin-top: 2px;
        }

        .menu-item-shortcut {
          color: rgba(255, 255, 255, 0.5);
          font-size: 12px;
          font-family: monospace;
          background: rgba(255, 255, 255, 0.1);
          padding: 2px 6px;
          border-radius: 4px;
        }

        /* Badge */
        .badge {
          min-width: 20px;
          height: 20px;
          padding: 0 6px;
          border-radius: 10px;
          font-size: 12px;
          font-weight: 600;
          display: flex;
          align-items: center;
          justify-content: center;
        }

        .badge.blue {
          background: #3b82f6;
          color: white;
        }

        .badge.red {
          background: #ef4444;
          color: white;
        }

        .badge.yellow {
          background: #f59e0b;
          color: white;
        }

        .badge.green {
          background: #10b981;
          color: white;
        }

        /* Menu Footer */
        .menu-footer {
          padding: 16px;
          border-top: 1px solid rgba(255, 255, 255, 0.1);
          color: rgba(255, 255, 255, 0.5);
          font-size: 12px;
          text-align: center;
        }

        /* Mobile Styles */
        :host(.mobile) .menu-panel {
          width: 85%;
          max-width: 320px;
        }

        /* Tutorial Overlay */
        .tutorial-overlay {
          position: absolute;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          background: rgba(0, 0, 0, 0.7);
          z-index: 2000;
          opacity: 0;
          transition: opacity 0.3s ease;
          pointer-events: none;
        }

        .tutorial-overlay.active {
          opacity: 1;
          pointer-events: auto;
        }

        .tutorial-highlight {
          position: absolute;
          border: 3px solid #fbbf24;
          border-radius: 12px;
          box-shadow: 0 0 0 9999px rgba(0, 0, 0, 0.7);
          transition: all 0.3s ease;
        }

        .tutorial-tooltip {
          position: absolute;
          background: white;
          padding: 16px;
          border-radius: 12px;
          box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
          max-width: 280px;
          z-index: 2001;
        }

        .tutorial-tooltip h3 {
          margin: 0 0 8px 0;
          font-size: 16px;
          color: #1f2937;
        }

        .tutorial-tooltip p {
          margin: 0 0 12px 0;
          font-size: 14px;
          color: #6b7280;
          line-height: 1.5;
        }

        .tutorial-btn {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: white;
          border: none;
          padding: 10px 20px;
          border-radius: 8px;
          font-size: 14px;
          font-weight: 500;
          cursor: pointer;
          width: 100%;
          touch-action: manipulation;
        }

        .tutorial-btn:active {
          transform: scale(0.98);
        }

        /* Scrollbar styling */
        .menu-items::-webkit-scrollbar {
          width: 6px;
        }

        .menu-items::-webkit-scrollbar-track {
          background: transparent;
        }

        .menu-items::-webkit-scrollbar-thumb {
          background: rgba(255, 255, 255, 0.2);
          border-radius: 3px;
        }

        .menu-items::-webkit-scrollbar-thumb:hover {
          background: rgba(255, 255, 255, 0.3);
        }
      </style>

      <!-- Backdrop -->
      <div class="backdrop" data-testid="menu-backdrop" role="button" aria-label="Close menu"></div>

      <!-- Menu Panel -->
      <nav class="menu-panel" role="navigation" aria-label="Main menu">
        <div class="menu-header">
          <h2 class="menu-title">Menu</h2>
          <p class="menu-subtitle">Navigate ALP</p>
          <button class="close-btn" aria-label="Close menu">&times;</button>
        </div>

        <div class="menu-items">
          ${menuItems.map(item => this.renderMenuItem(item, currentView)).join('')}
        </div>

        <div class="menu-footer">
          ALP v2.0.0 Unified
        </div>
      </nav>

      <!-- Tutorial Overlay -->
      <div class="tutorial-overlay" role="dialog" aria-modal="true" aria-label="Tutorial">
        <div class="tutorial-highlight"></div>
        <div class="tutorial-tooltip">
          <h3></h3>
          <p></p>
          <button class="tutorial-btn">Next</button>
        </div>
      </div>
    `;
  }

  private renderMenuItem(item: MenuItem, currentView: string): string {
    const isActive = item.view === currentView ||
      (item.view === 'export-modal' && currentView === 'export');
    const hasBadge = item.badge !== null && item.badge !== undefined && item.badge > 0;

    return `
      <div 
        class="menu-item ${isActive ? 'active' : ''}" 
        data-view="${item.view}"
        data-id="${item.id}"
        role="button"
        tabindex="0"
        aria-label="${item.label}"
        title="${item.description || ''}"
      >
        <span class="menu-item-icon">${item.icon}</span>
        <div class="menu-item-content">
          <div class="menu-item-label">${item.label}</div>
          ${item.description ? `<div class="menu-item-description">${item.description}</div>` : ''}
        </div>
        ${hasBadge ? `<span class="badge ${item.badgeColor}">${item.badge}</span>` : ''}
        ${item.shortcut ? `<span class="menu-item-shortcut">${item.shortcut}</span>` : ''}
      </div>
    `;
  }

  protected attachEventListeners(): void {
    // Event delegation on shadow root - survives innerHTML replacement
    if (!this.delegatedListenersAttached) {
      this.shadow.addEventListener('click', (e: Event) => {
        const rawTarget = e.target as Node;
        // Safely resolve the element, handling text nodes explicitly
        const element = rawTarget.nodeType === Node.TEXT_NODE ? rawTarget.parentElement : (rawTarget as Element);
        
        if (!element || typeof element.closest !== 'function') return;
        
        console.log('[Menu] Clicked on:', element.className || element.tagName);

        // Close button - safely check closest element
        if (element.closest('.close-btn')) {
          console.log('[Menu] Close button clicked');
          navigationStore.closeMenu();
          e.stopPropagation();
          return;
        }

        // Backdrop click
        if (element.closest('.backdrop')) {
          console.log('[Menu] Backdrop clicked');
          navigationStore.closeMenu();
          return;
        }

        // Menu items
        const menuItem = element.closest('.menu-item');
        if (menuItem) {
          const view = menuItem.getAttribute('data-view');
          console.log('[Menu] Menu item clicked, view:', view);
          if (view === 'export-modal') {
            navigationStore.openModal('export');
          } else if (view) {
            navigationStore.navigateTo(view as ViewType);
          }
        }
      });

      // Keyboard navigation via event delegation
      this.shadow.addEventListener('keydown', (e: Event) => {
        const kbEvent = e as KeyboardEvent;
        const target = e.target as Element;
        const menuItem = target.closest('.menu-item');

        if (menuItem && (kbEvent.key === 'Enter' || kbEvent.key === ' ')) {
          kbEvent.preventDefault();
          const view = menuItem.getAttribute('data-view');
          if (view === 'export-modal') {
            navigationStore.openModal('export');
          } else if (view) {
            navigationStore.navigateTo(view as ViewType);
          }
        }
      });

      this.delegatedListenersAttached = true;
    }

    // Touch gestures - attached to component, not shadow DOM elements
    this.setupTouchGestures();

    // Keyboard shortcuts - attached to document
    this.setupKeyboardShortcuts();

    // Subscribe to store changes
    this.subscribe('menuToggled', () => this.updateMenuState());
    this.subscribe('viewChanged', () => this.render());
    this.subscribe('badgesUpdated', () => this.render());
  }

  private setupTouchGestures(): void {
    // Touch start
    this.addEventListener('touchstart', (e: TouchEvent) => {
      const touch = e.touches[0];
      if (!touch) return;
      this.touchState = {
        startX: touch.clientX,
        startY: touch.clientY,
        startTime: Date.now(),
        currentX: touch.clientX,
        currentY: touch.clientY,
        isDragging: false,
        dragDirection: null
      };
    }, { passive: true });

    // Touch move
    this.addEventListener('touchmove', (e: TouchEvent) => {
      if (e.touches.length !== 1) return;

      const touch = e.touches[0];
      if (!touch) return;

      this.touchState.currentX = touch.clientX;
      this.touchState.currentY = touch.clientY;

      const deltaX = this.touchState.currentX - this.touchState.startX;
      const deltaY = this.touchState.currentY - this.touchState.startY;
      const absDeltaX = Math.abs(deltaX);
      const absDeltaY = Math.abs(deltaY);

      // Determine drag direction
      if (!this.touchState.dragDirection && (absDeltaX > 10 || absDeltaY > 10)) {
        this.touchState.dragDirection = absDeltaX > absDeltaY ? 'horizontal' : 'vertical';
      }

      // Only handle horizontal drags for menu
      if (this.touchState.dragDirection === 'horizontal') {
        this.touchState.isDragging = true;

        // Prevent default scrolling when dragging menu
        if (e.cancelable) {
          e.preventDefault();
        }

        // Apply drag transform in real-time
        const menuWidth = this.getProp<number>('menuWidth') ?? 280;
        if (navigationStore.isMenuOpen) {
          // Dragging to close (negative delta)
          if (deltaX < 0) {
            const progress = Math.min(Math.abs(deltaX) / menuWidth, 1);
            this.applyDragTransform(-progress);
          }
        } else {
          // Dragging to open (positive delta from edge)
          if (deltaX > 0 && this.touchState.startX < 50) {
            const progress = Math.min(deltaX / menuWidth, 1);
            this.applyDragTransform(progress - 1);
          }
        }
      }
    }, { passive: false });

    // Touch end
    this.addEventListener('touchend', (_e: TouchEvent) => {
      if (!this.touchState.isDragging) {
        // Check for tap
        const deltaTime = Date.now() - this.touchState.startTime;
        const deltaX = Math.abs(this.touchState.currentX - this.touchState.startX);
        const deltaY = Math.abs(this.touchState.currentY - this.touchState.startY);

        if (deltaTime < 300 && deltaX < 10 && deltaY < 10) {
          // This was a tap, let click handler deal with it
          return;
        }
      }

      // Calculate swipe velocity and distance
      const deltaX = this.touchState.currentX - this.touchState.startX;
      const deltaTime = Date.now() - this.touchState.startTime;
      const velocity = Math.abs(deltaX) / deltaTime;

      // Reset transform
      this.resetDragTransform();

      // Determine if swipe completed
      const isSwipe = Math.abs(deltaX) > this.swipeThreshold || velocity > this.swipeVelocityThreshold;

      if (isSwipe && this.touchState.dragDirection === 'horizontal') {
        if (navigationStore.isMenuOpen && deltaX < 0) {
          // Swipe left to close
          navigationStore.closeMenu();
        } else if (!navigationStore.isMenuOpen && deltaX > 0 && this.touchState.startX < 50) {
          // Swipe right from edge to open
          navigationStore.openMenu();
        }
      }

      // Reset touch state
      this.touchState.isDragging = false;
      this.touchState.dragDirection = null;
    }, { passive: true });

    // Edge swipe detection for opening menu
    this.boundEdgeTouchHandler = (_e: TouchEvent) => {
      if (_e.touches.length !== 1) return;

      const touch = _e.touches[0];
      if (!touch) return;

      // If touching within 20px of left edge and menu is closed
      if (touch.clientX < 20 && !navigationStore.isMenuOpen) {
        this.touchState.startX = touch.clientX;
        this.touchState.startY = touch.clientY;
      }
    };
    document.addEventListener('touchstart', this.boundEdgeTouchHandler, { passive: true });
  }

  private applyDragTransform(progress: number): void {
    const menuPanel = this.$('.menu-panel') as HTMLElement | null;
    if (menuPanel) {
      const translateX = progress * 100;
      menuPanel.style.transform = `translateX(${translateX}%)`;
      menuPanel.style.transition = 'none';
    }

    // Update backdrop opacity
    const backdrop = this.$('.backdrop') as HTMLElement | null;
    if (backdrop && this.isMobile) {
      const opacity = Math.max(0, 1 + progress);
      backdrop.style.opacity = opacity.toString();
    }
  }

  private resetDragTransform(): void {
    const menuPanel = this.$('.menu-panel') as HTMLElement | null;
    if (menuPanel) {
      menuPanel.style.transform = '';
      menuPanel.style.transition = '';
    }

    const backdrop = this.$('.backdrop') as HTMLElement | null;
    if (backdrop) {
      backdrop.style.opacity = '';
    }
  }

  private setupKeyboardShortcuts(): void {
    this.boundKeydownHandler = (e: KeyboardEvent) => {
      // Close menu on Escape
      if (e.key === 'Escape' && navigationStore.isMenuOpen) {
        navigationStore.closeMenu();
      }

      // Ctrl+K to toggle menu
      if (e.key === 'k' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        navigationStore.toggleMenu();
      }
    };
    document.addEventListener('keydown', this.boundKeydownHandler);
  }

  private updateMenuState(): void {
    const isOpen = navigationStore.isMenuOpen;

    if (isOpen) {
      this.classList.add('open');
      this.setAttribute('aria-expanded', 'true');

      // Focus management
      setTimeout(() => {
        const firstItem = this.$('.menu-item') as HTMLElement;
        if (firstItem) {
          firstItem.focus();
        }
      }, 100);

      // Check for tutorial mode
      if (!navigationStore.tutorialCompleted && this.isMobile) {
        this.startTutorial();
      }
    } else {
      this.classList.remove('open');
      this.setAttribute('aria-expanded', 'false');
      this.stopTutorial();
    }

    this.render();
  }

  private checkMobile(): void {
    const check = () => {
      this.isMobile = window.innerWidth < 768;
      if (this.isMobile) {
        this.classList.add('mobile');
      } else {
        this.classList.remove('mobile');
      }
    };

    check();
    this.boundResizeHandler = check;
    window.addEventListener('resize', this.boundResizeHandler);
  }

  // Tutorial Mode
  private startTutorial(): void {
    const steps: TutorialStep[] = [
      {
        target: '[data-id="chat"]',
        title: 'Start Chatting',
        description: 'Click here to start a conversation with your documents. Ask questions and get AI-powered answers.',
        position: 'right'
      },
      {
        target: '[data-id="dashboard"]',
        title: 'View Dashboard',
        description: 'Check your document statistics and system status here.',
        position: 'right'
      },
      {
        target: '[data-id="settings"]',
        title: 'Customize Settings',
        description: 'Adjust AI behavior, appearance, and other preferences.',
        position: 'right'
      }
    ];

    this.currentTutorialStep = 0;
    this.showTutorialStep(steps);
  }

  private showTutorialStep(steps: TutorialStep[]): void {
    if (this.currentTutorialStep >= steps.length) {
      this.completeTutorial();
      return;
    }

    const step = steps[this.currentTutorialStep];
    if (!step) {
      this.completeTutorial();
      return;
    }

    const overlay = this.$('.tutorial-overlay');
    const highlight = this.$('.tutorial-highlight') as HTMLElement | null;
    const tooltip = this.$('.tutorial-tooltip') as HTMLElement | null;

    if (!overlay || !highlight || !tooltip) return;

    // Find target element
    const target = this.$(step.target);
    if (!target) {
      this.currentTutorialStep++;
      this.showTutorialStep(steps);
      return;
    }

    // Show overlay
    overlay.classList.add('active');

    // Position highlight
    const rect = target.getBoundingClientRect();
    highlight.style.left = `${rect.left - 4}px`;
    highlight.style.top = `${rect.top - 4}px`;
    highlight.style.width = `${rect.width + 8}px`;
    highlight.style.height = `${rect.height + 8}px`;

    // Position tooltip
    const tooltipTitle = tooltip.querySelector('h3');
    const tooltipDesc = tooltip.querySelector('p');
    const tooltipBtn = tooltip.querySelector('button');

    if (tooltipTitle && step) tooltipTitle.textContent = step.title;
    if (tooltipDesc && step) tooltipDesc.textContent = step.description;
    if (tooltipBtn) {
      tooltipBtn.textContent = this.currentTutorialStep < steps.length - 1 ? 'Next' : 'Get Started';
      tooltipBtn.onclick = () => {
        this.currentTutorialStep++;
        this.showTutorialStep(steps);
      };
    }

    // Calculate tooltip position
    const tooltipRect = tooltip.getBoundingClientRect();
    let tooltipLeft = rect.right + 16;
    let tooltipTop = rect.top;

    // Adjust if off-screen
    if (tooltipLeft + tooltipRect.width > window.innerWidth) {
      tooltipLeft = rect.left - tooltipRect.width - 16;
    }
    if (tooltipTop + tooltipRect.height > window.innerHeight) {
      tooltipTop = window.innerHeight - tooltipRect.height - 16;
    }

    tooltip.style.left = `${tooltipLeft}px`;
    tooltip.style.top = `${tooltipTop}px`;
  }

  private completeTutorial(): void {
    navigationStore.completeTutorial();
    this.stopTutorial();
  }

  private stopTutorial(): void {
    const overlay = this.$('.tutorial-overlay');
    if (overlay) {
      overlay.classList.remove('active');
    }
  }

  protected afterConnect(): void {
    // Set initial ARIA attributes
    this.setAttribute('role', 'dialog');
    this.setAttribute('aria-modal', 'true');
    this.setAttribute('aria-label', 'Navigation menu');
    this.setAttribute('aria-expanded', 'false');

    // Check mobile state after connected
    this.checkMobile();
  }

  protected beforeDisconnect(): void {
    // Clean up document/window-level event listeners
    if (this.boundKeydownHandler) {
      document.removeEventListener('keydown', this.boundKeydownHandler);
      this.boundKeydownHandler = null;
    }
    if (this.boundEdgeTouchHandler) {
      document.removeEventListener('touchstart', this.boundEdgeTouchHandler);
      this.boundEdgeTouchHandler = null;
    }
    if (this.boundResizeHandler) {
      window.removeEventListener('resize', this.boundResizeHandler);
      this.boundResizeHandler = null;
    }
  }
}

// Define the component
defineComponent('alp-menu', AlpMenu);

export { AlpMenu };
export default AlpMenu;

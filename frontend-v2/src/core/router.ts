/**
 * ALP Router
 * Simple view router for switching between application views
 */

import type { ViewType } from './state/navigation-store';
import { navigationStore } from './state/navigation-store';
import { eventBus } from './events/bus';

export interface ViewComponent {
  name: string;
  element: HTMLElement;
  title: string;
  onMount?: () => void;
  onUnmount?: () => void;
  onVisible?: () => void;
  onHidden?: () => void;
}

export interface Route {
  name: ViewType;
  component: () => ViewComponent;
  title: string;
  icon?: string;
}

class Router {
  private views: Map<ViewType, ViewComponent> = new Map();
  private currentView: ViewType | null = null;
  private container: HTMLElement | null = null;
  private transitionDuration = 200; // Fast animation (200ms)

  constructor() {
    // Listen to navigation changes
    navigationStore.subscribe('viewChanged', (data: { view: ViewType; prevView: ViewType }) => {
      this.navigate(data.view, false); // Don't update store again
    });
  }

  /**
   * Set the container element for views
   */
  setContainer(element: HTMLElement): void {
    this.container = element;
  }

  /**
   * Register a view component
   */
  register(viewName: ViewType, component: ViewComponent): void {
    this.views.set(viewName, component);
    
    // Initially hide all views
    this.hideView(component);
  }

  /**
   * Navigate to a view
   */
  navigate(viewName: ViewType, updateStore = true): boolean {
    const view = this.views.get(viewName);
    if (!view) {
      console.error(`View "${viewName}" not found`);
      return false;
    }

    // Don't navigate if already on this view
    if (this.currentView === viewName) {
      return true;
    }

    const prevView = this.currentView ? this.views.get(this.currentView) : null;

    // Hide current view with animation
    if (prevView) {
      this.transitionOut(prevView, () => {
        this.hideView(prevView);
        if (prevView.onHidden) {
          prevView.onHidden();
        }
      });
    }

    // Show new view with animation
    this.showView(view);
    this.transitionIn(view, () => {
      if (view.onVisible) {
        view.onVisible();
      }
    });

    // Update state
    this.currentView = viewName;

    // Update document title
    document.title = `${view.title} - ALP`;

    // Update navigation store
    if (updateStore) {
      navigationStore.navigateTo(viewName);
    }

    // Emit event
    eventBus.emit('router:navigated', { view: viewName, prevView: this.currentView });

    return true;
  }

  /**
   * Get current view name
   */
  getCurrentView(): ViewType | null {
    return this.currentView;
  }

  /**
   * Get previous view name
   */
  getPreviousView(): ViewType | null {
    const history = navigationStore.getState().viewHistory;
    if (history.length > 1) {
      const prevView = history[history.length - 2];
      return prevView || null;
    }
    return null;
  }

  /**
   * Go back to previous view
   */
  back(): void {
    navigationStore.goBack();
  }

  /**
   * Check if a view is registered
   */
  hasView(viewName: ViewType): boolean {
    return this.views.has(viewName);
  }

  /**
   * Get all registered views
   */
  getViews(): ViewType[] {
    return Array.from(this.views.keys());
  }

  /**
   * Mount a view component to the container
   */
  private showView(view: ViewComponent): void {
    if (!this.container) return;

    // Ensure element is in container
    if (!this.container.contains(view.element)) {
      this.container.appendChild(view.element);
    }

    // Reset styles for animation
    view.element.style.display = '';
    view.element.style.opacity = '0';
    view.element.style.transform = 'translateX(20px)';
    view.element.style.transition = `opacity ${this.transitionDuration}ms ease-out, transform ${this.transitionDuration}ms ease-out`;

    // Call mount if first time
    if (view.onMount && !view.element.dataset.mounted) {
      view.onMount();
      view.element.dataset.mounted = 'true';
    }
  }

  /**
   * Hide a view component
   */
  private hideView(view: ViewComponent): void {
    view.element.style.display = 'none';
    view.element.style.opacity = '0';
    view.element.style.transform = '';
  }

  /**
   * Animate view transition in
   */
  private transitionIn(view: ViewComponent, callback?: () => void): void {
    // Force reflow
    void view.element.offsetHeight;

    // Apply visible styles
    view.element.style.opacity = '1';
    view.element.style.transform = 'translateX(0)';

    if (callback) {
      setTimeout(callback, this.transitionDuration);
    }
  }

  /**
   * Animate view transition out
   */
  private transitionOut(view: ViewComponent, callback?: () => void): void {
    view.element.style.opacity = '0';
    view.element.style.transform = 'translateX(-20px)';

    if (callback) {
      setTimeout(callback, this.transitionDuration);
    }
  }

  /**
   * Initialize router with default view
   */
  init(defaultView: ViewType = 'chat'): void {
    const savedView = navigationStore.currentView;
    const initialView = this.views.has(savedView) ? savedView : defaultView;
    this.navigate(initialView, false);
  }

  /**
   * Destroy router and cleanup
   */
  destroy(): void {
    // Call unmount on all views
    this.views.forEach(view => {
      if (view.onUnmount && view.element.dataset.mounted) {
        view.onUnmount();
      }
    });

    this.views.clear();
    this.currentView = null;
  }
}

// Create singleton
const router = new Router();

export { router };
export default router;

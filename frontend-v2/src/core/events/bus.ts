/**
 * ALP Core - Event Bus
 * Pub/sub system for decoupled component communication
 */

import type { AppEvent } from '../types';

type EventCallback<T = unknown> = (data: T) => void;

interface EventSubscription {
  unsubscribe: () => void;
}

class EventBus {
  private listeners: Map<string, Set<EventCallback>> = new Map();

  /**
   * Subscribe to an event
   */
  on<T>(event: string, callback: EventCallback<T>): EventSubscription {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set());
    }

    const callbacks = this.listeners.get(event)!;
    const wrappedCallback = callback as EventCallback;
    callbacks.add(wrappedCallback);

    return {
      unsubscribe: () => {
        callbacks.delete(wrappedCallback);
        if (callbacks.size === 0) {
          this.listeners.delete(event);
        }
      }
    };
  }

  /**
   * Subscribe to an event once
   */
  once<T>(event: string, callback: EventCallback<T>): void {
    const subscription = this.on<T>(event, (data) => {
      subscription.unsubscribe();
      callback(data);
    });
  }

  /**
   * Emit an event
   */
  emit<T>(event: string, data?: T): void {
    const callbacks = this.listeners.get(event);
    if (!callbacks) return;

    callbacks.forEach(callback => {
      try {
        callback(data);
      } catch (error) {
        console.error(`Event handler error for ${event}:`, error);
      }
    });
  }

  /**
   * Remove all listeners for an event
   */
  off(event: string): void {
    this.listeners.delete(event);
  }

  /**
   * Remove all listeners
   */
  clear(): void {
    this.listeners.clear();
  }

  /**
   * Get count of listeners for an event
   */
  listenerCount(event: string): number {
    return this.listeners.get(event)?.size || 0;
  }
}

// Create singleton instance
const eventBus = new EventBus();

// Typed event helpers for AppEvent
export function onAppEvent<T extends AppEvent['type']>(
  type: T,
  callback: (event: Extract<AppEvent, { type: T }>) => void
): EventSubscription {
  return eventBus.on(type, callback);
}

export function emitAppEvent(event: AppEvent): void {
  eventBus.emit(event.type, event);
}

export { eventBus };
export default eventBus;

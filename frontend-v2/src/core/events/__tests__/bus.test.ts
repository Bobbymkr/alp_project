import { describe, it, expect, vi, beforeEach } from 'vitest';
import { eventBus } from '@core/events/bus';

describe('eventBus', () => {
  beforeEach(() => {
    // Clear all listeners before each test
    eventBus.clear();
  });

  describe('on', () => {
    it('should register event listener', () => {
      const callback = vi.fn();
      const listener = eventBus.on('test', callback);
      
      expect(listener).toHaveProperty('unsubscribe');
      expect(typeof listener.unsubscribe).toBe('function');
    });

    it('should call callback when event is emitted', () => {
      const callback = vi.fn();
      eventBus.on('test', callback);
      
      eventBus.emit('test', { data: 'test' });
      
      expect(callback).toHaveBeenCalledTimes(1);
      expect(callback).toHaveBeenCalledWith({ data: 'test' });
    });

    it('should handle multiple listeners for same event', () => {
      const callback1 = vi.fn();
      const callback2 = vi.fn();
      
      eventBus.on('test', callback1);
      eventBus.on('test', callback2);
      
      eventBus.emit('test', {});
      
      expect(callback1).toHaveBeenCalledTimes(1);
      expect(callback2).toHaveBeenCalledTimes(1);
    });
  });

  describe('unsubscribe', () => {
    it('should remove event listener', () => {
      const callback = vi.fn();
      const listener = eventBus.on('test', callback);
      
      listener.unsubscribe();
      eventBus.emit('test', {});
      
      expect(callback).not.toHaveBeenCalled();
    });
  });

  describe('once', () => {
    it('should only call listener once', () => {
      const callback = vi.fn();
      eventBus.once('test', callback);
      
      eventBus.emit('test', {});
      eventBus.emit('test', {});
      
      expect(callback).toHaveBeenCalledTimes(1);
    });
  });

  describe('off', () => {
    it('should remove all listeners for event', () => {
      const callback1 = vi.fn();
      const callback2 = vi.fn();
      
      eventBus.on('test', callback1);
      eventBus.on('test', callback2);
      eventBus.off('test');
      
      eventBus.emit('test', {});
      
      expect(callback1).not.toHaveBeenCalled();
      expect(callback2).not.toHaveBeenCalled();
    });
  });

  describe('emit', () => {
    it('should emit event with payload', () => {
      const callback = vi.fn();
      const payload = { test: 'data', number: 123 };
      
      eventBus.on('test', callback);
      eventBus.emit('test', payload);
      
      expect(callback).toHaveBeenCalledWith(payload);
    });

    it('should not throw when emitting to non-existent listeners', () => {
      expect(() => eventBus.emit('nonexistent', {})).not.toThrow();
    });
  });

  describe('clear', () => {
    it('should remove all listeners', () => {
      const callback1 = vi.fn();
      const callback2 = vi.fn();
      
      eventBus.on('event1', callback1);
      eventBus.on('event2', callback2);
      eventBus.clear();
      
      eventBus.emit('event1', {});
      eventBus.emit('event2', {});
      
      expect(callback1).not.toHaveBeenCalled();
      expect(callback2).not.toHaveBeenCalled();
    });
  });

  describe('listenerCount', () => {
    it('should return correct listener count', () => {
      expect(eventBus.listenerCount('test')).toBe(0);
      
      const callback1 = vi.fn();
      const callback2 = vi.fn();
      
      eventBus.on('test', callback1);
      expect(eventBus.listenerCount('test')).toBe(1);
      
      eventBus.on('test', callback2);
      expect(eventBus.listenerCount('test')).toBe(2);
      
      const listener = eventBus.on('test', vi.fn());
      listener.unsubscribe();
      expect(eventBus.listenerCount('test')).toBe(2);
    });
  });
});

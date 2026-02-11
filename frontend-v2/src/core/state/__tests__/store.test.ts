import { describe, it, expect, vi, beforeEach } from 'vitest';
import { store } from '@core/state/store';
import type { ChatMessage, AppState } from '@core/types';

describe('store', () => {
  beforeEach(() => {
    // Reset store to initial state
    store.reset();
  });

  describe('getState', () => {
    it('should return current state', () => {
      const state = store.getState();
      
      expect(state).toHaveProperty('apiUrl');
      expect(state).toHaveProperty('apiKey');
      expect(state).toHaveProperty('systemStatus');
      expect(state).toHaveProperty('documents');
      expect(state).toHaveProperty('chatHistory');
      expect(state).toHaveProperty('ui');
    });

    it('should return immutable state', () => {
      const state = store.getState();
      
      expect(() => {
        (state as AppState).apiUrl = 'modified';
      }).toThrow();
    });
  });

  describe('get', () => {
    it('should return specific state value', () => {
      const apiUrl = store.get('apiUrl');
      expect(typeof apiUrl).toBe('string');
      
      const documents = store.get('documents');
      expect(Array.isArray(documents)).toBe(true);
    });
  });

  describe('set', () => {
    it('should update state value', () => {
      const newUrl = 'http://new-api.com';
      store.set('apiUrl', newUrl);
      
      expect(store.get('apiUrl')).toBe(newUrl);
    });

    it('should notify subscribers of changes', () => {
      const callback = vi.fn();
      const unsubscribe = store.subscribe(callback);
      
      store.set('apiUrl', 'http://test.com');
      
      expect(callback).toHaveBeenCalledTimes(1);
      
      unsubscribe();
    });
  });

  describe('subscribe', () => {
    it('should receive state updates', () => {
      const callback = vi.fn();
      store.subscribe(callback);
      
      store.set('apiUrl', 'http://test.com');
      
      expect(callback).toHaveBeenCalledWith(
        expect.objectContaining({ apiUrl: 'http://test.com' }),
        expect.any(Object)
      );
    });

    it('should allow unsubscribing', () => {
      const callback = vi.fn();
      const unsubscribe = store.subscribe(callback);
      
      unsubscribe();
      store.set('apiUrl', 'http://test.com');
      
      expect(callback).not.toHaveBeenCalled();
    });
  });

  describe('onEvent', () => {
    it('should listen for specific events', () => {
      const callback = vi.fn();
      store.onEvent('THEME_CHANGED', callback);
      
      store.dispatch({ type: 'THEME_CHANGED', payload: 'night' });
      
      expect(callback).toHaveBeenCalledWith({
        type: 'THEME_CHANGED',
        payload: 'night'
      });
    });

    it('should return unsubscribe function', () => {
      const callback = vi.fn();
      const unsubscribe = store.onEvent('THEME_CHANGED', callback);
      
      unsubscribe();
      store.dispatch({ type: 'THEME_CHANGED', payload: 'night' });

      expect(callback).not.toHaveBeenCalled();
    });
  });

  describe('dispatch', () => {
    it('should dispatch events', () => {
      const callback = vi.fn();
      store.onEvent('THEME_CHANGED', callback);

      store.dispatch({ type: 'THEME_CHANGED', payload: 'night' });
      
      expect(callback).toHaveBeenCalled();
    });

    it('should update state for built-in events', () => {
      store.dispatch({ type: 'THEME_CHANGED', payload: 'night' });
      
      expect(store.getState().ui.theme).toBe('night');
    });
  });

  describe('batch', () => {
    it('should batch multiple updates', () => {
      const callback = vi.fn();
      store.subscribe(callback);
      
      store.batch(() => {
        store.set('apiUrl', 'http://test1.com');
        store.set('apiUrl', 'http://test2.com');
        store.set('apiUrl', 'http://test3.com');
      });
      
      // Should only notify once after batch completes
      expect(callback).toHaveBeenCalledTimes(1);
    });
  });

  describe('setNested', () => {
    it('should update nested state', () => {
      store.setNested('ui', 'theme', 'night');
      
      expect(store.getState().ui.theme).toBe('night');
    });
  });

  describe('chat history', () => {
    it('should add messages', () => {
      const message: ChatMessage = {
        id: '1',
        type: 'user',
        content: 'Test message',
        timestamp: new Date().toISOString()
      };
      
      store.dispatch({ type: 'MESSAGE_SENT', payload: message });
      
      expect(store.getState().chatHistory).toHaveLength(1);
      expect(store.getState().chatHistory[0]?.content).toBe('Test message');
    });

    it('should clear chat history', () => {
      const message: ChatMessage = {
        id: '1',
        type: 'user',
        content: 'Test',
        timestamp: new Date().toISOString()
      };
      
      store.dispatch({ type: 'MESSAGE_SENT', payload: message });
      store.clearChatHistory();
      
      expect(store.getState().chatHistory).toHaveLength(0);
    });
  });

  describe('loading state', () => {
    it('should set loading state', () => {
      store.setLoading(true);
      expect(store.getState().ui.isLoading).toBe(true);
      
      store.setLoading(false);
      expect(store.getState().ui.isLoading).toBe(false);
    });
  });

  describe('error handling', () => {
    it('should set error', () => {
      store.setError('Test error');
      expect(store.getState().ui.error).toBe('Test error');
      expect(store.getState().ui.isLoading).toBe(false);
    });

    it('should clear error', () => {
      store.setError('Test error');
      store.setError(null);
      expect(store.getState().ui.error).toBeNull();
    });
  });

  describe('persona', () => {
    it('should change persona', () => {
      store.setPersona('academic');
      expect(store.getState().ui.persona).toBe('academic');
    });
  });

  describe('reset', () => {
    it('should reset to initial state', () => {
      store.set('apiUrl', 'http://modified.com');
      store.reset();
      
      expect(store.getState().apiUrl).toBe('http://localhost:8000');
    });
  });
});

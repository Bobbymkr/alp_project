/**
 * ALP Core - State Management
 * Lightweight, reactive state store with TypeScript
 */

import type { AppState, AppEvent, UserPersona, ChatMessage } from '../types';

// State change listener type
type StateListener = (state: AppState, prevState: AppState) => void;
type EventListener = (event: AppEvent) => void;

class StateManager {
  private state: AppState;
  private stateListeners: Set<StateListener> = new Set();
  private eventListeners: Map<string, Set<EventListener>> = new Map();
  private batching = false;
  private pendingUpdates: Array<Partial<AppState>> = [];

  constructor() {
    // Initialize with default state
    this.state = this.getInitialState();
    
    // Load persisted state from localStorage
    this.loadPersistedState();
  }

  private getInitialState(): AppState {
    const hour = new Date().getHours();
    let theme: AppState['ui']['theme'] = 'morning';
    
    if (hour >= 12 && hour < 17) theme = 'afternoon';
    else if (hour >= 17 && hour < 21) theme = 'evening';
    else if (hour >= 21 || hour < 5) theme = 'night';

    return {
      apiUrl: 'http://localhost:8000',
      apiKey: null,
      systemStatus: null,
      documents: [],
      chatHistory: [],
      currentConversation: null,
      ui: {
        theme,
        persona: 'auto',
        sidebarOpen: false,
        chatHistoryOpen: false,
        currentView: 'chat',
        isLoading: false,
        error: null
      }
    };
  }

  // Get current state (readonly)
  getState(): Readonly<AppState> {
    return Object.freeze({ ...this.state });
  }

  // Get specific state slice
  get<K extends keyof AppState>(key: K): AppState[K] {
    return this.state[key];
  }

  // Update state (immutable)
  set<K extends keyof AppState>(key: K, value: AppState[K]): void {
    const prevState = { ...this.state };
    this.state = { ...this.state, [key]: value };
    
    // Persist to localStorage if needed
    this.persistState(key);
    
    // Notify listeners
    if (!this.batching) {
      this.notifyListeners(prevState);
    } else {
      this.pendingUpdates.push({ [key]: value });
    }
  }

  // Batch multiple updates
  batch<T>(fn: () => T): T {
    this.batching = true;
    const prevState = { ...this.state };
    
    try {
      const result = fn();
      return result;
    } finally {
      this.batching = false;
      this.pendingUpdates = [];
      this.notifyListeners(prevState);
    }
  }

  // Deep merge for nested updates
  setNested<K extends keyof AppState, SK extends keyof AppState[K]>(
    key: K,
    subKey: SK,
    value: AppState[K][SK]
  ): void {
    const prevState = { ...this.state };
    const currentValue = this.state[key] as unknown as Record<string, unknown>;
    this.state = {
      ...this.state,
      [key]: {
        ...currentValue,
        [subKey]: value
      }
    } as AppState;
    
    this.persistState(key);
    
    if (!this.batching) {
      this.notifyListeners(prevState);
    }
  }

  // Subscribe to state changes
  subscribe(listener: StateListener): () => void {
    this.stateListeners.add(listener);
    
    // Return unsubscribe function
    return () => {
      this.stateListeners.delete(listener);
    };
  }

  // Subscribe to specific event type
  onEvent<T extends AppEvent['type']>(
    eventType: T,
    listener: (event: Extract<AppEvent, { type: T }>) => void
  ): () => void {
    if (!this.eventListeners.has(eventType)) {
      this.eventListeners.set(eventType, new Set());
    }
    
    const listeners = this.eventListeners.get(eventType)!;
    const wrappedListener = listener as EventListener;
    listeners.add(wrappedListener);
    
    return () => {
      listeners.delete(wrappedListener);
    };
  }

  // Dispatch event
  dispatch(event: AppEvent): void {
    // Notify specific event listeners
    const listeners = this.eventListeners.get(event.type);
    if (listeners) {
      listeners.forEach(listener => listener(event));
    }

    // Handle state updates for built-in events
    this.handleEvent(event);
  }

  private handleEvent(event: AppEvent): void {
    switch (event.type) {
      case 'API_STATUS_CHANGED':
        this.set('systemStatus', event.payload);
        break;
      
      case 'MESSAGE_RECEIVED':
        this.addChatMessage(event.payload);
        break;
      
      case 'MESSAGE_SENT':
        this.addChatMessage(event.payload);
        break;
      
      case 'THEME_CHANGED':
        this.setNested('ui', 'theme', event.payload);
        break;
      
      case 'PERSONA_CHANGED':
        this.setNested('ui', 'persona', event.payload);
        break;
      
      case 'ERROR_OCCURRED':
        this.setNested('ui', 'error', event.payload);
        this.setNested('ui', 'isLoading', false);
        break;
      
      case 'LOADING_STARTED':
        this.setNested('ui', 'isLoading', true);
        this.setNested('ui', 'error', null);
        break;
      
      case 'LOADING_COMPLETE':
        this.setNested('ui', 'isLoading', false);
        break;
      
      case 'DOCUMENTS_UPDATED':
        this.set('documents', event.payload);
        break;
      
      case 'CHAT_HISTORY_CLEARED':
        this.set('chatHistory', []);
        this.persistChatHistory();
        break;
    }
  }

  // Add chat message to history
  private addChatMessage(message: ChatMessage): void {
    const updated = [...this.state.chatHistory, message];
    this.set('chatHistory', updated);
    this.persistChatHistory();
  }

  // Clear chat history
  clearChatHistory(): void {
    this.dispatch({ type: 'CHAT_HISTORY_CLEARED' });
  }

  // Toggle sidebar
  toggleSidebar(): void {
    this.setNested('ui', 'sidebarOpen', !this.state.ui.sidebarOpen);
  }

  // Toggle chat history
  toggleChatHistory(): void {
    this.setNested('ui', 'chatHistoryOpen', !this.state.ui.chatHistoryOpen);
  }

  // Set loading state
  setLoading(loading: boolean): void {
    if (loading) {
      this.dispatch({ type: 'LOADING_STARTED' });
    } else {
      this.dispatch({ type: 'LOADING_COMPLETE' });
    }
  }

  // Set error
  setError(error: string | null): void {
    if (error) {
      this.dispatch({ type: 'ERROR_OCCURRED', payload: error });
    } else {
      this.setNested('ui', 'error', null);
    }
  }

  // Change persona
  setPersona(persona: UserPersona): void {
    this.dispatch({ type: 'PERSONA_CHANGED', payload: persona });
  }

  // Update API configuration
  setAPIConfig(url: string, key?: string): void {
    this.batch(() => {
      this.set('apiUrl', url);
      if (key !== undefined) {
        this.set('apiKey', key || null);
      }
    });
    this.persistAPIConfig();
  }

  // Persistence
  private persistState(key: keyof AppState): void {
    if (typeof localStorage === 'undefined') return;
    
    try {
      const value = this.state[key];
      localStorage.setItem(`alp_state_${key}`, JSON.stringify(value));
    } catch (error) {
      console.warn(`Failed to persist state for ${key}:`, error);
    }
  }

  private persistChatHistory(): void {
    if (typeof localStorage === 'undefined') return;
    
    try {
      localStorage.setItem('alp_chat_history', JSON.stringify(this.state.chatHistory));
    } catch (error) {
      console.warn('Failed to persist chat history:', error);
    }
  }

  private persistAPIConfig(): void {
    if (typeof localStorage === 'undefined') return;
    
    try {
      localStorage.setItem('alp_api_config', JSON.stringify({
        url: this.state.apiUrl,
        key: this.state.apiKey
      }));
    } catch (error) {
      console.warn('Failed to persist API config:', error);
    }
  }

  private loadPersistedState(): void {
    if (typeof localStorage === 'undefined') return;
    
    try {
      // Load chat history
      const history = localStorage.getItem('alp_chat_history');
      if (history) {
        this.state.chatHistory = JSON.parse(history);
      }

      // Load API config
      const apiConfig = localStorage.getItem('alp_api_config');
      if (apiConfig) {
        const parsed = JSON.parse(apiConfig);
        this.state.apiUrl = parsed.url || this.state.apiUrl;
        this.state.apiKey = parsed.key || null;
      }

      // Load persona preference
      const persona = localStorage.getItem('alp_persona');
      if (persona) {
        this.state.ui.persona = persona as UserPersona;
      }
    } catch (error) {
      console.warn('Failed to load persisted state:', error);
    }
  }

  // Notify all state listeners
  private notifyListeners(prevState: AppState): void {
    this.stateListeners.forEach(listener => {
      try {
        listener(this.state, prevState);
      } catch (error) {
        console.error('State listener error:', error);
      }
    });
  }

  // Reset to initial state
  reset(): void {
    const prevState = { ...this.state };
    this.state = this.getInitialState();
    this.notifyListeners(prevState);
  }
}

// Create singleton instance
const store = new StateManager();

// Export singleton
export { store };
export default store;

/**
 * ALP Navigation Store - Updated with Enhanced WebSocket
 * Extended state management for navigation, views, and menu
 * Now uses WebSocketManager for real-time communication
 */

import { store as baseStore } from './store';
import { eventBus } from '../events/bus';
import {
  getWebSocketManager,
  type WebSocketMessage,
  type ConnectionState
} from '../websocket-manager';

export type ViewType = 'chat' | 'dashboard' | 'settings' | 'maintenance';

export interface MenuItem {
  id: string;
  label: string;
  icon: string;
  view: ViewType | 'export-modal';
  badge?: number | null;
  badgeColor?: 'red' | 'yellow' | 'green' | 'blue';
  shortcut?: string;
  description?: string;
}

export interface NavigationState {
  currentView: ViewType;
  isMenuOpen: boolean;
  isModalOpen: boolean;
  modalType: 'settings' | 'export' | null;
  menuItems: MenuItem[];
  viewHistory: ViewType[];
  tutorialCompleted: boolean;
  badges: {
    documentCount: number;
    failedCount: number;
  };
  connectionState: ConnectionState;
  isOnline: boolean;
}

export interface SystemStatus {
  online: boolean;
  documentCount: number;
  pilotConfidence?: string;
  processing: boolean;
  failedDocuments: number;
  lastUpdate: string;
}

interface SettingsChange {
  key: string;
  value: unknown;
  timestamp: number;
  category?: string | undefined;
}

class NavigationStore {
  private state: NavigationState;
  private localCache: Map<string, unknown> = new Map();
  private syncQueue: SettingsChange[] = [];
  private syncTimeout: ReturnType<typeof setTimeout> | null = null;
  private wsManager: ReturnType<typeof getWebSocketManager>;
  private badgeUpdateInterval: ReturnType<typeof setInterval> | null = null;
  private unsubscribeFns: Array<() => void> = [];

  constructor() {
    this.state = this.getInitialState();
    this.loadPersistedNavigation();

    // Get apiKey from store (may be null if not yet initialized, will be set later)
    const apiKey = baseStore.get('apiKey');
    const wsConfig = apiKey ? { apiKey } : {};
    this.wsManager = getWebSocketManager(wsConfig);

    this.setupWebSocketListeners();
    this.connectWebSocket();
    this.startBadgePolling();
  }

  private getInitialState(): NavigationState {
    return {
      currentView: 'chat',
      isMenuOpen: false,
      isModalOpen: false,
      modalType: null,
      menuItems: [
        {
          id: 'chat',
          label: 'Chat',
          icon: '🤖',
          view: 'chat',
          shortcut: 'Ctrl+1',
          description: 'Start chatting with your documents'
        },
        {
          id: 'dashboard',
          label: 'Dashboard',
          icon: '📊',
          view: 'dashboard',
          badge: null,
          badgeColor: 'blue',
          shortcut: 'Ctrl+2',
          description: 'View document statistics'
        },
        {
          id: 'settings',
          label: 'Settings',
          icon: '⚙️',
          view: 'settings',
          shortcut: 'Ctrl+Shift+S',
          description: 'Configure ALP'
        },
        {
          id: 'maintenance',
          label: 'Maintenance',
          icon: '🔧',
          view: 'maintenance',
          badge: null,
          badgeColor: 'red',
          shortcut: 'Ctrl+3',
          description: 'System maintenance tools'
        },
        {
          id: 'export',
          label: 'Export Chat',
          icon: '📜',
          view: 'export-modal',
          shortcut: 'Ctrl+E',
          description: 'Export conversation to Markdown'
        }
      ],
      viewHistory: ['chat'],
      tutorialCompleted: false,
      badges: {
        documentCount: 0,
        failedCount: 0
      },
      connectionState: 'closed',
      isOnline: false
    };
  }

  // Setup WebSocket event listeners
  private setupWebSocketListeners(): void {
    // Listen for status updates
    const unsubStatus = this.wsManager.subscribe('websocket:status', (data: SystemStatus) => {
      this.updateSystemStatus(data);
    });
    this.unsubscribeFns.push(unsubStatus);

    // Listen for settings sync
    const unsubSettings = this.wsManager.subscribe('websocket:settings_sync', (data: { key: string; value: unknown }) => {
      this.handleRemoteSettingsChange(data);
    });
    this.unsubscribeFns.push(unsubSettings);

    // Listen for connection state changes
    const unsubConnected = this.wsManager.subscribe('websocket:connected', () => {
      this.state.connectionState = 'open';
      this.state.isOnline = true;
      this.notifyListeners('connectionStateChanged', { state: 'open', isOnline: true });
    });
    this.unsubscribeFns.push(unsubConnected);

    const unsubDisconnected = this.wsManager.subscribe('websocket:disconnected', () => {
      this.state.connectionState = this.wsManager.state;
      this.state.isOnline = false;
      this.notifyListeners('connectionStateChanged', { state: this.wsManager.state, isOnline: false });
    });
    this.unsubscribeFns.push(unsubDisconnected);

    // Listen for notifications
    const unsubNotification = this.wsManager.subscribe('websocket:notification', (data: unknown) => {
      eventBus.emit('notification', data);
    });
    this.unsubscribeFns.push(unsubNotification);

    // Listen for queue updates
    const unsubQueue = this.wsManager.subscribe('websocket:queued', (data: { id: string }) => {
      this.notifyListeners('settingsQueued', data);
    });
    this.unsubscribeFns.push(unsubQueue);

    const unsubFlush = this.wsManager.subscribe('websocket:flush_complete', (data: { sent: number; failed: number }) => {
      this.notifyListeners('settingsSyncComplete', data);
    });
    this.unsubscribeFns.push(unsubFlush);
  }

  private connectWebSocket(): void {
    // WebSocketManager handles connection automatically
    // Just sync the initial state
    this.state.connectionState = this.wsManager.state;
    this.state.isOnline = this.wsManager.isConnected;
  }

  // Getters
  getState(): Readonly<NavigationState> {
    return Object.freeze({ ...this.state });
  }

  get currentView(): ViewType {
    return this.state.currentView;
  }

  get isMenuOpen(): boolean {
    return this.state.isMenuOpen;
  }

  get isModalOpen(): boolean {
    return this.state.isModalOpen;
  }

  get modalType(): 'settings' | 'export' | null {
    return this.state.modalType;
  }

  get menuItems(): MenuItem[] {
    return this.state.menuItems.map(item => ({
      ...item,
      badge: item.id === 'dashboard' ? (this.state.badges.documentCount > 0 ? this.state.badges.documentCount : null) :
        item.id === 'maintenance' ? (this.state.badges.failedCount > 0 ? this.state.badges.failedCount : null) :
          (item.badge ?? null)
    }));
  }

  get tutorialCompleted(): boolean {
    return this.state.tutorialCompleted;
  }

  get isOnline(): boolean {
    return this.state.isOnline;
  }

  get connectionState(): ConnectionState {
    return this.state.connectionState;
  }

  // Navigation Actions
  navigateTo(view: ViewType): void {
    if (this.state.currentView === view) {
      if (this.state.isMenuOpen) {
        this.closeMenu();
      }
      return;
    }

    const prevState = { ...this.state };
    this.state.currentView = view;
    this.state.viewHistory = [...this.state.viewHistory, view].slice(-10);
    
    if (this.state.isMenuOpen) {
      this.closeMenu();
    }

    this.notifyListeners('viewChanged', { view, prevView: prevState.currentView });
    this.persistNavigation();
  }

  goBack(): void {
    if (this.state.viewHistory.length > 1) {
      const previousView = this.state.viewHistory[this.state.viewHistory.length - 2];
      if (previousView) {
        this.navigateTo(previousView);
      }
    }
  }

  // Menu Actions
  toggleMenu(): void {
    this.state.isMenuOpen = !this.state.isMenuOpen;
    this.notifyListeners('menuToggled', { isOpen: this.state.isMenuOpen });
  }

  openMenu(): void {
    if (!this.state.isMenuOpen) {
      this.state.isMenuOpen = true;
      this.notifyListeners('menuToggled', { isOpen: true });
    }
  }

  closeMenu(): void {
    if (this.state.isMenuOpen) {
      this.state.isMenuOpen = false;
      this.notifyListeners('menuToggled', { isOpen: false });
    }
  }

  // Modal Actions
  openModal(type: 'settings' | 'export'): void {
    this.state.isModalOpen = true;
    this.state.modalType = type;
    
    if (this.state.isMenuOpen) {
      this.closeMenu();
    }
    
    this.notifyListeners('modalOpened', { type });
  }

  closeModal(): void {
    if (this.state.isModalOpen) {
      this.state.isModalOpen = false;
      this.state.modalType = null;
      this.notifyListeners('modalClosed', {});
    }
  }

  // Tutorial Actions
  completeTutorial(): void {
    this.state.tutorialCompleted = true;
    this.persistNavigation();
    this.notifyListeners('tutorialCompleted', {});
  }

  resetTutorial(): void {
    this.state.tutorialCompleted = false;
    this.persistNavigation();
  }

  // Settings Management (Hybrid Storage)
  async getSetting<T>(key: string, defaultValue?: T): Promise<T | undefined> {
    // 1. Check memory cache
    if (this.localCache.has(key)) {
      return this.localCache.get(key) as T;
    }

    // 2. Check localStorage
    const local = localStorage.getItem(`alp.settings.${key}`);
    if (local) {
      const parsed = JSON.parse(local);
      this.localCache.set(key, parsed);
      return parsed;
    }

    // 3. Fetch from backend
    try {
      const apiKey = baseStore.get('apiKey');
      const apiUrl = baseStore.get('apiUrl');

      const response = await fetch(`${apiUrl}/settings/${key}`, {
        headers: { 'X-API-Key': apiKey || '' }
      });

      if (response.ok) {
        const data = await response.json();
        this.localCache.set(key, data.value);
        localStorage.setItem(`alp.settings.${key}`, JSON.stringify(data.value));
        return data.value;
      }
    } catch (error) {
      console.warn(`Failed to fetch setting ${key}:`, error);
    }

    return defaultValue;
  }

  async setSetting(key: string, value: unknown, category?: string): Promise<void> {
    // 1. Update local immediately
    this.localCache.set(key, value);
    localStorage.setItem(`alp.settings.${key}`, JSON.stringify(value));

    // 2. Notify listeners
    eventBus.emit('settings:localChange', { key, value });

    // 3. Send via WebSocket if connected, otherwise queue
    const message: Omit<WebSocketMessage, 'timestamp' | 'deviceId'> & { deviceId?: string } = {
      type: 'settings_update',
      payload: { key, value, category }
    };

    const sent = this.wsManager.send(message);

    if (!sent) {
      // Queue for later if not sent
      this.syncQueue.push({ key, value, timestamp: Date.now(), ...(category && { category }) });
      this.debouncedSync();
    }
  }

  private debouncedSync(): void {
    if (this.syncTimeout) {
      clearTimeout(this.syncTimeout);
    }
    this.syncTimeout = setTimeout(() => this.syncToServer(), 500);
  }

  private async syncToServer(): Promise<void> {
    if (this.syncQueue.length === 0) return;

    const changes = [...this.syncQueue];
    this.syncQueue = [];

    try {
      const apiKey = baseStore.get('apiKey');
      const apiUrl = baseStore.get('apiUrl');

      const response = await fetch(`${apiUrl}/settings`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': apiKey || ''
        },
        body: JSON.stringify({ changes })
      });

      if (response.ok) {
        eventBus.emit('settings:synced', { changes });
      } else {
        throw new Error('Failed to sync settings');
      }
    } catch (error) {
      console.warn('Settings sync failed, will retry:', error);
      // Re-queue for retry
      this.syncQueue.push(...changes);
      setTimeout(() => this.syncToServer(), 5000);
    }
  }

  private updateSystemStatus(data: Partial<SystemStatus>): void {
    if (data.documentCount !== undefined) {
      this.state.badges.documentCount = data.documentCount;
    }
    if (data.failedDocuments !== undefined) {
      this.state.badges.failedCount = data.failedDocuments;
    }
    if (data.online !== undefined) {
      this.state.isOnline = data.online;
    }

    eventBus.emit('systemStatusUpdated', data);
  }

  private handleRemoteSettingsChange(data: { key: string; value: unknown }): void {
    // Update local cache and storage
    this.localCache.set(data.key, data.value);
    localStorage.setItem(`alp.settings.${data.key}`, JSON.stringify(data.value));

    eventBus.emit('settings:remoteChange', data);
  }

  // Badge Updates (Hybrid: On action + Every 60s)
  private startBadgePolling(): void {
    this.badgeUpdateInterval = setInterval(() => {
      this.updateBadges();
    }, 60000);
  }

  async updateBadges(): Promise<void> {
    try {
      const apiKey = baseStore.get('apiKey');
      const apiUrl = baseStore.get('apiUrl');

      // Fetch document stats
      const [docResponse, failedResponse] = await Promise.all([
        fetch(`${apiUrl}/stats/documents`, {
          headers: { 'X-API-Key': apiKey || '' }
        }),
        fetch(`${apiUrl}/stats/failed`, {
          headers: { 'X-API-Key': apiKey || '' }
        })
      ]);

      if (docResponse.ok) {
        const docData = await docResponse.json();
        this.state.badges.documentCount = docData.count || 0;
      }

      if (failedResponse.ok) {
        const failedData = await failedResponse.json();
        this.state.badges.failedCount = failedData.count || 0;
      }

      this.notifyListeners('badgesUpdated', { ...this.state.badges });
    } catch (error) {
      console.warn('Failed to update badges:', error);
    }
  }

  // Persistence
  private persistNavigation(): void {
    try {
      localStorage.setItem('alp.navigation', JSON.stringify({
        currentView: this.state.currentView,
        tutorialCompleted: this.state.tutorialCompleted,
        viewHistory: this.state.viewHistory
      }));
    } catch (error) {
      console.warn('Failed to persist navigation:', error);
    }
  }

  private loadPersistedNavigation(): void {
    try {
      const saved = localStorage.getItem('alp.navigation');
      if (saved) {
        const parsed = JSON.parse(saved);
        this.state.currentView = parsed.currentView || 'chat';
        this.state.tutorialCompleted = parsed.tutorialCompleted || false;
        this.state.viewHistory = parsed.viewHistory || ['chat'];
      }
    } catch (error) {
      console.warn('Failed to load persisted navigation:', error);
    }
  }

  // Event System
  subscribe(event: string, callback: (data: any) => void): () => void {
    const subscription = eventBus.on(event, callback);
    return subscription.unsubscribe;
  }

  private notifyListeners(event: string, data: any): void {
    eventBus.emit(event, data);
    eventBus.emit('navigation:changed', this.getState());
  }

  // WebSocket Utilities
  getWebSocketStats() {
    return this.wsManager.getStats();
  }

  getWebSocketLogs() {
    return this.wsManager.getLogs();
  }

  reconnectWebSocket(): void {
    this.wsManager.connect();
  }

  // Cleanup
  destroy(): void {
    // Unsubscribe from WebSocket events
    this.unsubscribeFns.forEach(fn => fn());
    this.unsubscribeFns = [];

    if (this.badgeUpdateInterval) {
      clearInterval(this.badgeUpdateInterval);
    }
    if (this.syncTimeout) {
      clearTimeout(this.syncTimeout);
    }
  }
}

// Create singleton
const navigationStore = new NavigationStore();

export { navigationStore };
export default navigationStore;

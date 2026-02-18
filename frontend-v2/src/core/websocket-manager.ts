/**
 * ALP WebSocket Manager - Production-Ready Implementation
 * 
 * Features:
 * - Sequence number-based message ordering
 * - Exponential backoff with jitter
 * - Heartbeat mechanism (ping/pong)
 * - Offline message queue
 * - Connection state tracking
 * - Cross-tab coordination
 * - Structured logging
 * 
 * ⚠️ PRODUCTION TODO: API key authentication must be enforced before deployment.
 * Currently in development mode, WebSocket connects without valid API key.
 * See connect() method and URL construction for implementation details.
 */

import { eventBus } from './events/bus';
import { store } from './state/store';

// Message types
export interface WebSocketMessage {
  seq?: number;           // Sequence number for ordering
  timestamp: string;      // ISO timestamp
  type: string;           // Message type
  payload: unknown;       // Message data
  deviceId?: string;      // Source device ID
}

// Connection states
export type ConnectionState = 
  | 'closed' 
  | 'connecting' 
  | 'open' 
  | 'reconnecting' 
  | 'offline';

// Structured log entry
interface WebSocketLog {
  timestamp: string;
  event: 'connect' | 'disconnect' | 'message' | 'error' | 'heartbeat' | 'reconnect';
  details: Record<string, unknown>;
  latency?: number;
  connectionState: ConnectionState;
}

// Offline queue item
interface QueuedMessage {
  id: string;
  message: WebSocketMessage;
  priority: number;       // 1 (high) to 3 (low)
  enqueuedAt: number;
  retryCount: number;
}

// Configuration
interface WebSocketConfig {
  url: string;
  apiKey: string;
  reconnectAttempts: number;
  reconnectDelay: number;
  heartbeatInterval: number;
  heartbeatTimeout: number;
  maxQueueSize: number;
  maxQueueAge: number;    // milliseconds
  enableCrossTab: boolean;
}

class WebSocketManager {
  private ws: WebSocket | null = null;
  private config: WebSocketConfig;
  private connectionState: ConnectionState = 'closed';
  private devModeWarningShown = false;
  private serverUnavailableLogged = false;
  
  // Reconnection
  private reconnectAttempts = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  
  // Message ordering
  private expectedSeq = 0;
  private messageBuffer: Map<number, WebSocketMessage> = new Map();
  private lastReceivedSeq = -1;
  
  // Heartbeat
  private heartbeatInterval: ReturnType<typeof setInterval> | null = null;
  private heartbeatTimeout: ReturnType<typeof setTimeout> | null = null;
  private lastPongTime = Date.now();
  
  // Offline queue
  private offlineQueue: QueuedMessage[] = [];
  private isFlushingQueue = false;
  
  // Cross-tab coordination
  private broadcastChannel: BroadcastChannel | null = null;
  private isLeader = false;
  private leaderCheckInterval: ReturnType<typeof setInterval> | null = null;
  
  // Logging
  private logs: WebSocketLog[] = [];
  private maxLogs = 100;
  
  // Statistics
  private stats = {
    messagesSent: 0,
    messagesReceived: 0,
    reconnections: 0,
    errors: 0,
    latencySum: 0,
    latencyCount: 0
  };

  constructor(config?: Partial<WebSocketConfig>) {
    const apiUrl = store.get('apiUrl');
    const apiKey = store.get('apiKey');
    
    this.config = {
      url: config?.url || apiUrl.replace(/^http/, 'ws') + '/ws/status',
      apiKey: config?.apiKey || apiKey || '',
      reconnectAttempts: config?.reconnectAttempts || 5,
      reconnectDelay: config?.reconnectDelay || 1000,
      heartbeatInterval: config?.heartbeatInterval || 30000,
      heartbeatTimeout: config?.heartbeatTimeout || 60000,
      maxQueueSize: config?.maxQueueSize || 1000,
      maxQueueAge: config?.maxQueueAge || 30 * 24 * 60 * 60 * 1000, // 30 days
      enableCrossTab: config?.enableCrossTab ?? true
    };

    // Generate device ID
    this.deviceId = this.getOrCreateDeviceId();
    
    // Load offline queue from storage
    this.loadOfflineQueue();
    
    // Setup cross-tab coordination
    if (this.config.enableCrossTab) {
      this.setupCrossTabCoordination();
    }
    
    // Setup visibility change listener
    this.setupVisibilityListener();
  }

  private deviceId: string;

  // Getters
  get state(): ConnectionState {
    return this.connectionState;
  }

  get isConnected(): boolean {
    return this.connectionState === 'open' && this.ws?.readyState === WebSocket.OPEN;
  }

  get queueSize(): number {
    return this.offlineQueue.length;
  }

  get averageLatency(): number {
    return this.stats.latencyCount > 0 
      ? Math.round(this.stats.latencySum / this.stats.latencyCount) 
      : 0;
  }

  // Update configuration
  updateConfig(config: Partial<WebSocketConfig>): void {
    this.config = { ...this.config, ...config };
  }

  // Connection Management
  connect(): void {
    if (this.connectionState === 'open' || this.connectionState === 'connecting') {
      return;
    }

    if (this.config.enableCrossTab && !this.isLeader) {
      this.log('connect', { reason: 'Not leader tab, skipping connection' });
      return;
    }

    this.connectionState = 'connecting';
    this.log('connect', { attempt: this.reconnectAttempts + 1 });

    try {
      // ⚠️ PRODUCTION TODO: Remove development mode bypass before deployment
      // API key authentication must be required in production
      const isDevelopment = import.meta.env.DEV;
      const hasApiKey = this.config.apiKey && this.config.apiKey.length > 0;
      
      if (!hasApiKey && !isDevelopment) {
        console.warn('[WebSocket] No API key configured - connection aborted in production mode');
        this.connectionState = 'offline';
        return;
      }
      
      if (!hasApiKey && isDevelopment && !this.devModeWarningShown) {
        console.warn('[WebSocket] ⚠️ DEVELOPMENT MODE: Connecting without API key. This must be fixed before production!');
        this.devModeWarningShown = true;
      }
      
      // Build URL - include API key only if available
      const params = new URLSearchParams({ device_id: this.deviceId });
      if (hasApiKey) {
        params.set('api_key', this.config.apiKey);
      }
      const url = `${this.config.url}?${params.toString()}`;
      
      this.ws = new WebSocket(url);

      this.ws.onopen = this.handleOpen.bind(this);
      this.ws.onmessage = this.handleMessage.bind(this);
      this.ws.onclose = this.handleClose.bind(this);
      this.ws.onerror = this.handleError.bind(this);
    } catch (error) {
      this.handleError(error as Event);
    }
  }

  disconnect(): void {
    this.log('disconnect', { reason: 'Manual disconnect' });
    
    this.cleanup();
    
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    
    this.connectionState = 'closed';
    this.reconnectAttempts = 0;
  }

  private cleanup(): void {
    // Clear timers
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval);
      this.heartbeatInterval = null;
    }
    
    if (this.heartbeatTimeout) {
      clearTimeout(this.heartbeatTimeout);
      this.heartbeatTimeout = null;
    }
  }

  // Event Handlers
  private handleOpen(): void {
    const startTime = performance.now();
    this.connectionState = 'open';
    this.reconnectAttempts = 0;
    this.stats.reconnections++;
    
    this.log('connect', { 
      success: true, 
      latency: Math.round(performance.now() - startTime)
    });

    // Start heartbeat
    this.startHeartbeat();
    
    // Subscribe to channels
    this.send({
      type: 'subscribe',
      payload: {
        categories: ['status', 'settings', 'documents'],
        lastSeq: this.lastReceivedSeq
      }
    });
    
    // Flush offline queue
    this.flushQueue();
    
    // Broadcast to other tabs
    if (this.broadcastChannel) {
      this.broadcastChannel.postMessage({
        type: 'connection_state',
        state: 'open'
      });
    }
    
    eventBus.emit('websocket:connected', {});
  }

  private handleMessage(event: MessageEvent): void {
    const startTime = performance.now();
    
    try {
      const message: WebSocketMessage = JSON.parse(event.data);
      
      // Handle heartbeat responses
      if (message.type === 'pong') {
        this.lastPongTime = Date.now();
        this.stats.latencySum += performance.now() - startTime;
        this.stats.latencyCount++;
        return;
      }
      
      // Track sequence numbers
      if (message.seq !== undefined) {
        this.handleSequencedMessage(message);
      } else {
        // Legacy messages without sequence numbers
        this.processMessage(message);
      }
      
      this.stats.messagesReceived++;
      
    } catch (error) {
      this.log('error', { 
        error: 'Parse error', 
        data: event.data 
      });
    }
  }

  private handleClose(): void {
    this.cleanup();
    this.connectionState = 'closed';
    this.log('disconnect', { reason: 'Connection closed' });
    
    this.attemptReconnect();
    
    eventBus.emit('websocket:disconnected', {});
  }

  private handleError(error: Event): void {
    this.stats.errors++;
    
    // In development, log server unavailability only once
    const isDevelopment = import.meta.env.DEV;
    if (isDevelopment && !this.serverUnavailableLogged) {
      console.info('[WebSocket] Server not available at', this.config.url, '- real-time features disabled until server starts');
      this.serverUnavailableLogged = true;
    }
    
    this.log('error', { 
      error: error instanceof ErrorEvent ? error.message : 'Unknown error'
    });
  }

  // Message Ordering with Sequence Numbers
  private handleSequencedMessage(message: WebSocketMessage): void {
    const seq = message.seq!;
    
    // Duplicate or old message
    if (seq < this.expectedSeq) {
      this.log('message', { 
        action: 'ignored_duplicate', 
        seq,
        expected: this.expectedSeq 
      });
      return;
    }
    
    // Perfect sequence - process immediately
    if (seq === this.expectedSeq) {
      this.processMessage(message);
      this.expectedSeq++;
      this.lastReceivedSeq = seq;
      this.processBufferedMessages();
      return;
    }
    
    // Future message - buffer it
    this.messageBuffer.set(seq, message);
    this.log('message', { 
      action: 'buffered', 
      seq,
      expected: this.expectedSeq,
      bufferSize: this.messageBuffer.size
    });
    
    // Request retransmission of missing messages
    this.requestRetransmission(this.expectedSeq, seq - 1);
  }

  private processBufferedMessages(): void {
    while (this.messageBuffer.has(this.expectedSeq)) {
      const message = this.messageBuffer.get(this.expectedSeq)!;
      this.processMessage(message);
      this.messageBuffer.delete(this.expectedSeq);
      this.expectedSeq++;
      this.lastReceivedSeq = message.seq!;
    }
    
    // Clear old buffered messages (older than 5 minutes)
    const cutoff = Date.now() - 5 * 60 * 1000;
    for (const [seq, msg] of this.messageBuffer) {
      if (new Date(msg.timestamp).getTime() < cutoff) {
        this.messageBuffer.delete(seq);
        this.log('message', { action: 'expired_buffered', seq });
      }
    }
  }

  private requestRetransmission(fromSeq: number, toSeq: number): void {
    this.send({
      type: 'retransmit_request',
      payload: { fromSeq, toSeq }
    });
    
    this.log('message', { 
      action: 'retransmit_request', 
      fromSeq, 
      toSeq 
    });
  }

  private processMessage(message: WebSocketMessage): void {
    this.log('message', { 
      type: message.type, 
      seq: message.seq,
      deviceId: message.deviceId
    });
    
    // Broadcast to other tabs if leader
    if (this.isLeader && this.broadcastChannel) {
      this.broadcastChannel.postMessage({
        type: 'websocket_message',
        payload: message
      });
    }
    
    // Emit to local event bus
    eventBus.emit(`websocket:${message.type}`, message.payload);
    eventBus.emit('websocket:message', message);
  }

  // Reconnection with Exponential Backoff + Jitter
  private attemptReconnect(): void {
    const isDevelopment = import.meta.env.DEV;
    
    // In development, stop after 2 attempts to avoid console spam
    const maxAttempts = isDevelopment ? 2 : this.config.reconnectAttempts;
    
    if (this.reconnectAttempts >= maxAttempts) {
      this.log('reconnect', { 
        action: 'max_attempts_reached',
        attempts: this.reconnectAttempts 
      });
      this.connectionState = 'offline';
      return;
    }
    
    this.reconnectAttempts++;
    this.connectionState = 'reconnecting';
    
    // Exponential backoff with jitter (use longer delays in development)
    const baseDelay = this.config.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);
    const jitter = Math.random() * 1000; // 0-1s random jitter
    const maxDelay = isDevelopment ? 10000 : 30000; // Max 10s in dev, 30s in prod
    const delay = Math.min(baseDelay + jitter, maxDelay);
    
    this.log('reconnect', { 
      attempt: this.reconnectAttempts,
      delay: Math.round(delay),
      nextAttempt: new Date(Date.now() + delay).toISOString()
    });
    
    this.reconnectTimer = setTimeout(() => {
      this.connect();
    }, delay);
  }

  // Heartbeat Mechanism
  private startHeartbeat(): void {
    this.lastPongTime = Date.now();
    
    this.heartbeatInterval = setInterval(() => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        this.send({
          type: 'ping',
          payload: { timestamp: new Date().toISOString() }
        });
        
        // Check for pong timeout
        this.heartbeatTimeout = setTimeout(() => {
          const timeSincePong = Date.now() - this.lastPongTime;
          
          if (timeSincePong > this.config.heartbeatTimeout) {
            this.log('heartbeat', { 
              error: 'Pong timeout',
              timeSincePong 
            });
            
            // Force reconnection
            this.ws?.close();
          }
        }, this.config.heartbeatTimeout);
      }
    }, this.config.heartbeatInterval);
  }

  // Message Sending
  send(message: Omit<WebSocketMessage, 'timestamp' | 'deviceId'>): boolean {
    const fullMessage: WebSocketMessage = {
      ...message,
      timestamp: new Date().toISOString(),
      deviceId: this.deviceId
    };
    
    if (this.isConnected) {
      try {
        this.ws!.send(JSON.stringify(fullMessage));
        this.stats.messagesSent++;
        return true;
      } catch (error) {
        this.stats.errors++;
        this.queueMessage(fullMessage);
        return false;
      }
    } else {
      // Queue for later
      this.queueMessage(fullMessage);
      return false;
    }
  }

  // Offline Queue Management
  private queueMessage(message: WebSocketMessage, priority = 2): void {
    // Check storage limits
    if (this.offlineQueue.length >= this.config.maxQueueSize) {
      this.dropLowestPriorityMessage();
    }
    
    const queued: QueuedMessage = {
      id: this.generateMessageId(),
      message,
      priority,
      enqueuedAt: Date.now(),
      retryCount: 0
    };
    
    this.offlineQueue.push(queued);
    this.persistQueue();
    
    this.log('message', { 
      action: 'queued',
      id: queued.id,
      queueSize: this.offlineQueue.length
    });
    
    eventBus.emit('websocket:queued', { id: queued.id });
  }

  private async flushQueue(): Promise<void> {
    if (this.isFlushingQueue || !this.isConnected || this.offlineQueue.length === 0) {
      return;
    }
    
    this.isFlushingQueue = true;
    this.log('message', { 
      action: 'flush_start',
      queueSize: this.offlineQueue.length
    });
    
    // Sort by priority (lower number = higher priority)
    this.offlineQueue.sort((a, b) => a.priority - b.priority);
    
    // Process in batches of 50
    const batchSize = 50;
    const failed: QueuedMessage[] = [];
    
    while (this.offlineQueue.length > 0 && this.isConnected) {
      const batch = this.offlineQueue.splice(0, batchSize);
      
      for (const item of batch) {
        try {
          const success = this.send(item.message);
          if (!success) {
            item.retryCount++;
            if (item.retryCount < 3) {
              failed.push(item);
            }
          }
        } catch (error) {
          item.retryCount++;
          if (item.retryCount < 3) {
            failed.push(item);
          }
        }
      }
      
      // Small delay between batches to avoid overwhelming server
      if (this.offlineQueue.length > 0) {
        await new Promise(resolve => setTimeout(resolve, 100));
      }
    }
    
    // Put failed messages back in queue
    this.offlineQueue.unshift(...failed);
    this.persistQueue();
    
    this.isFlushingQueue = false;
    
    this.log('message', { 
      action: 'flush_complete',
      remaining: this.offlineQueue.length,
      failed: failed.length
    });
    
    eventBus.emit('websocket:flush_complete', { 
      sent: batchSize - failed.length,
      failed: failed.length
    });
  }

  private dropLowestPriorityMessage(): void {
    // Find oldest message with highest priority number (lowest priority)
    let dropIndex = -1;
    let oldestHighPriority = Infinity;
    
    for (let i = 0; i < this.offlineQueue.length; i++) {
      const item = this.offlineQueue[i];
      if (item && item.priority > 1 && item.enqueuedAt < oldestHighPriority) {
        oldestHighPriority = item.enqueuedAt;
        dropIndex = i;
      }
    }
    
    if (dropIndex >= 0) {
      const droppedMessages = this.offlineQueue.splice(dropIndex, 1);
      const dropped = droppedMessages[0];
      if (dropped) {
        this.log('message', { 
          action: 'dropped',
          id: dropped.id,
          priority: dropped.priority
        });
      }
    }
  }

  private persistQueue(): void {
    try {
      // Remove expired messages before persisting
      const now = Date.now();
      this.offlineQueue = this.offlineQueue.filter(
        item => now - item.enqueuedAt < this.config.maxQueueAge
      );
      
      localStorage.setItem('alp.ws.queue', JSON.stringify(this.offlineQueue));
    } catch (error) {
      console.warn('Failed to persist offline queue:', error);
    }
  }

  private loadOfflineQueue(): void {
    try {
      const saved = localStorage.getItem('alp.ws.queue');
      if (saved) {
        const parsed = JSON.parse(saved) as QueuedMessage[];
        const now = Date.now();
        
        // Filter out expired messages
        this.offlineQueue = parsed.filter(
          item => now - item.enqueuedAt < this.config.maxQueueAge
        );
        
        this.log('message', { 
          action: 'queue_loaded',
          loaded: this.offlineQueue.length,
          dropped: parsed.length - this.offlineQueue.length
        });
      }
    } catch (error) {
      console.warn('Failed to load offline queue:', error);
    }
  }

  // Cross-Tab Coordination
  private setupCrossTabCoordination(): void {
    try {
      this.broadcastChannel = new BroadcastChannel('alp_websocket');
      
      this.broadcastChannel.onmessage = (event) => {
        switch (event.data.type) {
          case 'websocket_message':
            // Received message from leader tab
            if (!this.isLeader) {
              this.processMessage(event.data.payload);
            }
            break;
            
          case 'leader_election':
            this.handleLeaderElection();
            break;
            
          case 'connection_state':
            if (!this.isLeader) {
              eventBus.emit('websocket:connection_state', event.data.state);
            }
            break;
        }
      };
      
      // Elect leader
      this.handleLeaderElection();
      
      // Periodic leader check
      this.leaderCheckInterval = setInterval(() => {
        this.handleLeaderElection();
      }, 5000);
      
    } catch (error) {
      console.warn('BroadcastChannel not supported, disabling cross-tab sync');
      this.config.enableCrossTab = false;
    }
  }

  private handleLeaderElection(): void {
    const wasLeader = this.isLeader;
    
    // Simple election: visible tab with oldest timestamp wins
    const isVisible = !document.hidden;
    const electionKey = 'alp.ws.leader';
    const myTimestamp = Date.now();
    
    if (isVisible) {
      const currentLeader = localStorage.getItem(electionKey);
      const leaderTimestamp = currentLeader ? parseInt(currentLeader) : 0;
      
      // If no leader or our timestamp is older, become leader
      if (!currentLeader || myTimestamp < leaderTimestamp || myTimestamp - leaderTimestamp > 10000) {
        localStorage.setItem(electionKey, myTimestamp.toString());
        this.isLeader = true;
        
        if (!wasLeader) {
          this.log('connect', { action: 'leader_elected' });
          
          // If we just became leader and were disconnected, connect now
          if (this.connectionState === 'closed' || this.connectionState === 'offline') {
            this.connect();
          }
        }
      } else {
        this.isLeader = false;
      }
    } else {
      this.isLeader = false;
    }
    
    if (wasLeader && !this.isLeader) {
      this.log('connect', { action: 'leader_stepped_down' });
      this.disconnect();
    }
  }

  private setupVisibilityListener(): void {
    document.addEventListener('visibilitychange', () => {
      if (this.config.enableCrossTab) {
        this.handleLeaderElection();
      } else {
        // Simple mode: connect when visible, disconnect when hidden
        if (document.hidden) {
          this.disconnect();
        } else {
          this.connect();
        }
      }
    });
  }

  // Logging
  private log(event: WebSocketLog['event'], details: Record<string, unknown>): void {
    const logEntry: WebSocketLog = {
      timestamp: new Date().toISOString(),
      event,
      details,
      connectionState: this.connectionState
    };
    
    this.logs.push(logEntry);
    
    // Keep only recent logs
    if (this.logs.length > this.maxLogs) {
      this.logs.shift();
    }
    
    // Emit for debugging
    eventBus.emit('websocket:log', logEntry);
    
    // Console log in development - disabled for cleaner console
    // if (import.meta.env.DEV) {
    //   console.log(`[WebSocket] ${event}:`, details);
    // }
  }

  getLogs(): WebSocketLog[] {
    return [...this.logs];
  }

  clearLogs(): void {
    this.logs = [];
  }

  // Subscribe to events
  subscribe(event: string, callback: (data: any) => void): () => void {
    const subscription = eventBus.on(event, callback);
    return subscription.unsubscribe;
  }

  // Statistics
  getStats() {
    return {
      ...this.stats,
      averageLatency: this.averageLatency,
      connectionState: this.connectionState,
      queueSize: this.queueSize,
      isLeader: this.isLeader
    };
  }

  // Utilities
  private getOrCreateDeviceId(): string {
    let deviceId = localStorage.getItem('alp.deviceId');
    if (!deviceId) {
      deviceId = 'device-' + Math.random().toString(36).substring(2, 15);
      localStorage.setItem('alp.deviceId', deviceId);
    }
    return deviceId;
  }

  private generateMessageId(): string {
    return `msg-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
  }

  // Cleanup
  destroy(): void {
    this.disconnect();
    
    if (this.broadcastChannel) {
      this.broadcastChannel.close();
    }
    
    if (this.leaderCheckInterval) {
      clearInterval(this.leaderCheckInterval);
    }
    
    // Clear leader status
    if (this.isLeader) {
      localStorage.removeItem('alp.ws.leader');
    }
  }
}

// Create singleton instance
let wsManager: WebSocketManager | null = null;

export function getWebSocketManager(config?: Partial<WebSocketConfig>): WebSocketManager {
  if (!wsManager) {
    wsManager = new WebSocketManager(config);
  }
  return wsManager;
}

export function destroyWebSocketManager(): void {
  if (wsManager) {
    wsManager.destroy();
    wsManager = null;
  }
}

export { WebSocketManager };
export type { WebSocketConfig, WebSocketLog };

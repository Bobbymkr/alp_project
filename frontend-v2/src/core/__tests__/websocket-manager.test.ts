/**
 * WebSocket Manager Tests
 * Comprehensive test suite for all WebSocket improvements
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { WebSocketManager, type WebSocketConfig } from '../websocket-manager';

// Mock WebSocket
const mockWebSocket = vi.fn().mockImplementation(() => ({
  readyState: 0, // CONNECTING
  send: vi.fn(),
  close: vi.fn()
})) as unknown as typeof WebSocket;

(global as any).WebSocket = mockWebSocket;

describe('WebSocketManager', () => {
  let wsManager: WebSocketManager;
  let mockWS: any;

  beforeEach(() => {
    vi.clearAllMocks();
    
    // Clear localStorage
    localStorage.clear();
    
    // Create config
    const config: WebSocketConfig = {
      url: 'ws://localhost:8000/ws/status',
      apiKey: 'test-api-key',
      reconnectAttempts: 3,
      reconnectDelay: 100,
      heartbeatInterval: 5000,
      heartbeatTimeout: 10000,
      maxQueueSize: 100,
      maxQueueAge: 24 * 60 * 60 * 1000,
      enableCrossTab: false
    };
    
    wsManager = new WebSocketManager(config);
    mockWS = (global.WebSocket as any).mock.results[0]?.value;
  });

  afterEach(() => {
    wsManager.destroy();
  });

  describe('Connection Management', () => {
    it('should create WebSocket connection on connect()', () => {
      wsManager.connect();
      expect(global.WebSocket).toHaveBeenCalledWith(
        'ws://localhost:8000/ws/status?api_key=test-api-key&device_id=device-'
      );
      expect(wsManager.state).toBe('connecting');
    });

    it('should handle successful connection', () => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      
      // Simulate open
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
      
      expect(wsManager.state).toBe('open');
      expect(wsManager.isConnected).toBe(true);
      expect(mockWS.send).toHaveBeenCalledWith(
        expect.stringContaining('subscribe')
      );
    });

    it('should handle connection error', () => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      
      mockWS.onerror(new Event('error'));
      
      expect(wsManager.getStats().errors).toBeGreaterThan(0);
    });

    it('should disconnect properly', () => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
      
      wsManager.disconnect();
      
      expect(mockWS.close).toHaveBeenCalled();
      expect(wsManager.state).toBe('closed');
    });
  });

  describe('Message Ordering with Sequence Numbers', () => {
    beforeEach(() => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
    });

    it('should process messages in order', () => {
      const messages: number[] = [];
      
      wsManager.subscribe('websocket:message', (msg: any) => {
        messages.push(msg.seq);
      });
      
      // Send messages out of order
      mockWS.onmessage({ data: JSON.stringify({ seq: 1, type: 'test', payload: {}, timestamp: new Date().toISOString() }) });
      mockWS.onmessage({ data: JSON.stringify({ seq: 0, type: 'test', payload: {}, timestamp: new Date().toISOString() }) });
      mockWS.onmessage({ data: JSON.stringify({ seq: 2, type: 'test', payload: {}, timestamp: new Date().toISOString() }) });
      
      // Should be processed in order: 0, 1, 2
      expect(messages).toEqual([0, 1, 2]);
    });

    it('should buffer out-of-order messages', () => {
      const messages: number[] = [];
      
      wsManager.subscribe('websocket:message', (msg: any) => {
        messages.push(msg.seq);
      });
      
      // Send seq 2 before seq 0 and 1
      mockWS.onmessage({ data: JSON.stringify({ seq: 2, type: 'test', payload: {}, timestamp: new Date().toISOString() }) });
      
      // Should not process yet
      expect(messages).toEqual([]);
      
      // Now send 0 and 1
      mockWS.onmessage({ data: JSON.stringify({ seq: 0, type: 'test', payload: {}, timestamp: new Date().toISOString() }) });
      mockWS.onmessage({ data: JSON.stringify({ seq: 1, type: 'test', payload: {}, timestamp: new Date().toISOString() }) });
      
      // All should be processed in order
      expect(messages).toEqual([0, 1, 2]);
    });

    it('should ignore duplicate messages', () => {
      const messages: number[] = [];
      
      wsManager.subscribe('websocket:message', (msg: any) => {
        messages.push(msg.seq);
      });
      
      mockWS.onmessage({ data: JSON.stringify({ seq: 0, type: 'test', payload: {}, timestamp: new Date().toISOString() }) });
      mockWS.onmessage({ data: JSON.stringify({ seq: 0, type: 'test', payload: {}, timestamp: new Date().toISOString() }) });
      mockWS.onmessage({ data: JSON.stringify({ seq: 1, type: 'test', payload: {}, timestamp: new Date().toISOString() }) });
      
      expect(messages).toEqual([0, 1]);
    });

    it('should request retransmission for missing messages', () => {
      mockWS.send.mockClear();
      
      mockWS.onmessage({ data: JSON.stringify({ seq: 2, type: 'test', payload: {}, timestamp: new Date().toISOString() }) });
      
      // Should request retransmission for seq 0 and 1
      expect(mockWS.send).toHaveBeenCalledWith(
        expect.stringContaining('retransmit_request')
      );
    });
  });

  describe('Exponential Backoff with Jitter', () => {
    it('should reconnect with exponential backoff', async () => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      
      const reconnectSpy = vi.spyOn(wsManager as any, 'connect');
      
      // Close connection
      mockWS.onclose();
      
      // First retry should be around 100ms (with jitter 0-1000ms)
      await new Promise(r => setTimeout(r, 1200));
      expect(reconnectSpy).toHaveBeenCalledTimes(1);
      
      // Second retry should be around 200ms (with jitter)
      mockWS = (global.WebSocket as any).mock.results[1]?.value;
      if (mockWS) mockWS.onclose();
      await new Promise(r => setTimeout(r, 1200));
      expect(reconnectSpy).toHaveBeenCalledTimes(2);
    });

    it('should give up after max attempts', async () => {
      wsManager.connect();
      
      let closeCount = 0;
      const maxAttempts = 3;
      
      // Simulate multiple failures
      for (let i = 0; i < maxAttempts + 1; i++) {
        mockWS = (global.WebSocket as any).mock.results[i]?.value;
        if (mockWS) {
          mockWS.onclose();
          closeCount++;
          await new Promise(r => setTimeout(r, 1500));
        }
      }
      
      // Should be in offline state
      expect(wsManager.state).toBe('offline');
    });
  });

  describe('Heartbeat Mechanism', () => {
    beforeEach(() => {
      vi.useFakeTimers();
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
    });

    afterEach(() => {
      vi.useRealTimers();
    });

    it('should send ping at regular intervals', () => {
      mockWS.send.mockClear();
      
      // Advance by heartbeat interval
      vi.advanceTimersByTime(5000);
      
      expect(mockWS.send).toHaveBeenCalledWith(
        expect.stringContaining('ping')
      );
    });

    it('should track pong responses', () => {
      mockWS.onmessage({
        data: JSON.stringify({ type: 'pong', timestamp: new Date().toISOString() })
      });
      
      const stats = wsManager.getStats();
      expect(stats.latencyCount).toBeGreaterThan(0);
    });

    it('should close connection on pong timeout', () => {
      // Don't respond to ping
      vi.advanceTimersByTime(10000);
      
      expect(mockWS.close).toHaveBeenCalled();
    });
  });

  describe('Offline Queue', () => {
    it('should queue messages when offline', () => {
      // Don't connect, stay offline
      const message = { type: 'test', payload: { data: 'test' } };
      
      const sent = wsManager.send(message);
      
      expect(sent).toBe(false);
      expect(wsManager.queueSize).toBe(1);
    });

    it('should persist queue to localStorage', () => {
      const message = { type: 'test', payload: { data: 'test' } };
      wsManager.send(message);
      
      const saved = localStorage.getItem('alp.ws.queue');
      expect(saved).toBeTruthy();
      expect(JSON.parse(saved!)).toHaveLength(1);
    });

    it('should flush queue when connected', async () => {
      // Queue some messages
      wsManager.send({ type: 'test1', payload: {} });
      wsManager.send({ type: 'test2', payload: {} });
      
      expect(wsManager.queueSize).toBe(2);
      
      // Connect
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
      
      // Wait for flush
      await new Promise(r => setTimeout(r, 200));
      
      expect(mockWS.send).toHaveBeenCalledTimes(2);
    });

    it('should drop lowest priority messages when queue is full', () => {
      // Fill queue to capacity
      for (let i = 0; i < 105; i++) {
        wsManager.send({ type: 'test', payload: { id: i } });
      }
      
      expect(wsManager.queueSize).toBeLessThanOrEqual(100);
    });

    it('should expire old messages', async () => {
      const oldMessage = {
        id: 'old',
        message: { type: 'test', payload: {}, timestamp: new Date(Date.now() - 31 * 24 * 60 * 60 * 1000).toISOString() },
        priority: 2,
        enqueuedAt: Date.now() - 31 * 24 * 60 * 60 * 1000,
        retryCount: 0
      };
      
      localStorage.setItem('alp.ws.queue', JSON.stringify([oldMessage]));
      
      // Create new manager (loads from storage)
      const newManager = new WebSocketManager({
        url: 'ws://localhost:8000/ws/status',
        apiKey: 'test',
        reconnectAttempts: 3,
        reconnectDelay: 100,
        heartbeatInterval: 5000,
        heartbeatTimeout: 10000,
        maxQueueSize: 100,
        maxQueueAge: 30 * 24 * 60 * 60 * 1000,
        enableCrossTab: false
      });
      
      expect(newManager.queueSize).toBe(0);
      newManager.destroy();
    });
  });

  describe('Connection State Tracking', () => {
    it('should track connection state changes', () => {
      const states: string[] = [];
      
      wsManager.subscribe('websocket:connected', () => states.push('connected'));
      wsManager.subscribe('websocket:disconnected', () => states.push('disconnected'));
      
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
      expect(states).toContain('connected');
      
      mockWS.onclose();
      expect(states).toContain('disconnected');
    });

    it('should provide accurate connection status', () => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      
      expect(wsManager.isConnected).toBe(false);
      
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
      
      expect(wsManager.isConnected).toBe(true);
    });
  });

  describe('Message Sending', () => {
    beforeEach(() => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
    });

    it('should send message when connected', () => {
      const message = { type: 'test', payload: { data: 'value' } };
      
      const sent = wsManager.send(message);
      
      expect(sent).toBe(true);
      expect(mockWS.send).toHaveBeenCalledWith(
        expect.stringContaining('test')
      );
    });

    it('should include timestamp and deviceId', () => {
      wsManager.send({ type: 'test', payload: {} });
      
      const sentMessage = JSON.parse(mockWS.send.mock.calls[0][0]);
      expect(sentMessage.timestamp).toBeDefined();
      expect(sentMessage.deviceId).toBeDefined();
    });

    it('should queue on send failure', () => {
      mockWS.send.mockImplementation(() => {
        throw new Error('Send failed');
      });
      
      const message = { type: 'test', payload: {} };
      const sent = wsManager.send(message);
      
      expect(sent).toBe(false);
      expect(wsManager.queueSize).toBe(1);
    });
  });

  describe('Statistics', () => {
    it('should track message statistics', () => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
      
      // Send messages
      wsManager.send({ type: 'test', payload: {} });
      wsManager.send({ type: 'test', payload: {} });
      
      // Receive messages
      mockWS.onmessage({
        data: JSON.stringify({ seq: 0, type: 'test', payload: {}, timestamp: new Date().toISOString() })
      });
      
      const stats = wsManager.getStats();
      expect(stats.messagesSent).toBe(2);
      expect(stats.messagesReceived).toBe(1);
    });

    it('should calculate average latency', () => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
      
      // Simulate pongs
      mockWS.onmessage({
        data: JSON.stringify({ type: 'pong', timestamp: new Date().toISOString() })
      });
      mockWS.onmessage({
        data: JSON.stringify({ type: 'pong', timestamp: new Date().toISOString() })
      });
      
      const stats = wsManager.getStats();
      expect(stats.averageLatency).toBeGreaterThanOrEqual(0);
    });
  });

  describe('Logging', () => {
    it('should log connection events', () => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      mockWS.readyState = WebSocket.OPEN;
      mockWS.onopen();
      
      const logs = wsManager.getLogs();
      expect(logs.some(log => log.event === 'connect')).toBe(true);
    });

    it('should log errors', () => {
      wsManager.connect();
      mockWS = (global.WebSocket as any).mock.results[0].value;
      mockWS.onerror(new Event('error'));
      
      const logs = wsManager.getLogs();
      expect(logs.some(log => log.event === 'error')).toBe(true);
    });

    it('should limit log size', () => {
      // Generate many logs
      for (let i = 0; i < 150; i++) {
        wsManager.connect();
        if (mockWS) mockWS.onclose();
      }
      
      const logs = wsManager.getLogs();
      expect(logs.length).toBeLessThanOrEqual(100);
    });

    it('should clear logs', () => {
      wsManager.connect();
      wsManager.clearLogs();
      
      expect(wsManager.getLogs()).toHaveLength(0);
    });
  });
});

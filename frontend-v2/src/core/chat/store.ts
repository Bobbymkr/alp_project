/**
 * ALP Chat Store
 * State management for chat conversations with streaming support
 * 
 * Features:
 * - Message history management
 * - Streaming text support (token-by-token)
 * - Citation tracking
 * - Conversation persistence
 * - Optimistic updates
 */


import { eventBus } from '../events/bus';

// ============================================================================
// Types
// ============================================================================

export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: number;
  citations?: Citation[];
  metadata?: MessageMetadata;
  isStreaming?: boolean;
  error?: string;
}

export interface Citation {
  id: string;
  documentId: string;
  documentName: string;
  page?: number;
  text: string;
  relevanceScore: number;
}

export interface MessageMetadata {
  model?: string;
  tokensUsed?: number;
  processingTime?: number;
  temperature?: number;
}

export interface Conversation {
  id: string;
  title: string;
  messages: Message[];
  createdAt: number;
  updatedAt: number;
  metadata?: ConversationMetadata;
}

export interface ConversationMetadata {
  documentIds?: string[];
  totalTokens?: number;
  messageCount?: number;
}

export interface ChatState {
  conversations: Map<string, Conversation>;
  currentConversationId: string | null;
  isLoading: boolean;
  isStreaming: boolean;
  streamingMessageId: string | null;
  error: string | null;
  pendingMessage: string | null;
}

export interface SendMessageOptions {
  conversationId?: string;
  citations?: boolean;
  temperature?: number;
  maxTokens?: number;
}

// ============================================================================
// Chat Store
// ============================================================================

class ChatStore {
  private state: ChatState;
  private readonly STORAGE_KEY = 'alp.chat.conversations';
  private readonly MAX_CONVERSATIONS = 50;
  private abortController: AbortController | null = null;

  constructor() {
    this.state = {
      conversations: new Map(),
      currentConversationId: null,
      isLoading: false,
      isStreaming: false,
      streamingMessageId: null,
      error: null,
      pendingMessage: null
    };
    
    this.loadConversations();
  }

  // ========================================================================
  // Getters
  // ========================================================================

  getState(): Readonly<ChatState> {
    return Object.freeze({ ...this.state });
  }

  getCurrentConversation(): Conversation | null {
    if (!this.state.currentConversationId) return null;
    return this.state.conversations.get(this.state.currentConversationId) || null;
  }

  getConversation(id: string): Conversation | null {
    return this.state.conversations.get(id) || null;
  }

  getAllConversations(): Conversation[] {
    return Array.from(this.state.conversations.values())
      .sort((a, b) => b.updatedAt - a.updatedAt);
  }

  getMessage(conversationId: string, messageId: string): Message | null {
    const conversation = this.state.conversations.get(conversationId);
    if (!conversation) return null;
    return conversation.messages.find(m => m.id === messageId) || null;
  }

  // ========================================================================
  // Conversation Management
  // ========================================================================

  createConversation(title?: string): Conversation {
    const id = this.generateId();
    const conversation: Conversation = {
      id,
      title: title || 'New Conversation',
      messages: [],
      createdAt: Date.now(),
      updatedAt: Date.now(),
      metadata: { messageCount: 0 }
    };

    this.state.conversations.set(id, conversation);
    this.state.currentConversationId = id;
    
    // Limit number of conversations
    this.cleanupOldConversations();
    
    this.saveConversations();
    this.emit('conversation:created', { conversation });
    
    return conversation;
  }

  switchConversation(id: string): boolean {
    if (!this.state.conversations.has(id)) {
      return false;
    }

    this.state.currentConversationId = id;
    this.emit('conversation:switched', { conversationId: id });
    return true;
  }

  deleteConversation(id: string): boolean {
    if (!this.state.conversations.has(id)) {
      return false;
    }

    this.state.conversations.delete(id);
    
    // If we deleted the current conversation, switch to another
    if (this.state.currentConversationId === id) {
      const remaining = this.getAllConversations();
      this.state.currentConversationId = remaining.length > 0 && remaining[0] ? remaining[0].id : null;
    }

    this.saveConversations();
    this.emit('conversation:deleted', { conversationId: id });
    return true;
  }

  updateConversationTitle(id: string, title: string): boolean {
    const conversation = this.state.conversations.get(id);
    if (!conversation) return false;

    conversation.title = title;
    conversation.updatedAt = Date.now();
    
    this.saveConversations();
    this.emit('conversation:updated', { conversation });
    return true;
  }

  private cleanupOldConversations(): void {
    const conversations = this.getAllConversations();
    if (conversations.length > this.MAX_CONVERSATIONS) {
      const toDelete = conversations.slice(this.MAX_CONVERSATIONS);
      for (const conv of toDelete) {
        if (conv.id !== this.state.currentConversationId) {
          this.state.conversations.delete(conv.id);
        }
      }
    }
  }

  // ========================================================================
  // Message Operations
  // ========================================================================

  async sendMessage(content: string, options: SendMessageOptions = {}): Promise<boolean> {
    const conversationId = options.conversationId || this.state.currentConversationId;
    
    if (!conversationId) {
      this.createConversation();
    }

    const conversation = this.state.conversations.get(conversationId || this.state.currentConversationId!);
    if (!conversation) {
      this.setError('No active conversation');
      return false;
    }

    // Cancel any ongoing stream
    this.abortStreaming();

    // Create user message
    const userMessage: Message = {
      id: this.generateId(),
      role: 'user',
      content,
      timestamp: Date.now()
    };

    // Add to conversation
    conversation.messages.push(userMessage);
    conversation.updatedAt = Date.now();
    this.updateMetadata(conversation);

    this.state.pendingMessage = null;
    this.emit('message:sent', { message: userMessage, conversationId: conversation.id });

    // Start streaming response
    await this.streamResponse(conversation, options);

    this.saveConversations();
    return true;
  }

  private async streamResponse(
    conversation: Conversation,
    options: SendMessageOptions
  ): Promise<void> {
    this.state.isStreaming = true;
    this.state.isLoading = true;
    this.emit('stream:started', { conversationId: conversation.id });

    // Create placeholder message
    const assistantMessage: Message = {
      id: this.generateId(),
      role: 'assistant',
      content: '',
      timestamp: Date.now(),
      isStreaming: true,
      citations: []
    };

    conversation.messages.push(assistantMessage);
    this.state.streamingMessageId = assistantMessage.id;

    this.abortController = new AbortController();

    try {
      const response = await fetch('/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': this.getApiKey()
        },
        body: JSON.stringify({
          messages: conversation.messages.slice(0, -1).map(m => ({
            role: m.role,
            content: m.content
          })),
          stream: true,
          citations: options.citations ?? true,
          temperature: options.temperature,
          max_tokens: options.maxTokens
        }),
        signal: this.abortController.signal
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      if (!response.body) {
        throw new Error('No response body');
      }

      // Read stream
      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        this.processStreamChunk(chunk, assistantMessage);
      }

      // Mark as complete
      assistantMessage.isStreaming = false;
      assistantMessage.metadata = {
        ...assistantMessage.metadata,
        processingTime: Date.now() - assistantMessage.timestamp
      };

      this.emit('message:completed', { message: assistantMessage });

    } catch (error) {
      if (error instanceof Error && error.name === 'AbortError') {
        assistantMessage.content += '\n\n[Stopped by user]';
      } else {
        assistantMessage.error = error instanceof Error ? error.message : 'Unknown error';
        this.setError(assistantMessage.error);
      }
      assistantMessage.isStreaming = false;
    } finally {
      this.state.isStreaming = false;
      this.state.isLoading = false;
      this.state.streamingMessageId = null;
      this.abortController = null;
      
      this.updateMetadata(conversation);
      this.saveConversations();
      
      this.emit('stream:ended', { conversationId: conversation.id });
    }
  }

  private processStreamChunk(chunk: string, message: Message): void {
    // Parse SSE format
    const lines = chunk.split('\n');
    
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = line.slice(6);
        
        if (data === '[DONE]') {
          return;
        }

        try {
          const parsed = JSON.parse(data);
          
          if (parsed.content) {
            message.content += parsed.content;
          }
          
          if (parsed.citations) {
            message.citations = [...(message.citations || []), ...parsed.citations];
          }
          
          if (parsed.metadata) {
            message.metadata = { ...message.metadata, ...parsed.metadata };
          }

          this.emit('stream:token', {
            messageId: message.id,
            content: parsed.content,
            citations: parsed.citations
          });

        } catch (e) {
          // Ignore parse errors for partial chunks
        }
      }
    }
  }

  abortStreaming(): void {
    if (this.abortController) {
      this.abortController.abort();
      this.abortController = null;
    }
  }

  // ========================================================================
  // Message Editing
  // ========================================================================

  editMessage(conversationId: string, messageId: string, newContent: string): boolean {
    const conversation = this.state.conversations.get(conversationId);
    if (!conversation) return false;

    const messageIndex = conversation.messages.findIndex(m => m.id === messageId);
    if (messageIndex === -1) return false;

    const message = conversation.messages[messageIndex];
    if (!message) return false;
    
    // Only allow editing user messages
    if (message.role !== 'user') return false;

    // Update message
    message.content = newContent;
    message.timestamp = Date.now();

    // Remove all subsequent messages
    conversation.messages = conversation.messages.slice(0, messageIndex + 1);
    
    conversation.updatedAt = Date.now();
    this.updateMetadata(conversation);
    
    this.saveConversations();
    this.emit('message:edited', { message, conversationId });
    
    // Regenerate response
    this.streamResponse(conversation, {});
    
    return true;
  }

  deleteMessage(conversationId: string, messageId: string): boolean {
    const conversation = this.state.conversations.get(conversationId);
    if (!conversation) return false;

    const index = conversation.messages.findIndex(m => m.id === messageId);
    if (index === -1) return false;

    conversation.messages.splice(index, 1);
    conversation.updatedAt = Date.now();
    this.updateMetadata(conversation);
    
    this.saveConversations();
    this.emit('message:deleted', { messageId, conversationId });
    
    return true;
  }

  // ========================================================================
  // Utility
  // ========================================================================

  private generateId(): string {
    return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  }

  private updateMetadata(conversation: Conversation): void {
    if (!conversation.metadata) {
      conversation.metadata = {};
    }
    
    conversation.metadata.messageCount = conversation.messages.length;
    
    const totalTokens = conversation.messages.reduce((sum, m) => {
      return sum + (m.metadata?.tokensUsed || 0);
    }, 0);
    
    conversation.metadata.totalTokens = totalTokens;
  }

  private setError(error: string | null): void {
    this.state.error = error;
    if (error) {
      this.emit('chat:error', { error });
    }
  }

  clearError(): void {
    this.state.error = null;
  }

  // ========================================================================
  // Persistence
  // ========================================================================

  private loadConversations(): void {
    try {
      const saved = localStorage.getItem(this.STORAGE_KEY);
      if (saved) {
        const data = JSON.parse(saved);
        for (const conv of data.conversations || []) {
          this.state.conversations.set(conv.id, conv);
        }
        this.state.currentConversationId = data.currentConversationId;
      }
    } catch (error) {
      console.error('Failed to load conversations:', error);
    }
  }

  private saveConversations(): void {
    try {
      const data = {
        conversations: Array.from(this.state.conversations.values()),
        currentConversationId: this.state.currentConversationId
      };
      localStorage.setItem(this.STORAGE_KEY, JSON.stringify(data));
    } catch (error) {
      console.error('Failed to save conversations:', error);
    }
  }

  exportConversations(): string {
    return JSON.stringify({
      conversations: Array.from(this.state.conversations.values()),
      exportDate: new Date().toISOString()
    }, null, 2);
  }

  importConversations(json: string): boolean {
    try {
      const data = JSON.parse(json);
      if (data.conversations && Array.isArray(data.conversations)) {
        for (const conv of data.conversations) {
          this.state.conversations.set(conv.id, conv);
        }
        this.saveConversations();
        this.emit('conversations:imported', { count: data.conversations.length });
        return true;
      }
      return false;
    } catch (error) {
      console.error('Failed to import conversations:', error);
      return false;
    }
  }

  // ========================================================================
  // Event Handling
  // ========================================================================

  private emit(event: string, data: unknown): void {
    eventBus.emit(event as any, data);
  }

  onMessage(callback: (message: Message, conversationId: string) => void): () => void {
    const subscription = eventBus.on('message:completed', (data: any) => {
      if (data?.message) {
        callback(data.message, data.conversationId);
      }
    });
    return () => subscription.unsubscribe();
  }

  onStreamToken(callback: (data: { messageId: string; content: string; citations?: Citation[] }) => void): () => void {
    const subscription = eventBus.on('stream:token', (data: any) => {
      callback(data);
    });
    return () => subscription.unsubscribe();
  }

  // ========================================================================
  // API Key Helper
  // ========================================================================

  private getApiKey(): string {
    return localStorage.getItem('alp.api_key') || '';
  }
}

// ============================================================================
// Singleton
// ============================================================================

let chatStore: ChatStore | null = null;

export function getChatStore(): ChatStore {
  if (!chatStore) {
    chatStore = new ChatStore();
  }
  return chatStore;
}

export function resetChatStore(): void {
  chatStore = null;
}

// Types are already exported above

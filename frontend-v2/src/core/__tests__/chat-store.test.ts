import { describe, it, expect, beforeEach } from 'vitest';
import { getChatStore, resetChatStore } from '../chat/store';
import type { Message } from '../chat/store';

describe('Chat Store', () => {
  let store: ReturnType<typeof getChatStore>;

  beforeEach(() => {
    resetChatStore();
    store = getChatStore();
    localStorage.clear();
  });

  describe('Conversation Management', () => {
    it('should create a new conversation', () => {
      const conversation = store.createConversation('Test Chat');
      expect(conversation).toBeDefined();
      expect(conversation.title).toBe('Test Chat');
      expect(conversation.messages).toHaveLength(0);
    });

    it('should switch between conversations', () => {
      const conv1 = store.createConversation('Chat 1');
      const conv2 = store.createConversation('Chat 2');

      store.switchConversation(conv1.id);
      expect(store.getCurrentConversation()?.id).toBe(conv1.id);

      store.switchConversation(conv2.id);
      expect(store.getCurrentConversation()?.id).toBe(conv2.id);
    });

    it('should delete conversations', () => {
      const conversation = store.createConversation('To Delete');
      const id = conversation.id;

      const deleted = store.deleteConversation(id);
      expect(deleted).toBe(true);
      expect(store.getConversation(id)).toBeNull();
    });
  });

  describe('Message Operations', () => {
    it('should edit user messages', () => {
      const conversation = store.createConversation();
      const message: Message = {
        id: 'test-msg',
        role: 'user',
        content: 'Original',
        timestamp: Date.now()
      };
      conversation.messages.push(message);

      const edited = store.editMessage(conversation.id, message.id, 'Edited');
      expect(edited).toBe(true);
      expect(conversation.messages[0]?.content).toBe('Edited');
    });

    it('should not edit assistant messages', () => {
      const conversation = store.createConversation();
      const message: Message = {
        id: 'test-msg',
        role: 'assistant',
        content: 'Assistant message',
        timestamp: Date.now()
      };
      conversation.messages.push(message);

      const edited = store.editMessage(conversation.id, message.id, 'Edited');
      expect(edited).toBe(false);
    });
  });

  describe('Persistence', () => {
    it('should persist conversations to localStorage', () => {
      store.createConversation('Persistent Chat');
      
      const saved = localStorage.getItem('alp.chat.conversations');
      expect(saved).toContain('Persistent Chat');
    });
  });
});

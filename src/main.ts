/**
 * @fileoverview Main entry point for ALP Frontend - Phase 5: Adaptive Persona System
 * 
 * Features:
 * - Initialize persona system with stored or default preference
 * - Add persona selector to UI
 * - Auto-detect persona on first user message
 * - Show persona indicator in header
 * - Wire up all components
 */

import { personaService } from './core/services/persona.js';
import { PersonaConfig, PersonaId, DEFAULT_PERSONA, personas } from './personas/config.js';
import './components/alp-persona-selector.js';
import './components/alp-chat.js';
import './components/alp-message.js';
import './components/alp-input.js';

/**
 * ALP Application class
 * Manages the main application lifecycle and UI
 */
class ALPApplication {
  /** Root container element */
  private rootElement: HTMLElement;
  
  /** Chat component reference */
  private chatComponent: HTMLElement | null = null;
  
  /** Persona selector reference */
  private selectorComponent: HTMLElement | null = null;
  
  /**
   * Create ALP Application instance
   * @param rootSelector - CSS selector for root container
   */
  constructor(rootSelector: string = '#app') {
    const root = document.querySelector(rootSelector);
    if (!root) {
      throw new Error(`ALP: Root element not found: ${rootSelector}`);
    }
    this.rootElement = root as HTMLElement;
  }
  
  /**
   * Initialize the ALP application
   * Sets up persona system, creates UI components, and wires up events
   */
  public initialize(): void {
    console.log('[ALP] Initializing Adaptive Persona System...');
    
    // Initialize persona service with stored or default persona
    this.initializePersona();
    
    // Create and render UI
    this.renderUI();
    
    // Set up event listeners
    this.setupEventListeners();
    
    // Apply initial persona styles
    personaService.applyPersonaStyles();
    
    console.log('[ALP] Initialization complete. Current persona:', personaService.getCurrentPersona().name);
  }
  
  /**
   * Initialize persona system
   * Loads stored preference or uses default
   * @private
   */
  private initializePersona(): void {
    const currentPersona = personaService.getCurrentPersona();
    
    // Log the initial state
    console.log('[ALP] Loaded persona:', currentPersona.name, `(ID: ${currentPersona.id})`);
    
    // Apply CSS variables to document root
    personaService.applyPersonaStyles(document.documentElement);
  }
  
  /**
   * Render the main UI
   * @private
   */
  private renderUI(): void {
    const currentPersona = personaService.getCurrentPersona();
    
    this.rootElement.innerHTML = `
      <div class="alp-app" data-persona="${currentPersona.id}">
        <header class="alp-header">
          <div class="header-branding">
            <h1 class="app-title">
              <span class="app-icon">🧠</span>
              <span>ALP</span>
            </h1>
            <span class="app-subtitle">Adaptive Learning Platform</span>
          </div>
          
          <div class="header-controls">
            <div class="persona-indicator" id="persona-indicator">
              <span class="indicator-icon">${currentPersona.icon}</span>
              <span class="indicator-text">${currentPersona.name}</span>
            </div>
            <alp-persona-selector 
              id="persona-selector"
              position="bottom"
            ></alp-persona-selector>
          </div>
        </header>
        
        <main class="alp-main">
          <alp-chat id="main-chat"></alp-chat>
        </main>
        
        <footer class="alp-footer">
          <p>ALP v0.5.0 - Phase 5: Adaptive Persona System</p>
        </footer>
      </div>
    `;
    
    // Store component references
    this.chatComponent = this.rootElement.querySelector('#main-chat');
    this.selectorComponent = this.rootElement.querySelector('#persona-selector');
  }
  
  /**
   * Set up event listeners
   * @private
   */
  private setupEventListeners(): void {
    // Subscribe to persona changes
    personaService.subscribe((persona: PersonaConfig) => {
      this.onPersonaChange(persona);
    });
    
    // Listen for persona selector changes
    this.selectorComponent?.addEventListener('persona-change', ((e: CustomEvent) => {
      console.log('[ALP] Persona changed via selector:', e.detail.persona.name);
    }) as EventListener);
    
    // Listen for chat messages
    this.chatComponent?.addEventListener('message-sent', ((e: CustomEvent) => {
      console.log('[ALP] User message:', e.detail.message.content);
      this.handleUserMessage(e.detail.message.content);
    }) as EventListener);
  }
  
  /**
   * Handle persona change
   * @param persona - New persona configuration
   * @private
   */
  private onPersonaChange(persona: PersonaConfig): void {
    // Update persona indicator
    const indicator = this.rootElement.querySelector('#persona-indicator');
    if (indicator) {
      indicator.innerHTML = `
        <span class="indicator-icon">${persona.icon}</span>
        <span class="indicator-text">${persona.name}</span>
      `;
    }
    
    // Update app data attribute
    const app = this.rootElement.querySelector('.alp-app');
    if (app) {
      app.setAttribute('data-persona', persona.id);
    }
    
    // Apply new styles
    personaService.applyPersonaStyles();
    
    // Notify user of change (optional, could be a toast)
    console.log(`[ALP] Switched to ${persona.name} persona`);
  }
  
  /**
   * Handle user message
   * Auto-detects persona on first message
   * @param content - Message content
   * @private
   */
  private handleUserMessage(content: string): void {
    // Check if this is the first message (for auto-detection)
    const chat = this.chatComponent as any;
    if (chat && chat.messages && chat.messages.length === 1) {
      const wasChanged = personaService.autoDetectAndSet(content, 0.3);
      if (wasChanged) {
        const newPersona = personaService.getCurrentPersona();
        console.log(`[ALP] Auto-detected and switched to ${newPersona.name} persona`);
      }
    }
    
    // Simulate assistant response (replace with actual API call)
    setTimeout(() => {
      this.simulateAssistantResponse(content);
    }, 1000);
  }
  
  /**
   * Simulate assistant response (for demo purposes)
   * @param userContent - User message content
   * @private
   */
  private simulateAssistantResponse(userContent: string): void {
    const persona = personaService.getCurrentPersona();
    let response: string;
    
    // Generate persona-appropriate response
    switch (persona.id) {
      case 'academic':
        response = `Based on your inquiry regarding "${userContent}", I would direct you to relevant literature and empirical studies. [1] Current research suggests multiple approaches to this question, with significant findings reported in recent peer-reviewed publications.`;
        break;
      case 'executive':
        response = `Key points regarding your request:
• Immediate action required
• Cost-benefit analysis favors implementation
• Timeline: Q2 2024
• ROI projected at 15-20%`;
        break;
      case 'conversational':
      default:
        response = `Hey! Great question about "${userContent}" 😊 I'd be happy to help you with that! Let me know if you need more details or have any follow-up questions! 💬`;
        break;
    }
    
    // Add assistant message to chat
    const chat = this.chatComponent as any;
    if (chat && chat.addMessage) {
      chat.addMessage({
        id: `response-${Date.now()}`,
        role: 'assistant',
        content: response,
        citations: persona.layout.showCitations ? [
          'Smith, J. (2024). Advanced Methods in AI Research. Journal of AI Studies.',
          'Executive Summary Report Q1 2024. Internal Documentation.'
        ] : undefined,
        timestamp: new Date()
      });
    }
  }
  
  /**
   * Manually set the active persona
   * @param personaId - Persona ID to activate
   */
  public setPersona(personaId: PersonaId): void {
    try {
      personaService.setPersona(personaId);
    } catch (error) {
      console.error('[ALP] Failed to set persona:', error);
    }
  }
  
  /**
   * Get current persona configuration
   * @returns Current persona config
   */
  public getCurrentPersona(): PersonaConfig {
    return personaService.getCurrentPersona();
  }
  
  /**
   * Reset to default persona
   */
  public resetPersona(): void {
    personaService.setPersona(DEFAULT_PERSONA);
    personaService.clearStoredPersona();
  }
}

/**
 * Initialize ALP when DOM is ready
 */
function initALP(): void {
  const app = new ALPApplication('#app');
  app.initialize();
  
  // Expose app instance globally for debugging
  (window as any).ALP = app;
}

// Start the application
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initALP);
} else {
  initALP();
}

// Export for module usage
export { ALPApplication, personaService, personas, DEFAULT_PERSONA };
export type { PersonaConfig, PersonaId };

/**
 * @fileoverview Persona Service - Singleton service for managing chat personas
 * 
 * Provides functionality for:
 * - Getting and setting the current persona
 * - Auto-detecting persona based on user input
 * - Subscribing to persona change events
 * - Persisting persona preference to localStorage
 */

import { 
  PersonaId, 
  PersonaConfig, 
  personas, 
  DEFAULT_PERSONA
} from '../../personas/config.js';

/** Storage key for localStorage persistence */
const STORAGE_KEY = 'alp_persona';

/** Type for persona change event callbacks */
type PersonaChangeCallback = (persona: PersonaConfig) => void;

/**
 * Singleton service for managing chat personas
 * @class
 */
class PersonaService {
  /** Current active persona */
  private currentPersona: PersonaConfig;
  
  /** Set of registered change callbacks */
  private subscribers: Set<PersonaChangeCallback>;
  
  /**
   * Creates a new PersonaService instance
   * Initializes with stored preference or default
   */
  constructor() {
    this.subscribers = new Set();
    this.currentPersona = this.loadStoredPersona();
  }
  
  /**
   * Load persona from localStorage or use default
   * @private
   * @returns The stored or default persona configuration
   */
  private loadStoredPersona(): PersonaConfig {
    if (typeof window === 'undefined') {
      return personas[DEFAULT_PERSONA];
    }
    
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        const personaId = stored as PersonaId;
        if (personas[personaId]) {
          return personas[personaId];
        }
      }
    } catch (error) {
      console.warn('[PersonaService] Failed to load stored persona:', error);
    }
    
    return personas[DEFAULT_PERSONA];
  }
  
  /**
   * Save current persona to localStorage
   * @private
   */
  private persistPersona(): void {
    if (typeof window === 'undefined') {
      return;
    }
    
    try {
      localStorage.setItem(STORAGE_KEY, this.currentPersona.id);
    } catch (error) {
      console.warn('[PersonaService] Failed to persist persona:', error);
    }
  }
  
  /**
   * Notify all subscribers of a persona change
   * @private
   */
  private notifySubscribers(): void {
    this.subscribers.forEach(callback => {
      try {
        callback(this.currentPersona);
      } catch (error) {
        console.error('[PersonaService] Subscriber callback error:', error);
      }
    });
  }
  
  /**
   * Get the currently active persona configuration
   * @returns The current persona config
   */
  public getCurrentPersona(): PersonaConfig {
    return this.currentPersona;
  }
  
  /**
   * Get the ID of the currently active persona
   * @returns The current persona ID
   */
  public getCurrentPersonaId(): PersonaId {
    return this.currentPersona.id;
  }
  
  /**
   * Manually set the active persona
   * @param id - The persona ID to activate
   * @returns The new persona configuration
   * @throws Error if invalid persona ID provided
   */
  public setPersona(id: PersonaId): PersonaConfig {
    if (!personas[id]) {
      throw new Error(`Invalid persona ID: ${id}`);
    }
    
    if (this.currentPersona.id !== id) {
      this.currentPersona = personas[id];
      this.persistPersona();
      this.notifySubscribers();
    }
    
    return this.currentPersona;
  }
  
  /**
   * Auto-detect the most appropriate persona based on user text
   * Analyzes keywords and assigns persona with highest match count
   * 
   * @param text - The user message to analyze
   * @returns Object containing suggested persona and match scores
   */
  public autoDetectPersona(text: string): { 
    suggested: PersonaConfig; 
    scores: Record<PersonaId, number>;
    confidence: number;
  } {
    const normalizedText = text.toLowerCase();
    const scores: Record<PersonaId, number> = {
      academic: 0,
      executive: 0,
      conversational: 0
    };
    
    // Count keyword matches for each persona
    (Object.keys(personas) as PersonaId[]).forEach(personaId => {
      const persona = personas[personaId];
      let count = 0;
      
      persona.autoDetect.keywords.forEach((keyword: string) => {
        const regex = new RegExp(`\\b${keyword.toLowerCase()}\\b`, 'g');
        const matches = normalizedText.match(regex);
        if (matches) {
          count += matches.length;
        }
      });
      
      scores[personaId] = count;
    });
    
    // Find persona with highest score
    let maxScore = 0;
    let suggestedId: PersonaId = DEFAULT_PERSONA;
    
    (Object.keys(scores) as PersonaId[]).forEach(personaId => {
      if (scores[personaId] > maxScore) {
        maxScore = scores[personaId];
        suggestedId = personaId;
      }
    });
    
    // Calculate confidence (0-1 based on score relative to text length)
    const totalKeywords = Object.values(scores).reduce((a, b) => a + b, 0);
    const confidence = totalKeywords > 0 ? maxScore / totalKeywords : 0;
    
    return {
      suggested: personas[suggestedId],
      scores,
      confidence
    };
  }
  
  /**
   * Auto-detect and automatically set the persona if confidence is high enough
   * @param text - The user message to analyze
   * @param threshold - Minimum confidence required to auto-switch (default: 0.5)
   * @returns True if persona was changed, false otherwise
   */
  public autoDetectAndSet(text: string, threshold = 0.5): boolean {
    const result = this.autoDetectPersona(text);
    
    if (result.confidence >= threshold && result.suggested.id !== this.currentPersona.id) {
      this.setPersona(result.suggested.id);
      return true;
    }
    
    return false;
  }
  
  /**
   * Subscribe to persona change events
   * @param callback - Function to call when persona changes
   * @returns Unsubscribe function
   */
  public subscribe(callback: PersonaChangeCallback): () => void {
    this.subscribers.add(callback);
    
    // Return unsubscribe function
    return () => {
      this.subscribers.delete(callback);
    };
  }
  
  /**
   * Apply persona CSS variables to a root element
   * @param rootElement - Element to apply CSS variables to (default: document.documentElement)
   */
  public applyPersonaStyles(rootElement: HTMLElement = document.documentElement): void {
    const { colors, typography } = this.currentPersona;
    
    rootElement.style.setProperty('--persona-primary', colors.primary);
    rootElement.style.setProperty('--persona-secondary', colors.secondary);
    rootElement.style.setProperty('--persona-background', colors.background);
    rootElement.style.setProperty('--persona-font', typography.fontFamily);
    rootElement.style.setProperty('--persona-line-height', String(typography.lineHeight));
    rootElement.style.setProperty('--persona-compact', this.currentPersona.layout.compactMode ? '1' : '0');
    rootElement.style.setProperty('--persona-show-citations', this.currentPersona.layout.showCitations ? '1' : '0');
    
    // Add data attribute for CSS selectors
    rootElement.setAttribute('data-persona', this.currentPersona.id);
  }
  
  /**
   * Clear stored persona preference
   */
  public clearStoredPersona(): void {
    if (typeof window !== 'undefined') {
      try {
        localStorage.removeItem(STORAGE_KEY);
      } catch (error) {
        console.warn('[PersonaService] Failed to clear stored persona:', error);
      }
    }
  }
}

// Export singleton instance
export const personaService = new PersonaService();

// Export class for testing
export { PersonaService };

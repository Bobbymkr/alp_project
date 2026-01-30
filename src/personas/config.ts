/**
 * @fileoverview Persona Configuration - Defines the structure and instances of chat personas
 * 
 * Three personas available:
 * - Academic: Blue theme, formal, citations prominent
 * - Executive: Navy theme, compact, bullet points
 * - Conversational: Warm theme, friendly, casual
 */

/**
 * Type representing the three available persona identifiers
 */
export type PersonaId = 'academic' | 'executive' | 'conversational';

/**
 * Configuration interface for a chat persona
 * @interface
 */
export interface PersonaConfig {
  /** Unique identifier for the persona */
  id: PersonaId;
  
  /** Display name for the persona */
  name: string;
  
  /** Emoji or icon representing the persona */
  icon: string;
  
  /** Short description of the persona's style */
  description: string;
  
  /** Color scheme for the persona */
  colors: {
    /** Primary accent color */
    primary: string;
    /** Secondary accent color */
    secondary: string;
    /** Background color for messages */
    background: string;
  };
  
  /** Typography settings */
  typography: {
    /** CSS font-family value */
    fontFamily: string;
    /** CSS line-height value */
    lineHeight: number;
  };
  
  /** Layout preferences */
  layout: {
    /** Whether to show citation references */
    showCitations: boolean;
    /** Whether to show summary before details */
    summaryFirst: boolean;
    /** Whether to use compact spacing */
    compactMode: boolean;
  };
  
  /** Auto-detection settings */
  autoDetect: {
    /** Keywords that trigger this persona */
    keywords: string[];
    /** Complexity threshold for academic detection */
    complexityThreshold: number;
  };
}

/**
 * Academic persona configuration
 * - Blue theme for scholarly appearance
 * - Merriweather font for readability
 * - Prominent citations
 * - Formal, structured responses
 */
export const academicPersona: PersonaConfig = {
  id: 'academic',
  name: 'Academic',
  icon: '📚',
  description: 'Formal and scholarly with detailed citations and structured analysis',
  colors: {
    primary: '#1565C0',
    secondary: '#64B5F6',
    background: '#F5F7FA'
  },
  typography: {
    fontFamily: '"Merriweather", "Georgia", serif',
    lineHeight: 1.7
  },
  layout: {
    showCitations: true,
    summaryFirst: false,
    compactMode: false
  },
  autoDetect: {
    keywords: [
      'research', 'study', 'analysis', 'paper', 'thesis', 'dissertation',
      'hypothesis', 'methodology', 'literature review', 'peer-reviewed',
      'abstract', 'conclusion', 'references', 'citation', 'journal',
      'academic', 'scholarly', 'empirical', 'qualitative', 'quantitative',
      'findings', 'evidence', 'experiment', 'data', 'survey'
    ],
    complexityThreshold: 0.7
  }
};

/**
 * Executive persona configuration
 * - Navy theme for professional appearance
 * - Compact, minimal layout
 * - Bullet points and summaries first
 * - Action-oriented responses
 */
export const executivePersona: PersonaConfig = {
  id: 'executive',
  name: 'Executive',
  icon: '💼',
  description: 'Concise and action-oriented with bullet points and executive summaries',
  colors: {
    primary: '#1A237E',
    secondary: '#3949AB',
    background: '#FAFAFA'
  },
  typography: {
    fontFamily: '"Inter", "Roboto", "Helvetica Neue", sans-serif',
    lineHeight: 1.4
  },
  layout: {
    showCitations: false,
    summaryFirst: true,
    compactMode: true
  },
  autoDetect: {
    keywords: [
      'summary', 'action', 'decision', 'strategy', 'ROI', 'KPI',
      'business', 'executive', 'management', 'leadership', 'stakeholder',
      'revenue', 'profit', 'cost', 'budget', 'forecast',
      'meeting', 'agenda', 'action items', 'deliverable', 'timeline',
      'proposal', 'presentation', 'board', 'investor', 'quarterly'
    ],
    complexityThreshold: 0.5
  }
};

/**
 * Conversational persona configuration
 * - Warm orange theme for friendly appearance
 * - Casual, approachable style
 * - Emoji support
 * - Friendly, explanatory responses
 */
export const conversationalPersona: PersonaConfig = {
  id: 'conversational',
  name: 'Conversational',
  icon: '💬',
  description: 'Friendly and approachable with casual language and emoji support',
  colors: {
    primary: '#E65100',
    secondary: '#FF9800',
    background: '#FFF8E1'
  },
  typography: {
    fontFamily: '"Open Sans", "Segoe UI", sans-serif',
    lineHeight: 1.6
  },
  layout: {
    showCitations: false,
    summaryFirst: false,
    compactMode: false
  },
  autoDetect: {
    keywords: [
      'help', 'explain', 'how to', 'what is', 'tell me', 'question',
      'curious', 'wondering', 'thinking', 'idea', 'suggestion',
      'chat', 'talk', 'discuss', 'conversation', 'casual',
      'friendly', 'simple', 'easy', 'beginner', 'new to',
      'thanks', 'please', 'appreciate', 'cool', 'awesome'
    ],
    complexityThreshold: 0.3
  }
};

/**
 * Map of all available personas by ID
 */
export const personas: Record<PersonaId, PersonaConfig> = {
  academic: academicPersona,
  executive: executivePersona,
  conversational: conversationalPersona
};

/**
 * Default persona to use when no preference is stored
 */
export const DEFAULT_PERSONA: PersonaId = 'conversational';

/**
 * Get a persona configuration by ID
 * @param id - The persona identifier
 * @returns The persona configuration, or the default if not found
 */
export function getPersonaById(id: string): PersonaConfig {
  const personaId = id as PersonaId;
  return personas[personaId] || personas[DEFAULT_PERSONA];
}

/**
 * Get all persona configurations as an array
 * @returns Array of all persona configurations
 */
export function getAllPersonas(): PersonaConfig[] {
  return Object.values(personas);
}

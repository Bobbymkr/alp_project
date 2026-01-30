/**
 * ALP Core - Type Definitions
 * World-class type safety foundation
 */

// API Response Types
export interface APIResponse<T = unknown> {
  success: boolean;
  data?: T;
  error?: APIError;
  meta?: ResponseMeta;
}

export interface APIError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  statusCode: number;
}

export interface ResponseMeta {
  timestamp: string;
  requestId: string;
  duration: number;
}

// Status Response
export interface SystemStatus {
  status: 'online' | 'offline' | 'degraded';
  model: string;
  device: string;
  documentCount: number;
  autoPilotEnabled: boolean;
  pilotConfidence: string;
  pilotLastRun: string;
  pilotScore: string;
}

// Chat Types
export interface ChatMessage {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  timestamp: string;
  sources?: Source[];
  contextUsed?: boolean;
  reasoning?: ReasoningStep[];
  confidence?: ConfidenceMetrics;
}

export interface Source {
  file: string;
  page: number;
  relevance: number;
  text?: string;
  verified?: boolean;
}

export interface ReasoningStep {
  step: number;
  title: string;
  description: string;
  confidence: number;
  duration: number;
  status: 'pending' | 'active' | 'complete' | 'error';
}

export interface ConfidenceMetrics {
  overall: number;
  sources: number;
  context: number;
  recency: number;
  details?: Record<string, number>;
}

// Document Types
export interface Document {
  id: string;
  fileName: string;
  filePath: string;
  chunkCount: number;
  pages?: number;
  title?: string;
  author?: string;
  uploadedAt: string;
  size: number;
  status: 'pending' | 'processing' | 'completed' | 'error';
}

export interface IngestResult {
  filesProcessed: number;
  chunksCreated: number;
  errors: string[];
  processingTime: number;
}

// Universal Ingestion Types
export type SourceType = 'youtube' | 'audio' | 'video' | 'pdf' | 'unknown';

export interface UniversalIngestRequest {
  source: string;
  useVision: boolean;
  topic?: string;
}

export interface UniversalIngestResult {
  status: 'success' | 'failed';
  message: string;
  sourceType: SourceType;
  chunksCreated: number;
  processingTime: number;
  source: string;
  error?: string;
}

// User Persona Types
export type UserPersona = 'academic' | 'executive' | 'conversational' | 'auto';

export interface PersonaConfig {
  id: UserPersona;
  name: string;
  description: string;
  theme: {
    primary: string;
    secondary: string;
    background: string;
  };
  preferences: {
    showCitations: boolean;
    showReasoning: boolean;
    summaryFirst: boolean;
    formalLanguage: boolean;
  };
}

// UI State Types
export interface UIState {
  theme: 'morning' | 'afternoon' | 'evening' | 'night';
  persona: UserPersona;
  sidebarOpen: boolean;
  chatHistoryOpen: boolean;
  currentView: 'chat' | 'documents' | 'settings';
  isLoading: boolean;
  error: string | null;
}

export interface AppState {
  apiUrl: string;
  apiKey: string | null;
  systemStatus: SystemStatus | null;
  documents: Document[];
  chatHistory: ChatMessage[];
  currentConversation: string | null;
  ui: UIState;
}

// Event Types
export type AppEvent =
  | { type: 'API_STATUS_CHANGED'; payload: SystemStatus }
  | { type: 'MESSAGE_RECEIVED'; payload: ChatMessage }
  | { type: 'MESSAGE_SENT'; payload: ChatMessage }
  | { type: 'THEME_CHANGED'; payload: UIState['theme'] }
  | { type: 'PERSONA_CHANGED'; payload: UserPersona }
  | { type: 'ERROR_OCCURRED'; payload: string }
  | { type: 'LOADING_STARTED' }
  | { type: 'LOADING_COMPLETE' }
  | { type: 'DOCUMENTS_UPDATED'; payload: Document[] }
  | { type: 'CHAT_HISTORY_CLEARED' };

// Web Component Types
export interface ComponentProps {
  [key: string]: unknown;
}

export type ComponentEventHandler = (event: CustomEvent) => void;

// Utility Types
export type Nullable<T> = T | null;
export type Optional<T> = T | undefined;
export type DeepReadonly<T> = {
  readonly [P in keyof T]: DeepReadonly<T[P]>;
};
export type DeepPartial<T> = {
  [P in keyof T]?: DeepPartial<T[P]>;
};

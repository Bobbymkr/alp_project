/**
 * ALP Core - API Client
 * World-class HTTP client with error handling, retries, and streaming
 */

import type { 
  SystemStatus, 
  Document, 
  IngestResult,
  UniversalIngestRequest,
  UniversalIngestResult
} from '../types';
import type {
  PerspectiveChatResponse,
  PerspectiveChatRequest,
  ConflictData,
  DomainListResponse,
  DomainRequest,
  DomainStatusResponse,
  SourceApprovalRequest,
} from '../types/perspective';

// Configuration interface
export interface APIClientConfig {
  baseUrl: string;
  apiKey?: string;
  timeout?: number;
  retries?: number;
  retryDelay?: number;
}

// Default configuration
// SECURITY: apiKey MUST be provided via VITE_API_KEY environment variable
// The apiKey default is intentionally empty - it must be explicitly set
const DEFAULT_CONFIG: Required<APIClientConfig> = {
  baseUrl: 'http://localhost:8000',
  apiKey: '',  // Required - must be set via createAPIClient({ apiKey: '...' })
  timeout: 300000, // 5 minutes for CPU processing
  retries: 3,
  retryDelay: 1000
};

class APIError extends Error {
  constructor(
    public code: string,
    message: string,
    public statusCode: number,
    public details?: Record<string, unknown>
  ) {
    super(message);
    this.name = 'APIError';
  }
}

class NetworkError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'NetworkError';
  }
}

class TimeoutError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'TimeoutError';
  }
}

export class APIClient {
  private config: Required<APIClientConfig>;
  private abortControllers: Map<string, AbortController> = new Map();

  constructor(config: APIClientConfig) {
    this.config = { ...DEFAULT_CONFIG, ...config };
  }

  // Update configuration
  updateConfig(config: Partial<APIClientConfig>): void {
    this.config = { ...this.config, ...config };
  }

  // Get current configuration
  getConfig(): Required<APIClientConfig> {
    return { ...this.config };
  }

  // Build request headers
  private buildHeaders(additionalHeaders?: Record<string, string>): HeadersInit {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...additionalHeaders
    };

    if (this.config.apiKey) {
      headers['X-API-Key'] = this.config.apiKey;
    }

    return headers;
  }

  // Execute request with retry logic
  private async executeRequest<T>(
    url: string,
    options: RequestInit,
    requestId: string
  ): Promise<T> {
    let lastError: Error | null = null;

    for (let attempt = 0; attempt < this.config.retries; attempt++) {
      try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), this.config.timeout);

        // Store controller for cancellation
        this.abortControllers.set(requestId, controller);

        const response = await fetch(url, {
          ...options,
          signal: controller.signal
        });

        clearTimeout(timeoutId);
        this.abortControllers.delete(requestId);

        // Handle HTTP errors
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({}));
          throw new APIError(
            errorData.code || 'HTTP_ERROR',
            errorData.message || `HTTP ${response.status}: ${response.statusText}`,
            response.status,
            errorData.details
          );
        }

        // Parse response
        const contentType = response.headers.get('content-type');
        if (contentType?.includes('application/json')) {
          return await response.json() as T;
        }

        return await response.text() as unknown as T;

      } catch (error) {
        lastError = error as Error;

        // Don't retry on client errors (4xx)
        if (error instanceof APIError && error.statusCode >= 400 && error.statusCode < 500) {
          throw error;
        }

        // Don't retry on abort (user cancellation)
        if (error instanceof Error && error.name === 'AbortError') {
          throw error;
        }

        // Wait before retry (exponential backoff)
        if (attempt < this.config.retries - 1) {
          const delay = this.config.retryDelay * Math.pow(2, attempt);
          await this.sleep(delay);
        }
      }
    }

    // All retries exhausted
    if (lastError instanceof APIError) {
      throw lastError;
    }

    if (lastError?.name === 'AbortError') {
      throw new TimeoutError('Request timed out after multiple retries');
    }

    throw new NetworkError(lastError?.message || 'Network request failed');
  }

  // Sleep utility
  private sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  // Cancel a specific request
  cancelRequest(requestId: string): void {
    const controller = this.abortControllers.get(requestId);
    if (controller) {
      controller.abort();
      this.abortControllers.delete(requestId);
    }
  }

  // Cancel all pending requests
  cancelAll(): void {
    this.abortControllers.forEach(controller => controller.abort());
    this.abortControllers.clear();
  }

  // GET request
  private async get<T>(endpoint: string, requestId?: string): Promise<T> {
    const id = requestId || this.generateRequestId();
    const url = `${this.config.baseUrl}${endpoint}`;

    return this.executeRequest<T>(url, {
      method: 'GET',
      headers: this.buildHeaders()
    }, id);
  }

  // POST request
  private async post<T>(endpoint: string, body: unknown, requestId?: string): Promise<T> {
    const id = requestId || this.generateRequestId();
    const url = `${this.config.baseUrl}${endpoint}`;

    return this.executeRequest<T>(url, {
      method: 'POST',
      headers: this.buildHeaders(),
      body: JSON.stringify(body)
    }, id);
  }

  // Generate unique request ID
  private generateRequestId(): string {
    return `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  // ============================================================
  // API ENDPOINTS
  // ============================================================

  // Check system status
  async checkStatus(): Promise<SystemStatus> {
    return this.get<SystemStatus>('/status');
  }

  // Send chat message
  async sendMessage(query: string, context?: string): Promise<{ answer: string; sources: Array<{file: string; page: number; relevance: number}> }> {
    const body = context ? { query, context } : { query };
    return this.post('/chat', body);
  }

  // Send chat message with streaming
  async *sendMessageStream(query: string, context?: string): AsyncGenerator<string, void, unknown> {
    const body = context ? { query, context } : { query };
    const controller = new AbortController();
    const requestId = this.generateRequestId();
    
    this.abortControllers.set(requestId, controller);

    try {
      const response = await fetch(`${this.config.baseUrl}/chat/stream`, {
        method: 'POST',
        headers: this.buildHeaders(),
        body: JSON.stringify(body),
        signal: controller.signal
      });

      if (!response.ok) {
        throw new APIError(
          'STREAM_ERROR',
          `Stream failed: ${response.statusText}`,
          response.status
        );
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('No response body');
      }

      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') return;
            try {
              const parsed = JSON.parse(data);
              if (parsed.content) {
                yield parsed.content;
              }
            } catch {
              // Ignore parse errors for incomplete chunks
            }
          }
        }
      }
    } finally {
      this.abortControllers.delete(requestId);
    }
  }

  // Ingest documents
  async ingestDocuments(directory?: string): Promise<IngestResult> {
    return this.post('/ingest', directory ? { directory } : {});
  }

  // Universal media ingestion (YouTube, audio, video)
  async ingestMedia(request: UniversalIngestRequest): Promise<UniversalIngestResult> {
    return this.post('/ingest_media', request);
  }

  // List documents
  async listDocuments(): Promise<{ documents: Document[]; total_count: number }> {
    return this.get('/documents');
  }

  // Upload file
  async uploadFile(file: File, onProgress?: (progress: number) => void): Promise<{ file_path: string }> {
    const formData = new FormData();
    formData.append('file', file);

    const controller = new AbortController();
    const requestId = this.generateRequestId();
    this.abortControllers.set(requestId, controller);

    // Create XMLHttpRequest for progress tracking
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();

      xhr.upload.addEventListener('progress', (event) => {
        if (event.lengthComputable && onProgress) {
          const progress = (event.loaded / event.total) * 100;
          onProgress(progress);
        }
      });

      xhr.addEventListener('load', () => {
        this.abortControllers.delete(requestId);
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            resolve(JSON.parse(xhr.responseText));
          } catch {
            reject(new Error('Invalid JSON response'));
          }
        } else {
          reject(new APIError(
            'UPLOAD_ERROR',
            xhr.statusText || 'Upload failed',
            xhr.status
          ));
        }
      });

      xhr.addEventListener('error', () => {
        this.abortControllers.delete(requestId);
        reject(new NetworkError('Upload failed'));
      });

      xhr.addEventListener('abort', () => {
        this.abortControllers.delete(requestId);
        reject(new Error('Upload cancelled'));
      });

      xhr.open('POST', `${this.config.baseUrl}/upload`);
      
      if (this.config.apiKey) {
        xhr.setRequestHeader('X-API-Key', this.config.apiKey);
      }

      xhr.send(formData);
    });
  }

  // Create backup
  async createBackup(): Promise<{ backup_path: string }> {
    return this.post('/backup', {});
  }

  // ============================================================
  // MULTI-PERSPECTIVE ENDPOINTS
  // ============================================================

  async sendPerspectiveChat(query: string, domain?: string): Promise<PerspectiveChatResponse> {
    const body: PerspectiveChatRequest = domain ? { query, domain } : { query };
    return this.post<PerspectiveChatResponse>('/chat/perspectives', body);
  }

  async getConflicts(): Promise<{ conflicts: ConflictData[]; total_count: number }> {
    return this.get<{ conflicts: ConflictData[]; total_count: number }>('/conflicts');
  }

  async getConflict(conflictId: string): Promise<ConflictData> {
    return this.get<ConflictData>(`/conflicts/${conflictId}`);
  }

  async listDomains(): Promise<DomainListResponse> {
    return this.get<DomainListResponse>('/domains');
  }

  async requestDomain(request: DomainRequest): Promise<DomainStatusResponse> {
    return this.post<DomainStatusResponse>('/domains/request', request);
  }

  async getDomainStatus(domainId: string): Promise<DomainStatusResponse> {
    return this.get<DomainStatusResponse>(`/domains/${domainId}/status`);
  }

  async addDomainSource(domainId: string, source: SourceApprovalRequest): Promise<{ source_id: string }> {
    return this.post(`/domains/${domainId}/sources`, source);
  }

  async approveDomainSource(domainId: string, sourceId: string): Promise<{ success: boolean }> {
    return this.post(`/domains/${domainId}/approve/${sourceId}`, {});
  }
}

// Create singleton instance
let apiClient: APIClient | null = null;

export function createAPIClient(config: APIClientConfig): APIClient {
  apiClient = new APIClient(config);
  return apiClient;
}

export function getAPIClient(): APIClient {
  if (!apiClient) {
    throw new Error('API client not initialized. Call createAPIClient first.');
  }
  return apiClient;
}

export { APIError, NetworkError, TimeoutError };

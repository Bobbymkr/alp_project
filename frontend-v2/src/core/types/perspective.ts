/**
 * ALP Multi-Perspective Types
 * TypeScript interfaces matching backend perspective models
 */

export type PerspectiveType = 'pro' | 'con' | 'neutral' | 'viewpoint_a' | 'viewpoint_b' | 'unclassified';

export type StanceType = 'supportive' | 'critical' | 'skeptical' | 'neutral';

export type SourceType = 'arxiv' | 'youtube' | 'youtube_verified' | 'pdf' | 'pdf_academic' | 'web' | 'code' | 'audio' | 'video' | 'unknown';

export type DomainStatus = 'requested' | 'learning' | 'active' | 'deprecated' | 'error';

export type SourceStatus = 'pending_approval' | 'approved' | 'ingested' | 'rejected' | 'error';

export interface PerspectiveSource {
  file: string;
  page: string | number;
  similarity: number;
  perspective: PerspectiveType;
}

export interface PerspectiveChunk {
  content: string;
  source: string;
  confidence: number;
  topics?: string[];
  stance?: StanceType;
  chunk_id?: string;
}

export interface ConflictData {
  cluster_id?: string;
  topic: string;
  consensus_score: number;
  pro_chunks?: string[];
  con_chunks?: string[];
  pro_strength?: number;
  con_strength?: number;
  pro_confidence?: number;
  con_confidence?: number;
  sources?: PerspectiveSource[];
}

export interface PerspectiveGroup {
  pro?: PerspectiveChunk[];
  con?: PerspectiveChunk[];
  neutral?: PerspectiveChunk[];
  viewpoint_a?: PerspectiveChunk[];
  viewpoint_b?: PerspectiveChunk[];
}

export interface ConfidenceBreakdown {
  vector_similarity: number;
  source_authority: number;
  extraction_quality: number;
  perspective_clarity: number;
  total: number;
}

export interface PerspectiveChatResponse {
  question: string;
  synthesis: string;
  perspectives: PerspectiveGroup;
  conflicts: ConflictData[];
  confidences: Record<string, number>;
  sources: PerspectiveSource[];
  has_conflicts: boolean;
  dominant_perspective: PerspectiveType;
  metadata?: {
    processing_time_ms?: number;
    total_chunks_analyzed?: number;
    domain?: string;
    [key: string]: unknown;
  };
}

export interface DomainSource {
  source_id: string;
  source_type: SourceType;
  url_or_path: string;
  title: string;
  status: SourceStatus;
  approved_by?: string;
  approved_at?: string;
  added_at: string;
  chunk_count?: number;
}

export interface DomainConfig {
  domain_id: string;
  name: string;
  description: string;
  status: DomainStatus;
  total_chunks: number;
  sources: DomainSource[];
  conflict_clusters: number;
  created_at: string;
  updated_at?: string;
}

export interface DomainListResponse {
  domains: DomainConfig[];
  total_count: number;
}

export interface DomainStatusResponse {
  domain_id: string;
  name: string;
  status: DomainStatus;
  sources: DomainSource[];
  statistics: {
    total_chunks: number;
    perspectives_count: Record<PerspectiveType, number>;
    conflict_clusters: number;
  };
}

export interface PerspectiveChatRequest {
  query: string;
  domain?: string;
}

export interface DomainRequest {
  domain_id: string;
  name: string;
  description: string;
}

export interface SourceApprovalRequest {
  source_type: SourceType;
  url_or_path: string;
  title: string;
}

export const SOURCE_AUTHORITY_SCORES: Record<SourceType, number> = {
  arxiv: 0.90,
  youtube_verified: 0.75,
  youtube: 0.60,
  pdf_academic: 0.80,
  pdf: 0.70,
  web: 0.50,
  audio: 0.55,
  video: 0.55,
  code: 0.65,
  unknown: 0.40,
};

export const CONFIDENCE_WEIGHTS = {
  vector_similarity: 0.25,
  source_authority: 0.30,
  extraction_quality: 0.25,
  perspective_clarity: 0.20,
} as const;

export function calculateConfidence(breakdown: Omit<ConfidenceBreakdown, 'total'>): number {
  return (
    breakdown.vector_similarity * CONFIDENCE_WEIGHTS.vector_similarity +
    breakdown.source_authority * CONFIDENCE_WEIGHTS.source_authority +
    breakdown.extraction_quality * CONFIDENCE_WEIGHTS.extraction_quality +
    breakdown.perspective_clarity * CONFIDENCE_WEIGHTS.perspective_clarity
  );
}

export function getConfidenceLevel(confidence: number): 'high' | 'medium' | 'low' {
  if (confidence >= 0.80) return 'high';
  if (confidence >= 0.60) return 'medium';
  return 'low';
}

export function getPerspectiveColor(perspective: PerspectiveType): string {
  const colors: Record<PerspectiveType, string> = {
    pro: 'var(--color-success, #22c55e)',
    con: 'var(--color-error, #ef4444)',
    neutral: 'var(--color-info, #3b82f6)',
    viewpoint_a: 'var(--color-primary, #2563eb)',
    viewpoint_b: 'var(--color-secondary, #10b981)',
    unclassified: 'var(--color-text-tertiary, #94a3b8)',
  };
  return colors[perspective];
}

export function getPerspectiveLabel(perspective: PerspectiveType): string {
  const labels: Record<PerspectiveType, string> = {
    pro: 'Supporting',
    con: 'Opposing',
    neutral: 'Neutral',
    viewpoint_a: 'Viewpoint A',
    viewpoint_b: 'Viewpoint B',
    unclassified: 'Unclassified',
  };
  return labels[perspective];
}

"""
Data Models for Multi-Perspective Intelligence System

This module defines the core data structures for perspective analysis.
All models are designed to integrate seamlessly with existing ChromaDB infrastructure.

Key Design Decisions:
1. Lightweight metadata that can be stored in ChromaDB's existing schema
2. No schema changes required - uses existing metadata dictionary
3. Type-safe with Literal types for constrained values
4. Purely statistical confidence scoring (no LLM judgment)
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union


class PerspectiveType(str, Enum):
    """Perspective classification types for content analysis."""

    PRO = "pro"
    CON = "con"
    NEUTRAL = "neutral"
    VIEWPOINT_A = "viewpoint_a"
    VIEWPOINT_B = "viewpoint_b"
    UNCLASSIFIED = "unclassified"


class StanceType(str, Enum):
    """Stance types indicating the tone of the content."""

    SUPPORTIVE = "supportive"
    CRITICAL = "critical"
    SKEPTICAL = "skeptical"
    NEUTRAL = "neutral"


class SourceType(str, Enum):
    """Source types for authority scoring."""

    ARXIV = "arxiv"
    YOUTUBE = "youtube"
    YOUTUBE_VERIFIED = "youtube_verified"
    PDF = "pdf"
    PDF_ACADEMIC = "pdf_academic"
    WEB = "web"
    CODE = "code"
    AUDIO = "audio"
    VIDEO = "video"
    UNKNOWN = "unknown"


class DomainStatus(str, Enum):
    """Status of domain learning process."""

    REQUESTED = "requested"
    LEARNING = "learning"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    ERROR = "error"


class SourceStatus(str, Enum):
    """Status of individual sources within a domain."""

    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    INGESTED = "ingested"
    REJECTED = "rejected"
    ERROR = "error"


@dataclass
class PerspectiveMetadata:
    """
    Lightweight metadata for ChromaDB integration.

    Designed to be stored in existing ChromaDB metadata dictionary.
    No schema changes required - just add these fields to chunk metadata.

    Attributes:
        perspective_type: Classification of the chunk's perspective
        stance: The tone/attitude of the content
        confidence_extraction: LLM confidence in classification (0.0-1.0)
        domain_tags: List of domain categories this chunk belongs to
        topics: Specific topics within the domain
        chunk_id: Unique identifier for this chunk
        source_type: Type of source (arxiv, youtube, pdf, etc.)
        conflicts_with: List of chunk IDs that contradict this chunk
        supports: List of chunk IDs that support this chunk
        processed_at: Timestamp when perspective was extracted
        version: Schema version for future migrations
    """

    perspective_type: str
    stance: str
    confidence_extraction: float
    domain_tags: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    chunk_id: str = ""
    source_type: str = "unknown"
    conflicts_with: List[str] = field(default_factory=list)
    supports: List[str] = field(default_factory=list)
    processed_at: str = field(default_factory=lambda: datetime.now().isoformat())
    version: str = "1.0"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for ChromaDB metadata storage."""
        return {
            "perspective_type": self.perspective_type,
            "stance": self.stance,
            "confidence_extraction": self.confidence_extraction,
            "domain_tags": ",".join(self.domain_tags) if self.domain_tags else "",
            "topics": ",".join(self.topics) if self.topics else "",
            "chunk_id": self.chunk_id,
            "source_type": self.source_type,
            "conflicts_with": ",".join(self.conflicts_with)
            if self.conflicts_with
            else "",
            "supports": ",".join(self.supports) if self.supports else "",
            "perspective_processed_at": self.processed_at,
            "perspective_version": self.version,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PerspectiveMetadata":
        """Create from ChromaDB metadata dictionary."""

        def parse_list(value: str) -> List[str]:
            if not value:
                return []
            return [v.strip() for v in value.split(",") if v.strip()]

        return cls(
            perspective_type=data.get(
                "perspective_type", PerspectiveType.UNCLASSIFIED.value
            ),
            stance=data.get("stance", StanceType.NEUTRAL.value),
            confidence_extraction=float(data.get("confidence_extraction", 0.0)),
            domain_tags=parse_list(data.get("domain_tags", "")),
            topics=parse_list(data.get("topics", "")),
            chunk_id=data.get("chunk_id", ""),
            source_type=data.get("source_type", "unknown"),
            conflicts_with=parse_list(data.get("conflicts_with", "")),
            supports=parse_list(data.get("supports", "")),
            processed_at=data.get(
                "perspective_processed_at", datetime.now().isoformat()
            ),
            version=data.get("perspective_version", "1.0"),
        )

    @classmethod
    def unclassified(cls, chunk_id: str = "") -> "PerspectiveMetadata":
        """Create default unclassified metadata for existing chunks."""
        return cls(
            perspective_type=PerspectiveType.UNCLASSIFIED.value,
            stance=StanceType.NEUTRAL.value,
            confidence_extraction=0.0,
            chunk_id=chunk_id,
        )


@dataclass
class SourceAuthority:
    """
    Pre-computed source quality scores.

    Purely statistical - no LLM involvement in scoring.
    Based on venue/channel reputation and content type.

    Authority scores determine the weight given to different sources
    in confidence calculations.
    """

    BASE_SCORES: Dict[str, float] = field(
        default_factory=lambda: {
            SourceType.ARXIV.value: 0.90,
            SourceType.YOUTUBE.value: 0.60,
            SourceType.YOUTUBE_VERIFIED.value: 0.75,
            SourceType.PDF.value: 0.70,
            SourceType.PDF_ACADEMIC.value: 0.80,
            SourceType.WEB.value: 0.50,
            SourceType.CODE.value: 0.65,
            SourceType.AUDIO.value: 0.55,
            SourceType.VIDEO.value: 0.55,
            SourceType.UNKNOWN.value: 0.50,
        }
    )

    MULTIPLIERS: Dict[str, float] = field(
        default_factory=lambda: {
            "arxiv_top_tier": 1.1,  # NeurIPS, ICML, etc.
            "arxiv_highly_cited": 1.05,
            "youtube_verified_educational": 1.3,
            "youtube_verified_expert": 1.2,
            "youtube_popular_unverified": 0.8,
            "pdf_academic_publisher": 1.3,
            "pdf_self_published": 0.7,
            "web_wikipedia": 0.75,
            "web_blog": 0.6,
        }
    )

    @classmethod
    def score(
        cls,
        source_type: str,
        citation_count: int = 0,
        is_verified: bool = False,
        is_educational: bool = False,
        publisher_type: Optional[str] = None,
        **kwargs,
    ) -> float:
        """
        Calculate authority score for a source.

        Args:
            source_type: Type of source (arxiv, youtube, pdf, etc.)
            citation_count: Number of citations (for academic sources)
            is_verified: Whether the source/creator is verified
            is_educational: Whether the content is educational
            publisher_type: Type of publisher (academic, self_published, etc.)
            **kwargs: Additional factors for future extensions

        Returns:
            Authority score between 0.0 and 1.0

        Formula:
            base_score * multipliers (capped at 1.0)
        """
        instance = cls()

        base = instance.BASE_SCORES.get(source_type, 0.50)

        multiplier = 1.0

        if source_type == SourceType.ARXIV.value:
            if citation_count >= 100:
                multiplier *= instance.MULTIPLIERS.get("arxiv_highly_cited", 1.05)
            if publisher_type == "top_tier":
                multiplier *= instance.MULTIPLIERS.get("arxiv_top_tier", 1.1)

        elif source_type in [
            SourceType.YOUTUBE.value,
            SourceType.YOUTUBE_VERIFIED.value,
        ]:
            if is_verified and is_educational:
                multiplier *= instance.MULTIPLIERS.get(
                    "youtube_verified_educational", 1.3
                )
            elif is_verified:
                multiplier *= instance.MULTIPLIERS.get("youtube_verified_expert", 1.2)
            elif not is_verified:
                multiplier *= instance.MULTIPLIERS.get(
                    "youtube_popular_unverified", 0.8
                )

        elif source_type in [SourceType.PDF.value, SourceType.PDF_ACADEMIC.value]:
            if publisher_type == "academic":
                multiplier *= instance.MULTIPLIERS.get("pdf_academic_publisher", 1.3)
            elif publisher_type == "self_published":
                multiplier *= instance.MULTIPLIERS.get("pdf_self_published", 0.7)

        final_score = base * multiplier

        return min(1.0, max(0.0, final_score))

    @classmethod
    def detect_source_type(
        cls, source_path: str, metadata: Optional[Dict] = None
    ) -> str:
        """
        Auto-detect source type from path and metadata.

        Args:
            source_path: File path or URL
            metadata: Optional metadata with source hints

        Returns:
            Detected source type string
        """
        if metadata:
            explicit_type = metadata.get("source_type", "")
            if explicit_type:
                return explicit_type

        path_lower = source_path.lower()

        if "arxiv.org" in path_lower:
            return SourceType.ARXIV.value
        elif "youtube.com" in path_lower or "youtu.be" in path_lower:
            if metadata and metadata.get("channel_verified"):
                return SourceType.YOUTUBE_VERIFIED.value
            return SourceType.YOUTUBE.value
        elif path_lower.endswith(".pdf"):
            if metadata and metadata.get("publisher_type") == "academic":
                return SourceType.PDF_ACADEMIC.value
            return SourceType.PDF.value
        elif path_lower.startswith(("http://", "https://")):
            return SourceType.WEB.value
        elif any(path_lower.endswith(ext) for ext in [".mp3", ".wav", ".m4a", ".flac"]):
            return SourceType.AUDIO.value
        elif any(path_lower.endswith(ext) for ext in [".mp4", ".avi", ".mkv", ".mov"]):
            return SourceType.VIDEO.value
        elif any(path_lower.endswith(ext) for ext in [".py", ".js", ".ts", ".java"]):
            return SourceType.CODE.value

        return SourceType.UNKNOWN.value


@dataclass
class ConflictCluster:
    """
    Represents a cluster of conflicting perspectives on a topic.

    A conflict cluster groups chunks with opposing perspectives
    (pro/con) on the same topic, enabling balanced presentation.

    Attributes:
        cluster_id: Unique identifier for this conflict
        topic: The topic being debated
        domain: Domain this conflict belongs to
        pro_chunks: Chunk IDs supporting the position
        con_chunks: Chunk IDs opposing the position
        neutral_chunks: Chunk IDs with neutral perspective
        pro_strength: Aggregate confidence of pro arguments
        con_strength: Aggregate confidence of con arguments
        consensus_score: 0 = total conflict, 1 = agreement
        created_at: When this cluster was identified
        last_updated: When cluster was last modified
        access_count: How often this conflict is referenced
    """

    cluster_id: str
    topic: str
    domain: str
    pro_chunks: List[str] = field(default_factory=list)
    con_chunks: List[str] = field(default_factory=list)
    neutral_chunks: List[str] = field(default_factory=list)
    pro_strength: float = 0.0
    con_strength: float = 0.0
    consensus_score: float = 0.5
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())
    access_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "cluster_id": self.cluster_id,
            "topic": self.topic,
            "domain": self.domain,
            "pro_chunks": self.pro_chunks,
            "con_chunks": self.con_chunks,
            "neutral_chunks": self.neutral_chunks,
            "pro_strength": self.pro_strength,
            "con_strength": self.con_strength,
            "consensus_score": self.consensus_score,
            "created_at": self.created_at,
            "last_updated": self.last_updated,
            "access_count": self.access_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConflictCluster":
        """Create from dictionary."""
        return cls(
            cluster_id=data.get("cluster_id", ""),
            topic=data.get("topic", ""),
            domain=data.get("domain", ""),
            pro_chunks=data.get("pro_chunks", []),
            con_chunks=data.get("con_chunks", []),
            neutral_chunks=data.get("neutral_chunks", []),
            pro_strength=data.get("pro_strength", 0.0),
            con_strength=data.get("con_strength", 0.0),
            consensus_score=data.get("consensus_score", 0.5),
            created_at=data.get("created_at", datetime.now().isoformat()),
            last_updated=data.get("last_updated", datetime.now().isoformat()),
            access_count=data.get("access_count", 0),
        )

    def calculate_consensus(self) -> float:
        """
        Calculate consensus score based on perspective strengths.

        Returns:
            Score between 0.0 (total conflict) and 1.0 (agreement)

        Formula:
            consensus = 1 - abs(pro_strength - con_strength) / (pro_strength + con_strength)
        """
        if self.pro_strength == 0 and self.con_strength == 0:
            return 1.0

        total = self.pro_strength + self.con_strength
        if total == 0:
            return 1.0

        difference = abs(self.pro_strength - self.con_strength)
        self.consensus_score = 1.0 - (difference / total)

        return self.consensus_score


@dataclass
class DomainSource:
    """
    Represents a source within a domain for active learning.

    Attributes:
        source_id: Unique identifier
        source_type: Type of source (arxiv, youtube, pdf)
        url_or_path: URL or file path
        title: Human-readable title
        author_or_channel: Author name or YouTube channel
        quality_score: Pre-computed authority score
        status: Current status (pending, approved, ingested, etc.)
        added_at: When source was added
        approved_by: User who approved (for audit)
        chunks_created: Number of chunks created from this source
        perspective_breakdown: Count by perspective type
    """

    source_id: str
    source_type: str
    url_or_path: str
    title: str
    author_or_channel: str = "Unknown"
    quality_score: float = 0.5
    status: str = SourceStatus.PENDING_APPROVAL.value
    added_at: str = field(default_factory=lambda: datetime.now().isoformat())
    approved_by: Optional[str] = None
    chunks_created: int = 0
    perspective_breakdown: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for YAML serialization."""
        return {
            "id": self.source_id,
            "type": self.source_type,
            "url_or_path": self.url_or_path,
            "title": self.title,
            "author_or_channel": self.author_or_channel,
            "quality_score": self.quality_score,
            "status": self.status,
            "added_at": self.added_at,
            "approved_by": self.approved_by,
            "chunks_created": self.chunks_created,
            "perspective_breakdown": self.perspective_breakdown,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DomainSource":
        """Create from dictionary."""
        return cls(
            source_id=data.get("id", data.get("source_id", "")),
            source_type=data.get("type", data.get("source_type", "unknown")),
            url_or_path=data.get("url_or_path", ""),
            title=data.get("title", "Unknown"),
            author_or_channel=data.get("author_or_channel", "Unknown"),
            quality_score=data.get("quality_score", 0.5),
            status=data.get("status", SourceStatus.PENDING_APPROVAL.value),
            added_at=data.get("added_at", datetime.now().isoformat()),
            approved_by=data.get("approved_by"),
            chunks_created=data.get("chunks_created", 0),
            perspective_breakdown=data.get("perspective_breakdown", {}),
        )


@dataclass
class DomainConfig:
    """
    Configuration for a knowledge domain.

    Stored as YAML file in data/domains/{domain_id}.yaml

    Attributes:
        domain_id: Unique identifier
        name: Human-readable name
        description: Domain description
        status: Current status (requested, learning, active, etc.)
        learned_at: When domain learning completed
        sources: List of sources in this domain
        total_chunks: Total number of chunks
        perspectives_count: Count by perspective type
        conflict_clusters: Number of identified debates
        tags: Domain tags for categorization
        dependencies: Related domains
        created_at: When domain was created
        updated_at: When domain was last updated
    """

    domain_id: str
    name: str
    description: str = ""
    status: str = DomainStatus.REQUESTED.value
    learned_at: Optional[str] = None
    sources: List[DomainSource] = field(default_factory=list)
    total_chunks: int = 0
    perspectives_count: Dict[str, int] = field(default_factory=dict)
    conflict_clusters: int = 0
    tags: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for YAML serialization."""
        return {
            "domain_id": self.domain_id,
            "name": self.name,
            "description": self.description,
            "status": self.status,
            "learned_at": self.learned_at,
            "sources": [s.to_dict() for s in self.sources],
            "total_chunks": self.total_chunks,
            "perspectives": self.perspectives_count,
            "conflict_clusters": self.conflict_clusters,
            "tags": self.tags,
            "dependencies": self.dependencies,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DomainConfig":
        """Create from dictionary."""
        sources = [
            DomainSource.from_dict(s) if isinstance(s, dict) else s
            for s in data.get("sources", [])
        ]

        return cls(
            domain_id=data.get("domain_id", data.get("id", "")),
            name=data.get("name", ""),
            description=data.get("description", ""),
            status=data.get("status", DomainStatus.REQUESTED.value),
            learned_at=data.get("learned_at"),
            sources=sources,
            total_chunks=data.get("total_chunks", 0),
            perspectives_count=data.get(
                "perspectives", data.get("perspectives_count", {})
            ),
            conflict_clusters=data.get("conflict_clusters", 0),
            tags=data.get("tags", []),
            dependencies=data.get("dependencies", []),
            created_at=data.get("created_at", datetime.now().isoformat()),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
        )

    @classmethod
    def create_new(
        cls, domain_id: str, name: str, description: str = ""
    ) -> "DomainConfig":
        """Create a new domain configuration."""
        return cls(
            domain_id=domain_id.lower().replace(" ", "_"),
            name=name,
            description=description,
            status=DomainStatus.REQUESTED.value,
        )


@dataclass
class ExtractionResult:
    """
    Result of perspective extraction for a batch of chunks.

    Attributes:
        chunk_id: ID of the chunk
        perspective_type: Extracted perspective
        stance: Extracted stance
        confidence: LLM confidence in extraction
        domain_tags: Extracted domain tags
        topics: Extracted topics
        key_claims: Main assertions identified
        raw_response: Raw LLM response for debugging
        processing_time: Time taken for extraction
    """

    chunk_id: str
    perspective_type: str
    stance: str
    confidence: float
    domain_tags: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    key_claims: List[str] = field(default_factory=list)
    raw_response: str = ""
    processing_time: float = 0.0

    def to_metadata(self, source_type: str = "unknown") -> PerspectiveMetadata:
        """Convert to PerspectiveMetadata for storage."""
        return PerspectiveMetadata(
            perspective_type=self.perspective_type,
            stance=self.stance,
            confidence_extraction=self.confidence,
            domain_tags=self.domain_tags,
            topics=self.topics,
            chunk_id=self.chunk_id,
            source_type=source_type,
        )


@dataclass
class MultiPerspectiveResponse:
    """
    Response from multi-perspective chat query.

    Extends standard chat response with perspective breakdown.

    Attributes:
        question: Original question
        synthesis: Overall answer synthesizing perspectives
        perspectives: Chunks grouped by perspective type
        conflicts: Identified conflict clusters
        confidences: Confidence scores per perspective
        sources: All sources used
        metadata: Additional metadata
    """

    question: str
    synthesis: str
    perspectives: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)
    conflicts: List[ConflictCluster] = field(default_factory=list)
    confidences: Dict[str, float] = field(default_factory=dict)
    sources: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def has_conflicts(self) -> bool:
        """Check if any conflicts were detected."""
        return len(self.conflicts) > 0

    def get_dominant_perspective(self) -> str:
        """Get the perspective with highest confidence."""
        if not self.confidences:
            return PerspectiveType.NEUTRAL.value
        return max(self.confidences.items(), key=lambda x: x[1])[0]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response."""
        return {
            "question": self.question,
            "synthesis": self.synthesis,
            "perspectives": self.perspectives,
            "conflicts": [c.to_dict() for c in self.conflicts],
            "confidences": self.confidences,
            "sources": self.sources,
            "metadata": self.metadata,
            "has_conflicts": self.has_conflicts(),
            "dominant_perspective": self.get_dominant_perspective(),
        }

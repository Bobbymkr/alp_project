# ALP Phase 2: Discovery & API Integrations Specification

## Overview

Phase 2 implements the **Resource Discovery Layer** that finds learning resources from approved sources based on goal decomposition search queries.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Discovery Layer                               │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │ arXiv Client │    │ YouTube Client│    │ Podcast Client│       │
│  │              │    │              │    │              │       │
│  │ - Categories │    │ - Channels   │    │ - RSS Feeds  │       │
│  │ - Authors    │    │ - Playlists  │    │ - Search     │       │
│  │ - Search     │    │ - Search     │    │              │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│           │                  │                  │                  │
│           └──────────────────┼──────────────────┘                  │
│                              ▼                                       │
│                  ┌──────────────────────┐                           │
│                  │   ResourceFinder     │                           │
│                  │   (Orchestrator)     │                           │
│                  └──────────────────────┘                           │
│                              │                                       │
│                              ▼                                       │
│                  ┌──────────────────────┐                           │
│                  │   QueueManager       │                           │
│                  │   (Phase 1 ✅)       │                           │
│                  └──────────────────────┘                           │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Components

### 1. ArXivClient

**Purpose**: Search and retrieve academic papers from arXiv.

**Features**:
- Search by category (e.g., `cs.AI`, `q-fin.GN`)
- Search by author
- Full-text search across abstracts
- Download PDF metadata (not full PDFs)
- Rate limiting (3 requests/second)

**API**: Uses `arxiv` Python library (free, no API key needed)

```python
class ArxivClient:
    """ArXiv API client for paper discovery."""
    
    def search_by_category(self, category: str, max_results: int = 20) -> List[ArxivResource]
    def search_by_author(self, author: str, max_results: int = 20) -> List[ArxivResource]
    def search_by_query(self, query: str, max_results: int = 20) -> List[ArxivResource]
    def get_paper_details(self, paper_id: str) -> ArxivResource
```

### 2. YouTubeClient

**Purpose**: Discover videos from YouTube channels and playlists.

**Features**:
- Search by channel
- Search by playlist
- Full-text search
- Video metadata retrieval
- Transcript extraction (via youtube-transcript-api)

**API**: Requires YouTube Data API v3 key (free tier: 10,000 units/day)

```python
class YouTubeClient:
    """YouTube Data API v3 client."""
    
    def __init__(self, api_key: str = None)
    def search_videos(self, query: str, max_results: int = 20) -> List[YouTubeResource]
    def get_channel_videos(self, channel_id: str, max_results: int = 50) -> List[YouTubeResource]
    def get_playlist_videos(self, playlist_id: str, max_results: int = 50) -> List[YouTubeResource]
    def get_video_transcript(self, video_id: str) -> Optional[str]
```

### 3. PodcastClient

**Purpose**: Discover podcast episodes from RSS feeds.

**Features**:
- Parse RSS feeds
- Search episodes by keyword
- Episode metadata retrieval
- Audio URL extraction

**API**: Uses `feedparser` (free, no API key needed)

```python
class PodcastClient:
    """Podcast RSS client."""
    
    def parse_feed(self, rss_url: str) -> PodcastFeed
    def search_episodes(self, rss_url: str, query: str) -> List[PodcastEpisode]
    def get_episode_metadata(self, episode_url: str) -> PodcastEpisode
```

### 4. ResourceFinder (Orchestrator)

**Purpose**: Unified discovery interface that coordinates all clients.

```python
class ResourceFinder:
    """Unified resource discovery orchestrator."""
    
    def __init__(
        self,
        arxiv_client: ArxivClient,
        youtube_client: YouTubeClient,
        podcast_client: PodcastClient,
        source_manager: SourceManager,
    )
    
    async def discover_for_goal(self, goal: Goal) -> List[DiscoveredResource]
    async def discover_for_queries(
        self,
        queries: List[str],
        source_types: List[SourceType] = None,
    ) -> List[DiscoveredResource]
```

---

## Data Models

### DiscoveredResource (Extended)

```python
@dataclass
class DiscoveredResource:
    """Resource discovered during discovery phase."""
    
    id: str
    source_type: SourceType          # youtube, arxiv, podcast, etc.
    title: str                       # Resource title
    url: str                         # Link to resource
    author_or_channel: str            # Creator/channel name
    
    # Discovery metadata
    relevance_score: float           # 0-1, how relevant to goal
    discovered_at: datetime
    from_approved_source: bool       # Was it from an approved source?
    approved_source_id: Optional[str]
    
    # Content metadata
    published_date: Optional[datetime]
    duration_seconds: Optional[int]  # For video/audio
    description: Optional[str]
    thumbnail_url: Optional[str]
```

### SourceType Enum (Extended)

```python
class SourceType(str, enum.Enum):
    ARXIV_CATEGORY = "arxiv_category"
    ARXIV_AUTHOR = "arxiv_author"
    YOUTUBE_CHANNEL = "youtube_channel"
    YOUTUBE_PLAYLIST = "youtube_playlist"
    PODCAST_RSS = "podcast_rss"
    BLOG_RSS = "blog_rss"
    WEB_DOMAIN = "web_domain"
    MANUAL_UPLOAD = "manual_upload"
```

---

## Configuration

```yaml
learning:
  discovery:
    arxiv:
      enabled: true
      rate_limit_rps: 3
      categories:
        - cs.AI
        - cs.LG
        - q-fin.GN
        - stat.ML
    
    youtube:
      enabled: true
      api_key: ${YOUTUBE_API_KEY}  # Set via env var
      max_results_per_query: 20
    
    podcasts:
      enabled: true
      cache_ttl_hours: 24
    
    web:
      enabled: false  # Phase 3
      timeout_seconds: 30
```

---

## Discovery Workflow

```
1. Goal Created
   │
   ▼
2. GoalDecomposer generates search queries
   │
   ▼
3. ResourceFinder receives queries
   │
   ▼
4. For each query:
   │  a. Check which source types are approved
   │  b. Call appropriate client(s)
   │  c. Filter results by relevance score
   │  d. Deduplicate results
   │
   ▼
5. For each discovered resource:
   │  a. Check if from approved source
   │  b. If auto_learn=True → auto-approve
   │  c. Else → add to pending queue
   │
   ▼
6. QueueManager processes (Phase 1 ✅)
```

---

## Error Handling

| Error Type | Handling |
|------------|----------|
| Rate limit exceeded | Backoff + retry with exponential delay |
| API key invalid | Log error, skip source type |
| Network timeout | Retry 3 times, then skip |
| No results found | Log info, continue to next query |
| Invalid source | Log warning, skip |

---

## Dependencies

```txt
# Phase 2 - Discovery
arxiv>=2.0.0
google-api-python-client>=2.0.0
youtube-transcript-api>=0.6.0
feedparser>=6.0.0
pytube>=15.0.0
```

---

## File Structure

```
src/learning/
├── __init__.py
├── models.py                    # ✅ Phase 1
├── database.py                  # ✅ Phase 1
├── goal_engine.py              # ✅ Phase 1
├── goal_decomposer.py          # ✅ Phase 1
├── source_manager.py           # ✅ Phase 1
├── queue_manager.py            # ✅ Phase 1
├── learning_processor.py       # ✅ Phase 1
├── evaluator.py                # ✅ Phase 1
├── cli.py                     # ✅ Phase 1
│
├── discovery/                  # NEW - Phase 2
│   ├── __init__.py
│   ├── base.py                # Base client class
│   ├── arxiv_client.py        # ArXiv API
│   ├── youtube_client.py       # YouTube Data API
│   ├── podcast_client.py      # RSS parsing
│   ├── web_scraper.py        # (Phase 3)
│   └── resource_finder.py    # Orchestrator
│
├── transcription/              # NEW - Phase 3
│   └── whisper_transcriber.py
│
└── extraction/                 # NEW - Phase 3
    └── actionable_extractor.py
```

---

## Testing Strategy

```python
# tests/learning/discovery/
# ├── test_arxiv_client.py      # Mock arXiv API
# ├── test_youtube_client.py    # Mock YouTube API
# ├── test_podcast_client.py    # Mock RSS feeds
# └── test_resource_finder.py   # Integration tests
```

---

## Implementation Order

1. **Week 1**: ArXivClient + basic ResourceFinder
2. **Week 2**: YouTubeClient + transcript support
3. **Week 3**: PodcastClient + RSS parsing
4. **Week 4**: Integration testing + bug fixes

---

## Success Criteria

- [ ] ArXivClient can search by category, author, and query
- [ ] YouTubeClient can search channels and playlists
- [ ] PodcastClient can parse RSS feeds
- [ ] ResourceFinder orchestrates all clients
- [ ] Discovered resources flow to QueueManager
- [ ] Auto-approval works for approved sources
- [ ] All tests pass (target: 61 → 80+ tests)

---

## Notes

- All API clients are **async-first** for performance
- Rate limiting built into each client
- Graceful degradation if API unavailable
- Source trust scores influence relevance scoring
- Deduplication prevents duplicate resources

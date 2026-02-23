"""
Web Scraper Module - Curated Web Content Extraction

This module scrapes and extracts content from web sources:
- Blog posts and articles
- Documentation
- News sites
- Educational platforms

Integrates with the learning processor pipeline.

Usage:
    from src.learning.scraping import WebScraper, ScrapedContent

    scraper = WebScraper(config)
    content = await scraper.scrape_url("https://example.com/article")
"""

import logging
import re
import asyncio
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from urllib.parse import urlparse, urljoin
from enum import Enum

logger = logging.getLogger(__name__)


class ScrapingError(Exception):
    """Raised when scraping fails."""

    pass


class ContentQuality(Enum):
    """Quality assessment of scraped content."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    FAILED = "failed"


@dataclass
class ScrapedContent:
    """Content scraped from a web page."""

    url: str
    title: str
    text: str
    html: Optional[str] = None
    author: Optional[str] = None
    publish_date: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    links: List[str] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    quality: ContentQuality = ContentQuality.MEDIUM
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "title": self.title,
            "text": self.text,
            "author": self.author,
            "publish_date": self.publish_date,
            "metadata": self.metadata,
            "links": self.links,
            "quality": self.quality.value,
            "error": self.error,
        }


class WebScraper:
    """
    Web scraper for extracting content from various web sources.

    Features:
    - Multiple parsing strategies
    - Metadata extraction
    - Link/image extraction
    - Quality assessment
    - Rate limiting
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize web scraper.

        Args:
            config: Configuration dict with keys:
                - timeout: request timeout in seconds
                - max_retries: maximum retry attempts
                - user_agent: custom user agent
                - max_content_length: max text length
                - extract_images: whether to extract images
                - rate_limit_delay: delay between requests
        """
        self.config = config or {}
        self.timeout = self.config.get("timeout", 30)
        self.max_retries = self.config.get("max_retries", 3)
        self.user_agent = self.config.get(
            "user_agent", "ALP/1.0 (Autonomous Learning Partner)"
        )
        self.max_content_length = self.config.get("max_content_length", 50000)
        self.extract_images = self.config.get("extract_images", False)
        self.rate_limit_delay = self.config.get("rate_limit_delay", 1.0)

        self._session = None
        self._bs4_available = None
        self._traversed_urls: Set[str] = set()

    def _check_bs4_available(self) -> bool:
        """Check if BeautifulSoup4 is available."""
        if self._bs4_available is None:
            try:
                from bs4 import BeautifulSoup

                self._bs4_available = True
            except ImportError:
                self._bs4_available = False
                logger.warning("beautifulsoup4 not installed. Using fallback parsing.")
        return self._bs4_available

    async def _get_session(self):
        """Get or create aiohttp session."""
        if self._session is None:
            import aiohttp

            self._session = aiohttp.ClientSession(
                headers={"User-Agent": self.user_agent},
                timeout=aiohttp.ClientTimeout(total=self.timeout),
            )
        return self._session

    async def scrape_url(
        self,
        url: str,
        extract_links: bool = True,
    ) -> ScrapedContent:
        """
        Scrape content from a URL.

        Args:
            url: URL to scrape
            extract_links: Whether to extract links

        Returns:
            ScrapedContent
        """
        # Check if already traversed
        if url in self._traversed_urls:
            logger.debug(f"Already traversed: {url}")

        self._traversed_urls.add(url)

        for attempt in range(self.max_retries):
            try:
                return await self._scrape_single(url, extract_links)
            except Exception as e:
                logger.warning(f"Attempt {attempt + 1} failed for {url}: {e}")
                if attempt == self.max_retries - 1:
                    return ScrapedContent(
                        url=url,
                        title="",
                        text="",
                        quality=ContentQuality.FAILED,
                        error=str(e),
                    )
                await asyncio.sleep(1 * (attempt + 1))

        return ScrapedContent(
            url=url,
            title="",
            text="",
            quality=ContentQuality.FAILED,
            error="Max retries exceeded",
        )

    async def _scrape_single(
        self,
        url: str,
        extract_links: bool,
    ) -> ScrapedContent:
        """Scrape a single URL."""
        session = await self._get_session()

        async with session.get(url) as response:
            if response.status != 200:
                raise ScrapingError(f"HTTP {response.status}")

            html = await response.text()

            # Determine content type
            content_type = response.headers.get("Content-Type", "")

            # Parse HTML
            if self._check_bs4_available():
                from bs4 import BeautifulSoup

                soup = BeautifulSoup(html, "html.parser")

                # Extract components
                title = self._extract_title(soup)
                text = self._extract_text(soup)
                author = self._extract_author(soup, html)
                publish_date = self._extract_date(soup, html)
                metadata = self._extract_metadata(soup, html)

                links = []
                if extract_links:
                    links = self._extract_links(soup, url)

                images = []
                if self.extract_images:
                    images = self._extract_images(soup, url)

                quality = self._assess_quality(text, len(html))

            else:
                # Fallback parsing
                title = self._extract_title_fallback(html)
                text = self._extract_text_fallback(html)
                author = None
                publish_date = None
                metadata = {}
                links = []
                images = []
                quality = ContentQuality.MEDIUM

            # Truncate if needed
            if len(text) > self.max_content_length:
                text = text[: self.max_content_length] + "..."

            return ScrapedContent(
                url=url,
                title=title,
                text=text,
                html=html[:10000] if html else None,
                author=author,
                publish_date=publish_date,
                metadata=metadata,
                links=links,
                images=images,
                quality=quality,
            )

    def _extract_title(self, soup) -> str:
        """Extract title from soup."""
        # Try multiple methods
        if soup.title:
            return soup.title.string or ""

        h1 = soup.find("h1")
        if h1:
            return h1.get_text(strip=True)

        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            return og_title["content"]

        return ""

    def _extract_text(self, soup) -> str:
        """Extract main text content."""
        # Remove script and style elements
        for element in soup(["script", "style", "nav", "header", "footer"]):
            element.decompose()

        # Try to find main content
        main = (
            soup.find("main")
            or soup.find("article")
            or soup.find("div", class_=re.compile(r"content|article|post"))
        )

        if main:
            text = main.get_text(separator="\n", strip=True)
        else:
            text = soup.get_text(separator="\n", strip=True)

        # Clean up whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = text.strip()

        return text

    def _extract_author(self, soup, html: str) -> Optional[str]:
        """Extract author information."""
        # Meta tags
        author_meta = (
            soup.find("meta", attrs={"name": "author"})
            or soup.find("meta", property="article:author")
            or soup.find("meta", attrs={"name": "twitter:creator"})
        )
        if author_meta and author_meta.get("content"):
            return author_meta["content"]

        # JSON-LD
        json_ld = soup.find("script", type="application/ld+json")
        if json_ld:
            try:
                import json

                data = json.loads(json_ld.string)
                if isinstance(data, dict):
                    return data.get("author", {}).get("name")
                elif isinstance(data, list):
                    for item in data:
                        if item.get("author"):
                            return item["author"].get("name")
            except:
                pass

        return None

    def _extract_date(self, soup, html: str) -> Optional[str]:
        """Extract publication date."""
        # Meta tags
        date_meta = (
            soup.find("meta", property="article:published_time")
            or soup.find("meta", attrs={"name": "date"})
            or soup.find("meta", attrs={"name": "pubdate"})
            or soup.find("time")
        )
        if date_meta:
            content = (
                date_meta.get("content")
                or date_meta.get("datetime")
                or date_meta.get_text(strip=True)
            )
            if content:
                return content

        return None

    def _extract_metadata(self, soup, html: str) -> Dict[str, Any]:
        """Extract metadata."""
        metadata = {}

        # Meta description
        desc = soup.find("meta", attrs={"name": "description"})
        if desc and desc.get("content"):
            metadata["description"] = desc["content"]

        # OG tags
        og_tags = ["title", "description", "image", "url"]
        for tag in og_tags:
            og = soup.find("meta", property=f"og:{tag}")
            if og and og.get("content"):
                metadata[f"og_{tag}"] = og["content"]

        # Keywords
        keywords = soup.find("meta", attrs={"name": "keywords"})
        if keywords and keywords.get("content"):
            metadata["keywords"] = keywords["content"]

        return metadata

    def _extract_links(self, soup, base_url: str) -> List[str]:
        """Extract relevant links."""
        links = []

        for a in soup.find_all("a", href=True):
            href = a["href"]

            # Make absolute
            full_url = urljoin(base_url, href)

            # Filter out irrelevant links
            if self._is_relevant_link(full_url):
                links.append(full_url)

        return list(set(links))[:50]  # Limit to 50

    def _extract_images(self, soup, base_url: str) -> List[str]:
        """Extract image URLs."""
        images = []

        for img in soup.find_all("img", src=True):
            src = img["src"]
            full_url = urljoin(base_url, src)
            images.append(full_url)

        return list(set(images))[:20]

    def _is_relevant_link(self, url: str) -> bool:
        """Check if link is relevant for learning."""
        parsed = urlparse(url)
        path = parsed.path.lower()

        # Exclude common non-content paths
        excluded = ["/tag/", "/category/", "/author/", "/archive/", "/search"]

        for ex in excluded:
            if ex in path:
                return False

        return True

    def _assess_quality(self, text: str, html_length: int) -> ContentQuality:
        """Assess content quality."""
        if not text:
            return ContentQuality.FAILED

        # Check text density
        text_ratio = len(text) / max(html_length, 1)

        if text_ratio < 0.05:
            return ContentQuality.LOW
        elif text_ratio < 0.15:
            return ContentQuality.MEDIUM
        else:
            return ContentQuality.HIGH

    def _extract_title_fallback(self, html: str) -> str:
        """Extract title without BeautifulSoup."""
        match = re.search(r"<title>(.*?)</title>", html, re.I)
        if match:
            return match.group(1).strip()
        return ""

    def _extract_text_fallback(self, html: str) -> str:
        """Extract text without BeautifulSoup."""
        # Remove scripts and styles
        text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.I | re.S)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.I | re.S)

        # Remove HTML tags
        text = re.sub(r"<[^>]+>", " ", text)

        # Decode HTML entities
        import html

        text = html.unescape(text)

        # Clean whitespace
        text = re.sub(r"\s+", " ", text).strip()

        return text

    async def scrape_multiple(
        self,
        urls: List[str],
        max_concurrent: int = 3,
    ) -> List[ScrapedContent]:
        """
        Scrape multiple URLs.

        Args:
            urls: List of URLs to scrape
            max_concurrent: Max concurrent requests

        Returns:
            List of ScrapedContent
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def scrape_with_limit(url: str) -> ScrapedContent:
            async with semaphore:
                await asyncio.sleep(self.rate_limit_delay)
                return await self.scrape_url(url)

        tasks = [scrape_with_limit(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        valid_results = []
        for r in results:
            if isinstance(r, ScrapedContent):
                valid_results.append(r)
            elif isinstance(r, Exception):
                logger.error(f"Scraping failed: {r}")

        return valid_results

    async def scrape_with_crawl(
        self,
        start_url: str,
        max_pages: int = 5,
        max_depth: int = 2,
    ) -> List[ScrapedContent]:
        """
        Scrape a site with crawling.

        Args:
            start_url: Starting URL
            max_pages: Maximum pages to scrape
            max_depth: Maximum crawl depth

        Returns:
            List of ScrapedContent
        """
        results = []
        visited = set()
        queue = [(start_url, 0)]

        while queue and len(results) < max_pages:
            url, depth = queue.pop(0)

            if url in visited or depth > max_depth:
                continue

            visited.add(url)

            # Scrape this page
            content = await self.scrape_url(url)
            results.append(content)

            # Add links to queue if within depth limit
            if depth < max_depth and content.quality != ContentQuality.FAILED:
                for link in content.links[:10]:  # Limit links per page
                    if link not in visited:
                        queue.append((link, depth + 1))

            # Rate limit
            await asyncio.sleep(self.rate_limit_delay)

        return results

    async def close(self):
        """Close the session."""
        if self._session:
            await self._session.close()
            self._session = None


class RateLimitedScraper(WebScraper):
    """Web scraper with stricter rate limiting."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.requests_per_second = self.config.get("requests_per_second", 1)
        self._last_request_time = 0

    async def _get_session(self):
        session = await super()._get_session()

        # Apply rate limiting
        import time

        now = time.time()
        elapsed = now - self._last_request_time
        if elapsed < (1.0 / self.requests_per_second):
            await asyncio.sleep((1.0 / self.requests_per_second) - elapsed)

        self._last_request_time = time.time()
        return session

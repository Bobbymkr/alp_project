"""
ArXiv Discovery Client

Discovers academic papers from arXiv.org using the arXiv API.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
from urllib.parse import quote_plus

import aiohttp

from .base import (
    DiscoveryClientBase,
    DiscoveredResource,
    NetworkError,
    RateLimitError,
)
from src.source_taxonomy import ContentSourceType

logger = logging.getLogger(__name__)

ARXIV_API_URL = "http://export.arxiv.org/api/query"


@dataclass
class ArxivPaper:
    id: str
    title: str
    summary: str
    authors: List[str]
    published: datetime
    updated: datetime
    categories: List[str]
    primary_category: str
    pdf_url: str
    arxiv_url: str
    comment: Optional[str] = None
    journal_ref: Optional[str] = None
    doi: Optional[str] = None


class ArxivClient(DiscoveryClientBase):
    def __init__(
        self,
        rate_limit: float = 0.33,
        max_retries: int = 3,
        timeout: float = 30.0,
    ):
        super().__init__(
            rate_limit=rate_limit, max_retries=max_retries, timeout=timeout
        )
        self._session: Optional[aiohttp.ClientSession] = None

    @property
    def source_type(self) -> str:
        return "arxiv"

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    def _build_query(self, search_query: str, max_results: int = 20, **kwargs) -> str:
        params = {"search_query": search_query, "max_results": max_results, **kwargs}
        query_string = "&".join(f"{k}={quote_plus(str(v))}" for k, v in params.items())
        return f"{ARXIV_API_URL}?{query_string}"

    async def _fetch_feed(self, url: str) -> str:
        session = await self._get_session()

        async def _fetch():
            async with session.get(url) as response:
                if response.status != 200:
                    raise NetworkError(f"ArXiv API returned {response.status}")
                return await response.text()

        return await self._request_with_retry(_fetch)

    def _parse_datetime(self, date_str: str) -> datetime:
        try:
            return datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            try:
                return datetime.strptime(date_str[:10], "%Y-%m-%d")
            except ValueError:
                return datetime.now()

    def _text(self, element, tag: str) -> Optional[str]:
        """Get text from element, handling namespace."""
        found = element.find(f"atom:{tag}", {"atom": "http://www.w3.org/2005/Atom"})
        if found is not None:
            return found.text
        # Try without namespace
        found = element.find(tag)
        return found.text if found is not None else None

    def _attr(self, element, tag: str, attr: str) -> Optional[str]:
        """Get attribute from element."""
        found = element.find(f"atom:{tag}", {"atom": "http://www.w3.org/2005/Atom"})
        if found is not None:
            return found.get(attr)
        found = element.find(tag)
        return found.get(attr) if found is not None else None

    def _parse_feed(self, xml_content: str) -> List[ArxivPaper]:
        import xml.etree.ElementTree as ET

        papers = []

        try:
            root = ET.fromstring(xml_content)
        except ET.ParseError as e:
            logger.error(f"Failed to parse XML: {e}")
            return papers

        # Register namespace
        ns = {"atom": "http://www.w3.org/2005/Atom"}

        for entry in root.findall(".//atom:entry", ns):
            try:
                # Get ID
                arxiv_id = self._text(entry, "id") or ""
                paper_id = (
                    arxiv_id.split("/")[-1].replace("abs", "")
                    if arxiv_id
                    else "unknown"
                )

                # Get title
                title = self._text(entry, "title") or "Untitled"
                title = title.replace("\n", " ").strip()

                # Get summary
                summary = self._text(entry, "summary") or ""
                summary = summary.replace("\n", " ").strip()

                # Get authors
                authors = []
                for author in entry.findall(".//atom:author", ns):
                    name = self._text(author, "name")
                    if name:
                        authors.append(name.strip())

                # Get dates
                published_str = self._text(entry, "published")
                published = (
                    self._parse_datetime(published_str)
                    if published_str
                    else datetime.now()
                )

                updated_str = self._text(entry, "updated")
                updated = (
                    self._parse_datetime(updated_str) if updated_str else published
                )

                # Get categories
                categories = [
                    cat.get("term", "") for cat in entry.findall(".//atom:category", ns)
                ]
                categories = [c for c in categories if c]
                primary_cat = categories[0] if categories else "unknown"

                # Get links
                pdf_url = ""
                arxiv_url = ""
                for link in entry.findall("atom:link", ns):
                    if link.get("title") == "pdf":
                        pdf_url = link.get("href", "")
                    elif link.get("type") == "text/html":
                        arxiv_url = link.get("href", "")

                # Get optional fields
                comment = self._text(entry, "comment")
                journal_ref = self._text(entry, "journal_ref")
                doi = self._text(entry, "doi")

                papers.append(
                    ArxivPaper(
                        id=paper_id,
                        title=title,
                        summary=summary,
                        authors=authors,
                        published=published,
                        updated=updated,
                        categories=categories,
                        primary_category=primary_cat,
                        pdf_url=pdf_url,
                        arxiv_url=arxiv_url,
                        comment=comment,
                        journal_ref=journal_ref,
                        doi=doi,
                    )
                )

            except Exception as e:
                logger.warning(f"Failed to parse entry: {e}")
                continue

        return papers

    def _paper_to_resource(
        self, paper: ArxivPaper, relevance: float = 0.5
    ) -> DiscoveredResource:
        return DiscoveredResource(
            id=f"arxiv:{paper.id}",
            source_type=ContentSourceType.ARXIV.value,
            title=paper.title,
            url=paper.pdf_url or paper.arxiv_url,
            author_or_channel=", ".join(paper.authors[:3])
            if paper.authors
            else "Unknown",
            relevance_score=relevance,
            from_approved_source=False,
            published_date=paper.published,
            description=paper.summary[:500] if paper.summary else None,
        )

    async def search_by_category(
        self, category: str, max_results: int = 20, sort_by: str = "relevance"
    ) -> List[ArxivPaper]:
        url = self._build_query(
            f"cat:{category}", max_results=max_results, sortBy=sort_by
        )
        logger.info(f"Searching arXiv category: {category}")
        xml_content = await self._fetch_feed(url)
        papers = self._parse_feed(xml_content)
        logger.info(f"Found {len(papers)} papers in category {category}")
        return papers

    async def search_by_author(
        self, author: str, max_results: int = 20, sort_by: str = "submittedDate"
    ) -> List[ArxivPaper]:
        url = self._build_query(f"au:{author}", max_results=max_results, sortBy=sort_by)
        logger.info(f"Searching arXiv author: {author}")
        xml_content = await self._fetch_feed(url)
        papers = self._parse_feed(xml_content)
        logger.info(f"Found {len(papers)} papers by {author}")
        return papers

    async def search_by_query(
        self, query: str, max_results: int = 20, sort_by: str = "relevance"
    ) -> List[ArxivPaper]:
        url = self._build_query(f"all:{query}", max_results=max_results, sortBy=sort_by)
        logger.info(f"Searching arXiv: {query}")
        xml_content = await self._fetch_feed(url)
        papers = self._parse_feed(xml_content)
        logger.info(f"Found {len(papers)} papers for query: {query}")
        return papers

    async def get_paper(self, paper_id: str) -> Optional[ArxivPaper]:
        url = self._build_query(f"id:{paper_id}", max_results=1)
        xml_content = await self._fetch_feed(url)
        papers = self._parse_feed(xml_content)
        return papers[0] if papers else None

    async def close(self) -> None:
        await super().close()
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None


async def search_arxiv_papers(
    query: str, max_results: int = 20
) -> List[DiscoveredResource]:
    """Convenience function to search arXiv."""
    async with ArxivClient() as client:
        papers = await client.search_by_query(query, max_results=max_results)
        return [client._paper_to_resource(p, relevance=0.7) for p in papers]

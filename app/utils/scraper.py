"""
Web scraper utility for Content Catalyst AI
Uses httpx + BeautifulSoup for URL content extraction
"""

import asyncio
import re
from typing import Dict, List, Optional, Tuple, Any
from urllib.parse import urljoin, urlparse, urlunparse
from dataclasses import dataclass
from datetime import datetime

import httpx
from bs4 import BeautifulSoup, Tag
from rich.console import Console

from ..core.config import settings

console = Console()

@dataclass
class ScrapedContent:
    """Structured scraped content"""
    url: str
    title: str
    content: str
    meta_description: str
    headings: Dict[str, List[str]]  # h1, h2, h3, etc.
    links: List[Dict[str, str]]
    images: List[Dict[str, str]]
    word_count: int
    scraped_at: datetime
    status_code: int
    content_type: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "title": self.title,
            "content": self.content,
            "meta_description": self.meta_description,
            "headings": self.headings,
            "links": self.links,
            "images": self.images,
            "word_count": self.word_count,
            "scraped_at": self.scraped_at.isoformat(),
            "status_code": self.status_code,
            "content_type": self.content_type
        }

class WebScraper:
    """
    Web scraper using httpx and BeautifulSoup
    Handles content extraction with retry logic and error handling
    """
    
    def __init__(self, timeout: int = None, max_retries: int = None):
        self.timeout = timeout or settings.request_timeout
        self.max_retries = max_retries or settings.max_retries
        
        # HTTP client configuration
        self.client_config = {
            "timeout": self.timeout,
            "follow_redirects": True,
            "headers": {
                "User-Agent": settings.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Accept-Encoding": "gzip, deflate",
                "DNT": "1",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1"
            }
        }
        
        console.print(f"🕷️  Web scraper initialized (timeout: {self.timeout}s, retries: {self.max_retries})")
    
    async def scrape_url(self, url: str, extract_links: bool = True) -> Optional[ScrapedContent]:
        """
        Scrape a single URL and extract content
        
        Args:
            url: URL to scrape
            extract_links: Whether to extract links from the page
            
        Returns:
            ScrapedContent object or None if failed
        """
        # Validate URL
        if not self._is_valid_url(url):
            console.print(f"❌ Invalid URL: {url}")
            return None
        
        # Normalize URL
        url = self._normalize_url(url)
        
        async with httpx.AsyncClient(**self.client_config) as client:
            for attempt in range(self.max_retries + 1):
                try:
                    console.print(f"🔍 Scraping: {url} (attempt {attempt + 1})")
                    
                    response = await client.get(url)
                    response.raise_for_status()
                    
                    # Check content type
                    content_type = response.headers.get("content-type", "").lower()
                    if "text/html" not in content_type:
                        console.print(f"⚠️  Non-HTML content type: {content_type}")
                        return None
                    
                    # Parse content
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Extract content
                    content = self._extract_content(soup, url, extract_links)
                    content.status_code = response.status_code
                    content.content_type = content_type
                    content.scraped_at = datetime.utcnow()
                    
                    console.print(f"✅ Successfully scraped {url} ({content.word_count} words)")
                    return content
                    
                except httpx.HTTPStatusError as e:
                    console.print(f"⚠️  HTTP error {e.response.status_code}: {url}")
                    if attempt == self.max_retries:
                        return None
                    
                except httpx.RequestError as e:
                    console.print(f"⚠️  Request error: {e}")
                    if attempt == self.max_retries:
                        return None
                    
                except Exception as e:
                    console.print(f"❌ Unexpected error scraping {url}: {e}")
                    if attempt == self.max_retries:
                        return None
                
                # Wait before retry
                await asyncio.sleep(2 ** attempt)
        
        return None
    
    def scrape_url_sync(self, url: str, extract_links: bool = True) -> Optional[ScrapedContent]:
        """Synchronous wrapper for scrape_url"""
        try:
            # Try to get existing event loop
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Create new event loop in thread
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(asyncio.run, self.scrape_url(url, extract_links))
                    return future.result()
            else:
                return loop.run_until_complete(self.scrape_url(url, extract_links))
        except RuntimeError:
            # No event loop exists, create one
            return asyncio.run(self.scrape_url(url, extract_links))
    
    async def scrape_multiple_urls(
        self, 
        urls: List[str], 
        max_concurrent: int = 5,
        extract_links: bool = False
    ) -> List[Optional[ScrapedContent]]:
        """
        Scrape multiple URLs concurrently
        
        Args:
            urls: List of URLs to scrape
            max_concurrent: Maximum concurrent requests
            extract_links: Whether to extract links
            
        Returns:
            List of ScrapedContent objects (None for failed URLs)
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def scrape_with_semaphore(url: str) -> Optional[ScrapedContent]:
            async with semaphore:
                return await self.scrape_url(url, extract_links)
        
        console.print(f"🕷️  Scraping {len(urls)} URLs (max {max_concurrent} concurrent)")
        
        tasks = [scrape_with_semaphore(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                console.print(f"❌ Error scraping {urls[i]}: {result}")
                processed_results.append(None)
            else:
                processed_results.append(result)
        
        successful = sum(1 for r in processed_results if r is not None)
        console.print(f"✅ Successfully scraped {successful}/{len(urls)} URLs")
        
        return processed_results
    
    def _extract_content(self, soup: BeautifulSoup, url: str, extract_links: bool) -> ScrapedContent:
        """Extract structured content from BeautifulSoup object"""
        
        # Remove unwanted elements
        self._clean_soup(soup)
        
        # Extract title
        title = self._extract_title(soup)
        
        # Extract meta description
        meta_description = self._extract_meta_description(soup)
        
        # Extract main content
        content = self._extract_main_content(soup)
        
        # Extract headings
        headings = self._extract_headings(soup)
        
        # Extract links and images
        links = self._extract_links(soup, url) if extract_links else []
        images = self._extract_images(soup, url)
        
        # Calculate word count
        word_count = len(content.split())
        
        return ScrapedContent(
            url=url,
            title=title,
            content=content,
            meta_description=meta_description,
            headings=headings,
            links=links,
            images=images,
            word_count=word_count,
            scraped_at=datetime.utcnow(),
            status_code=200,  # Will be updated by caller
            content_type=""   # Will be updated by caller
        )
    
    def _clean_soup(self, soup: BeautifulSoup):
        """Remove unwanted elements from soup"""
        # Remove script and style elements
        for element in soup(["script", "style", "nav", "footer", "header", "aside"]):
            element.decompose()
        
        # Remove comments
        from bs4 import Comment
        for element in soup.find_all(string=lambda text: isinstance(text, Comment)):
            element.extract()
        
        # Remove elements with common unwanted classes/ids
        unwanted_selectors = [
            '[class*="ad"]', '[class*="advertisement"]', '[class*="sidebar"]',
            '[class*="cookie"]', '[class*="popup"]', '[class*="modal"]',
            '[id*="ad"]', '[id*="sidebar"]', '[id*="footer"]'
        ]
        
        for selector in unwanted_selectors:
            for element in soup.select(selector):
                element.decompose()
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title"""
        # Try different title sources
        title_sources = [
            soup.find("title"),
            soup.find("h1"),
            soup.find("meta", {"property": "og:title"}),
            soup.find("meta", {"name": "twitter:title"})
        ]
        
        for source in title_sources:
            if source:
                if source.name == "meta":
                    title = source.get("content", "").strip()
                else:
                    title = source.get_text().strip()
                
                if title:
                    return self._clean_text(title)
        
        return "Untitled"
    
    def _extract_meta_description(self, soup: BeautifulSoup) -> str:
        """Extract meta description"""
        description_sources = [
            soup.find("meta", {"name": "description"}),
            soup.find("meta", {"property": "og:description"}),
            soup.find("meta", {"name": "twitter:description"})
        ]
        
        for source in description_sources:
            if source:
                desc = source.get("content", "").strip()
                if desc:
                    return self._clean_text(desc)
        
        return ""
    
    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        """Extract main content text"""
        # Try to find main content areas
        content_selectors = [
            "main", "article", '[role="main"]',
            ".content", ".post", ".entry",
            "#content", "#main", "#post"
        ]
        
        for selector in content_selectors:
            content_element = soup.select_one(selector)
            if content_element:
                return self._clean_text(content_element.get_text())
        
        # Fallback to body content
        body = soup.find("body")
        if body:
            return self._clean_text(body.get_text())
        
        # Last resort - all text
        return self._clean_text(soup.get_text())
    
    def _extract_headings(self, soup: BeautifulSoup) -> Dict[str, List[str]]:
        """Extract all headings by level"""
        headings = {}
        
        for level in range(1, 7):  # h1 to h6
            tag = f"h{level}"
            heading_elements = soup.find_all(tag)
            
            if heading_elements:
                headings[tag] = [
                    self._clean_text(h.get_text()) 
                    for h in heading_elements
                ]
        
        return headings
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """Extract all links from the page"""
        links = []
        
        for link in soup.find_all("a", href=True):
            href = link["href"]
            text = self._clean_text(link.get_text())
            
            # Convert relative URLs to absolute
            absolute_url = urljoin(base_url, href)
            
            # Skip empty links or javascript/mailto links
            if (absolute_url and 
                not absolute_url.startswith(("javascript:", "mailto:", "tel:"))):
                
                links.append({
                    "url": absolute_url,
                    "text": text,
                    "title": link.get("title", "")
                })
        
        return links
    
    def _extract_images(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """Extract all images from the page"""
        images = []
        
        for img in soup.find_all("img", src=True):
            src = img["src"]
            alt = img.get("alt", "")
            
            # Convert relative URLs to absolute
            absolute_url = urljoin(base_url, src)
            
            images.append({
                "url": absolute_url,
                "alt": alt,
                "title": img.get("title", "")
            })
        
        return images
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ""
        
        # Replace multiple whitespace with single space
        text = re.sub(r'\s+', ' ', text)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def _is_valid_url(self, url: str) -> bool:
        """Check if URL is valid"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    def _normalize_url(self, url: str) -> str:
        """Normalize URL format"""
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        # Parse and rebuild URL to normalize
        parsed = urlparse(url)
        return urlunparse(parsed)

# Global scraper instance
_scraper: Optional[WebScraper] = None

def get_scraper() -> WebScraper:
    """Get or create global scraper instance"""
    global _scraper
    if _scraper is None:
        _scraper = WebScraper()
    return _scraper

# Convenience functions
def scrape_url(url: str, extract_links: bool = True) -> Optional[ScrapedContent]:
    """Simple URL scraping function"""
    scraper = get_scraper()
    return scraper.scrape_url_sync(url, extract_links)

async def scrape_urls(urls: List[str], max_concurrent: int = 5) -> List[Optional[ScrapedContent]]:
    """Simple multiple URL scraping function"""
    scraper = get_scraper()
    return await scraper.scrape_multiple_urls(urls, max_concurrent)
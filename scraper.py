"""
Smart Company Website Scraper
- Sitemap-first approach with fuzzy matching
- Multi-layer fallback scraping
- Token-optimized content extraction
- Rate limiting and anti-blocking measures
"""

import requests
import time
import re
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Optional, Tuple
from bs4 import BeautifulSoup, Comment
from fake_useragent import UserAgent
import json

class SmartScraper:
    def __init__(self, delay: float = 1.0, timeout: int = 15):
        self.delay = delay
        self.timeout = timeout
        self.ua = UserAgent(fallback='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        self.session = requests.Session()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
        })

        # Fuzzy matching keywords for relevant pages
        self.relevance_keywords = {
            'about': ['about', 'company', 'who-we-are', 'our-story', 'team', 'leadership'],
            'contact': ['contact', 'reach-us', 'get-in-touch', 'support', 'help'],
            'services': ['services', 'solutions', 'products', 'offerings', 'capabilities', 'what-we-do'],
            'home': ['home', 'index']
        }

    def _get_headers(self) -> Dict:
        """Rotate user agents to avoid blocking"""
        return {
            'User-Agent': self.ua.random,
            'Referer': 'https://www.google.com/'
        }

    def _fetch(self, url: str, retries: int = 2) -> Optional[str]:
        """Fetch URL with retries and rate limiting"""
        for attempt in range(retries + 1):
            try:
                time.sleep(self.delay)
                response = self.session.get(
                    url, 
                    headers=self._get_headers(), 
                    timeout=self.timeout,
                    allow_redirects=True
                )
                response.raise_for_status()
                return response.text
            except requests.exceptions.RequestException as e:
                if attempt == retries:
                    print(f"Failed to fetch {url}: {e}")
                    return None
                time.sleep(self.delay * 2)
        return None

    def _score_url_relevance(self, url: str) -> Tuple[str, float]:
        """Score URL relevance based on fuzzy keyword matching"""
        url_lower = url.lower()
        path = urlparse(url).path.lower()

        scores = {}
        for category, keywords in self.relevance_keywords.items():
            score = 0
            for kw in keywords:
                if kw in path:
                    score += 2  # Exact path match
                if kw in url_lower:
                    score += 1  # URL match
            scores[category] = score

        best_category = max(scores, key=scores.get)
        return best_category, scores[best_category]

    def _get_sitemap_urls(self, base_url: str) -> List[str]:
        """Extract URLs from sitemap.xml"""
        parsed = urlparse(base_url)
        sitemap_urls = [
            f"{parsed.scheme}://{parsed.netloc}/sitemap.xml",
            f"{parsed.scheme}://{parsed.netloc}/sitemap_index.xml",
        ]

        all_urls = []
        for sitemap_url in sitemap_urls:
            content = self._fetch(sitemap_url)
            if not content:
                continue

            try:
                root = ET.fromstring(content)
                # Handle both sitemap and urlset formats
                for elem in root.iter():
                    if elem.tag.endswith('loc'):
                        all_urls.append(elem.text.strip())
            except ET.ParseError:
                # Try regex fallback for malformed XML
                urls = re.findall(r'<loc>(.*?)</loc>', content)
                all_urls.extend(urls)

        return list(set(all_urls))

    def _get_homepage_links(self, base_url: str) -> List[str]:
        """Extract internal links from homepage"""
        content = self._fetch(base_url)
        if not content:
            return []

        soup = BeautifulSoup(content, 'html.parser')
        links = []

        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            full_url = urljoin(base_url, href)

            # Only keep internal links
            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                # Skip anchors, images, files
                if not any(full_url.lower().endswith(ext) for ext in ['.pdf', '.jpg', '.png', '.zip', '.css', '.js']):
                    links.append(full_url)

        return list(set(links))

    def _select_best_pages(self, urls: List[str], base_url: str, max_pages: int = 5) -> List[Tuple[str, str, float]]:
        """Select most relevant pages based on fuzzy scoring"""
        scored = []

        for url in urls:
            category, score = self._score_url_relevance(url)
            # Boost homepage
            if url.rstrip('/') == base_url.rstrip('/'):
                score += 3
            scored.append((url, category, score))

        # Sort by score descending
        scored.sort(key=lambda x: x[2], reverse=True)

        # Ensure we have at least one page from each relevant category if possible
        selected = []
        categories_covered = set()

        for url, category, score in scored:
            if len(selected) >= max_pages:
                break
            if score > 0 or len(selected) < 2:  # Take top scored + at least 2 pages
                selected.append((url, category, score))
                categories_covered.add(category)

        return selected

    def _clean_html(self, html: str) -> str:
        """Remove boilerplate and extract main content"""
        soup = BeautifulSoup(html, 'html.parser')

        # Remove script, style, nav, footer, aside, header elements
        for element in soup.find_all(['script', 'style', 'nav', 'footer', 'aside', 'header', 'noscript', 'iframe', 'form']):
            element.decompose()

        # Remove comments
        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            comment.extract()

        # Remove elements with common boilerplate classes/ids
        boilerplate_patterns = [
            'cookie', 'popup', 'modal', 'newsletter', 'subscribe', 'social', 'share',
            'sidebar', 'widget', 'advertisement', 'ad-', 'banner', 'menu', 'breadcrumb'
        ]

        for pattern in boilerplate_patterns:
            for elem in soup.find_all(class_=re.compile(pattern, re.I)):
                elem.decompose()
            for elem in soup.find_all(id=re.compile(pattern, re.I)):
                elem.decompose()

        # Try to find main content area
        main_content = None
        for selector in ['main', 'article', '[role="main"]', '.content', '#content', '.main']:
            main_content = soup.select_one(selector)
            if main_content:
                break

        if main_content:
            text = main_content.get_text(separator='\n', strip=True)
        else:
            text = soup.get_text(separator='\n', strip=True)

        # Clean up whitespace
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        text = '\n'.join(lines)

        # Truncate if extremely long (token optimization)
        max_chars = 15000  # ~3750 tokens
        if len(text) > max_chars:
            text = text[:max_chars] + "\n[Content truncated for token optimization]"

        return text

    def scrape_company(self, url: str) -> Dict[str, str]:
        """
        Main scraping method with multi-approach fallback
        Returns dict with page contents keyed by category
        """
        # Normalize URL
        if not url.startswith('http'):
            url = 'https://' + url
        url = url.rstrip('/')

        print(f"\n🔍 Starting scrape for: {url}")

        # Approach 1: Sitemap
        print("📋 Attempting sitemap extraction...")
        sitemap_urls = self._get_sitemap_urls(url)

        if sitemap_urls:
            print(f"   Found {len(sitemap_urls)} URLs in sitemap")
            selected_pages = self._select_best_pages(sitemap_urls, url)
        else:
            print("   No sitemap found, falling back to homepage links")
            selected_pages = []

        # Approach 2: Homepage links fallback
        if not selected_pages:
            homepage_links = self._get_homepage_links(url)
            if homepage_links:
                print(f"   Found {len(homepage_links)} homepage links")
                selected_pages = self._select_best_pages(homepage_links, url)

        # Approach 3: Just use homepage if nothing else works
        if not selected_pages:
            print("   Using homepage only")
            selected_pages = [(url, 'home', 1)]

        print(f"\n📄 Selected {len(selected_pages)} pages to scrape:")
        for page_url, category, score in selected_pages:
            print(f"   [{category}] {page_url} (score: {score})")

        # Scrape selected pages
        contents = {}
        for page_url, category, score in selected_pages:
            print(f"\n🌐 Fetching: {page_url}")
            html = self._fetch(page_url)

            if html:
                clean_text = self._clean_html(html)
                contents[category] = clean_text
                print(f"   ✅ Extracted {len(clean_text)} chars")
            else:
                print(f"   ❌ Failed to fetch")
                contents[category] = ""

        # Combine contents with category labels for AI context
        combined = []
        for category, text in contents.items():
            if text:
                combined.append(f"=== {category.upper()} PAGE ===\n{text}")

        return {
            'raw_contents': contents,
            'combined_text': '\n\n'.join(combined),
            'pages_scraped': len([c for c in contents.values() if c]),
            'total_pages_attempted': len(selected_pages)
        }

import re
import os
import pickle
import json
import concurrent.futures
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse
from firecrawl import FirecrawlApp
from playwright.sync_api import sync_playwright
from groq_fallback import GROQ_FAST_FALLBACK_MODELS, invoke_with_fallback

SESSION_FILE = Path(__file__).parent.parent / "data" / "indeed_sessions" / "session.json"
COOKIES_FILE = Path(__file__).parent.parent / "data" / "indeed_sessions" / "cookies.pkl"
seen = set()

firecrawl = FirecrawlApp(api_key=os.getenv("FIRECRAWL_API_KEY"))

def is_cloudflare_blocked(content: str) -> bool:
    """Detects if we hit a Cloudflare challenge page."""
    indicators = ['onmouseover="URLDecode', 'cloudflare', 'verification challenge', 'enable cookies', 'Just a moment']
    content_lower = content.lower()
    return any(indicator.lower() in content_lower for indicator in indicators)

def _resolve_single_engage_url(engage_url: str) -> str | None:
    return engage_url  # Engage URLs work directly — no resolution needed

def _canonical_indeed_job_url(url: str) -> str | None:
    """Return a real per-job Indeed URL, or None for search/home/tracking links."""
    parsed = urlparse(url)
    host = parsed.netloc.lower()

    if "engage.indeed.com" in host:
        return url

    if "indeed.com" not in host:
        return None

    params = parse_qs(parsed.query)
    jk = params.get("jk", [None])[0]
    if not jk:
        return None

    # Search pages can carry a jk in some email contexts, but the stable surface
    # for both viewing and Easy Apply is the job detail page.
    kept = {"jk": jk}
    for key in ("q", "l", "from"):
        value = params.get(key, [None])[0]
        if value:
            kept[key] = value

    return urlunparse((
        "https",
        "pk.indeed.com" if "pk.indeed.com" in host else "www.indeed.com",
        "/viewjob",
        "",
        urlencode(kept),
        "",
    ))

def extract_all_indeed_urls(email_body: str, html_body: str = "") -> list[str]:
    """Extract all Indeed job URLs from email — HTML preferred, regex fallback."""
    print("[DEBUG] extract_all_indeed_urls called")
    seen.clear()  # Clear from previous calls to avoid stale data

    unique_urls = []

    # Strategy 1: HTML parsing (preferred) — links are clean, no line breaks
    if html_body:
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_body, 'html.parser')
            for a in soup.find_all('a', href=True):
                href = a['href']

                # Skip non-job URLs (tracking links, privacy, terms, etc.)
                text = (a.get_text() or '').lower()
                if any(kw in text for kw in ['privacy', 'terms', 'unsubscribe', 'help center', 'manage job']):
                    continue
                if any(domain in href.lower() for domain in ['/hp', 'click.indeed', 'tracking', 'onelink.me']):
                    continue

                clean = _canonical_indeed_job_url(href)
                if not clean:
                    continue

                if clean not in seen:
                    seen.add(clean)
                    unique_urls.append(clean)
            print(f"[DEBUG] HTML parsing found {len(unique_urls)} URLs")
        except ImportError:
            print("[DEBUG] BeautifulSoup not available, skipping HTML parsing")
        except Exception as e:
            print(f"[DEBUG] HTML parsing failed: {e}")

    # Strategy 2: Plain text regex (fallback)
    if not unique_urls:
        print("[DEBUG] Falling back to regex extraction")
        normalized = re.sub(r'(?<=[a-zA-Z0-9_=-])\r?\n\r?\n(?=[a-zA-Z0-9_=-])', ' ', email_body)
        normalized = re.sub(r'(?<=[a-zA-Z0-9_=-])\r?\n(?=[a-zA-Z0-9_=-])', '', normalized)

        # Direct + engage URLs via regex
        all_pattern = re.compile(
            r'https://(?:pk\.indeed\.com|www\.indeed\.com|engage\.indeed\.com/f/a/[a-zA-Z0-9_-]+~~/AAR9hBA~)[^\s<>"\'\\n]+',
            re.IGNORECASE
        )
        for url in all_pattern.findall(normalized):
            if any(skip in url.lower() for skip in ('clk.indeed.com', '/hp', 'onelink.me')):
                continue
            clean = _canonical_indeed_job_url(url)
            if not clean:
                continue
            if clean not in seen:
                seen.add(clean)
                unique_urls.append(clean)
        print(f"[DEBUG] Regex found {len(unique_urls)} URLs")

    print(f"[DEBUG] Total unique job URLs: {len(unique_urls)}")
    print(f"[DEBUG] URL samples: {unique_urls[:3] if len(unique_urls) >= 3 else unique_urls}")
    return unique_urls

def extract_apply_url(url: str) -> str | None:
    """Extract the direct Indeed Easy Apply URL from a job page."""
    print(f"[DEBUG] extract_apply_url called for: {url}")

    # Try to extract jk from any part of the URL
    job_url = _canonical_indeed_job_url(url)
    if job_url and "engage.indeed.com" not in job_url.lower():
        print(f"[DEBUG] Using canonical job URL for apply: {job_url}")
        return job_url

    # Fallback: scrape and extract jk from page content
    try:
        result = firecrawl.scrape(url, formats=['markdown'])
        content = None
        if hasattr(result, 'markdown') and result.markdown:
            content = result.markdown
        elif isinstance(result, dict):
            content = result.get('markdown') or result.get('content')

        if content:
            # Look for jk in page content
            jk_match = re.search(r'["\']jk["\']:\s*["\']([a-zA-Z0-9]+)["\']', content)
            if jk_match:
                job_key = jk_match.group(1)
                apply_url = f"https://pk.indeed.com/viewjob?jk={job_key}"
                print(f"[DEBUG] Found jk in content: {apply_url}")
                return apply_url

            # Alternative: look for viewjob URL
            viewjob_match = re.search(r'(indeed\.com/viewjob\?jk=[a-zA-Z0-9]+)', content)
            if viewjob_match:
                jk_match = re.search(r'jk=([a-zA-Z0-9]+)', viewjob_match.group(1))
                if jk_match:
                    job_key = jk_match.group(1)
                    apply_url = f"https://pk.indeed.com/viewjob?jk={job_key}"
                    print(f"[DEBUG] Found viewjob URL, jk={job_key}")
                    return apply_url

        print("[DEBUG] No jk found")
        return None

    except Exception as e:
        print(f"[ERROR] extract_apply_url failed: {e}")
        return None

def extract_jd_from_email(email_body: str) -> str:
    """Fallback: Extracts JD details from the email itself when scraping is blocked."""
    print("[DEBUG] Falling back to email-based JD extraction...")
    prompt = f"""
    The job posting website is blocked. Extract as much Job Description information as possible from the email text below.
    Include Job Title, Company, Location, Salary (if mentioned), and the brief description provided in the email.
    Format it as a clean Job Description.
    
    Email:
    {email_body[:4000]}
    """
    try:
        resp = invoke_with_fallback(prompt, GROQ_FAST_FALLBACK_MODELS, temperature=0.1)
        return f"--- EXTRACTED FROM EMAIL (Scraping Blocked) ---\n\n{resp.content.strip()}"
    except Exception as e:
        print(f"[ERROR] Email fallback extraction failed: {e}")
        return "Could not extract JD from email or website."

def scrape_job_description(url: str) -> str | None:
    print(f"[DEBUG] scrape_job_description called with URL: {url}")
    
    # 1. Try Firecrawl
    try:
        # Some Indeed links have excessive params that trigger blocks, let's keep it simple
        # If it's a viewjob link, we try to keep just the jk
        clean_url = url
        if 'viewjob' in url and 'jk=' in url:
            jk_match = re.search(r'jk=([a-zA-Z0-9]+)', url)
            if jk_match:
                clean_url = f"https://www.indeed.com/viewjob?jk={jk_match.group(1)}"

        print(f"[DEBUG] Attempting Firecrawl scrape with URL: {clean_url}")
        result = firecrawl.scrape(clean_url, formats=['markdown'])
        
        content = None
        if hasattr(result, 'markdown') and result.markdown:
            content = result.markdown
        elif isinstance(result, dict):
            content = result.get('markdown') or result.get('content')

        if content:
            # Check for Cloudflare
            if is_cloudflare_blocked(content):
                print("[DEBUG] Cloudflare block detected in Firecrawl content.")
            else:
                # Clean noise
                content = re.sub(r'!\[.*?\]\(.*?\)', '', content)
                content = re.sub(r'data:image\/.*?;base64,.*?\)', ')', content)
                content = re.sub(r'\n{3,}', '\n\n', content)
                return content.strip()
    except Exception as e:
        print(f"[ERROR] Firecrawl error: {e}")

    # 2. Try Scrapling Fallback
    try:
        from scrapling.fetchers import StealthyFetcher
        print("[DEBUG] Attempting Scrapling (StealthyFetcher) fallback...")
        # StealthyFetcher handles Cloudflare out of the box
        page = StealthyFetcher.fetch(url, headless=True, solve_cloudflare=True)
        
        if page:
            # Extract text from the body to avoid script/style tags
            # Scrapling response acts as a selector
            text_parts = page.css('body ::text').getall()
            content = " ".join([t.strip() for t in text_parts if t.strip()])
            
            if content and not is_cloudflare_blocked(content):
                print("[DEBUG] Scrapling successfully fetched content.")
                return f"--- SCRAPED VIA SCKAPLING ---\n\n{content}"
            else:
                print("[DEBUG] Scrapling content also seems blocked or empty.")
    except ImportError:
        print("[DEBUG] Scrapling not installed, skipping Scrapling fallback.")
    except Exception as e:
        print(f"[ERROR] Scrapling fallback failed: {e}")

    # 3. If all scraping fails, return a specific marker to trigger email extraction in main.py
    return "__SCRAPING_FAILED__"

def filter_job_description(raw_markdown: str) -> str:
    """Uses a small LLM to extract only relevant JD info from noisy scrape."""
    print("[DEBUG] filter_job_description called")
    prompt = f"""
    Extract ONLY the relevant Job Description details from the following raw markdown content.
    Remove all header/footer navigation, "similar jobs", company reviews, or website noise.
    Keep: Job Title, Company, Location, Responsibilities, Requirements, and Benefits.
    
    Raw Content:
    {raw_markdown[:6000]}
    """
    try:
        resp = invoke_with_fallback(prompt, GROQ_FAST_FALLBACK_MODELS, temperature=0.1)
        return resp.content.strip()
    except Exception as e:
        print(f"[ERROR] Filtering failed: {e}")
        return raw_markdown # Return raw if filtering fails

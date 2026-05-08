import os
import re
from firecrawl import FirecrawlApp
from langchain_groq import ChatGroq

# Using a more capable model for higher accuracy in link detection
llm = ChatGroq(model="llama-3.3-70b-versatile")
firecrawl = FirecrawlApp(api_key=os.getenv("FIRECRAWL_API_KEY"))

# We can use a faster model for the simpler task of JD filtering
filter_llm = ChatGroq(model="llama-3.1-8b-instant")

def is_cloudflare_blocked(content: str) -> bool:
    """Detects if we hit a Cloudflare challenge page."""
    indicators = ['onmouseover="URLDecode', 'cloudflare', 'verification challenge', 'enable cookies', 'Just a moment']
    content_lower = content.lower()
    return any(indicator.lower() in content_lower for indicator in indicators)

def extract_all_indeed_urls(email_body: str) -> list[str]:
    """Extract all Indeed job URLs from an email body."""
    print("[DEBUG] extract_all_indeed_urls called")

    # First, extract all URLs directly from the email using regex
    direct_urls = re.findall(r'https://pk\.indeed\.com/[a-zA-Z0-9/_?=&%-]+', email_body)
    print(f"[DEBUG] Found {len(direct_urls)} URLs via regex")

    # Filter to unique job URLs
    unique_urls = []
    seen = set()
    for url in direct_urls:
        # Clean URL - remove tracking params that might cause issues
        clean = url.split('&tmtk=')[0].split('&tk=')[0]
        if clean not in seen and ('viewjob' in clean or 'clk' in clean or 'rc/clk' in clean):
            seen.add(clean)
            unique_urls.append(clean)

    print(f"[DEBUG] Filtered to {len(unique_urls)} unique URLs")
    return unique_urls

def extract_apply_url(url: str) -> str | None:
    """Extract the direct Indeed Easy Apply URL from a job page."""
    print(f"[DEBUG] extract_apply_url called for: {url}")

    # Try to extract jk from any part of the URL
    jk_match = re.search(r'jk=([a-zA-Z0-9]+)', url)
    if jk_match:
        job_key = jk_match.group(1)
        apply_url = f"https://smartapply.indeed.com/beta/indeedapply/form/contact-info-module?jk={job_key}"
        print(f"[DEBUG] Constructed apply URL: {apply_url}")
        return apply_url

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
                apply_url = f"https://smartapply.indeed.com/beta/indeedapply/form/contact-info-module?jk={job_key}"
                print(f"[DEBUG] Found jk in content: {apply_url}")
                return apply_url

            # Alternative: look for viewjob URL
            viewjob_match = re.search(r'(indeed\.com/viewjob\?jk=[a-zA-Z0-9]+)', content)
            if viewjob_match:
                jk_match = re.search(r'jk=([a-zA-Z0-9]+)', viewjob_match.group(1))
                if jk_match:
                    job_key = jk_match.group(1)
                    apply_url = f"https://smartapply.indeed.com/beta/indeedapply/form/contact-info-module?jk={job_key}"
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
        resp = filter_llm.invoke(prompt)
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
        resp = filter_llm.invoke(prompt)
        return resp.content.strip()
    except Exception as e:
        print(f"[ERROR] Filtering failed: {e}")
        return raw_markdown # Return raw if filtering fails
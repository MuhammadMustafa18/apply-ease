import os
from firecrawl import FirecrawlApp
from langchain_groq import ChatGroq

llm = ChatGroq(model="llama-3.3-70b-versatile")
firecrawl = FirecrawlApp(api_key=os.getenv("FIRECRAWL_API_KEY"))

def extract_indeed_url(email_body: str) -> str | None:
    print("[DEBUG] extract_indeed_url called")
    prompt = f"""
    You are a link extractor. Find the first URL that points to a job posting on Indeed.com.
    The URL must contain 'indeed.com' and typically includes '/viewjob', 'jk=', 'rcvk' etc.
    Return ONLY the full URL. If none found, return exactly the word 'null'.
    
    Email body:
    {email_body[:3000]}  # Truncate to avoid huge prompts
    """
    try:
        print("[DEBUG] Calling LLM to extract Indeed URL...")
        resp = llm.invoke(prompt)
        url = resp.content.strip()
        print(f"[DEBUG] LLM returned: {url}")
        if url.lower() == 'null' or 'indeed.com' not in url:
            print("[DEBUG] No valid Indeed URL found")
            return None
        print(f"[DEBUG] Extracted Indeed URL: {url}")
        return url
    except Exception as e:
        print(f"[ERROR] LLM extraction failed: {e}")
        return None

def scrape_job_description(url: str) -> str | None:
    print(f"[DEBUG] scrape_job_description called with URL: {url}")
    try:
        result = firecrawl.scrape(url, formats=['markdown'])
        print(f"[DEBUG] Result type: {type(result)}")
        
        # New SDK returns object with attributes
        if hasattr(result, 'markdown') and result.markdown:
            print(f"[DEBUG] Got markdown, length: {len(result.markdown)}")
            return result.markdown
        
        # Fallback agar dict ho
        if isinstance(result, dict):
            content = result.get('markdown') or result.get('content')
            if content:
                return content
        
        print("[DEBUG] No content found")
        return None
    except Exception as e:
        print(f"[ERROR] Firecrawl error: {e}")
        return None
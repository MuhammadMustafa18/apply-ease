"""
Browser Agent — LLM-driven browser for navigating Indeed job pages.
Uses Playwright + Groq LLM to read page state and take actions.
No hardcoded selectors — adapts to UI changes automatically.
"""
import json
import pickle
import json as json_module
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

SESSIONS_DIR = Path(__file__).parent.parent / "data" / "indeed_sessions"
COOKIES_FILE = SESSIONS_DIR / "cookies.pkl"
SESSION_FILE = SESSIONS_DIR / "session.json"

STEALTH_ARGS = [
    '--disable-blink-features=AutomationControlled',
    '--exclude-switches', 'enable-automation',
    '--no-first-run',
]


def _get_llm():
    from langchain_groq import ChatGroq
    return ChatGroq(model="llama-3.1-8b-instant")


def snapshot_page(page) -> str:
    """Capture structured DOM snapshot from the current page."""
    try:
        return page.evaluate("""
            () => {
                const elements = [];
                const seen = new Set();

                const all = document.querySelectorAll(
                    'button, a[href], input:not([type="hidden"]), ' +
                    'textarea, select, [role="button"], [role="link"]'
                );

                all.forEach((el, i) => {
                    const tag = el.tagName.toLowerCase();
                    const text = (el.innerText || '').trim().slice(0, 80);
                    const ariaLabel = el.getAttribute('aria-label') || '';
                    const placeholder = el.getAttribute('placeholder') || '';
                    const type = el.getAttribute('type') || '';
                    const name = el.getAttribute('name') || '';
                    const id = el.getAttribute('id') || '';
                    const href = (el.getAttribute('href') || '').slice(0, 120);
                    const isVisible = el.offsetHeight > 0 && el.offsetWidth > 0;

                    if (!isVisible && tag !== 'input' && tag !== 'select') return;

                    const key = `${tag}|${text}|${ariaLabel}|${placeholder}`;
                    if (seen.has(key)) return;
                    seen.add(key);

                    elements.push({
                        index: i,
                        tag,
                        text,
                        ariaLabel,
                        placeholder,
                        type,
                        name,
                        id,
                        href,
                    });
                });

                return JSON.stringify({
                    url: window.location.href,
                    title: document.title,
                    elements
                });
            }
        """)
    except Exception as e:
        return json.dumps({"url": page.url, "title": "", "elements": [], "error": str(e)})


class BrowserAgent:
    """
    LLM-driven browser agent that reads page state and decides actions.

    Usage:
        agent = BrowserAgent(page, task="Find and click the Apply button")
        result = agent.run(max_steps=10)
    """

    def __init__(self, page, task: str, verbose: bool = True):
        self.page = page
        self.task = task
        self.verbose = verbose
        self.history = []

    def _describe_elements(self, snapshot_json: str) -> str:
        try:
            data = json.loads(snapshot_json)
        except:
            return snapshot_json[:2000]

        lines = [f"URL: {data.get('url', '')}", f"Title: {data.get('title', '')}",
                 "\nInteractive elements:", "-" * 80]
        for el in data.get('elements', [])[:100]:
            parts = [
                f"[{el['index']}]",
                el['tag'],
                f'text="{el["text"]}"' if el['text'] else '',
                f'aria="{el["ariaLabel"]}"' if el['ariaLabel'] else '',
                f'ph="{el["placeholder"]}"' if el['placeholder'] else '',
                f'type={el["type"]}' if el['type'] else '',
                f'name={el["name"]}' if el['name'] else '',
                f'id={el["id"]}' if el['id'] else '',
                f'href={el["href"]}' if el['href'] else '',
            ]
            lines.append(' | '.join(p for p in parts if p))
        return '\n'.join(lines)

    def _llm_decide_action(self, page_snapshot: str) -> str:
        elements = self._describe_elements(page_snapshot)
        prompt = f"""You are controlling a browser. The user wants to:

TASK: {self.task}

Respond with ONLY one action:
- click[N] — click element by index
- type[N,text] — type into element by index
- select[N,value] — select dropdown option by index
- scroll — scroll down
- wait[N] — wait N seconds
- done — task complete
- fail — cannot complete task

Elements:
{elements}
"""
        try:
            llm = _get_llm()
            resp = llm.invoke(prompt)
            decision = resp.content.strip()
            if self.verbose:
                print(f"[AGENT] LLM: {decision[:200]}")
            return decision
        except Exception as e:
            return f"fail — LLM error: {e}"

    def _parse_action(self, decision: str) -> tuple:
        decision = decision.strip()
        if decision.startswith('click['):
            inner = decision[6:decision.index(']')]
            return ('click', [int(inner)])
        elif decision.startswith('type['):
            inner = decision[5:decision.index(']')]
            idx_str, _, text = inner.partition(',')
            return ('type', [int(idx_str), text.strip()])
        elif decision.startswith('select['):
            inner = decision[7:decision.index(']')]
            idx_str, _, value = inner.partition(',')
            return ('select', [int(idx_str), value.strip()])
        elif decision.startswith('wait['):
            secs = int(decision[5:decision.index(']')])
            return ('wait', [secs])
        elif decision == 'scroll':
            return ('scroll', [])
        elif decision in ('done', 'fail'):
            return (decision, [])
        return ('unknown', [decision])

    def _build_element_map(self, snapshot_json: str) -> dict:
        try:
            data = json.loads(snapshot_json)
            return {el['index']: el for el in data.get('elements', [])}
        except:
            return {}

    def run(self, max_steps: int = 15) -> dict:
        for step in range(max_steps):
            self.page.wait_for_timeout(1500)
            try:
                self.page.wait_for_load_state('networkidle', timeout=5000)
            except:
                pass

            snapshot = snapshot_page(self.page)
            element_map = self._build_element_map(snapshot)

            if self.verbose:
                print(f"\n[AGENT step {step+1}/{max_steps}] {self.page.url[:80]}")

            decision = self._llm_decide_action(snapshot)
            self.history.append({"step": step+1, "decision": decision, "url": self.page.url})

            if decision.startswith('done'):
                msg = decision[5:].strip() if len(decision) > 4 else "Task completed"
                return {"success": True, "message": msg, "steps": step+1, "history": self.history}

            if decision.startswith('fail'):
                msg = decision[5:].strip() if len(decision) > 4 else "Could not complete"
                return {"success": False, "message": msg, "steps": step+1, "history": self.history}

            action, args = self._parse_action(decision)

            if action == 'click':
                idx = args[0]
                el = element_map.get(idx)
                if el:
                    try:
                        all_els = self.page.query_selector_all(
                            'button, a, input, textarea, select, [role="button"], [role="link"]'
                        )
                        matched = [e for e in all_els if
                                   (e.inner_text().strip() == el['text']) or
                                   (e.get_attribute('aria-label') == el['ariaLabel'])]
                        if matched:
                            matched[0].click()
                            if self.verbose:
                                print(f"[AGENT] Clicked: {el['text'] or el['tag']}")
                        else:
                            all_els[idx].click()
                            if self.verbose:
                                print(f"[AGENT] Clicked by index: {idx}")
                    except Exception as e:
                        if self.verbose:
                            print(f"[AGENT] Click failed: {e}")

            elif action == 'type':
                idx, text = args[0], args[1]
                el = element_map.get(idx)
                if el:
                    try:
                        inputs = self.page.query_selector_all('input, textarea')
                        for inp in inputs:
                            if inp.get_attribute('name') == el['name'] or inp.get_attribute('id') == el['id']:
                                inp.fill(text)
                                if self.verbose:
                                    print(f"[AGENT] Typed in {el['name'] or el['id']}: {text[:30]}...")
                                break
                    except Exception as e:
                        if self.verbose:
                            print(f"[AGENT] Type failed: {e}")

            elif action == 'select':
                idx, value = args[0], args[1]
                el = element_map.get(idx)
                if el:
                    try:
                        selects = self.page.query_selector_all('select')
                        for sel in selects:
                            if sel.get_attribute('name') == el['name']:
                                sel.select_option(value)
                                if self.verbose:
                                    print(f"[AGENT] Selected {value} in {el['name']}")
                                break
                    except Exception as e:
                        if self.verbose:
                            print(f"[AGENT] Select failed: {e}")

            elif action == 'scroll':
                self.page.evaluate('window.scrollBy(0, 400)')

            elif action == 'wait':
                self.page.wait_for_timeout(args[0] * 1000)

            else:
                if self.verbose:
                    print(f"[AGENT] Unknown: {decision[:100]}")

        return {"success": False, "message": f"Max steps ({max_steps}) reached", "steps": max_steps, "history": self.history}


def _resolve_url_via_browser(engage_url: str) -> str | None:
    """Open engage URL in browser with Indeed session and return the final job URL."""
    import asyncio
    async def _resolve():
        async with sync_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={'width': 1280, 'height': 900},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
            )
            try:
                page = await context.new_page()
                print(f"[DEBUG] Navigating to: {engage_url[:150]}...")
                await page.goto(engage_url, timeout=20000)
                await page.wait_for_load_state('domcontentloaded', timeout=10000)
                final_url = page.url
                print(f"[DEBUG] Final URL: {final_url[:150]}")
                if 'indeed.com' in final_url and ('viewjob' in final_url or 'job' in final_url or 'engage' in final_url):
                    return final_url
                return final_url if 'indeed' in final_url else None
            finally:
                await browser.close()
    try:
        loop = asyncio.new_event_loop()
        result = loop.run_until_complete(_resolve())
        loop.close()
        return result
    except Exception as e:
        print(f"[DEBUG] Browser resolution failed: {e}")
        return None

def create_browser_with_session() -> tuple:
    """Launch browser with saved Indeed session cookies."""
    if not SESSION_FILE.exists() or not COOKIES_FILE.exists():
        raise Exception("No Indeed session. Please login first.")

    with open(SESSION_FILE) as f:
        session = json.load(f)
    if not session.get("logged_in"):
        raise Exception("Not logged in to Indeed. Please login first.")

    with open(COOKIES_FILE, 'rb') as f:
        cookies = pickle.load(f)

    print(f"[DEBUG] Loaded {len(cookies)} cookies from session file")
    domain_counts = {}
    for c in cookies:
        domain_counts[c.get('domain', 'unknown')] = domain_counts.get(c.get('domain', 'unknown'), 0) + 1
    print(f"[DEBUG] Cookie domains: {domain_counts}")

    p = sync_playwright().start()
    browser = p.chromium.launch(headless=False)
    context = browser.new_context(
        viewport={'width': 1280, 'height': 900},
        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
        locale='en-US',
    )
    context.add_cookies(cookies)
    applied = context.cookies()
    print(f"[DEBUG] Context cookies after add: {len(applied)}")
    for c in applied:
        if 'indeed' in c['domain'] or 'secure' in c['domain']:
            print(f"  {c['domain']:30s} {c['name']:30s}")
    page = context.new_page()
    page.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    """)
    return p, browser, context, page


def agentic_read_job_page(job_url: str, task: str = None) -> dict:
    """
    Navigate to a job page using Playwright with Indeed session cookies.
    Engage URLs are opened directly — they resolve properly with session cookies.
    """
    print(f"[DEBUG] agentic_read_job_page URL: {job_url}")

    try:
        p, browser, context, page = create_browser_with_session()
    except Exception as e:
        return {"success": False, "error": str(e), "action_needed": "login"}

    try:
        page.goto(job_url, timeout=30000)
        page.wait_for_timeout(4000)

        if "login" in page.url.lower() and "account" not in page.url.lower():
            return {
                "success": False,
                "error": "Session expired — please click 'Connect Indeed' in the sidebar to re-login.",
                "action_needed": "relogin"
            }

        if "secure.indeed.com" in page.url.lower() or "auth" in page.url.lower():
            return {
                "success": False,
                "error": "Easy Apply requires re-login. In the browser window that opened, log in to your Indeed account, then click Smart Read again.",
                "action_needed": "relogin_in_browser"
            }

        if task is None:
            task = (
                "Read the job page carefully. Extract and return: job title, company name, "
                "location, salary range (if shown), full job description, key requirements, "
                "and any benefits listed. Be thorough and include all details visible on the page."
            )

        agent = BrowserAgent(page, task=task, verbose=True)
        result = agent.run(max_steps=8)

        if result.get("success"):
            # Also grab direct page text as backup
            page_text = page.evaluate("""
                () => {
                    const main = document.querySelector('main') || document.body;
                    return main.innerText.slice(0, 10000);
                }
            """)
            return {
                "success": True,
                "content": result.get("message", "") + "\n\n--- RAW PAGE TEXT ---\n" + page_text,
                "steps": result.get("steps"),
                "url": page.url,
            }
        else:
            return {
                "success": False,
                "error": result.get("message"),
                "steps": result.get("steps"),
                "url": page.url,
            }

    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}
    finally:
        try:
            browser.close()
        except:
            pass
        try:
            p.stop()
        except:
            pass

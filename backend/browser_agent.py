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
PROFILE_FILE = SESSIONS_DIR.parent / "profile.md"

STEALTH_ARGS = [
    '--disable-blink-features=AutomationControlled',
    '--exclude-switches', 'enable-automation',
    '--no-first-run',
    '--disable-blink-features=BadHTTPSProticol',
]

import random
import time


def _human_delay(min_ms: int = 1000, max_ms: int = 3000):
    """Add random delay to mimic human behavior"""
    delay = random.uniform(min_ms, max_ms) / 1000
    time.sleep(delay)


def _human_type(page, element, text: str):
    """Type with human-like delays - letter by letter, no paste"""
    element.click()
    _human_delay(200, 400)
    # Clear existing text by selecting all and deleting
    element.select_all()
    _human_delay(100, 200)
    element.fill("")  # Clear but then we'll type fresh
    _human_delay(100, 300)
    # Type letter by letter with highly variable human delays
    for char in text:
        element.type(char)
        _human_delay(100, 350)  # 100-350ms between keystrokes (more randomized)


def _load_profile() -> dict:
    """Load user profile from profile.md and extract structured data."""
    if not PROFILE_FILE.exists():
        return {}
    try:
        content = PROFILE_FILE.read_text(encoding='utf-8')
        # Parse simple key: value pairs from markdown
        profile = {}
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if ':' in line and not line.startswith('#') and not line.startswith('-'):
                key, _, value = line.partition(':')
                profile[key.strip().lower().replace(' ', '_')] = value.strip()
        return profile
    except Exception as e:
        print(f"[AGENT] Failed to load profile: {e}")
        return {}


def _find_and_fill_field(page, field_name: str, value: str) -> bool:
    """Find a form field by various attributes and fill it."""
    if not value:
        return False

    # Try multiple strategies to find the field
    strategies = [
        # By data-testid (Indeed's main attribute)
        lambda: page.query_selector(f'[data-testid="{field_name}"] input'),
        lambda: page.query_selector(f'[data-testid="{field_name}"]'),
        lambda: page.query_selector(f'input[data-testid*="{field_name}"]'),
        # By name attribute
        lambda: page.query_selector(f'input[name="{field_name}"]'),
        lambda: page.query_selector(f'input[name*="{field_name}"]'),
        # By id attribute
        lambda: page.query_selector(f'#input-{field_name}'),
        lambda: page.query_selector(f'input[id*="{field_name}"]'),
        # By placeholder text
        lambda: page.query_selector(f'input[placeholder*="{field_name}" i]'),
        lambda: page.query_selector(f'input[placeholder*="{value}" i]'),
        # By aria-label
        lambda: page.query_selector(f'input[aria-label*="{field_name}" i]'),
        lambda: page.query_selector(f'input[aria-label*="{value}" i]'),
    ]

    # Also try partial/fuzzy matches for common fields
    field_mappings = {
        'name': ['input-name', 'name', 'fullName', 'full-name', 'full_name', 'applicantName'],
        'email': ['input-email', 'email', 'emailAddress', 'email-address', 'applicantEmail'],
        'phone': ['input-phone', 'phone', 'phoneNumber', 'phone-number', 'phoneNumber', 'tel'],
        'address': ['input-street', 'address', 'street', 'street1', 'street-address', 'streetAddress'],
        'city': ['input-city', 'city', 'cityName'],
        'state': ['input-state', 'state', 'stateProvince', 'region'],
        'zip': ['input-zip', 'zip', 'zipcode', 'zipCode', 'postalCode', 'postal', 'zipcode'],
    }

    if field_name in field_mappings:
        for attr in field_mappings[field_name]:
            strategies.extend([
                lambda a=attr: page.query_selector(f'[data-testid="{a}"]'),
                lambda a=attr: page.query_selector(f'input[name="{a}"]'),
                lambda a=attr: page.query_selector(f'#{a}'),
            ])

    for strategy in strategies:
        try:
            elem = strategy()
            if elem and elem.is_visible() and elem.is_enabled():
                _human_delay(200, 600)
                elem.fill(str(value))
                return True
        except:
            pass

    return False


def _get_llm():
    from groq_fallback import invoke_with_fallback

    class FallbackLLM:
        def invoke(self, prompt: str):
            return invoke_with_fallback(
                prompt,
                [
                    "meta-llama/llama-4-scout-17b-16e-instruct",
                    "openai/gpt-oss-120b",
                    "llama-3.3-70b-versatile",
                ],
                temperature=0.1,
            )

    return FallbackLLM()


def _extract_field_values_from_profile(profile_content: str, form_fields: list[dict]) -> dict:
    """
    Use LLM to intelligently map form fields to profile values.
    Takes the profile markdown and a list of field descriptions from the form.
    Returns a dict of {field_index: "value to type"}
    """
    prompt = f"""You are an intelligent form filler. Match form fields to profile data.

IMPORTANT:
- Only use values that appear in the profile or are reasonable derivations
- Do NOT make up values like "Software Engineer" if it doesn't exist in profile
- If "Automation & Webscraping" is in profile for job title, use that
- If "Freelancing" is the company, use that
- Best match is allowed, but no fabricating completely wrong values

PROFILE:
{profile_content}

FORM FIELDS:
"""
    for f in form_fields:
        placeholder = f.get('placeholder', '')
        name = f.get('name', '')
        prompt += f"- [{f['index']}] tag={f['tag']} name='{name}' placeholder='{placeholder}' label='{f.get('ariaLabel','')}'\n"

    prompt += """
Respond ONLY with JSON mapping field index to value:
{"0": "Best match value", "1": "Another match"}
Only include confident matches. Empty dict if no good matches.
"""

    try:
        llm = _get_llm()
        resp = llm.invoke(prompt)
        import re
        match = re.search(r'\{[^}]+\}', resp.content, re.DOTALL)
        if match:
            return json.loads(match.group())
    except Exception as e:
        print(f"[AGENT] LLM field mapping failed: {e}")
    return {}


def snapshot_page(page) -> str:
    """Capture structured DOM snapshot from the current page."""
    try:
        return page.evaluate("""
            () => {
                const elements = [];
                const seen = new Set();

                // Collect all elements from main document AND iframes
                const allElements = [];

                // Main document
                document.querySelectorAll('button, a[href], input:not([type="hidden"]), ' +
                    'textarea, select, [role="button"], [role="link"], [role="submit"]'
                ).forEach(el => allElements.push(el));

                // Also check iframes (Indeed SmartApply uses iframes)
                document.querySelectorAll('iframe').forEach(iframe => {
                    try {
                        const iframeDoc = iframe.contentDocument || iframe.contentWindow.document;
                        iframeDoc.querySelectorAll('button, input, textarea, select').forEach(el => {
                            allElements.push(el);
                        });
                    } catch(e) {} // Cross-origin iframe, skip
                });

                allElements.forEach((el, i) => {
                    const tag = el.tagName.toLowerCase();
                    const text = (el.innerText || '').trim().slice(0, 80);
                    const ariaLabel = el.getAttribute('aria-label') || '';
                    const placeholder = el.getAttribute('placeholder') || '';
                    const type = el.getAttribute('type') || '';
                    const name = el.getAttribute('name') || '';
                    const id = el.getAttribute('id') || '';
                    const href = (el.getAttribute('href') || '').slice(0, 120);
                    const dataTestid = el.getAttribute('data-testid') || '';

                    // For inputs, don't filter by visibility (they may be in hidden containers)
                    const isFormField = tag === 'input' || tag === 'textarea' || tag === 'select';
                    const style = window.getComputedStyle(el);
                    const isVisible = el.offsetHeight > 0 && el.offsetWidth > 0 &&
                        style.visibility !== 'hidden' && style.display !== 'none' && parseFloat(style.opacity) > 0;

                    // Include all form fields regardless of visibility, buttons only if visible
                    if (!isFormField && !isVisible) return;

                    const key = `${tag}|${text}|${ariaLabel}|${placeholder}|${name}`;
                    if (seen.has(key)) return;
                    seen.add(key);

                    elements.push({
                        index: elements.length, // Use actual index in our list
                        tag,
                        text,
                        ariaLabel,
                        placeholder,
                        type,
                        name,
                        id,
                        href,
                        dataTestid,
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

    def __init__(self, page, task: str, verbose: bool = True, auto_apply: bool = False):
        self.page = page
        self.task = task
        self.verbose = verbose
        self.auto_apply = auto_apply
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
                f'data-testid={el["dataTestid"]}' if el['dataTestid'] else '',
                f'href={el["href"]}' if el['href'] else '',
            ]
            lines.append(' | '.join(p for p in parts if p))
        return '\n'.join(lines)

    def _llm_decide_action(self, page_snapshot: str) -> str:
        elements = self._describe_elements(page_snapshot)

        # Add auto-apply instructions if enabled
        # Get full profile content for LLM
        profile_content = ""
        if PROFILE_FILE.exists():
            profile_content = PROFILE_FILE.read_text(encoding='utf-8')

        auto_apply_note = ""
        if self.auto_apply:
            auto_apply_note = f"""
AUTO-APPLY MODE: You have access to the user's profile below. Use it to fill ALL form fields.
Look for: name, email, phone, address, work history, education, skills, summary, etc.

USER PROFILE:
{profile_content}

Tasks:
1. If you see Apply button, click it FIRST
2. For form fields, look at the field label/name and fill with relevant profile data
3. If a field asks for "current job" fill with work experience, if "summary" fill with professional summary, etc.
4. After filling, the system will auto-click Continue buttons - you just need to fill fields
"""

        prompt = f"""You are controlling a browser. The user wants to:

TASK: {self.task}
{auto_apply_note}
IMPORTANT RULES:
- SCROLL if you don't see any form fields or buttons to click
- On form pages: FILL ALL visible empty fields, then click Continue/Next/Submit
- Never say fail — keep going until you reach a confirmation or error page
- Look for: Continue, Next, Submit Application buttons

Respond with ONLY one action:
- click[N] — click element by index (the index is shown before each element, like [0], [1], etc.)
- type[N,text] — type into element by index
- select[N,value] — select dropdown option by index
- scroll — scroll down (do this to find more elements)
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

    def _find_and_click_apply_button(self) -> bool:
        """Find and click the Apply button on a job page."""
        apply_selectors = [
            'button:has-text("Apply")',
            'a:has-text("Apply")',
            '[data-testid="apply-button"]',
            'button[data-testid="apply-button"]',
            '.jobsearch-JobInfo-applyButton',
            '#indeedApplyButton',
            '[data-brand="indeed"]',
            'button:has-text("Apply with Indeed")',
        ]

        for selector in apply_selectors:
            try:
                elements = self.page.query_selector_all(selector)
                for el in elements:
                    text = (el.inner_text() or '').lower()
                    # Skip if it's an "Applied" button (already applied)
                    if 'applied' in text or 'unavailable' in text:
                        continue
                    if el.is_visible():
                        el.scroll_into_view_if_needed()
                        _human_delay(400, 800)
                        el.click(force=True)
                        if self.verbose:
                            print(f"[AGENT] Clicked apply: {selector}")
                        return True
            except Exception as e:
                if self.verbose:
                    print(f"[AGENT] Apply button click failed: {e}")
                continue
        return False

    def _auto_fill_form(self, profile: dict) -> int:
        """Use LLM to intelligently fill form fields based on profile."""
        if not profile or not self.auto_apply:
            return 0

        profile_content = PROFILE_FILE.read_text(encoding='utf-8') if PROFILE_FILE.exists() else str(profile)
        print(f"[DEBUG] Profile loaded: {len(profile_content)} chars")
        print(f"[DEBUG PROFILE SNIPPET]\n{profile_content[:300]}")

        # Get form fields from current page snapshot
        try:
            snapshot = snapshot_page(self.page)
            data = json.loads(snapshot)
            elements = data.get('elements', [])
        except:
            elements = []

        # Filter to input elements only
        input_fields = [
            {k: el.get(k) for k in ['index', 'tag', 'name', 'id', 'placeholder', 'ariaLabel', 'dataTestid']}
            for el in elements
            if el.get('tag') in ('input', 'textarea') and el.get('name')
        ]

        # Check what page we're on
        current_url = self.page.url.lower()
        print(f"[DEBUG] Current URL: {current_url}")
        print(f"[DEBUG] Found {len(input_fields)} input fields")

        if not input_fields:
            print("[DEBUG] No input fields found - this page may be review/confirm page")
            return 0

        # DEBUG: Print form fields
        print("[DEBUG FORM FIELDS]")
        for f in input_fields:
            print(f"  idx={f['index']} name='{f.get('name','')}' placeholder='{f.get('placeholder','')}' label='{f.get('ariaLabel','')}'")

        # Ask LLM to map profile values to form fields
        field_mappings = _extract_field_values_from_profile(profile_content, input_fields)
        print(f"[DEBUG LLM RESPONSE] {field_mappings}")

        filled = 0
        for idx_str, value in field_mappings.items():
            try:
                idx = int(idx_str)
                # Find element by index in original elements list
                el_data = next((e for e in elements if e.get('index') == idx), None)
                if not el_data:
                    continue

                # Build safe selectors (skip empty values)
                selectors = []
                if el_data.get('name'):
                    selectors.append(f'input[name="{el_data["name"]}"]')
                    selectors.append(f'textarea[name="{el_data["name"]}"]')
                if el_data.get('id'):
                    selectors.append(f'#{el_data["id"]}')
                if el_data.get('dataTestid'):
                    selectors.append(f'[data-testid="{el_data["dataTestid"]}"]')

                for selector in selectors:
                    try:
                        elem = self.page.query_selector(selector)
                        if elem and elem.is_visible() and elem.is_enabled():
                            _human_delay(300, 700)
                            _human_type(self.page, elem, value)
                            if self.verbose:
                                print(f"[AGENT] LLM-filled [{idx}]: {value[:30]}...")
                            filled += 1
                            break
                    except:
                        pass
            except Exception as e:
                if self.verbose:
                    print(f"[AGENT] Fill failed for {idx_str}: {e}")

        return filled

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
        # Load profile once at start for auto-filling forms
        profile = _load_profile()
        if profile and self.verbose:
            print(f"[AGENT] Loaded profile with {len(profile)} fields")
        elif self.verbose:
            print(f"[AGENT] Profile empty or not found")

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

            # STEP 0: On first step with auto_apply, find and click Apply button first
            if self.auto_apply and step == 0:
                apply_clicked = self._find_and_click_apply_button()
                if apply_clicked:
                    if self.verbose:
                        print(f"[AGENT] Clicked Apply button, moving to form...")
                    continue  # Move to next step (form page)

            # STEP 0b: On resume selection page, DO NOT select anything - just click Continue/Skip
            # This forces Indeed to show contact/experience fields instead of using resume defaults
            if self.auto_apply and 'resume-selection' in self.page.url.lower():
                # Don't fill any resume field - let Indeed show the full form
                # Click the Skip or Continue button (which might skip this step entirely)
                for selector in [
                    'button:has-text("Skip to application")',
                    'button:has-text("Continue without uploading")',
                    '[data-testid="skip-button"]',
                    'button:has-text("Skip")',
                ]:
                    try:
                        btn = self.page.locator(selector).first
                        if btn.is_visible(timeout=1000):
                            btn.scroll_into_view_if_needed()
                            _human_delay(500, 1000)
                            btn.click(force=True)
                            if self.verbose:
                                print(f"[AGENT] Skipped resume selection")
                            _human_delay(1500, 2500)  # Wait for next page
                            continue
                    except:
                        pass

            # STEP 1: Auto-fill form fields (runs every step for multi-step forms)
            if profile:
                filled = self._auto_fill_form(profile)
                if filled > 0 and self.verbose:
                    print(f"[AGENT] Auto-filled {filled} form fields")

            decision = self._llm_decide_action(snapshot)
            self.history.append({"step": step+1, "decision": decision, "url": self.page.url})

            if decision.startswith('done'):
                msg = decision[5:].strip() if len(decision) > 4 else "Task completed"
                return {"success": True, "message": msg, "steps": step+1, "history": self.history}

            if decision.startswith('fail'):
                msg = decision[5:].strip() if len(decision) > 4 else "Could not complete"
                return {"success": False, "message": msg, "steps": step+1, "history": self.history}

            action, args = self._parse_action(decision)

            auto_clicked = False  # Track if STEP 1 handled the click

            if action == 'click':
                idx = args[0]
                el = element_map.get(idx)
                if el:
                    try:
                        # STEP 1: Always try Continue/Next buttons FIRST — non-negotiable for forms
                        for selector in [
                            'button:has-text("Continue")',
                            '[data-testid="continue-button"]',
                            'button:has-text("Next")',
                            'button:has-text("Submit")',
                        ]:
                            try:
                                btns = self.page.locator(selector)
                                if btns.count() > 0:
                                    for btn in btns.all():
                                        try:
                                            # Try to make visible if not, then click
                                            btn.scroll_into_view_if_needed()
                                            _human_delay(200, 400)
                                            if btn.is_visible(timeout=2000):
                                                btn.click(force=True)
                                                if self.verbose:
                                                    print(f"[AGENT] Auto-clicked: {selector}")
                                                auto_clicked = True
                                                break
                                            elif btn.is_enabled(timeout=500):
                                                btn.click(force=True)
                                                if self.verbose:
                                                    print(f"[AGENT] Auto-clicked (enabled): {selector}")
                                                auto_clicked = True
                                                break
                                        except:
                                            continue
                            except:
                                pass
                        if auto_clicked:
                            continue  # Loop to next step instead of returning from run()

                        # STEP 2: Then try the LLM's chosen element
                        all_els = self.page.query_selector_all(
                            'button, a, input, textarea, select, [role="button"], [role="link"]'
                        )
                        matched = [e for e in all_els if
                                   (e.inner_text().strip() == el['text']) or
                                   (e.get_attribute('aria-label') == el['ariaLabel']) or
                                   (e.get_attribute('data-testid') == el['dataTestid'])]
                        if matched:
                            matched[0].click()
                            if self.verbose:
                                print(f"[AGENT] Clicked: {el['text'] or el['tag']}")
                        else:
                            el_text = (el['text'] or '').lower().strip()
                            for e in all_els:
                                btn_text = (e.inner_text() or '').strip().lower()
                                if el_text and btn_text and (el_text in btn_text or btn_text in el_text):
                                    e.click()
                                    if self.verbose:
                                        print(f"[AGENT] Clicked (partial): {e.inner_text().strip()}")
                                    return
                            if idx < len(all_els):
                                target = all_els[idx]
                                try:
                                    target.scroll_into_view_if_needed()
                                    target.click(force=True)
                                except:
                                    target.click()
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
                try:
                    self.page.evaluate('window.scrollBy(0, 400)')
                except:
                    self.page.keyboard.press('PageDown')
                _human_delay(500, 1000)

            elif action == 'wait':
                self.page.wait_for_timeout(args[0] * 1000)

            # STEP 2: ALWAYS check for Continue/Next buttons after ANY action
            if self.auto_apply:
                for selector in [
                    'button:has-text("Continue")',
                    '[data-testid="continue-button"]',
                    'button:has-text("Next")',
                    'button:has-text("Submit")',
                ]:
                    try:
                        btns = self.page.locator(selector)
                        if btns.count() > 0:
                            for btn in btns.all():
                                try:
                                    btn.scroll_into_view_if_needed()
                                    _human_delay(300, 600)
                                    if btn.is_enabled(timeout=1000):
                                        btn.click(force=True)
                                        if self.verbose:
                                            print(f"[AGENT] STEP2 Auto-clicked: {selector}")
                                        break
                                except:
                                    continue
                    except:
                        pass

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


def agentic_read_job_page(job_url: str, task: str = None, auto_apply: bool = False) -> dict:
    """
    Navigate to a job page using Playwright with Indeed session cookies.
    Engage URLs are opened directly — they resolve properly with session cookies.

    Args:
        job_url: The Indeed job URL to navigate to
        task: Custom task for the LLM agent (optional)
        auto_apply: If True, also fills forms and attempts to submit application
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

        agent = BrowserAgent(page, task=task, verbose=True, auto_apply=auto_apply)

        if auto_apply:
            # For auto-apply: navigate through the entire form flow
            result = agent.run(max_steps=20)
        else:
            # For read-only: just read the job page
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

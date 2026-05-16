"""
Indeed SmartApply Automation
Uses saved cookies to navigate and apply to jobs
Multi-step form handling for Indeed Easy Apply
"""
import json
import pickle
import re
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from typing import Optional

SESSIONS_DIR = Path(__file__).parent.parent / "data" / "indeed_sessions"
COOKIES_FILE = SESSIONS_DIR / "cookies.pkl"
SESSION_FILE = SESSIONS_DIR / "session.json"

# Stealth config - avoid bot detection
STEALTH_ARGS = [
    '--disable-blink-features=AutomationControlled',
    '--exclude-switches', 'enable-automation',
    '--disable-infobars',
    '--no-first-run',
    '--no-sandbox',
    '--disable-dev-shm-usage',
    '--disable-gpu',
]

def load_cookies():
    """Load saved cookies from file"""
    if not COOKIES_FILE.exists():
        return None
    try:
        with open(COOKIES_FILE, 'rb') as f:
            cookies = pickle.load(f)
        print(f"[DEBUG] Loaded {len(cookies)} cookies")
        return cookies
    except Exception as e:
        print(f"[ERROR] Failed to load cookies: {e}")
        return None

def check_session_valid() -> bool:
    """Check if we have a valid Indeed session"""
    if not SESSION_FILE.exists():
        return False
    try:
        with open(SESSION_FILE, 'r') as f:
            session = json.load(f)
        return session.get("logged_in", False)
    except:
        return False

def apply_to_job(apply_url: str, profile_data: dict, resume_content: str = None) -> dict:
    """
    Navigate to Indeed SmartApply form and submit application.

    Args:
        apply_url: The smartapply.indeed.com URL with jk param
        profile_data: Dict with name, email, phone, address, etc.
        resume_content: Optional resume text to paste

    Returns:
        dict with status, message, and any error details
    """
    if not check_session_valid():
        return {
            "success": False,
            "error": "Not logged in. Please login first via /indeed/login",
            "action_needed": "login"
        }

    cookies = load_cookies()
    if not cookies:
        return {
            "success": False,
            "error": "No cookies found. Please login again.",
            "action_needed": "login"
        }

    print(f"[DEBUG] Starting apply automation for: {apply_url[:80]}...")

    browser = None
    playwright = None

    try:
        # Start playwright with stealth mode
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(
            headless=False,  # Always non-headless for SmartApply
            args=STEALTH_ARGS
        )

        # Create context with saved cookies
        context = browser.new_context(
            viewport={'width': 1280, 'height': 800},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
        )

        # Add cookies
        context.add_cookies(cookies)

        page = context.new_page()

        # Remove automation detection
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        print("[DEBUG] Navigating to apply URL...")
        page.goto(apply_url, timeout=30000)

        # Wait for page to settle
        page.wait_for_timeout(3000)

        # Check if redirected to login (session expired)
        if "login" in page.url.lower():
            return {
                "success": False,
                "error": "Session expired. Please login again.",
                "action_needed": "relogin"
            }

        # Step through the multi-step form
        result = _handle_smartapply_form(page, profile_data, resume_content)

        # Close gracefully
        page.close()
        context.close()
        browser.close()
        playwright.stop()

        return result

    except Exception as e:
        print(f"[ERROR] Apply automation failed: {e}")
        if browser:
            try:
                browser.close()
            except:
                pass
        if playwright:
            try:
                playwright.stop()
            except:
                pass
        return {
            "success": False,
            "error": str(e)
        }

def _handle_smartapply_form(page, profile: dict, resume_text: str = None) -> dict:
    """
    Handle Indeed SmartApply multi-step form.
    Steps typically: Contact Info → Resume → Cover Letter → Questions → Review → Submit
    """
    print("[DEBUG] Starting SmartApply form handling...")

    step = 0
    max_steps = 10
    errors = []

    while step < max_steps:
        step += 1
        print(f"[DEBUG] Form step {step}: {page.url[:100]}")

        try:
            # Check for error states
            page.wait_for_timeout(1000)

            # Look for "Already applied" or errors
            error_selectors = [
                '.indeed-checkmark',  # Success indicator
                '[data-testid="already-applied"]',
                '.error-message',
                '#indeed-apply-error'
            ]

            for selector in error_selectors:
                try:
                    elem = page.query_selector(selector)
                    if elem:
                        text = elem.inner_text()
                        if "already" in text.lower() or "applied" in text.lower():
                            return {
                                "success": True,
                                "message": "Already applied to this job",
                                "status": "already_applied"
                            }
                except:
                    pass

            # Try to find and fill form fields based on current step
            filled = _fill_current_step(page, profile, resume_text, step)

            if not filled:
                # Maybe we've reached the end or there's an unexpected state
                if _is_review_page(page):
                    print("[DEBUG] Reached review page - ready to submit")
                    break

            # Click "Next" or "Continue" button
            next_clicked = _click_next_button(page)

            if not next_clicked:
                print("[DEBUG] No next button found - checking page state...")
                # Check if we're done
                if "confirmation" in page.url.lower() or _is_success_page(page):
                    return {
                        "success": True,
                        "message": "Application submitted successfully!",
                        "status": "submitted"
                    }
                break

            page.wait_for_timeout(2000)  # Wait for form transition

        except Exception as e:
            print(f"[DEBUG] Step {step} error: {e}")
            errors.append(str(e))
            page.wait_for_timeout(1000)
            continue

    # Try to submit from review page
    if _is_review_page(page):
        return _submit_application(page)
    else:
        return {
            "success": False,
            "message": "Could not complete form - unexpected page state",
            "errors": errors,
            "current_url": page.url
        }

def _fill_current_step(page, profile: dict, resume_text: str, step: int) -> bool:
    """Fill form fields based on current step"""
    filled = False

    # Common field selectors for Indeed SmartApply
    field_mapping = {
        # Contact Info
        'name': ['input[name="name"]', '#input-name', '[data-testid="name"]'],
        'email': ['input[name="email"]', '#input-email', '[data-testid="email"]'],
        'phone': ['input[name="phone"]', '#input-phone', '[data-testid="phone"]'],
        'address': ['input[name="address"]', '#input-address', '[data-testid="street1"]'],
        'city': ['input[name="city"]', '#input-city'],
        'state': ['input[name="state"]', 'select[name="state"]', '#state-select'],
        'zip': ['input[name="zip"]', '#input-zip', '[data-testid="zipcode"]'],

        # Resume step
        'resume_upload': ['input[type="file"]', '[data-testid="resume-upload"]'],

        # Cover letter
        'cover_letter': ['textarea[name="coverLetter"]', '#cover-letter-textarea'],
    }

    # Fill text fields
    for field, selectors in field_mapping.items():
        value = profile.get(field) or profile.get(field.replace('_', ''))
        if not value:
            continue

        for selector in selectors:
            try:
                elem = page.query_selector(selector)
                if elem and elem.is_visible():
                    elem.fill(value)
                    print(f"[DEBUG] Filled {field} with: {value[:30]}...")
                    filled = True
                    break
            except:
                pass

    # Handle phone formatting (remove any non-digits, format as needed)
    phone = profile.get('phone') or profile.get('phone_number')
    if phone:
        clean_phone = re.sub(r'[^\d]', '', phone)
        phone_selectors = ['input[name="phone"]', '#input-phone', '[data-testid="phone"]']
        for selector in phone_selectors:
            try:
                elem = page.query_selector(selector)
                if elem and elem.is_visible():
                    elem.fill(clean_phone)
                    filled = True
                    break
            except:
                pass

    # Try to upload resume if available
    if resume_text:
        file_input = page.query_selector('input[type="file"]')
        if file_input and file_input.is_visible():
            print("[DEBUG] Resume upload field detected - would need file path")

    return filled

def _click_next_button(page) -> bool:
    """Click the next/continue button on the form - ALWAYS prioritize Continue buttons on CV confirmation"""
    # FIRST: Auto-click any Continue/Next/Submit buttons (non-negotiable for form progression)
    # This runs BEFORE LLM decision - ensures CV confirmation page works
    priority_selectors = [
        'button:has-text("Continue")',
        'button:has-text("Next")',
        'button:has-text("Submit Application")',
        'button:has-text("Submit")',
        '[data-testid="continue-button"]',
        'button[type="submit"]',
        'a:has-text("Continue")',
    ]

    print("[DEBUG] STEP 1: Auto-clicking Continue/Next buttons...")
    for selector in priority_selectors:
        try:
            buttons = page.query_selector_all(selector)
            for button in buttons:
                try:
                    if not button.is_visible():
                        continue
                    if not button.is_enabled():
                        continue
                    button_text = (button.inner_text() or '').strip()
                    # Skip back buttons
                    if 'back' in button_text.lower():
                        continue
                    # Skip secondary buttons like "Save draft" or "Cancel"
                    skip_words = ['save', 'draft', 'cancel', 'upload', 'choose']
                    if any(word in button_text.lower() for word in skip_words):
                        continue

                    print(f"[DEBUG] Auto-clicking: '{button_text[:50]}' ({selector})")
                    button.scroll_into_view_if_needed()
                    button.click(force=True)
                    return True
                except Exception as e:
                    print(f"[DEBUG] Button click failed: {e}")
                    continue
        except:
            pass

    print("[DEBUG] No Continue/Next buttons found, trying general submit...")
    # Fallback: try any enabled submit button
    try:
        submit_buttons = page.query_selector_all('button[type="submit"]')
        for btn in submit_buttons:
            if btn.is_visible() and btn.is_enabled():
                btn.click(force=True)
                return True
    except:
        pass

    return False

def _is_review_page(page) -> bool:
    """Check if we're on the review page"""
    review_indicators = [
        'Review Your Application',
        'review-submit',
        'application-review',
        'confirm-and-submit'
    ]
    try:
        content = page.content()
        return any(indicator.lower() in content.lower() for indicator in review_indicators)
    except:
        return False

def _is_success_page(page) -> bool:
    """Check if application was submitted successfully"""
    success_indicators = [
        'application submitted',
        'success',
        'confirmation',
        'thank you for applying'
    ]
    try:
        content = page.content()
        return any(indicator.lower() in content.lower() for indicator in success_indicators)
    except:
        return False

def _submit_application(page) -> dict:
    """Submit the application from review page"""
    print("[DEBUG] Submitting application...")

    submit_selectors = [
        'button:has-text("Submit Application")',
        'button:has-text("Submit")',
        '[data-testid="submit-application"]',
        '#submit-application-button'
    ]

    for selector in submit_selectors:
        try:
            button = page.query_selector(selector)
            if button and button.is_visible():
                button.click()
                page.wait_for_timeout(3000)  # Wait for submission

                if _is_success_page(page):
                    return {
                        "success": True,
                        "message": "Application submitted successfully!",
                        "status": "submitted"
                    }
                break
        except:
            pass

    # Take screenshot for debugging
    try:
        page.screenshot(path=str(SESSIONS_DIR / "apply_result.png"))
    except:
        pass

    return {
        "success": False,
        "message": "Submit button not found or click failed",
        "current_url": page.url
    }

def apply_batch(jobs: list[dict], profile: dict) -> dict:
    """
    Apply to multiple jobs in batch.

    Args:
        jobs: List of dicts with 'apply_url' key
        profile: Profile data dict

    Returns:
        Summary of application results
    """
    results = {
        "total": len(jobs),
        "successful": 0,
        "failed": 0,
        "already_applied": 0,
        "details": []
    }

    for i, job in enumerate(jobs):
        print(f"[DEBUG] Processing job {i+1}/{len(jobs)}: {job.get('company', 'Unknown')}")

        apply_url = job.get('apply_url')
        if not apply_url:
            results["failed"] += 1
            results["details"].append({
                "company": job.get('company'),
                "status": "failed",
                "error": "No apply URL"
            })
            continue

        result = apply_to_job(apply_url, profile, job.get('resume_text'))

        if result.get("success"):
            results["successful"] += 1
            if result.get("status") == "already_applied":
                results["already_applied"] += 1
        else:
            results["failed"] += 1

        results["details"].append({
            "company": job.get('company'),
            "role": job.get('role'),
            "status": result.get("status") or ("success" if result.get("success") else "failed"),
            "message": result.get("message"),
            "error": result.get("error")
        })

        # Delay between applications to avoid rate limiting
        if i < len(jobs) - 1:
            time.sleep(5)

    return results
"""
Indeed session management - Phase 1
Stores login session for auto-apply feature
"""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
import pickle

SESSIONS_DIR = Path(__file__).parent.parent / "data" / "indeed_sessions"
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)

SESSION_FILE = SESSIONS_DIR / "session.json"
COOKIES_FILE = SESSIONS_DIR / "cookies.pkl"

def save_session(page, email: str):
    """Save Indeed session after successful login"""
    cookies = page.context.cookies()

    session_data = {
        "email": email,
        "logged_in": True,
    }

    with open(SESSION_FILE, 'w') as f:
        json.dump(session_data, f)

    with open(COOKIES_FILE, 'wb') as f:
        pickle.dump(cookies, f)

    print(f"[DEBUG] Session saved for {email}")

def get_session_status() -> dict:
    """Check if we have a valid Indeed session"""
    if not SESSION_FILE.exists() or not COOKIES_FILE.exists():
        return {"logged_in": False, "email": None}

    try:
        with open(SESSION_FILE, 'r') as f:
            session = json.load(f)
        return {
            "logged_in": session.get("logged_in", False),
            "email": session.get("email", None)
        }
    except Exception as e:
        print(f"[ERROR] Failed to read session: {e}")
        return {"logged_in": False, "email": None}

def clear_session():
    """Clear stored session"""
    if SESSION_FILE.exists():
        SESSION_FILE.unlink()
    if COOKIES_FILE.exists():
        COOKIES_FILE.unlink()
    print("[DEBUG] Session cleared")

def login_to_indeed(email: str = None, password: str = None) -> dict:
    """
    Login to Indeed and save session.
    Supports both email/password and Google OAuth.
    If email/password provided, uses direct login.
    Otherwise, opens page for Google OAuth.
    """
    print(f"[DEBUG] Starting Indeed login")

    # Check if we already have a valid session — if so, skip browser launch
    if SESSION_FILE.exists() and COOKIES_FILE.exists():
        try:
            with open(SESSION_FILE, 'r') as f:
                session = json.load(f)
            if session.get("logged_in"):
                print("[DEBUG] Valid session already exists, skipping browser login")
                return {
                    "success": True,
                    "message": "Already logged in. Session restored from cookies."
                }
        except Exception:
            pass

    browser = None
    try:
        p = sync_playwright().start()
        # Use stealth mode to help avoid Cloudflare detection
        browser = p.chromium.launch(
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]
        )
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
            locale='en-US',
        )
        page = context.new_page()

        # Route: try direct login page first (avoids /auth Cloudflare gate)
        login_urls = [
            "https://secure.indeed.com/account/login?hl=en&continue=https%3A%2F%2Fwww.indeed.com%2Faccount",
            "https://www.indeed.com/account/login",
            "https://secure.indeed.com/auth?hl=en&co=US&continue=https%3A%2F%2Fwww.indeed.com%2Faccount&tmpl=desktop",
        ]

        login_url = login_urls[0]
        for url in login_urls:
            try:
                print(f"[DEBUG] Trying URL: {url}")
                page.goto(url, timeout=45000)
                page.wait_for_timeout(3000)

                # Check if Cloudflare challenge is blocking
                page_content = page.inner_html('body')
                if 'cloudflare' in page_content.lower() or 'just a moment' in page_content.lower():
                    print(f"[DEBUG] Cloudflare challenge detected on {url}, trying next...")
                    continue
                break
            except Exception as e:
                print(f"[DEBUG] Failed to load {url}: {e}")
                continue

        # Wait for page to stabilize (Cloudflare or normal load)
        print("[DEBUG] Waiting for page to load...")
        try:
            page.wait_for_load_state('networkidle', timeout=15000)
        except:
            pass
        page.wait_for_timeout(3000)

        # Take debug screenshot
        try:
            page.screenshot(path=str(SESSIONS_DIR / "indeed_login_debug.png"), full_page=True)
            print("[DEBUG] Screenshot saved")
        except Exception as e:
            print(f"[DEBUG] Screenshot failed: {e}")

        current_url = page.url
        print(f"[DEBUG] Current URL: {current_url}")

        # Check page content for login form elements
        body_html = page.inner_html('body')
        has_cloudflare = 'cloudflare' in body_html.lower() or 'just a moment' in body_html.lower() or 'checking your browser' in body_html.lower()

        if has_cloudflare:
            print("[ERROR] Cloudflare challenge is blocking. Indeed requires browser verification.")
            browser.close()
            p.stop()
            return {
                "success": False,
                "error": "Cloudflare challenge detected. Please log in manually via your browser and copy cookies, or try again later when Indeed's challenge clears."
            }

        # Look for sign-in elements
        google_button = None
        email_input = None
        password_input = None

        # Google OAuth button selectors
        google_selectors = [
            'button:has-text("Sign in with Google")',
            'button:has-text("Continue with Google")',
            '[data-provider="google"]',
            '.google-signin-button',
        ]

        for selector in google_selectors:
            try:
                btn = page.query_selector(selector)
                if btn and btn.is_visible():
                    google_button = btn
                    print(f"[DEBUG] Found Google button: {selector}")
                    break
            except:
                continue

        # Email/password inputs (fallback)
        if not google_button:
            try:
                email_input = page.query_selector('input[type="email"], input[name="email"], input[id="email"]')
                password_input = page.query_selector('input[type="password"], input[name="password"]')
            except:
                pass

        if not google_button and not email_input:
            # Try clicking "Sign in" link that goes to login page
            signin_links = page.query_selector_all('a[href*="login"]')
            for link in signin_links:
                try:
                    link_text = link.inner_text().lower()
                    if 'sign in' in link_text:
                        print(f"[DEBUG] Clicking Sign in link...")
                        link.click()
                        page.wait_for_timeout(3000)
                        break
                except:
                    continue

            # Refresh URL check after potential navigation
            current_url = page.url
            print(f"[DEBUG] URL after sign-in click: {current_url}")

            # If already on account page, login succeeded
            if "/account" in current_url.lower():
                print("[DEBUG] Already on account page — login successful")
                save_session(page, "google_oauth")
                browser.close()
                p.stop()
                return {"success": True, "message": "Login successful! Session saved."}

        # Final check after any navigation
        body_html = page.inner_html('body')
        if 'cloudflare' in body_html.lower() or 'just a moment' in body_html.lower():
            print("[ERROR] Cloudflare challenge blocking after sign-in click")
            browser.close()
            p.stop()
            return {
                "success": False,
                "error": "Cloudflare challenge detected. Cannot proceed with automated login."
            }

        # Try Google button again
        for selector in google_selectors:
            try:
                btn = page.query_selector(selector)
                if btn and btn.is_visible():
                    google_button = btn
                    break
            except:
                continue

        if not google_button:
            # Re-check for email/password form
            try:
                email_input = page.query_selector('input[type="email"], input[name="email"], input[id="email"]')
                password_input = page.query_selector('input[type="password"]')
            except:
                pass

        if not google_button and not email_input:
            # If already redirected to account page, login was successful
            if "/account" in current_url.lower():
                print("[DEBUG] Already on account page — login successful")
                save_session(page, "google_oauth")
                browser.close()
                p.stop()
                return {
                    "success": True,
                    "message": "Login successful! Session saved."
                }

            print(f"[DEBUG] No login form found. Page URL: {page.url}")
            browser.close()
            p.stop()
            return {
                "success": False,
                "error": f"No login form found. Page may have changed. URL: {page.url}"
            }

        # --- Email/Password Login path ---
        if email_input and password_input and email and password:
            print("[DEBUG] Using email/password login...")
            email_input.fill(email)
            page.wait_for_timeout(500)
            password_input.fill(password)
            page.wait_for_timeout(500)
            # Find and click submit button
            submit = page.query_selector('button[type="submit"], input[type="submit"]')
            if submit:
                submit.click()
            page.wait_for_timeout(5000)

        # --- Google OAuth path ---
        elif google_button:
            print("[DEBUG] Clicking Google sign-in button...")
            google_button.click()
            page.wait_for_timeout(5000)
            # Check if already on account page after click
            if "/account" in page.url.lower():
                print("[DEBUG] Redirected to account page — login successful")
                save_session(page, "google_oauth")
                browser.close()
                p.stop()
                return {"success": True, "message": "Login successful! Session saved."}

        # Wait for redirect back to Indeed
        page.wait_for_timeout(3000)
        try:
            page.wait_for_load_state('domcontentloaded', timeout=10000)
        except:
            pass

        current_url = page.url
        print(f"[DEBUG] Current URL after login attempt: {current_url}")

        if "login" in current_url.lower() and "account" not in current_url.lower():
            print("[DEBUG] Still on login page - login may have failed")
            browser.close()
            p.stop()
            return {
                "success": False,
                "error": "Login may have failed or requires 2FA verification. Please try again."
            }

        # Login successful - save session
        user_email = None
        try:
            email_element = page.query_selector('[data-testid="account-menu-trigger"] span, .user-email')
            if email_element:
                user_email = email_element.inner_text()
        except:
            pass

        save_session(page, user_email or "google_oauth")
        print("[DEBUG] Session saved successfully!")

        browser.close()
        p.stop()
        return {
            "success": True,
            "message": "Login successful! Session saved."
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        err_str = str(e)
        print(f"[ERROR] Login failed: {err_str}")
        if browser:
            try:
                browser.close()
            except:
                pass
        try:
            p.stop()
        except:
            pass
        return {"success": False, "error": err_str}
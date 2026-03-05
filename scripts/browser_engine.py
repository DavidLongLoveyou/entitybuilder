"""
Browser Engine — Playwright wrapper for Entity Builder V2
==========================================================
Manages browser lifecycle, cookie persistence, and stealth mode.
Each site gets its own cookies stored per-project in the DB.
"""
import asyncio
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from db import save_cookie, get_cookie, delete_cookie


class BrowserEngine:
    """Playwright browser wrapper with cookie persistence and stealth."""

    def __init__(self, headless=False, timeout=30000):
        self.headless = headless
        self.timeout = timeout
        self.playwright = None
        self.browser = None
        self.context = None
        self._pages = {}  # site_name -> page

    async def launch(self):
        """Start Playwright browser with stealth configuration."""
        from playwright.async_api import async_playwright

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process',
            ]
        )
        # Default context with realistic settings
        self.context = await self.browser.new_context(
            viewport={'width': 1366, 'height': 768},
            user_agent=(
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/121.0.0.0 Safari/537.36'
            ),
            locale='en-US',
            timezone_id='Asia/Ho_Chi_Minh',
        )
        self.context.set_default_timeout(self.timeout)

        # Stealth: mask webdriver detection
        await self.context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => false });
            Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
            window.chrome = { runtime: {} };
            Object.defineProperty(navigator, 'maxTouchPoints', { get: () => 0 });
        """)

        return self

    async def new_page(self, site_name, project_id):
        """Create a new page for a site, loading cookies if available."""
        cookie_record = get_cookie(site_name, project_id)
        if cookie_record and cookie_record.get('cookie_data'):
            cookies = cookie_record['cookie_data']
            if isinstance(cookies, list):
                # Filter valid cookies (must have name and value)
                valid = [c for c in cookies if c.get('name') and c.get('value')]
                if valid:
                    await self.context.add_cookies(valid)

        page = await self.context.new_page()
        self._pages[site_name] = page
        return page

    async def save_page_cookies(self, site_name, project_id):
        """Save current context cookies for a site to DB."""
        cookies = await self.context.cookies()
        # Filter cookies relevant to this site domain
        site_cookies = [
            c for c in cookies
            if site_name in c.get('domain', '')
        ]
        if site_cookies:
            save_cookie(site_name, project_id, site_cookies)
            return len(site_cookies)
        return 0

    async def close_page(self, site_name):
        """Close a specific site's page."""
        page = self._pages.pop(site_name, None)
        if page and not page.is_closed():
            await page.close()

    async def close(self):
        """Close browser and cleanup."""
        for site_name in list(self._pages.keys()):
            await self.close_page(site_name)
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    def get_page(self, site_name):
        """Get existing page for a site."""
        return self._pages.get(site_name)

    @property
    def open_pages(self):
        """Number of currently open pages."""
        return len(self._pages)

    # --- Convenience methods ---

    async def goto(self, page, url, wait_until='domcontentloaded'):
        """Navigate to URL with error handling."""
        try:
            await page.goto(url, wait_until=wait_until, timeout=self.timeout)
            return True
        except Exception as e:
            print(f"  ❌ Navigation failed: {url} — {e}")
            return False

    async def safe_click(self, page, selector, timeout=5000):
        """Click an element with error handling."""
        try:
            await page.wait_for_selector(selector, timeout=timeout)
            await page.click(selector)
            return True
        except Exception:
            return False

    async def safe_fill(self, page, selector, value, timeout=5000):
        """Fill an input field with error handling."""
        try:
            await page.wait_for_selector(selector, timeout=timeout)
            await page.fill(selector, value)
            return True
        except Exception:
            return False

    async def human_type(self, page, selector, text, delay_ms=50):
        """Type text character by character like a human."""
        try:
            await page.wait_for_selector(selector, timeout=5000)
            await page.click(selector)
            await page.type(selector, text, delay=delay_ms)
            return True
        except Exception:
            return False

    async def screenshot(self, page, path):
        """Take a screenshot."""
        try:
            await page.screenshot(path=path, full_page=False)
            return True
        except Exception:
            return False

    async def evaluate_js(self, page, script):
        """Execute JavaScript on the page."""
        try:
            return await page.evaluate(script)
        except Exception as e:
            print(f"  ❌ JS eval failed: {e}")
            return None

    async def wait_for_popup(self, page, action_fn, timeout=10000):
        """Wait for a popup window after performing an action."""
        try:
            async with page.context.expect_page(timeout=timeout) as popup_info:
                await action_fn()
            popup = await popup_info.value
            await popup.wait_for_load_state()
            return popup
        except Exception:
            return None


# --- Sync wrapper for use from non-async code ---

class BrowserEngineSync:
    """Synchronous wrapper around BrowserEngine for use in scripts."""

    def __init__(self, headless=False, timeout=30000):
        self._engine = BrowserEngine(headless=headless, timeout=timeout)
        self._loop = None

    def _get_loop(self):
        if self._loop is None or self._loop.is_closed():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
        return self._loop

    def launch(self):
        return self._get_loop().run_until_complete(self._engine.launch())

    def new_page(self, site_name, project_id):
        return self._get_loop().run_until_complete(
            self._engine.new_page(site_name, project_id)
        )

    def save_page_cookies(self, site_name, project_id):
        return self._get_loop().run_until_complete(
            self._engine.save_page_cookies(site_name, project_id)
        )

    def close_page(self, site_name):
        return self._get_loop().run_until_complete(self._engine.close_page(site_name))

    def close(self):
        return self._get_loop().run_until_complete(self._engine.close())

    @property
    def open_pages(self):
        return self._engine.open_pages


if __name__ == "__main__":
    print("BrowserEngine module loaded successfully.")
    print("Usage: from browser_engine import BrowserEngine")
    print("  engine = BrowserEngine(headless=False)")
    print("  await engine.launch()")
    print("  page = await engine.new_page('quora.com', project_id)")

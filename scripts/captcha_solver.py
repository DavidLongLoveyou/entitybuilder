"""
CAPTCHA Solver — AI-powered CAPTCHA bypass for Entity Builder V2
================================================================
Adapted from: https://github.com/aydinnyunus/ai-captcha-bypass
Uses Gemini or OpenAI Vision API to analyze and solve CAPTCHAs.
Max 2 attempts then HUMAN_NEEDED.
"""
import asyncio
import base64
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)


class CaptchaSolver:
    """AI-powered CAPTCHA solver using vision models."""

    # Known CAPTCHA selectors (common patterns)
    CAPTCHA_INDICATORS = [
        'iframe[src*="recaptcha"]',
        'iframe[src*="hcaptcha"]',
        '.g-recaptcha',
        '.h-captcha',
        'img[alt*="captcha" i]',
        'img[src*="captcha" i]',
        'input[name*="captcha" i]',
        '#captcha',
        '.captcha',
    ]

    MAX_ATTEMPTS = 2

    def __init__(self, provider='gemini', api_key=None):
        """
        Args:
            provider: 'gemini' or 'openai'
            api_key: API key for the provider
        """
        self.provider = provider
        self.api_key = api_key or os.environ.get(
            'GOOGLE_API_KEY' if provider == 'gemini' else 'OPENAI_API_KEY', ''
        )

    async def detect(self, page):
        """
        Detect if the current page has a CAPTCHA.
        Returns: captcha type str or None.
        """
        for selector in self.CAPTCHA_INDICATORS:
            try:
                element = await page.query_selector(selector)
                if element:
                    if 'recaptcha' in selector:
                        return 'recaptcha_v2'
                    elif 'hcaptcha' in selector:
                        return 'hcaptcha'
                    else:
                        return 'text'
            except Exception:
                continue
        return None

    async def solve(self, page, captcha_type):
        """
        Attempt to solve a detected CAPTCHA.
        Returns: True if solved, False otherwise.
        """
        for attempt in range(self.MAX_ATTEMPTS):
            print(f"  🔐 CAPTCHA attempt {attempt+1}/{self.MAX_ATTEMPTS}: {captcha_type}")

            try:
                if captcha_type == 'text':
                    success = await self._solve_text_captcha(page)
                elif captcha_type == 'recaptcha_v2':
                    success = await self._solve_recaptcha(page)
                elif captcha_type == 'hcaptcha':
                    success = await self._solve_hcaptcha(page)
                else:
                    print(f"  ⚠️  Unsupported CAPTCHA type: {captcha_type}")
                    return False

                if success:
                    print(f"  ✅ CAPTCHA solved on attempt {attempt+1}")
                    return True

            except Exception as e:
                print(f"  ❌ CAPTCHA solve error: {e}")

        print(f"  ❌ CAPTCHA failed after {self.MAX_ATTEMPTS} attempts → HUMAN_NEEDED")
        return False

    async def handle(self, page):
        """
        Auto-detect and attempt to solve CAPTCHA.
        Returns: 'NO_CAPTCHA', 'SOLVED', or 'HUMAN_NEEDED'
        """
        captcha_type = await self.detect(page)

        if not captcha_type:
            return 'NO_CAPTCHA'

        success = await self.solve(page, captcha_type)
        return 'SOLVED' if success else 'HUMAN_NEEDED'

    # --- Private solver methods ---

    async def _screenshot_element(self, page, selector=None):
        """Screenshot a specific element or the full page, return base64."""
        try:
            if selector:
                element = await page.query_selector(selector)
                if element:
                    screenshot = await element.screenshot()
                    return base64.b64encode(screenshot).decode('utf-8')
            # Fallback: full page screenshot
            screenshot = await page.screenshot()
            return base64.b64encode(screenshot).decode('utf-8')
        except Exception:
            return None

    async def _ask_ai(self, image_b64, prompt):
        """Send image to AI vision model and get text response."""
        if self.provider == 'gemini':
            return await self._ask_gemini(image_b64, prompt)
        elif self.provider == 'openai':
            return await self._ask_openai(image_b64, prompt)
        return None

    async def _ask_gemini(self, image_b64, prompt):
        """Use Google Gemini Vision API."""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel('gemini-2.0-flash')

            # Prepare image
            image_data = base64.b64decode(image_b64)

            response = model.generate_content([
                prompt,
                {'mime_type': 'image/png', 'data': image_data}
            ])

            return response.text.strip() if response.text else None
        except Exception as e:
            print(f"  ❌ Gemini API error: {e}")
            return None

    async def _ask_openai(self, image_b64, prompt):
        """Use OpenAI Vision API."""
        try:
            import openai
            client = openai.OpenAI(api_key=self.api_key)

            response = client.chat.completions.create(
                model='gpt-4o',
                messages=[{
                    'role': 'user',
                    'content': [
                        {'type': 'text', 'text': prompt},
                        {
                            'type': 'image_url',
                            'image_url': {
                                'url': f'data:image/png;base64,{image_b64}'
                            }
                        }
                    ]
                }],
                max_tokens=100
            )

            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"  ❌ OpenAI API error: {e}")
            return None

    async def _solve_text_captcha(self, page):
        """Solve a simple text/image CAPTCHA."""
        # Find CAPTCHA image
        captcha_img = await page.query_selector(
            'img[alt*="captcha" i], img[src*="captcha" i], .captcha img, #captcha img'
        )
        if not captcha_img:
            return False

        image_b64 = await self._screenshot_element(page, 'img[alt*="captcha" i], img[src*="captcha" i]')
        if not image_b64:
            return False

        # Ask AI to read the text
        answer = await self._ask_ai(
            image_b64,
            "Read the text in this CAPTCHA image. Return ONLY the text characters, nothing else. "
            "If you see distorted letters/numbers, try your best to read them accurately."
        )

        if not answer:
            return False

        # Clean the answer (remove spaces, keep only alphanumeric)
        cleaned = ''.join(c for c in answer if c.isalnum())

        # Find the input field for CAPTCHA
        captcha_input = await page.query_selector(
            'input[name*="captcha" i], input[id*="captcha" i], input[placeholder*="captcha" i]'
        )
        if captcha_input:
            await captcha_input.fill(cleaned)
            return True

        return False

    async def _solve_recaptcha(self, page):
        """
        Attempt to solve reCAPTCHA v2.
        First tries the checkbox. If image challenge appears, use AI.
        """
        # Try clicking the checkbox first
        try:
            recaptcha_frame = page.frame_locator('iframe[src*="recaptcha"]')
            checkbox = recaptcha_frame.locator('.recaptcha-checkbox-border')
            await checkbox.click(timeout=5000)
            await asyncio.sleep(2)

            # Check if it was solved (checkbox checkmark appears)
            is_checked = await recaptcha_frame.locator('.recaptcha-checkbox-checked').count()
            if is_checked > 0:
                return True

        except Exception:
            pass

        # If image challenge appeared, screenshot and analyze
        try:
            challenge_frame = page.frame_locator('iframe[src*="recaptcha"][title*="challenge"]')
            image_b64 = await self._screenshot_element(page)
            if not image_b64:
                return False

            answer = await self._ask_ai(
                image_b64,
                "There is a reCAPTCHA image challenge on this page. "
                "Identify which grid squares match the prompt. "
                "Return the grid positions as numbers 1-9 (top-left=1, top-right=3, bottom-left=7, bottom-right=9). "
                "Format: comma-separated numbers like: 1,3,5,7"
            )

            if not answer:
                return False

            # Parse positions and click
            import re
            positions = re.findall(r'\d+', answer)
            for pos in positions:
                pos_num = int(pos)
                if 1 <= pos_num <= 9:
                    row = (pos_num - 1) // 3
                    col = (pos_num - 1) % 3
                    tile = challenge_frame.locator(f'table tr:nth-child({row+1}) td:nth-child({col+1})')
                    await tile.click()
                    await asyncio.sleep(0.3)

            # Click verify
            verify_btn = challenge_frame.locator('#recaptcha-verify-button')
            await verify_btn.click()
            await asyncio.sleep(2)

            return True

        except Exception as e:
            print(f"  ❌ reCAPTCHA challenge failed: {e}")
            return False

    async def _solve_hcaptcha(self, page):
        """Attempt to solve hCaptcha (similar flow to reCAPTCHA)."""
        # hCaptcha is harder — for now, just try the checkbox
        try:
            hcaptcha_frame = page.frame_locator('iframe[src*="hcaptcha"]')
            checkbox = hcaptcha_frame.locator('#checkbox')
            await checkbox.click(timeout=5000)
            await asyncio.sleep(2)
            return True
        except Exception:
            return False


if __name__ == "__main__":
    print("CaptchaSolver module loaded successfully.")
    print("Supported types: text, recaptcha_v2, hcaptcha")
    print("Max attempts: 2 → HUMAN_NEEDED")
    print("Providers: gemini (default), openai")

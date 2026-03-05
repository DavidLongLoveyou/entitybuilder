"""
Email Verifier — OTP/Verification link fetcher for Recipe Executor
===================================================================
Integrates gmail_verify.py IMAP functions into the execution flow.
Can be called from recipe_executor when a site requires email verification.
"""
import asyncio
import json
import re
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from gmail_verify import connect_imap, find_verification_email, extract_urls


class EmailVerifier:
    """Handles email verification during automated execution."""

    # Common OTP patterns (4-8 digits)
    OTP_PATTERNS = [
        r'\b(\d{4,8})\b',                    # Plain digits
        r'(?:code|otp|pin|mã)[:\s]*(\d{4,8})', # "code: 123456"
        r'(\d{4,8})(?:\s*is\s+your)',         # "123456 is your..."
        r'verification\s+code[:\s]*(\d{4,8})', # "verification code: 123456"
    ]

    def __init__(self, gmail_address, gmail_app_password):
        self.gmail = gmail_address
        self.password = gmail_app_password
        self._connection = None

    def connect(self):
        """Establish IMAP connection."""
        self._connection = connect_imap(self.gmail, self.password)
        return self._connection is not None

    def disconnect(self):
        """Close IMAP connection."""
        if self._connection:
            try:
                self._connection.logout()
            except Exception:
                pass
            self._connection = None

    def get_verification_url(self, site_name, wait_time=15, max_retries=3):
        """
        Fetch verification URL from inbox for a specific site.

        Args:
            site_name: Domain to search for (e.g., 'quora.com')
            wait_time: Seconds between retries
            max_retries: Max number of retry attempts

        Returns:
            str: verification URL, or None if not found
        """
        if not self._connection:
            if not self.connect():
                return None

        url = find_verification_email(
            self._connection, site_name,
            wait_time=wait_time, max_retries=max_retries
        )
        return url

    def get_otp_code(self, site_name, wait_time=15, max_retries=3):
        """
        Fetch OTP code from inbox for a specific site.

        Args:
            site_name: Domain to search for
            wait_time: Seconds between retries
            max_retries: Max number of retry attempts

        Returns:
            str: OTP code, or None if not found
        """
        if not self._connection:
            if not self.connect():
                return None

        import imaplib
        import email as email_lib

        self._connection.select("inbox")

        for attempt in range(max_retries):
            # Search for recent emails from site
            status, messages = self._connection.search(
                None, f'(UNSEEN FROM "{site_name}")'
            )
            if status == 'OK' and messages[0]:
                msg_ids = messages[0].split()
                if msg_ids:
                    latest_id = msg_ids[-1]
                    status, msg_data = self._connection.fetch(latest_id, '(RFC822)')
                    if status == 'OK':
                        for response_part in msg_data:
                            if isinstance(response_part, tuple):
                                msg = email_lib.message_from_bytes(response_part[1])
                                body = self._extract_body(msg)
                                otp = self._find_otp(body)
                                if otp:
                                    return otp

            if attempt < max_retries - 1:
                time.sleep(wait_time)

        return None

    def auto_verify(self, page, site_name, verify_type='url'):
        """
        Full auto-verification flow for use with Playwright page.

        Args:
            page: Playwright page (async)
            site_name: Domain
            verify_type: 'url' (click confirm link) or 'otp' (extract code)

        Returns:
            dict: {success, method, value}
        """
        if verify_type == 'url':
            url = self.get_verification_url(site_name)
            if url:
                return {'success': True, 'method': 'url', 'value': url}
        elif verify_type == 'otp':
            code = self.get_otp_code(site_name)
            if code:
                return {'success': True, 'method': 'otp', 'value': code}

        return {'success': False, 'method': verify_type, 'value': None}

    def _extract_body(self, msg):
        """Extract text body from email message."""
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() in ("text/plain", "text/html"):
                    payload = part.get_payload(decode=True)
                    if payload:
                        charset = part.get_content_charset() or 'utf-8'
                        try:
                            body += payload.decode(charset)
                        except (UnicodeDecodeError, LookupError):
                            try:
                                body += payload.decode('latin-1')
                            except Exception:
                                pass
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                charset = msg.get_content_charset() or 'utf-8'
                try:
                    body += payload.decode(charset)
                except (UnicodeDecodeError, LookupError):
                    try:
                        body += payload.decode('latin-1')
                    except Exception:
                        pass
        return body

    def _find_otp(self, body):
        """Extract OTP code from email body text."""
        for pattern in self.OTP_PATTERNS:
            matches = re.findall(pattern, body, re.IGNORECASE)
            if matches:
                # Return the first match that looks like OTP (4-8 digits)
                for m in matches:
                    if 4 <= len(m) <= 8:
                        return m
        return None


# --- Integration helper for recipe_executor ---

async def verify_email_during_execution(page, site_name, gmail_config, verify_type='auto'):
    """
    Called by recipe_executor when a recipe step requires email verification.

    Args:
        page: Playwright page
        site_name: Domain
        gmail_config: dict with 'address' and 'app_password'
        verify_type: 'url', 'otp', or 'auto' (try both)

    Returns:
        dict: {success, method, value}
    """
    verifier = EmailVerifier(
        gmail_config['address'],
        gmail_config['app_password']
    )

    try:
        if not verifier.connect():
            return {'success': False, 'error': 'IMAP connection failed'}

        if verify_type == 'auto':
            # Try URL first, then OTP
            result = verifier.auto_verify(page, site_name, 'url')
            if result['success']:
                # Navigate to verification URL
                await page.goto(result['value'], wait_until='domcontentloaded')
                return result

            result = verifier.auto_verify(page, site_name, 'otp')
            if result['success']:
                return result

            return {'success': False, 'error': 'No verification email found'}
        else:
            result = verifier.auto_verify(page, site_name, verify_type)
            if result['success'] and verify_type == 'url':
                await page.goto(result['value'], wait_until='domcontentloaded')
            return result

    finally:
        verifier.disconnect()


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python email_verifier.py <email> <app_password> <site_name> [url|otp]")
        print("Example: python email_verifier.py user@gmail.com xxxx quora.com url")
        sys.exit(1)

    email_addr = sys.argv[1]
    app_pass = sys.argv[2]
    site = sys.argv[3]
    vtype = sys.argv[4] if len(sys.argv) > 4 else 'url'

    verifier = EmailVerifier(email_addr, app_pass)
    if verifier.connect():
        result = verifier.auto_verify(None, site, vtype)
        verifier.disconnect()
        print(json.dumps(result, indent=2))
    else:
        print(json.dumps({"success": False, "error": "Connection failed"}))

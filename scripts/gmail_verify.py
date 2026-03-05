import imaplib
import email
import re
import time
import sys
import json


def extract_urls(text):
    """Finds all URLs in the given text."""
    url_pattern = re.compile(r'https?://[^\s<>"\']+')
    return url_pattern.findall(text)


def connect_imap(user, password, host="imap.gmail.com"):
    """Connect to the IMAP server."""
    mail = imaplib.IMAP4_SSL(host)
    try:
        mail.login(user, password)
        return mail
    except imaplib.IMAP4.error as e:
        print(json.dumps({"success": False, "error": f"Login failed: {e}"}))
        return None


def _parse_email_body(msg):
    """Extract text body from an email message object."""
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type in ("text/plain", "text/html"):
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


def _extract_verify_url(body):
    """Extract verification URL from email body text."""
    urls = extract_urls(body)
    verify_keywords = ('verify', 'confirm', 'activate', 'auth', 'validate', 'registration')
    verify_urls = [u for u in urls if any(k in u.lower() for k in verify_keywords)]
    if verify_urls:
        return verify_urls[0]
    return urls[0] if urls else None


def _fetch_latest_email(mail, msg_ids):
    """Fetch and parse the latest email from a list of message IDs."""
    latest_id = msg_ids[-1]
    status, msg_data = mail.fetch(latest_id, '(RFC822)')
    if status != 'OK':
        return None
    for response_part in msg_data:
        if isinstance(response_part, tuple):
            msg = email.message_from_bytes(response_part[1])
            body = _parse_email_body(msg)
            return _extract_verify_url(body)
    return None


def find_verification_email(mail, sender_keyword, wait_time=15, max_retries=3):
    """Search for the verification email from the specified sender."""
    mail.select("inbox")

    # Try UNSEEN first
    for attempt in range(max_retries):
        status, messages = mail.search(None, f'(UNSEEN FROM "{sender_keyword}")')
        if status == 'OK' and messages[0]:
            msg_ids = messages[0].split()
            if msg_ids:
                result = _fetch_latest_email(mail, msg_ids)
                if result:
                    return result

        if attempt < max_retries - 1:
            time.sleep(wait_time)

    # Fallback: search ALL (including read) from sender
    status, messages = mail.search(None, f'(FROM "{sender_keyword}")')
    if status == 'OK' and messages[0]:
        msg_ids = messages[0].split()
        if msg_ids:
            return _fetch_latest_email(mail, msg_ids)

    return None


if __name__ == "__main__":
    # Usage: python gmail_verify.py "user@gmail.com" "app_password" "medium.com"
    if len(sys.argv) < 4:
        print(json.dumps({"success": False, "error": "Usage: gmail_verify.py email password sender_keyword"}))
        sys.exit(1)

    email_user = sys.argv[1]
    email_pass = sys.argv[2]
    sender = sys.argv[3]

    mail_client = connect_imap(email_user, email_pass)
    if mail_client:
        result = find_verification_email(mail_client, sender, wait_time=15, max_retries=3)
        mail_client.logout()

        if result:
            print(json.dumps({"success": True, "verify_url": result}))
        else:
            print(json.dumps({"success": False, "error": "Verification email not found after retries"}))
    else:
        sys.exit(1)

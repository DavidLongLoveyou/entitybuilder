"""
Recipe Executor — Runs JSON recipe steps via Playwright
========================================================
Reads a recipe JSON (from scout/DB) and executes each step
on a Playwright page. Supports variable injection.
"""
import asyncio
import json
import os
import sys
import re
import random
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from db import (
    get_generated_content, mark_content_used,
    update_task_status, increment_recipe_success, increment_recipe_fail
)


class RecipeExecutor:
    """Execute a recipe JSON step-by-step on a Playwright page."""

    # Supported actions
    ACTIONS = {
        'goto', 'click', 'fill', 'type', 'select', 'wait',
        'screenshot', 'evaluate_js', 'upload', 'wait_for_popup',
        'check', 'scroll', 'hover', 'press_key', 'verify_email',
        'google_oauth', 'check_url', 'wait_for_url',
    }

    def __init__(self, browser_engine=None, captcha_solver=None):
        self.browser = browser_engine
        self.captcha = captcha_solver
        self.results = {
            'status': 'PENDING',
            'steps_completed': 0,
            'steps_total': 0,
            'error': None,
            'profile_url': None,
            'links_placed': [],
            'screenshots': [],
        }

    def resolve_variables(self, text, variables):
        """Replace {{variable}} placeholders with actual values."""
        if not isinstance(text, str):
            return text
        for key, value in variables.items():
            text = text.replace(f'{{{{{key}}}}}', str(value))
        return text

    def resolve_step(self, step, variables):
        """Resolve all variable placeholders in a step dict."""
        resolved = {}
        for k, v in step.items():
            if isinstance(v, str):
                resolved[k] = self.resolve_variables(v, variables)
            elif isinstance(v, dict):
                resolved[k] = self.resolve_step(v, variables)
            elif isinstance(v, list):
                resolved[k] = [
                    self.resolve_variables(item, variables) if isinstance(item, str) else item
                    for item in v
                ]
            else:
                resolved[k] = v
        return resolved

    async def execute(self, page, recipe, variables=None):
        """
        Execute a recipe on the given page.

        Args:
            page: Playwright page object
            recipe: dict with 'steps' list
            variables: dict of {{key}} -> value mappings

        Returns:
            dict with execution results
        """
        variables = variables or {}
        steps = recipe.get('steps', [])
        self.results['steps_total'] = len(steps)

        for i, raw_step in enumerate(steps):
            step = self.resolve_step(raw_step, variables)
            action = step.get('action', '')

            if action not in self.ACTIONS:
                print(f"  ⚠️  Unknown action: {action} (step {i+1})")
                continue

            # Add random delay for human-like behavior
            delay = step.get('delay', random.uniform(0.5, 2.0))
            await asyncio.sleep(delay)

            success = await self._execute_step(page, step, i)

            if success:
                self.results['steps_completed'] += 1
            else:
                # Retry once
                retry = step.get('retry', True)
                if retry:
                    await asyncio.sleep(1)
                    success = await self._execute_step(page, step, i)
                    if success:
                        self.results['steps_completed'] += 1
                        continue

                # Check if step is required
                required = step.get('required', True)
                if required:
                    self.results['status'] = 'FAILED'
                    self.results['error'] = f"Step {i+1} failed: {action} — {step}"
                    return self.results

        self.results['status'] = 'SUCCESS'
        return self.results

    async def _execute_step(self, page, step, index):
        """Execute a single recipe step."""
        action = step['action']
        try:
            if action == 'goto':
                url = step['url']
                wait = step.get('wait_until', 'domcontentloaded')
                await page.goto(url, wait_until=wait, timeout=step.get('timeout', 30000))
                return True

            elif action == 'click':
                selector = step['selector']
                timeout = step.get('timeout', 5000)
                await page.wait_for_selector(selector, timeout=timeout)
                await page.click(selector)
                return True

            elif action == 'fill':
                selector = step['selector']
                value = step['value']
                timeout = step.get('timeout', 5000)
                await page.wait_for_selector(selector, timeout=timeout)
                await page.fill(selector, value)
                return True

            elif action == 'type':
                selector = step['selector']
                value = step['value']
                delay = step.get('type_delay', 50)
                await page.wait_for_selector(selector, timeout=5000)
                await page.click(selector)
                await page.type(selector, value, delay=delay)
                return True

            elif action == 'select':
                selector = step['selector']
                value = step['value']
                await page.select_option(selector, value)
                return True

            elif action == 'wait':
                wait_for = step.get('for', 'timeout')
                timeout = step.get('timeout', 3000)
                if wait_for == 'timeout':
                    await asyncio.sleep(timeout / 1000)
                elif wait_for == 'selector':
                    await page.wait_for_selector(step['selector'], timeout=timeout)
                elif wait_for == 'navigation':
                    await page.wait_for_load_state('domcontentloaded', timeout=timeout)
                elif wait_for == 'popup':
                    await asyncio.sleep(timeout / 1000)
                return True

            elif action == 'screenshot':
                path = step.get('path', f'screenshot_{index}.png')
                await page.screenshot(path=path, full_page=step.get('full_page', False))
                self.results['screenshots'].append(path)
                return True

            elif action == 'evaluate_js':
                script = step['script']
                result = await page.evaluate(script)
                if step.get('save_as'):
                    self.results[step['save_as']] = result
                return True

            elif action == 'upload':
                selector = step['selector']
                file_path = step['file']
                if os.path.exists(file_path):
                    await page.set_input_files(selector, file_path)
                    return True
                else:
                    print(f"  ❌ Upload file not found: {file_path}")
                    return False

            elif action == 'check':
                selector = step['selector']
                await page.check(selector)
                return True

            elif action == 'scroll':
                direction = step.get('direction', 'down')
                amount = step.get('amount', 300)
                if direction == 'down':
                    await page.evaluate(f'window.scrollBy(0, {amount})')
                else:
                    await page.evaluate(f'window.scrollBy(0, -{amount})')
                return True

            elif action == 'hover':
                selector = step['selector']
                await page.hover(selector)
                return True

            elif action == 'press_key':
                key = step['key']
                await page.keyboard.press(key)
                return True

            elif action == 'wait_for_popup':
                # Handle OAuth popup flow
                trigger_selector = step.get('trigger_selector')
                if trigger_selector:
                    async with page.context.expect_page(timeout=step.get('timeout', 10000)) as popup_info:
                        await page.click(trigger_selector)
                    popup = await popup_info.value
                    await popup.wait_for_load_state()
                    # Execute sub-steps on popup
                    for sub_step in step.get('popup_steps', []):
                        await self._execute_step(popup, sub_step, index)
                    return True
                return False

            elif action == 'verify_email':
                # Auto-fetch verification from Gmail IMAP
                from email_verifier import verify_email_during_execution
                site_name = step.get('site_name', '')
                gmail_config = step.get('gmail_config', {})
                verify_type = step.get('verify_type', 'auto')  # 'url', 'otp', 'auto'
                otp_selector = step.get('otp_selector')  # input for OTP

                result = await verify_email_during_execution(
                    page, site_name, gmail_config, verify_type
                )
                if result.get('success'):
                    if result['method'] == 'otp' and otp_selector:
                        await page.fill(otp_selector, result['value'])
                    # URL verification auto-navigates in the helper
                    self.results['email_verified'] = True
                    return True
                else:
                    print(f"  ⚠️  Email verification failed for {site_name}")
                    return False

            elif action == 'google_oauth':
                """
                Handle Google OAuth sign-in.
                Since Gmail is already logged in (shared context),
                clicking 'Sign in with Google' will auto-select the account.
                Popup or redirect flow both handled.
                """
                trigger_selector = step.get('selector', '')
                email = step.get('email', '')
                timeout = step.get('timeout', 15000)

                if trigger_selector:
                    try:
                        # Try popup flow first
                        async with page.context.expect_page(timeout=5000) as popup_info:
                            await page.wait_for_selector(trigger_selector, timeout=timeout)
                            await page.click(trigger_selector)
                        popup = await popup_info.value
                        await popup.wait_for_load_state('domcontentloaded')
                        await asyncio.sleep(2)

                        # If account chooser appears (and Gmail is logged in), click the account
                        try:
                            if email:
                                account_sel = f'[data-email="{email}"]'
                                await popup.wait_for_selector(account_sel, timeout=5000)
                                await popup.click(account_sel)
                            else:
                                # Click first account in list
                                await popup.wait_for_selector('[data-authuser]', timeout=5000)
                                await popup.click('[data-authuser]:first-child')
                            await asyncio.sleep(3)
                        except Exception:
                            # No account chooser — might have auto-selected
                            pass

                        # Wait for popup to close (OAuth complete)
                        try:
                            await popup.wait_for_event('close', timeout=10000)
                        except Exception:
                            pass

                    except Exception:
                        # Fallback: redirect flow (no popup)
                        try:
                            await page.wait_for_selector(trigger_selector, timeout=timeout)
                            await page.click(trigger_selector)
                            await asyncio.sleep(3)
                            # Account chooser in same tab
                            if email:
                                try:
                                    account_sel = f'[data-email="{email}"]'
                                    await page.wait_for_selector(account_sel, timeout=5000)
                                    await page.click(account_sel)
                                    await asyncio.sleep(3)
                                except Exception:
                                    pass
                        except Exception as e2:
                            print(f"  ⚠️  google_oauth fallback also failed: {e2}")
                            return False

                else:
                    # No trigger — Google session already active (skip)
                    print(f"  ℹ️  google_oauth: no selector, assuming session active")

                return True

            elif action == 'check_url':
                """Verify current page URL contains expected string."""
                expected = step.get('contains', '')
                current = page.url
                if expected and expected not in current:
                    print(f"  ⚠️  check_url failed: expected '{expected}' in '{current}'")
                    return step.get('required', False) is False  # soft fail by default
                return True

            elif action == 'wait_for_url':
                """Wait until URL contains expected string."""
                expected = step.get('contains', '')
                timeout = step.get('timeout', 15000)
                try:
                    await page.wait_for_url(f'**{expected}**', timeout=timeout)
                    return True
                except Exception:
                    print(f"  ⚠️  wait_for_url timeout: '{expected}'")
                    return False

        except Exception as e:
            print(f"  ❌ Step {index+1} [{action}] failed: {e}")
            return False

        return False


def build_variables(config, generated_data, nap_data, site_name,
                    link_instructions=None, project_id=None):
    """Build the variables dict for recipe execution from project config."""
    variables = {
        'brand': config.get('brand_name', ''),
        'email': config.get('gmail', {}).get('address', ''),
        'password': config.get('gmail', {}).get('password', ''),
        'money_site': config.get('money_site', ''),
        'name': nap_data.get('name', config.get('brand_name', '')),
        'address': nap_data.get('address', ''),
        'phone': nap_data.get('phone', ''),
        'niche': config.get('niche', ''),
        'tagline': config.get('tagline', ''),
        'site': site_name,
    }

    # Bios from generated data or config
    bios = {}
    if generated_data and 'bios' in generated_data:
        bios = generated_data['bios']
    elif 'bios' in config:
        bios = config['bios']

    variables['bio_short'] = bios.get('short', f"{variables['brand']} — {variables['niche']}")
    variables['bio_medium'] = bios.get('medium', variables['bio_short'])
    variables['bio_long'] = bios.get('long', variables['bio_medium'])
    variables['bio'] = variables['bio_medium']  # default

    # Pre-gen content from DB
    if project_id:
        contents = get_generated_content(project_id, site_name)
        for c in contents:
            ctype = c['content_type']
            if ctype == 'bio' and 'bio' not in variables:
                variables['bio'] = c['content_text']
            elif ctype == 'blog_post':
                variables['post'] = c['content_text']
                variables['post_id'] = c['id']
            elif ctype == 'comment':
                variables['comment'] = c['content_text']
                variables['comment_id'] = c['id']
            elif ctype == 'forum_reply':
                variables['reply'] = c['content_text']

    if link_instructions:
        variables['link_instructions'] = link_instructions

    return variables


if __name__ == "__main__":
    print("RecipeExecutor module loaded successfully.")
    print("Usage:")
    print("  executor = RecipeExecutor(browser_engine)")
    print("  result = await executor.execute(page, recipe, variables)")

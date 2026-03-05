"""
Worker Pool — Concurrent task execution for Entity Builder V2
=============================================================
Manages multiple Playwright workers running tasks in parallel.
Configurable max_concurrent via config.json or dashboard.
"""
import asyncio
import json
import os
import sys
import time
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from db import (
    update_task_status, get_pending_tasks,
    save_timeline, increment_recipe_success, increment_recipe_fail,
    save_cookie, get_cookie, save_account
)
from browser_engine import BrowserEngine
from recipe_executor import RecipeExecutor, build_variables
from captcha_solver import CaptchaSolver


class WorkerPool:
    """Manages concurrent browser workers for task execution."""

    def __init__(self, max_concurrent=5, max_per_domain=1,
                 delay_between_tasks=3, headless=False, captcha_provider='gemini'):
        self.max_concurrent = max_concurrent
        self.max_per_domain = max_per_domain
        self.delay_between_tasks = delay_between_tasks
        self.headless = headless
        self.captcha_provider = captcha_provider

        # Runtime state
        self._active_domains = defaultdict(int)
        self._semaphore = None
        self._results = []
        self._running = False

    @classmethod
    def from_config(cls, config):
        """Create WorkerPool from project config.json."""
        pool_config = config.get('worker_pool', {})
        return cls(
            max_concurrent=pool_config.get('max_concurrent', 5),
            max_per_domain=pool_config.get('max_per_domain', 1),
            delay_between_tasks=pool_config.get('delay_between_tasks', 3),
            headless=pool_config.get('headless', False),
            captcha_provider=pool_config.get('captcha_provider', 'gemini'),
        )

    async def run(self, tasks, config, generated_data, nap_data,
                  link_plan=None, project_id=None):
        """
        Run tasks concurrently with worker pool.

        Args:
            tasks: list of task dicts from DB
            config: project config dict
            generated_data: AI-generated content
            nap_data: NAP variations
            link_plan: link wheel plan
            project_id: project ID in DB

        Returns:
            list of result dicts per task
        """
        self._semaphore = asyncio.Semaphore(self.max_concurrent)
        self._results = []
        self._running = True

        print(f"\n  🚀 Worker Pool: {self.max_concurrent} concurrent, "
              f"{len(tasks)} tasks queued")
        print(f"  {'─' * 45}")

        # Create tasks
        workers = []
        for i, task in enumerate(tasks):
            if not self._running:
                break
            worker = asyncio.create_task(
                self._run_worker(i, task, config, generated_data,
                                 nap_data, link_plan, project_id)
            )
            workers.append(worker)

        # Wait for all workers
        if workers:
            await asyncio.gather(*workers, return_exceptions=True)

        # Summary
        success = sum(1 for r in self._results if r.get('status') == 'SUCCESS')
        failed = sum(1 for r in self._results if r.get('status') == 'FAILED')
        human = sum(1 for r in self._results if r.get('status') == 'HUMAN_NEEDED')

        print(f"\n  {'─' * 45}")
        print(f"  📊 Results: ✅{success}  ❌{failed}  ⚠️{human}  "
              f"(total: {len(self._results)})")

        return self._results

    async def _run_worker(self, index, task, config, generated_data,
                          nap_data, link_plan, project_id):
        """Run a single task with semaphore and domain limiting."""
        site_name = task['site_name']

        # Wait for domain availability
        while self._active_domains[site_name] >= self.max_per_domain:
            await asyncio.sleep(1)

        async with self._semaphore:
            self._active_domains[site_name] += 1
            try:
                result = await self._execute_task(
                    index, task, config, generated_data,
                    nap_data, link_plan, project_id
                )
                self._results.append(result)
            except Exception as e:
                print(f"  ❌ Worker {index} crashed: {e}")
                self._results.append({
                    'site': site_name,
                    'task_id': task['id'],
                    'status': 'FAILED',
                    'error': str(e)
                })
                update_task_status(task['id'], 'FAILED', error_log=str(e))
            finally:
                self._active_domains[site_name] -= 1

    async def _execute_task(self, index, task, config, generated_data,
                            nap_data, link_plan, project_id):
        """Execute a single task: launch browser, run recipe, report."""
        site_name = task['site_name']
        phase = task['phase']

        print(f"\n  [{index+1}] 🌐 {site_name} — phase: {phase}")

        # Load recipe from DB
        from db import get_recipe_from_db
        recipe_record = get_recipe_from_db(site_name)

        if not recipe_record or not recipe_record.get('recipe_json'):
            print(f"  ⚠️  No recipe for {site_name} — needs scouting first")
            update_task_status(task['id'], 'HUMAN_NEEDED',
                               human_reason='no_recipe')
            return {
                'site': site_name,
                'task_id': task['id'],
                'status': 'HUMAN_NEEDED',
                'reason': 'no_recipe'
            }

        # Parse recipe
        try:
            recipe_data = json.loads(recipe_record['recipe_json'])
        except json.JSONDecodeError:
            print(f"  ❌ Invalid recipe JSON for {site_name}")
            update_task_status(task['id'], 'FAILED',
                               error_log='invalid_recipe_json')
            return {
                'site': site_name,
                'task_id': task['id'],
                'status': 'FAILED',
                'error': 'invalid_recipe_json'
            }

        # Get phase-specific recipe module
        modules = recipe_data.get('modules', {})
        phase_map = {
            'register': 'register',
            'login': 'login_with',
            'profile': 'edit_profile',
            'post': 'post',
            'comment': 'comment',
            'interact': 'interact',
        }
        module_key = phase_map.get(phase, phase)
        module_recipe = modules.get(module_key)

        if not module_recipe:
            print(f"  ⚠️  No '{module_key}' module in recipe for {site_name}")
            update_task_status(task['id'], 'HUMAN_NEEDED',
                               human_reason=f'no_{module_key}_module')
            return {
                'site': site_name,
                'task_id': task['id'],
                'status': 'HUMAN_NEEDED',
                'reason': f'no_{module_key}_module'
            }

        # Build variables
        from link_wheel import generate_site_link_instructions
        link_instructions = ''
        if link_plan:
            link_instructions = generate_site_link_instructions(site_name, link_plan)

        variables = build_variables(
            config, generated_data, nap_data, site_name,
            link_instructions, project_id
        )

        # Launch browser and execute
        engine = BrowserEngine(headless=self.headless)
        captcha = CaptchaSolver(provider=self.captcha_provider)

        try:
            await engine.launch()
            page = await engine.new_page(site_name, project_id)

            executor = RecipeExecutor(browser_engine=engine, captcha_solver=captcha)
            result = await executor.execute(page, module_recipe, variables)

            # Handle CAPTCHA if detected on page
            captcha_result = await captcha.handle(page)
            if captcha_result == 'HUMAN_NEEDED':
                result['status'] = 'HUMAN_NEEDED'
                result['error'] = 'captcha_failed'

            # Save cookies after successful execution
            if result['status'] == 'SUCCESS':
                await engine.save_page_cookies(site_name, project_id)
                increment_recipe_success(site_name)
            else:
                increment_recipe_fail(site_name)

            # Update task status in DB
            update_task_status(
                task['id'],
                result['status'],
                human_reason=result.get('error') if result['status'] == 'HUMAN_NEEDED' else None,
                error_log=result.get('error') if result['status'] == 'FAILED' else None,
                post_url=result.get('profile_url')
            )

            result['site'] = site_name
            result['task_id'] = task['id']

            status_icon = {'SUCCESS': '✅', 'FAILED': '❌', 'HUMAN_NEEDED': '⚠️'}.get(
                result['status'], '❓')
            print(f"  {status_icon} {site_name}: {result['status']}")

            return result

        finally:
            await engine.close()

        # Delay between tasks
        if self.delay_between_tasks > 0:
            await asyncio.sleep(self.delay_between_tasks)

    def stop(self):
        """Stop accepting new tasks."""
        self._running = False

    def update_concurrency(self, new_max):
        """Update max concurrent workers (for dashboard slider)."""
        self.max_concurrent = new_max
        if self._semaphore:
            self._semaphore = asyncio.Semaphore(new_max)
        print(f"  ⚙️  Worker pool updated: max_concurrent = {new_max}")


# --- Sync wrapper ---

def run_pool_sync(tasks, config, generated_data, nap_data,
                  link_plan=None, project_id=None):
    """Run worker pool synchronously (for use from CLI)."""
    pool = WorkerPool.from_config(config)
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        results = loop.run_until_complete(
            pool.run(tasks, config, generated_data, nap_data,
                     link_plan, project_id)
        )
        return results
    finally:
        loop.close()


if __name__ == "__main__":
    print("WorkerPool module loaded successfully.")
    print("Usage:")
    print("  pool = WorkerPool(max_concurrent=5)")
    print("  results = await pool.run(tasks, config, ...)")
    print("  OR: results = run_pool_sync(tasks, config, ...)")

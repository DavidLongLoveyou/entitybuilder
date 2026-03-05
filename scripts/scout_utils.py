"""
Scout Utils — Helper functions for scout workflow
===================================================
Saves scout results (recipe + generated content) to DB.
Provides template matching for known platforms.
"""
import json
import os
import sys
import uuid

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from db import (
    get_connection, save_recipe_to_db, get_recipe_from_db,
    save_generated_content, get_project_by_name,
    get_stale_recipes, reset_recipe_status
)


# ============================================================
# TEMPLATE DB — Known platform patterns
# ============================================================

PLATFORM_TEMPLATES = {
    'wordpress': {
        'platform': 'wordpress',
        'patterns': {
            'signup_form': ['#user_login', '#user_email', '#user_pass', '#registerform'],
            'login_form': ['#loginform', '#user_login', '#user_pass'],
            'profile_page': ['/wp-admin/profile.php', '/settings/profile'],
            'bio_field': ['#description', 'textarea[name="description"]'],
            'website_field': ['#url', 'input[name="url"]'],
        },
        'category': 'blog',
        'capabilities': ['profile', 'bio', 'website_link', 'blog', 'comments'],
    },
    'blogger': {
        'platform': 'blogger',
        'patterns': {
            'signup': ['accounts.google.com'],
            'profile_page': ['/edit-profile', 'blogger.com/profile'],
            'bio_field': ['#intro', 'textarea.intro'],
        },
        'category': 'blog',
        'capabilities': ['profile', 'bio', 'blog', 'comments'],
    },
    'medium': {
        'platform': 'medium',
        'patterns': {
            'signup': ['medium.com/m/signin'],
            'profile_page': ['/me/settings'],
            'bio_field': ['textarea[name="bio"]', '.bio-input'],
        },
        'category': 'blog',
        'capabilities': ['profile', 'bio', 'blog', 'comments', 'follow'],
    },
    'gravatar': {
        'platform': 'gravatar',
        'patterns': {
            'signup': ['gravatar.com/connect'],
            'profile_page': ['/profiles/edit'],
            'bio_field': ['#description', '.description-field'],
        },
        'category': 'profile',
        'capabilities': ['profile', 'bio', 'website_link', 'social_links', 'avatar'],
    },
    'about.me': {
        'platform': 'about.me',
        'patterns': {
            'signup': ['about.me/signup'],
            'login': ['about.me/login'],
            'bio_field': ['.bio-editor', '#bio'],
            'website_field': ['.website-input'],
        },
        'category': 'profile',
        'capabilities': ['profile', 'bio', 'website_link', 'social_links'],
    },
}


def match_template(dom_selectors):
    """
    Match extracted DOM selectors against known platform templates.

    Args:
        dom_selectors: list of CSS selectors found on the page

    Returns:
        (platform_name, confidence, matched_fields) or (None, 0, {})
    """
    best_match = None
    best_score = 0
    best_fields = {}

    for platform, template in PLATFORM_TEMPLATES.items():
        score = 0
        matched = {}
        total_patterns = 0

        for field_name, patterns in template['patterns'].items():
            total_patterns += 1
            for pattern in patterns:
                if any(pattern in sel for sel in dom_selectors):
                    score += 1
                    matched[field_name] = pattern
                    break

        if total_patterns > 0:
            confidence = score / total_patterns
            if confidence > best_score:
                best_score = confidence
                best_match = platform
                best_fields = matched

    return best_match, best_score, best_fields


def get_template(platform_name):
    """Get a platform template by name."""
    return PLATFORM_TEMPLATES.get(platform_name)


# ============================================================
# SAVE SCOUT RESULTS
# ============================================================

def save_scout_result(project_name, site_name, recipe_json,
                      generated_content=None, capabilities=None,
                      category=None):
    """
    Save complete scout result to DB.

    Args:
        project_name: Project name (e.g. 'propmason')
        site_name: Domain (e.g. 'quora.com')
        recipe_json: dict with full recipe (6 modules)
        generated_content: list of dicts [{content_type, content_text, ...}]
        capabilities: list of site capabilities
        category: site category (blog, profile, qa, social, etc.)

    Returns:
        dict with recipe_id and content_ids
    """
    project = get_project_by_name(project_name)
    if not project:
        print(f"  ❌ Project '{project_name}' not found in DB")
        return None

    project_id = project['id']

    # Save recipe
    recipe_str = json.dumps(recipe_json, ensure_ascii=False, indent=2)
    caps = capabilities or recipe_json.get('capabilities', [])
    cat = category or recipe_json.get('platform_type', 'unknown')

    recipe_id = save_recipe_to_db(site_name, cat, caps, recipe_str)
    print(f"  ✅ Recipe saved: {site_name} → DB (id: {recipe_id})")

    # Reset recipe status if re-scouting
    reset_recipe_status(site_name)

    # Save generated content
    content_ids = []
    if generated_content:
        for content in generated_content:
            cid = save_generated_content(
                project_id=project_id,
                site_name=site_name,
                content_type=content.get('content_type', 'bio'),
                content_text=content.get('content_text', ''),
                context_notes=content.get('context_notes'),
                platform_type=content.get('platform_type', cat),
                anchor_text=content.get('anchor_text'),
                anchor_type=content.get('anchor_type'),
            )
            content_ids.append(cid)
            print(f"  📝 Content saved: {content.get('content_type')} → DB")

    return {
        'recipe_id': recipe_id,
        'content_ids': content_ids,
        'site': site_name,
        'project': project_name,
    }


# ============================================================
# SCOUT STATUS QUERIES
# ============================================================

def get_unscouted_sites(project_name):
    """Get sites in project that haven't been scouted yet."""
    project = get_project_by_name(project_name)
    if not project:
        return []

    project_id = project['id']
    conn = get_connection()

    # Get all site_names from tasks
    task_sites = conn.execute(
        "SELECT DISTINCT site_name FROM tasks WHERE project_id=?",
        (project_id,)
    ).fetchall()

    # Get all site_names that have recipes
    recipe_sites = conn.execute(
        "SELECT site_name FROM recipes"
    ).fetchall()

    conn.close()

    task_set = {r['site_name'] for r in task_sites}
    recipe_set = {r['site_name'] for r in recipe_sites}

    return list(task_set - recipe_set)


def get_scout_summary(project_name=None):
    """Get summary of all scouted sites."""
    conn = get_connection()

    if project_name:
        recipes = conn.execute(
            "SELECT site_name, category, capabilities, status, success_count, fail_count, updated_at FROM recipes ORDER BY updated_at DESC"
        ).fetchall()
    else:
        recipes = conn.execute(
            "SELECT site_name, category, capabilities, status, success_count, fail_count, updated_at FROM recipes ORDER BY updated_at DESC"
        ).fetchall()

    conn.close()

    summary = {
        'total': len(recipes),
        'active': 0,
        'stale': 0,
        'sites': [],
    }

    for r in recipes:
        status = r['status'] or 'active'
        if status == 'stale':
            summary['stale'] += 1
        else:
            summary['active'] += 1

        summary['sites'].append({
            'site': r['site_name'],
            'category': r['category'],
            'status': status,
            'success': r['success_count'],
            'fail': r['fail_count'],
            'updated': r['updated_at'],
        })

    return summary


def print_scout_status():
    """Print scout status to console."""
    summary = get_scout_summary()

    print(f"\n  📊 Scout Status: {summary['total']} sites")
    print(f"  ✅ Active: {summary['active']} | ⚠️  Stale: {summary['stale']}")
    print(f"  {'─' * 50}")

    for s in summary['sites']:
        icon = '✅' if s['status'] == 'active' else '⚠️'
        print(f"  {icon} {s['site']:<25} ({s['category']:<10}) "
              f"S:{s['success']} F:{s['fail']}")

    # Show stale recipes needing re-scout
    stale = get_stale_recipes()
    if stale:
        print(f"\n  ⚠️  RECIPES CẦN RE-SCOUT ({len(stale)}):")
        for r in stale:
            print(f"  → {r['site_name']} (fail: {r['fail_count']}, "
                  f"updated: {r['updated_at']})")
        print(f"\n  💡 Chạy: /scout {' '.join(r['site_name'] for r in stale)}")

    print()


# ============================================================
# RECIPE FORMAT HELPER
# ============================================================

def create_empty_recipe(site_name, platform_type='unknown'):
    """Create an empty recipe template for a site."""
    return {
        'site': site_name,
        'scouted_at': None,
        'scouted_by': 'antigravity',
        'version': 1,
        'platform_type': platform_type,
        'modules': {
            'register': None,
            'login_with': None,
            'edit_profile': None,
            'post': None,
            'comment': None,
            'interact': None,
        },
        'capabilities': [],
        'link_placement': {},
        'notes': '',
    }


# ============================================================
# CLI
# ============================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Scout Utils — Entity Builder V2')
    subparsers = parser.add_subparsers(dest='command')

    # Status command
    subparsers.add_parser('status', help='Show scout status')

    # Save command
    save_parser = subparsers.add_parser('save', help='Save scout result')
    save_parser.add_argument('--project', required=True, help='Project name')
    save_parser.add_argument('--site', required=True, help='Site domain')
    save_parser.add_argument('--recipe', required=True, help='Recipe JSON file')
    save_parser.add_argument('--content', help='Content JSON file')

    # Unscouted command
    unscouted_parser = subparsers.add_parser('unscouted', help='Show unscouted sites')
    unscouted_parser.add_argument('--project', required=True, help='Project name')

    args = parser.parse_args()

    if args.command == 'status':
        print_scout_status()

    elif args.command == 'save':
        with open(args.recipe, 'r', encoding='utf-8') as f:
            recipe = json.load(f)

        content = None
        if args.content:
            with open(args.content, 'r', encoding='utf-8') as f:
                content = json.load(f)

        result = save_scout_result(args.project, args.site, recipe, content)
        if result:
            print(f"  ✅ Saved: {result}")

    elif args.command == 'unscouted':
        sites = get_unscouted_sites(args.project)
        if sites:
            print(f"  📋 Unscouted sites ({len(sites)}):")
            for s in sites:
                print(f"  → {s}")
        else:
            print("  ✅ All sites scouted!")

    else:
        parser.print_help()

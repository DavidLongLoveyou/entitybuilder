"""
Link Wheel Planner — Phân tích, Nhóm & Tạo sơ đồ link wheel
==============================================================
Chức năng:
1. Đọc danh sách sites + capabilities từ DB
2. Lọc sites có clickable links
3. Nhóm sites theo category → tạo NHIỀU wheel nếu cần
4. Max 6 site/wheel (SEO best practice: 4-6 optimal)
5. Xuất full plan + diagram cho user review
6. Xuất per-site link instructions cho browser_subagent

Best Practice:
- 4-6 sites per wheel (sweet spot)
- 2-3 sites = 1 micro-wheel
- 7+ sites = split thành 2+ wheels
- Nhóm cùng category → wheel cùng loại (blog wheel, profile wheel...)
- Category ít (<3 sites) → merge vào nhóm gần nhất
"""
import json
import os
from collections import defaultdict

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
SITES_DB_PATH = os.path.join(DATA_DIR, 'sites_db.json')

# SEO Best Practice Constants
MAX_SITES_PER_WHEEL = 6
MIN_SITES_PER_WHEEL = 2
OPTIMAL_WHEEL_SIZE = 5

# Category merge priority (small categories merge into these)
CATEGORY_MERGE_MAP = {
    'blog': 'blog',
    'qa': 'blog',         # Q&A sites merge into blog wheel
    'community': 'social',
    'social': 'social',
    'profile': 'profile',
    'business': 'profile', # Business profiles merge into profile wheel
}


def load_sites_db():
    """Load the sites capability database."""
    if os.path.exists(SITES_DB_PATH):
        with open(SITES_DB_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def get_site_capabilities(site_name):
    """Get capabilities for a specific site."""
    db = load_sites_db()
    return db.get(site_name, None)


def get_linkable_sites(active_sites):
    """
    From active sites, return only those that support clickable links.
    Returns list of dicts with site info + best link placement.
    """
    db = load_sites_db()
    linkable = []

    for site in active_sites:
        info = db.get(site)
        if not info:
            linkable.append({
                'site': site,
                'known': False,
                'category': 'unknown',
                'best_placement': 'unknown',
                'clickable': True,  # assume yes, AI will verify
                'max_links': 1,
                'note': 'Site không có trong database — AI sẽ phân tích khi chạy'
            })
            continue

        best = _find_best_link_placement(info)
        if best:
            linkable.append({
                'site': site,
                'known': True,
                'category': info.get('category', 'unknown'),
                'best_placement': best['key'],
                'max_links': best['info'].get('max_links', 1),
                'clickable': best['info'].get('clickable', False),
                'note': best['info'].get('note', ''),
                'all_placements': list(info.get('link_placement', {}).keys())
            })
        else:
            linkable.append({
                'site': site,
                'known': True,
                'category': info.get('category', 'unknown'),
                'best_placement': 'none',
                'clickable': False,
                'max_links': 0,
                'note': 'Site không hỗ trợ clickable links'
            })

    return linkable


def _find_best_link_placement(site_info):
    """Find the best link placement for social link wheel."""
    placements = site_info.get('link_placement', {})

    priority = ['social_links', 'link_hub', 'profile_bio', 'about_widget',
                'startup_page', 'company_page', 'blog_post', 'answer_post']

    for key in priority:
        if key in placements:
            info = placements[key]
            if info.get('clickable', False) and info.get('allowed', False):
                return {'key': key, 'info': info}

    for key, info in placements.items():
        if info.get('clickable', False) and info.get('allowed', False):
            return {'key': key, 'info': info}

    return None


# ============================================================
# GROUPING — Split sites into optimal wheels
# ============================================================

def _group_sites_by_category(linkable_sites):
    """Group linkable sites by their category."""
    groups = defaultdict(list)
    for site in linkable_sites:
        cat = site.get('category', 'unknown')
        merged_cat = CATEGORY_MERGE_MAP.get(cat, cat)
        groups[merged_cat].append(site)
    return dict(groups)


def _merge_small_groups(groups):
    """
    Merge groups with < MIN_SITES_PER_WHEEL into the largest nearby group.
    """
    if len(groups) <= 1:
        return groups

    # Sort groups by size (largest first)
    sorted_cats = sorted(groups.keys(), key=lambda c: len(groups[c]), reverse=True)

    merged = {}
    small_sites = []

    for cat in sorted_cats:
        if len(groups[cat]) >= MIN_SITES_PER_WHEEL:
            merged[cat] = groups[cat]
        else:
            small_sites.extend(groups[cat])

    # Merge small groups into the largest group
    if small_sites:
        if merged:
            largest = max(merged.keys(), key=lambda c: len(merged[c]))
            merged[largest].extend(small_sites)
        else:
            merged['mixed'] = small_sites

    return merged


def _split_large_groups(groups):
    """Split groups with > MAX_SITES_PER_WHEEL into smaller wheels."""
    result = {}
    for cat, sites in groups.items():
        if len(sites) <= MAX_SITES_PER_WHEEL:
            result[cat] = sites
        else:
            # Split into chunks of OPTIMAL_WHEEL_SIZE
            chunks = [sites[i:i + OPTIMAL_WHEEL_SIZE]
                      for i in range(0, len(sites), OPTIMAL_WHEEL_SIZE)]

            # If last chunk is too small, merge with previous
            if len(chunks) > 1 and len(chunks[-1]) < MIN_SITES_PER_WHEEL:
                overflow = chunks.pop()
                chunks[-1].extend(overflow)

            for idx, chunk in enumerate(chunks):
                label = f"{cat}_{idx + 1}" if len(chunks) > 1 else cat
                result[label] = chunk

    return result


def plan_wheels(active_sites):
    """
    Main planning function: analyze sites → group → split → return wheel plan.

    Returns dict of wheel_name → list of site_info dicts.
    """
    linkable = get_linkable_sites(active_sites)

    # Filter to only clickable sites
    clickable = [s for s in linkable if s.get('clickable', False)]
    non_clickable = [s for s in linkable if not s.get('clickable', False)]

    if len(clickable) < MIN_SITES_PER_WHEEL:
        return {
            'wheels': {},
            'non_clickable': non_clickable,
            'all_sites': linkable,
            'error': f'Cần ít nhất {MIN_SITES_PER_WHEEL} site có clickable links.'
        }

    # Step 1: Group by category
    groups = _group_sites_by_category(clickable)

    # Step 2: Merge small groups
    groups = _merge_small_groups(groups)

    # Step 3: Split large groups
    groups = _split_large_groups(groups)

    return {
        'wheels': groups,
        'non_clickable': non_clickable,
        'all_sites': linkable,
        'error': None
    }


# ============================================================
# LINK WHEEL GENERATION
# ============================================================

def generate_link_wheel(active_sites, money_site):
    """
    Generate a complete link wheel plan with multiple wheels if needed.

    Returns:
    {
        "money_site": "https://...",
        "wheels": [
            {
                "name": "blog",
                "chain": ["blogger.com", "wordpress.com", "medium.com"],
                "links": [...]
            },
            ...
        ],
        "non_clickable": [...],
        "links": [...],  # all links flat
        "diagram": "...",
        "sites_analysis": [...]
    }
    """
    plan = plan_wheels(active_sites)

    if plan.get('error'):
        return {
            'money_site': money_site,
            'wheels': [],
            'chain': [],
            'links': [],
            'diagram': f"⚠️ {plan['error']}",
            'sites_analysis': plan['all_sites'],
            'non_clickable': plan.get('non_clickable', [])
        }

    all_links = []
    all_chains = []
    wheels_output = []

    for wheel_name, sites in plan['wheels'].items():
        # Optimize order within each wheel
        ordered = _optimize_chain_order(sites)
        chain_names = [s['site'] for s in ordered]
        all_chains.extend(chain_names)

        wheel_links = []

        for i, site_info in enumerate(ordered):
            next_site = ordered[(i + 1) % len(ordered)]

            # Link to next site in wheel
            wheel_links.append({
                'from': site_info['site'],
                'to_site': next_site['site'],
                'to_url': f"[profile URL of {next_site['site']}]",
                'placement': site_info.get('best_placement', 'profile_bio'),
                'type': 'wheel',
                'wheel': wheel_name
            })

            # Link to money site
            wheel_links.append({
                'from': site_info['site'],
                'to_site': 'money_site',
                'to_url': money_site,
                'placement': site_info.get('best_placement', 'profile_bio'),
                'type': 'money_site',
                'wheel': wheel_name
            })

        all_links.extend(wheel_links)
        wheels_output.append({
            'name': wheel_name,
            'chain': chain_names,
            'links': wheel_links,
            'size': len(chain_names)
        })

    # Build diagram
    diagram = _build_multi_diagram(wheels_output, money_site,
                                   plan.get('non_clickable', []))

    return {
        'money_site': money_site,
        'wheels': wheels_output,
        'chain': all_chains,  # backward compat
        'links': all_links,
        'diagram': diagram,
        'sites_analysis': plan['all_sites'],
        'non_clickable': plan.get('non_clickable', []),
        'config': {
            'max_per_wheel': MAX_SITES_PER_WHEEL,
            'min_per_wheel': MIN_SITES_PER_WHEEL,
            'total_wheels': len(wheels_output),
            'total_sites': len(all_chains)
        }
    }


def _optimize_chain_order(sites):
    """
    Optimize chain order within a wheel.
    Pattern: blog → other → profile → unknown
    """
    profile_sites = [s for s in sites if s.get('category') in ('profile',)]
    blog_sites = [s for s in sites if s.get('category') in ('blog',)]
    other_sites = [s for s in sites
                   if s.get('category') not in ('profile', 'blog')
                   and s.get('known', True)]
    unknown = [s for s in sites if not s.get('known', True)]

    return blog_sites + other_sites + profile_sites + unknown


def _build_multi_diagram(wheels, money_site, non_clickable):
    """Build a text diagram showing all wheels."""
    lines = []
    lines.append("┌─────────────────────────────────────────────┐")
    lines.append("│            🔗 LINK WHEEL PLAN                │")
    lines.append("└─────────────────────────────────────────────┘")
    lines.append("")

    total_sites = sum(w['size'] for w in wheels)
    total_wheel_links = total_sites
    total_money_links = total_sites

    lines.append(f"  📊 {total_sites} sites | {len(wheels)} wheel(s) | "
                 f"Max {MAX_SITES_PER_WHEEL}/wheel")
    lines.append("")

    for w_idx, wheel in enumerate(wheels):
        chain = wheel['chain']
        n = len(chain)
        cat_label = wheel['name'].replace('_', ' ').upper()

        lines.append(f"  ── Wheel {w_idx + 1}: {cat_label} ({n} sites) "
                     f"{'─' * max(1, 30 - len(cat_label))}")
        lines.append("")

        for i in range(n):
            current = chain[i]
            next_site = chain[(i + 1) % n]
            if i < n - 1:
                lines.append(f"    {current}  ──→  {next_site}")
            else:
                lines.append(f"    {current}  ──→  {chain[0]}  ↩️")

        lines.append(f"    {'─' * 35}")
        lines.append(f"    ↳ Tất cả → {money_site}")
        lines.append("")

    if non_clickable:
        lines.append("  ── ⚠️ KHÔNG HỖ TRỢ LINK (chỉ profile) ──────")
        for s in non_clickable:
            lines.append(f"    ⊘ {s['site']}  ({s.get('note', '')})")
        lines.append("")

    lines.append(f"  📈 Tổng: {total_sites} sites | "
                 f"{total_wheel_links} wheel links | "
                 f"{total_money_links} money links")

    return "\n".join(lines)


# ============================================================
# WHEEL SUGGESTIONS (V2 — for dashboard & Antigravity)
# ============================================================

def suggest_wheels(active_sites, money_site, project_config=None):
    """
    Generate wheel suggestions with explanations.
    Used by dashboard and Antigravity to suggest optimal wheel sets.

    Returns:
        {
            'suggestions': [
                {
                    'wheel_name': 'blog',
                    'sites': ['blogger.com', 'wordpress.com', ...],
                    'reason': 'Blog platforms grouped for content wheel',
                    'strategy': 'Post blog articles with links to each other + money site',
                    'priority': 'high'
                },
                ...
            ],
            'warnings': ['quora.com does not support clickable profile links'],
            'total_link_slots': 12,
            'recommendation': 'Start with blog wheel (strongest dofollow links)'
        }
    """
    plan = generate_link_wheel(active_sites, money_site)

    suggestions = []
    warnings = []

    for wheel in plan.get('wheels', []):
        cat = wheel['name'].replace('_', ' ').title()
        size = wheel['size']

        # Per-category strategy
        strategies = {
            'blog': 'Post SEO-optimized articles with anchor text links. Each blog links to next in chain + money site.',
            'profile': 'Fill all profile fields, especially bio + website URL. Social links section for wheel connections.',
            'social': 'Create posts/pins with links. Use profile bio for money site link.',
            'mixed': 'Diverse link placements: bios, posts, and social links depending on each site capabilities.',
        }

        base_cat = wheel['name'].split('_')[0] if '_' in wheel['name'] else wheel['name']
        strategy = strategies.get(base_cat, strategies['mixed'])

        priority = 'high' if base_cat in ('blog',) else 'medium'

        suggestions.append({
            'wheel_name': cat,
            'sites': wheel['chain'],
            'size': size,
            'reason': f'{cat} platforms grouped — {size} sites in wheel',
            'strategy': strategy,
            'priority': priority,
            'links': wheel['links'],
        })

    # Warnings for non-clickable sites
    for site in plan.get('non_clickable', []):
        warnings.append(
            f"{site['site']} — {site.get('note', 'does not support clickable links')}"
        )

    # Overall recommendation
    if suggestions:
        high_priority = [s for s in suggestions if s['priority'] == 'high']
        if high_priority:
            recommendation = (
                f"Start with {high_priority[0]['wheel_name']} wheel "
                f"({high_priority[0]['size']} sites — strongest link value)"
            )
        else:
            recommendation = (
                f"Start with {suggestions[0]['wheel_name']} wheel "
                f"({suggestions[0]['size']} sites)"
            )
    else:
        recommendation = "Not enough linkable sites to form a wheel. Scout more sites."

    # Count total link slots
    total_slots = sum(
        len(s.get('links', []))
        for s in suggestions
    )

    return {
        'suggestions': suggestions,
        'warnings': warnings,
        'total_link_slots': total_slots,
        'recommendation': recommendation,
        'diagram': plan.get('diagram', ''),
        'config': plan.get('config', {}),
    }


# ============================================================
# PER-SITE INSTRUCTIONS
# ============================================================

def generate_site_link_instructions(site_name, link_plan):
    """Generate link placement instructions for a specific site."""
    site_links = [l for l in link_plan['links'] if l['from'] == site_name]

    if not site_links:
        return ""

    # Find which wheel this site belongs to
    wheel_name = site_links[0].get('wheel', 'unknown')

    lines = [f"\nLINK PLACEMENT (BẮT BUỘC — wheel: {wheel_name}):"]

    money_links = [l for l in site_links if l['type'] == 'money_site']
    wheel_links = [l for l in site_links if l['type'] == 'wheel']

    # Money site link first (highest priority)
    for link in money_links:
        lines.append(f"  🏠 Link về money site: {link['to_url']}")
        lines.append(f"     Placement: {link['placement']}")

    # Wheel links
    for link in wheel_links:
        lines.append(f"  🔗 Link đến profile tiếp theo: {link['to_url']}")
        lines.append(f"     (Site: {link['to_site']} — dùng profile URL đã tạo)")
        lines.append(f"     Placement: {link['placement']}")

    lines.append("")
    lines.append("  ⚠️ Nếu site chỉ cho 1 link → ưu tiên money site.")
    lines.append("  ⚠️ Nếu site cho 2+ link → đặt cả money site + wheel link.")

    return "\n".join(lines)


# ============================================================
# SITE ANALYSIS REPORT
# ============================================================

# Per-category recommendations for entity optimization
_CATEGORY_RECS = {
    'blog': [
        'Đăng 1 blog post với anchor text về money site',
        'Thêm About widget/sidebar với links nếu có',
        'Tối ưu blog title = Brand Name',
    ],
    'qa': [
        'Tạo Quora Space cho brand nếu có',
        'Viết 2-3 answers với link về money site',
        'Profile bio chỉ hiện text, tận dụng credentials',
    ],
    'profile': [
        'Điền ĐẦY ĐỦ tất cả fields (bio, location, social...)',
        'Đặt money site làm CTA/website chính',
        'Thêm tất cả social links có thể',
    ],
    'social': [
        'Tạo 1-2 pins/posts với link về money site',
        'Profile bio + website link',
        'Verify website nếu platform cho phép',
    ],
    'business': [
        'Tạo company/startup page đầy đủ',
        'Thêm social links + website',
        'Description kèm keywords chính',
    ],
    'community': [
        'Cẩn thận spam detection (Reddit, forums)',
        'Profile bio + website link',
        'Tham gia organic trước khi post links',
    ],
}


def generate_single_site_analysis(site_name):
    """
    Generate analysis for a single site.
    Returns a formatted string with capabilities, link placements, and recommendations.
    Used by generate_site_instructions to embed analysis per-site.
    """
    db = load_sites_db()
    info = db.get(site_name)

    if not info:
        return f"\nSITE ANALYSIS ({site_name}):\n  ❓ Chưa có trong database — tự phân tích khi đăng ký.\n"

    cat = info.get('category', 'unknown')
    caps = info.get('capabilities', [])
    placements = info.get('link_placement', {})
    signup = info.get('signup_methods', [])
    notes = info.get('notes', '')

    lines = [f"\nSITE ANALYSIS ({site_name} — {cat}):"]
    lines.append(f"  Signup: {', '.join(signup)}")
    lines.append(f"  Capabilities: {', '.join(caps)}")

    # Link placement details
    for place_key, place_info in placements.items():
        clickable = place_info.get('clickable', False)
        max_l = place_info.get('max_links', 0)
        note = place_info.get('note', '')
        icon = '✅' if clickable else '⚠️'
        click_text = 'clickable' if clickable else 'NOT clickable'
        lines.append(f"  {icon} {place_key}: {click_text} (max {max_l}) — {note}")

    # Category recommendations
    recs = _CATEGORY_RECS.get(cat, [])
    if recs:
        lines.append(f"  📋 Recommendations:")
        for rec in recs:
            lines.append(f"    → {rec}")

    if notes:
        lines.append(f"  💡 {notes}")

    return "\n".join(lines)


def generate_site_analysis_report(active_sites):
    """
    Generate a pre-execution analysis report for all active sites.
    Shows capabilities, link opportunities, and recommendations.
    """
    db = load_sites_db()
    lines = []
    lines.append("┌─────────────────────────────────────────────┐")
    lines.append("│         📊 SITE ANALYSIS REPORT              │")
    lines.append("└─────────────────────────────────────────────┘")
    lines.append("")

    known_count = 0
    unknown_count = 0
    total_link_slots = 0

    for site in active_sites:
        info = db.get(site)

        if not info:
            unknown_count += 1
            lines.append(f"  ❓ {site}")
            lines.append(f"     Chưa có trong database — AI sẽ phân tích khi chạy")
            lines.append("")
            continue

        known_count += 1
        cat = info.get('category', 'unknown')
        caps = info.get('capabilities', [])
        placements = info.get('link_placement', {})
        signup = info.get('signup_methods', [])

        lines.append(f"  {'─' * 45}")
        lines.append(f"  📌 {site} ({cat})")
        lines.append(f"     Signup: {', '.join(signup)}")
        lines.append(f"     Capabilities: {', '.join(caps)}")

        # Link placement details
        for place_key, place_info in placements.items():
            clickable = place_info.get('clickable', False)
            max_l = place_info.get('max_links', 0)
            note = place_info.get('note', '')
            icon = '✅' if clickable else '⚠️'
            click_text = 'clickable' if clickable else 'NOT clickable'

            lines.append(f"     {icon} {place_key}: {click_text}"
                         f" (max {max_l}) — {note}")

            if clickable:
                total_link_slots += max_l

        # Category recommendations
        recs = _CATEGORY_RECS.get(cat, [])
        if recs:
            lines.append(f"     📋 Recommendations:")
            for rec in recs:
                lines.append(f"        → {rec}")

        # Site-specific notes
        notes = info.get('notes', '')
        if notes:
            lines.append(f"     💡 {notes}")

        lines.append("")

    lines.append(f"  {'═' * 45}")
    lines.append(f"  📈 Tổng: {known_count} known | "
                 f"{unknown_count} unknown | "
                 f"~{total_link_slots} link slots")
    lines.append("")

    return "\n".join(lines)


# ============================================================
# SAVE / LOAD
# ============================================================

def save_link_plan(project_name, plan):
    """Save link plan to project directory."""
    projects_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'projects', project_name
    )
    plan_path = os.path.join(projects_dir, 'link_plan.json')
    with open(plan_path, 'w', encoding='utf-8') as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)
    return plan_path


def load_link_plan(project_name):
    """Load existing link plan."""
    projects_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'projects', project_name
    )
    plan_path = os.path.join(projects_dir, 'link_plan.json')
    if os.path.exists(plan_path):
        with open(plan_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


# ============================================================
# CLI
# ============================================================

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python link_wheel.py <sites...> [--money-site URL]")
        print("Example: python link_wheel.py blogger.com wordpress.com quora.com about.me medium.com tumblr.com pinterest.com --money-site https://propmason.com")
        sys.exit(1)

    money = "https://example.com"
    sites = []

    i = 1
    while i < len(sys.argv):
        if sys.argv[i] == '--money-site' and i + 1 < len(sys.argv):
            money = sys.argv[i + 1]
            i += 2
        else:
            sites.append(sys.argv[i])
            i += 1

    plan = generate_link_wheel(sites, money)
    print(plan['diagram'])
    print(f"\nConfig: {json.dumps(plan['config'], indent=2)}")

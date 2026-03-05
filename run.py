"""
Entity Identity Builder — Main Orchestrator
=============================================
Chạy: python run.py <project-name>
Ví dụ: python run.py propmason

Hoặc dùng qua Antigravity: /entity-builder
"""
import sys
import os
import json
import argparse
import time
import random
from datetime import datetime

# Fix Unicode output on Windows (cp1252 can't handle emoji/box chars)
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        os.environ.setdefault('PYTHONIOENCODING', 'utf-8')

# Add paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(SCRIPT_DIR, 'scripts'))

from db import (
    init_db, create_project, get_project_by_name, add_task,
    get_pending_tasks, update_task_status, get_all_tasks,
    get_human_needed_tasks, get_task_summary,
    save_account, get_account,
    get_cookie, save_timeline, get_aged_accounts,
    get_generated_content, get_stale_recipes
)
from recipe_manager import load_recipe, save_recipe
from nap_generator import generate_variations
from setup import parse_sites_file, validate_config
from session_manager import (
    load_session, create_session, update_state,
    mark_site_done, mark_site_started, complete_session,
    get_resume_info, print_resume_prompt
)
from link_wheel import (
    generate_link_wheel, generate_site_link_instructions,
    save_link_plan, load_link_plan, get_site_capabilities,
    generate_site_analysis_report, generate_single_site_analysis,
    suggest_wheels
)


# ============================================================
# DISPLAY HELPERS
# ============================================================

def header(text, icon="🏗️", width=50):
    """Print a clean header"""
    print(f"\n{'─'*width}")
    print(f"  {icon}  {text}")
    print(f"{'─'*width}")


def progress(current, total, site_name):
    """Print progress indicator"""
    bar_len = 20
    filled = int(bar_len * current / total) if total > 0 else 0
    bar = "█" * filled + "░" * (bar_len - filled)
    pct = int(100 * current / total) if total > 0 else 0
    print(f"\n  [{current}/{total}] {bar} {pct}%  →  {site_name}")


def ok(msg):
    print(f"  ✅ {msg}")


def warn(msg):
    print(f"  ⚠️  {msg}")


def err(msg):
    print(f"  ❌ {msg}")


def info(msg):
    print(f"  📋 {msg}")


# ============================================================
# CONFIG & VALIDATION
# ============================================================

def load_config(project_name):
    """Load project config.json"""
    config_path = os.path.join(SCRIPT_DIR, 'projects', project_name, 'config.json')
    if not os.path.exists(config_path):
        err(f"Project '{project_name}' chưa tồn tại.")
        info(f"Chạy: python setup.py {project_name}")
        sys.exit(1)

    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    config['_project_name'] = project_name
    config['_project_dir'] = os.path.join(SCRIPT_DIR, 'projects', project_name)
    config['_config_path'] = config_path
    config['_sites_path'] = os.path.join(SCRIPT_DIR, 'projects', project_name, 'sites.txt')

    return config


def load_sites(project_name):
    """Load sites from sites.txt"""
    sites_path = os.path.join(SCRIPT_DIR, 'projects', project_name, 'sites.txt')
    if not os.path.exists(sites_path):
        err(f"sites.txt không tồn tại: {sites_path}")
        info(f"Chạy: python setup.py {project_name}")
        sys.exit(1)

    sites = parse_sites_file(sites_path)
    if not sites:
        warn("sites.txt trống hoặc tất cả đều bị comment (#)")
        info(f"Mở file: {sites_path}")
        info("Bỏ # ở đầu dòng cho website muốn chạy.")
        sys.exit(1)

    return sites


def load_generated(project_name):
    """Load AI-generated content (bio, keywords) if exists"""
    gen_path = os.path.join(SCRIPT_DIR, 'projects', project_name, 'generated.json')
    if os.path.exists(gen_path):
        with open(gen_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def save_generated(project_name, data):
    """Save AI-generated content"""
    gen_path = os.path.join(SCRIPT_DIR, 'projects', project_name, 'generated.json')
    with open(gen_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return gen_path


# ============================================================
# DB INIT
# ============================================================

def init_project_db(config, sites):
    """Initialize database and create project + tasks"""
    init_db()

    pid = create_project(
        config['_project_name'],
        config['brand_name'],
        config.get('niche', ''),
        config.get('money_site', ''),
        config['_project_dir']
    )

    # Check existing tasks
    existing = get_all_tasks(pid)
    existing_sites = {t['site_name'] for t in existing}

    new_count = 0
    for site in sites:
        if site not in existing_sites:
            add_task(pid, site, 'register')
            new_count += 1

    if new_count > 0:
        info(f"Added {new_count} new tasks")

    return pid


def init_project_db_v2(config, sites):
    """Initialize database with phase-based tasks for V2 execution."""
    init_db()

    pid = create_project(
        config['_project_name'],
        config['brand_name'],
        config.get('niche', ''),
        config.get('money_site', ''),
        config['_project_dir']
    )

    # V2 phases in execution order
    PHASES = ['register', 'login', 'profile', 'post', 'interact', 'comment']

    # Phase groups — shortcuts for common combos
    PHASE_GROUPS = {
        'setup': ['register', 'login', 'profile'],  # Gom đăng ký + đăng nhập + profile
        'engage': ['post', 'interact', 'comment'],   # Gom tương tác
    }

    existing = get_all_tasks(pid)
    existing_keys = {(t['site_name'], t['phase']) for t in existing}

    new_count = 0
    for site in sites:
        for phase in PHASES:
            if (site, phase) not in existing_keys:
                add_task(pid, site, phase)
                new_count += 1

    if new_count > 0:
        info(f"Added {new_count} new tasks ({len(sites)} sites × {len(PHASES)} phases)")

    return pid


# ============================================================
# INSTRUCTION GENERATION
# ============================================================

def generate_site_instructions(config, site_name, generated_data, nap_data, link_plan=None):
    """Generate browser_subagent instructions for a specific site"""
    brand = config['brand_name']
    money_site = config.get('money_site', '')
    gmail = config.get('gmail', {}).get('address', '')

    # Use generated bios if available, otherwise from config
    bios = {}
    if generated_data and 'bios' in generated_data:
        bios = generated_data['bios']
    elif 'bios' in config:
        bios = config['bios']

    bio_short = bios.get('short', f'{brand} chuyên về {config.get("niche", "")}.')
    bio_medium = bios.get('medium', bio_short)

    # Check for existing recipe
    recipe = load_recipe(site_name)
    recipe_hint = ""
    if recipe:
        recipe_hint = f"\n\nEXISTING RECIPE:\n{json.dumps(recipe, indent=2, ensure_ascii=False)}"

    # Site capabilities hint
    caps = get_site_capabilities(site_name)
    caps_hint = ""
    if caps:
        caps_hint = f"\n\nSITE CAPABILITIES (từ database):"
        caps_hint += f"\n- Category: {caps.get('category', 'unknown')}"
        caps_hint += f"\n- Signup: {', '.join(caps.get('signup_methods', []))}"
        caps_hint += f"\n- Profile fields: {', '.join(caps.get('profile_fields', []))}"
        caps_hint += f"\n- Notes: {caps.get('notes', '')}"

    # Link placement instructions from link plan
    link_instructions = ""
    if link_plan:
        link_instructions = generate_site_link_instructions(site_name, link_plan)

    # Per-site analysis (embedded into instructions)
    site_analysis = generate_single_site_analysis(site_name)

    # Avatar detection
    avatar_path = None
    project_dir = config.get('_project_dir', '')
    for ext in ['jpg', 'jpeg', 'png', 'webp', 'gif']:
        candidate = os.path.join(project_dir, f'avatar.{ext}')
        if os.path.exists(candidate):
            avatar_path = candidate
            break

    avatar_instructions = ""
    if avatar_path:
        avatar_instructions = f"""
AVATAR/PHOTO HANDLING:
  📷 File: {avatar_path}
  ⚠️ QUAN TRỌNG — TRÁNH LẶP VÔ ÍCH:
  - Nếu site cho phép BỎ QUA avatar (có nút Skip / Next / Later / X) → BỎ QUA, tiếp tục setup profile.
  - Nếu site BẮT BUỘC upload avatar/photo VÀ KHÔNG CÓ cách bỏ qua (popup chặn, không có Skip):
    → THỬ upload file: {avatar_path} (tìm nút Upload/Choose file/Add photo)
    → Nếu upload THẤT BẠI hoặc bị loop (thử quá 2 lần) → SKIP NGAY:
      1. Report status = HUMAN_NEEDED
      2. human_reason = 'avatar_required'
      3. Screenshot trang bị chặn
      4. ĐÓNG tab → chuyển sang site tiếp theo
    → KHÔNG được thử lại quá 2 lần. Tránh lặp tốn thời gian.
  - Nếu site KHÔNG yêu cầu avatar → bỏ qua hoàn toàn.
"""

    instructions = f"""You are the Entity Builder automation agent. Create a profile on {site_name} for "{brand}".

GMAIL SESSION: Already logged in as {gmail} via Google OAuth.

SPEED: Hành động NHANH — không chờ không cần thiết, skip animation, click ngay khi element xuất hiện.

STRATEGY (try in order):
1. GOOGLE OAUTH (preferred): Look for "Sign in with Google" / "Continue with Google"
   ⚠️ QUAN TRỌNG — POPUP WINDOW:
   Khi click "Sign in with Google" → một CỬA SỔ POPUP NHỎ sẽ mở ra (accounts.google.com).
   → PHẢI chuyển sang cửa sổ/tab popup đó (tìm tab accounts.google.com)
   → Click chọn tài khoản {gmail} trong popup
   → Tiếp tục nhấn continue, chấp nhận điều khoản → tự động quay lại tab site gốc
   → KHÔNG tìm kiếm trên tab cũ — account chooser NẰM TRONG POPUP!
2. EMAIL REGISTRATION (fallback): Use {gmail}

PROFILE DATA:
- Display Name: {nap_data.get('name', brand)}
- Bio (short): {bio_short}
- Bio (medium): {bio_medium}
- Website: {money_site}
- Location: {nap_data.get('address', '')}
{caps_hint}{recipe_hint}{link_instructions}{avatar_instructions}{site_analysis}

STEPS:
1. ⚠️ ĐÓNG TẤT CẢ tab cũ từ site trước (giữ lại tab Gmail duy nhất)
2. Navigate to https://{site_name}
3. Find signup/login → Try Google OAuth first
4. After login → navigate to profile/settings
5. Fill profile fields (bio, website, location...)
6. Place links as specified in LINK PLACEMENT section
7. Save profile → Screenshot kết quả cuối
8. ⚠️ ĐÓNG tab site này sau khi xong (chỉ giữ Gmail)

TAB MANAGEMENT (tránh tràn RAM):
- Giữ tối đa 15 tab mở cùng lúc
- Khi đạt 15 tab → đóng các tab site CŨ NHẤT trước khi mở site mới
- Luôn giữ tab Gmail mở suốt session
- Nếu site xong và không cần quay lại → có thể đóng tab để tiết kiệm RAM

IMPORTANT — SAVE RECIPE:
After completing, report back these details so we can save a recipe:
- Signup method that worked
- Exact profile URL
- Which fields were available
- Where links were placed (bio, website field, social links section...)
- Any obstacles encountered

OTP/EMAIL VERIFICATION (qua tab Gmail đã mở sẵn):
Nếu site yêu cầu verify email/OTP sau đăng ký:
1. Chuyển sang tab Gmail (mail.google.com) đã mở sẵn
2. Refresh inbox → tìm email mới nhất từ {site_name}
3. Mở email → lấy OTP code hoặc click confirm link
4. Quay lại tab {site_name} → nhập OTP hoặc xác nhận
5. Nếu không thấy email sau 15s → check Spam
6. CHỈ báo HUMAN_NEEDED nếu: CAPTCHA hình ảnh / Phone SMS / Manual approval / Avatar upload bắt buộc không skip được

STOP IF: CAPTCHA hình ảnh / Phone SMS verify / Avatar bắt buộc (sau 2 lần thử) / Site error → report status as HUMAN_NEEDED

⚠️ HUMAN_NEEDED → SKIP & TIẾP TỤC:
Nếu site yêu cầu CAPTCHA/Phone SMS → KHÔNG DỪNG. Chỉ:
1. Report status = HUMAN_NEEDED + human_reason
2. Screenshot trang bị block
3. ĐÓNG tab site này
4. CHUYỂN SANG site tiếp theo ngay lập tức
User sẽ xử lý các site HUMAN_NEEDED SAU KHI toàn bộ queue hoàn tất.

RETURN:
- status: SUCCESS / HUMAN_NEEDED / SITE_ERROR / PARTIAL
- human_reason: (nếu HUMAN_NEEDED) 'captcha' / 'phone_sms' / 'manual_approval' / 'avatar_required' / mô tả
- auth_method: google_oauth / email / none
- profile_url: URL of profile page
- links_placed: list of links placed and where
- capabilities_discovered: list of features (blog, comment, forum, etc.)
- error_detail: if any error
"""
    return instructions


# ============================================================
# REPORTING
# ============================================================

def print_summary(project_id, config, sites, compact=False):
    """Print task summary"""
    summary = get_task_summary(project_id)
    human_tasks = get_human_needed_tasks(project_id)

    total = sum(summary.values())
    s = summary.get('SUCCESS', 0)
    p = summary.get('PENDING', 0)
    h = summary.get('HUMAN_NEEDED', 0)
    f = summary.get('FAILED', 0)

    if compact:
        print(f"\n  📊 ✅{s}  ⏳{p}  ⚠️{h}  ❌{f}  (total: {total})")
        return

    header(f"REPORT — {config['brand_name']}", "📊")
    print(f"  ✅ SUCCESS:      {s}")
    print(f"  ⏳ PENDING:      {p}")
    print(f"  ⚠️  HUMAN_NEEDED: {h}")
    print(f"  ❌ FAILED:       {f}")
    print(f"\n  📈 Total: {total} | Active in sites.txt: {len(sites)}")

    if human_tasks:
        print(f"\n  ⚠️  CẦN XỬ LÝ THỦ CÔNG ({len(human_tasks)}):")
        for t in human_tasks:
            print(f"     → {t['site_name']}: {t.get('human_reason', 'Unknown')}")

    print(f"{'─'*50}")


# ============================================================
# AI GENERATION
# ============================================================

def needs_ai_generation(config):
    """Check if bio_mode is 'ai' and no generated.json exists"""
    bio_mode = config.get('bio_mode', 'ai')
    if bio_mode != 'ai':
        return False
    generated = load_generated(config['_project_name'])
    return generated is None


def print_ai_prompt(config):
    """Print prompt for Antigravity agent to generate bio + keywords"""
    brand = config['brand_name']
    niche = config.get('niche', '')
    tagline = config.get('tagline', '')
    money_site = config.get('money_site', '')
    gen_path = os.path.join(config['_project_dir'], 'generated.json')

    header("AI GENERATION REQUIRED", "🤖")
    print(f"""
  bio_mode = "ai" → AI sẽ tạo bio + keywords.

  📘 SKILL: entity-profile-generator
  📄 Path:  skills/entity-profile-generator/SKILL.md

  CONTEXT:
    Brand: {brand}
    Niche: {niche}
    Tagline: {tagline}
    Website: {money_site}

  GENERATE → save to: {gen_path}
  FORMAT:
  {{
    "bios": {{
      "short": "≤160 chars, E-E-A-T optimized",
      "medium": "2-3 sentences, expertise-focused",
      "long": "4-6 sentences, comprehensive"
    }},
    "keywords": ["8-15 semantic keywords"],
    "entity_descriptors": ["3-5 entity attributes"],
    "content_angles": ["3-5 blog topic ideas"]
  }}

  ⚠️ NONSTOP — KHÔNG DỪNG:
  1. Generate bio + keywords theo format trên
  2. Save vào file: {gen_path}
  3. Tiếp tục ngay: python run.py {config['_project_name']}
  KHÔNG chờ user confirm. Tự chạy bước tiếp.
""")
    print(f"{'─'*50}")


# ============================================================
# INTERACTIVE MENU
# ============================================================

def list_projects():
    """List available projects"""
    projects_dir = os.path.join(SCRIPT_DIR, 'projects')
    if not os.path.exists(projects_dir):
        return []
    return [d for d in os.listdir(projects_dir)
            if os.path.isdir(os.path.join(projects_dir, d))]


def interactive_menu():
    """Show interactive menu when no args provided"""
    header("ENTITY IDENTITY BUILDER", "🏗️")

    projects = list_projects()

    if projects:
        print(f"\n  📁 Projects hiện có:\n")
        for i, p in enumerate(projects, 1):
            config_path = os.path.join(SCRIPT_DIR, 'projects', p, 'config.json')
            status = "✅" if os.path.exists(config_path) else "⚠️"
            gen_path = os.path.join(SCRIPT_DIR, 'projects', p, 'generated.json')
            has_gen = " 🤖" if os.path.exists(gen_path) else ""
            # Check for active session
            session_info = get_resume_info(p)
            session_tag = ""
            if session_info:
                session_tag = f" 🔄 ({session_info['last_state']})"
            print(f"     {i}. {status} {p}{has_gen}{session_tag}")
    else:
        warn("Chưa có project nào.")

    print(f"""
  📝 CÁCH DÙNG:

  ┌────────────────────────────────────────────────────┐
  │  python run.py <project>               Chạy tool  │
  │  python run.py <project> --status      Xem status  │
  │  python run.py <project> --human       Việc cần tay│
  │  python run.py <project> --resume      Resume      │
  │  python run.py <project> --new-session Bắt đầu mới │
  │  python run.py <project> --dry-run     Chạy thử    │
  │  python run.py <project> --site x      1 site      │
  │  python setup.py <tên>                 Tạo mới     │
  └────────────────────────────────────────────────────┘

  💡 Ví dụ:
     python run.py propmason
     python run.py propmason --status
     python run.py propmason --resume
     python run.py propmason --site quora.com
     python setup.py my-new-brand
""")
    print(f"{'─'*50}")


# ============================================================
# MAIN
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="🏗️ Entity Identity Builder — Tự động xây dựng brand entity",
        epilog="""
Ví dụ:
  python run.py propmason              Chạy tool cho project 'propmason'
  python run.py propmason --status     Xem trạng thái
  python run.py propmason --dry-run    Chạy thử (không mở trình duyệt)
  python run.py propmason --site x.com Chạy 1 site cụ thể

Tạo project mới:
  python setup.py ten-brand
""",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('project', nargs='?', help='Tên project (slug), ví dụ: propmason')
    parser.add_argument('--status', action='store_true', help='Xem trạng thái hiện tại')
    parser.add_argument('--site', help='Chạy cho 1 site cụ thể, ví dụ: quora.com')
    parser.add_argument('--dry-run', action='store_true', help='Chạy thử — in instruction, không mở trình duyệt')
    parser.add_argument('--delay', type=int, default=0, help='Delay (giây) giữa các site, ví dụ: --delay 10')
    parser.add_argument('--resume', action='store_true', help='Kiểm tra và resume session bị ngắt')
    parser.add_argument('--new-session', action='store_true', help='Bắt đầu session mới (bỏ qua session cũ)')
    parser.add_argument('--human', action='store_true', help='Xem danh sách site cần xử lý tay + hướng dẫn')

    # V2 args
    parser.add_argument('--phase',
                        choices=['register', 'login', 'profile', 'post', 'interact', 'comment',
                                 'setup', 'engage', 'all'],
                        help='V2: Chạy phase cụ thể hoặc group (setup=register+login+profile, engage=post+interact+comment, all)')
    parser.add_argument('--exec', action='store_true',
                        help='V2: Chạy bằng Playwright executor (thay vì text instructions)')
    parser.add_argument('--workers', type=int, default=5,
                        help='V2: Số worker đồng thời (default: 5)')
    parser.add_argument('--headless', action='store_true',
                        help='V2: Chạy browser headless (không hiển thị)')
    parser.add_argument('--export', choices=['accounts', 'timeline', 'activity', 'content'],
                        help='V2: Xuất dữ liệu ra CSV')

    args = parser.parse_args()

    # No project → interactive menu
    if not args.project:
        interactive_menu()
        return

    header(f"ENTITY BUILDER — {args.project.upper()}")

    # 1. Load config + sites
    config = load_config(args.project)
    sites = load_sites(args.project)

    # 2. Validate config
    errors = validate_config(config)
    if errors:
        err("Config chưa hoàn chỉnh:\n")
        for e_msg, e_fix in errors:
            print(f"     ❌ {e_msg}")
            print(f"        💡 {e_fix}\n")
        info(f"File: {config['_config_path']}")
        sys.exit(1)

    ok(f"Brand: {config['brand_name']}")
    ok(f"Sites: {len(sites)} active")

    # === V2 EXPORT MODE ===
    if args.export:
        project_id = init_project_db(config, sites)
        export_data(args.project, project_id, args.export)
        return

    # === V2 EXEC MODE (Playwright recipe-driven) ===
    if args.exec or args.phase:
        run_v2_executor(args, config, sites)
        return

    # === V1 MODE (text instructions for browser_subagent) ===

    # 3. Init DB
    project_id = init_project_db(config, sites)

    # 4. Status mode
    if args.status:
        print_summary(project_id, config, sites)
        resume_info = get_resume_info(args.project)
        if resume_info:
            print_resume_prompt(resume_info)
        return

    # 4a. Human mode — show tasks that need manual intervention
    if args.human:
        human_tasks = get_human_needed_tasks(project_id)
        if not human_tasks:
            ok("Không có task nào cần xử lý tay! 🎉")
            return

        header("CẦN XỬ LÝ TAY", "⚠️")
        for i, t in enumerate(human_tasks, 1):
            reason = t.get('human_reason', t.get('error_detail', 'Unknown'))
            print(f"\n  {i}. {t['site_name']} — {reason}")
            print(f"     🌐 Mở: https://{t['site_name']}")

            # Show specific guidance based on reason
            if 'captcha' in reason.lower():
                print(f"     📋 Giải CAPTCHA → Save profile")
            elif 'phone' in reason.lower() or 'sms' in reason.lower():
                print(f"     📋 Nhập mã SMS xác minh")
            elif 'avatar' in reason.lower():
                print(f"     📋 Upload avatar/photo thủ công → Save profile")
            elif 'approval' in reason.lower():
                print(f"     📋 Chờ review (thường 1-2 ngày)")
            else:
                print(f"     📋 Xử lý thủ công theo mô tả")

            print(f"     🔄 Sau khi xong: python run.py {args.project} --site {t['site_name']}")

        print(f"\n  {'─'*45}")
        print(f"  📈 Tổng: {len(human_tasks)} site(s) cần xử lý tay")
        return

    # 4b. Check for previous session and resume
    resume_info = get_resume_info(args.project)
    if resume_info and not args.new_session:
        print_resume_prompt(resume_info)
        if args.resume:
            ok("Resuming từ session trước...")
        else:
            info("Dùng --resume để tiếp tục, hoặc --new-session để bắt đầu mới.")
            return
    else:
        # Create fresh session
        create_session(args.project)
        resume_info = None

    # Determine resume point
    resume_from = resume_info['resume_from'] if resume_info else 'validate'

    # 5. Check AI generation (skip if already done in previous session)
    if resume_from in ('validate', 'bio_generation'):
        if needs_ai_generation(config):
            update_state(args.project, 'BIO_REVIEW')
            print_ai_prompt(config)
            return

    # Mark bio as done
    update_state(args.project, 'BIO_DONE', bio_confirmed=True)

    # 6. Load generated data
    generated = load_generated(args.project)
    nap_data = generate_variations(config)
    ok(f"NAP: {nap_data.get('name')}")

    # 6b. Link Wheel Planning
    link_plan = load_link_plan(args.project)
    if not link_plan:
        header("LINK WHEEL", "🔗")
        plan = generate_link_wheel(sites, config.get('money_site', ''))
        if plan['chain']:
            print(plan['diagram'])
            save_link_plan(args.project, plan)
            link_plan = plan
            ok(f"Link plan saved → {len(plan['chain'])} sites in wheel")
            info("📋 Review link_plan.json → chỉnh sửa nếu cần → chạy lại.")
        else:
            warn(plan['diagram'])
            link_plan = None
    else:
        ok(f"Link plan loaded → {len(link_plan.get('chain', []))} sites in wheel")

    # 7. Get pending tasks (skip sites already done in this session)
    if args.site:
        all_tasks = get_all_tasks(project_id)
        pending = [t for t in all_tasks if t['site_name'] == args.site and t['status'] == 'PENDING']
    else:
        pending = get_pending_tasks(project_id)

    # Filter out sites already processed in this session's resume
    if resume_info:
        already_processed = set(resume_info.get('sites_processed', []))
        pending = [t for t in pending if t['site_name'] not in already_processed]
        if already_processed:
            info(f"⏩ Bỏ qua {len(already_processed)} site(s) đã xử lý trong session trước")

    if not pending:
        ok("All tasks completed!")
        complete_session(args.project)
        print_summary(project_id, config, sites, compact=True)
        return

    total = len(pending)
    info(f"{total} site(s) pending")

    # 8. Dry run
    if args.dry_run:
        header("DRY RUN", "🔍")
        for i, task in enumerate(pending, 1):
            progress(i, total, task['site_name'])
            instr = generate_site_instructions(
                config, task['site_name'], generated, nap_data, link_plan
            )
            print(f"  {'─'*40}")
            # Show first 3 lines only for dry-run
            lines = instr.strip().split('\n')[:3]
            for line in lines:
                print(f"  {line}")
            print(f"  ... ({len(instr)} chars total)")
        print_summary(project_id, config, sites, compact=True)
        return

    # 9. Gmail login step — track in session
    if resume_from in ('validate', 'bio_generation', 'gmail_login'):
        update_state(args.project, 'GMAIL_AUTH')
        info("📧 Mở tab Gmail (mail.google.com) — giữ tab này mở suốt session.")
        info(f"   Account: {config.get('gmail', {}).get('address', 'N/A')}")
        info("   Agent sẽ dùng tab Gmail để đọc OTP/verify link khi cần.")
        print(f"  {'─'*40}")
        # The actual Gmail login is done by the Antigravity agent
        # via browser_subagent — opens mail.google.com and keeps tab open.

    # 10. Dispatch mode — with progress & session tracking
    update_state(args.project, 'SITE_LOOP')
    header("DISPATCH", "🚀")

    for i, task in enumerate(pending, 1):
        progress(i, total, task['site_name'])

        # Track which site we're working on
        mark_site_started(args.project, task['site_name'])

        instructions = generate_site_instructions(
            config, task['site_name'], generated, nap_data, link_plan
        )

        print(f"\n  Task ID: {task['id']}")
        print(f"  {'─'*40}")
        print(instructions)
        print(f"  {'─'*40}")

        # Rate limiting delay
        if args.delay > 0 and i < total:
            delay = args.delay + random.randint(0, 5)
            info(f"⏳ Delay {delay}s trước site tiếp theo...")
            time.sleep(delay)

    print_summary(project_id, config, sites)

    # 11. Show HUMAN_NEEDED queue if any
    human_tasks = get_human_needed_tasks(project_id)
    if human_tasks:
        print()
        header("CẦN XỬ LÝ TAY", "⚠️")
        print(f"  Tool đã bỏ qua {len(human_tasks)} site(s) — bạn xử lý khi rảnh:")
        print()
        for i, t in enumerate(human_tasks, 1):
            reason = t.get('human_reason', t.get('error_detail', 'Unknown'))
            print(f"  {i}. {t['site_name']} — {reason}")
        print(f"\n  💡 Xem chi tiết: python run.py {args.project} --human")
        print(f"{'─'*50}")


# ============================================================
# V2 EXECUTOR — Recipe-driven Playwright execution
# ============================================================

def run_v2_executor(args, config, sites):
    """V2 execution mode: recipe-driven Playwright automation."""
    import asyncio

    phase = args.phase or 'all'
    headless = getattr(args, 'headless', False)
    max_workers = getattr(args, 'workers', 5)

    header(f"V2 EXECUTOR — Phase: {phase.upper()}", "🚀")

    # Init DB with per-phase tasks
    project_id = init_project_db_v2(config, sites)

    # Load data
    generated = load_generated(args.project)
    nap_data = generate_variations(config)
    ok(f"NAP: {nap_data.get('name')}")

    # Link wheel
    link_plan = load_link_plan(args.project)
    if not link_plan:
        plan = generate_link_wheel(sites, config.get('money_site', ''))
        if plan.get('chain'):
            save_link_plan(args.project, plan)
            link_plan = plan
            ok(f"Link plan: {len(plan['chain'])} sites")

    # Phase groups — shortcuts for common combos
    PHASE_GROUPS = {
        'setup': ['register', 'login', 'profile'],
        'engage': ['post', 'interact', 'comment'],
    }

    # Get tasks for requested phase(s)
    all_tasks = get_all_tasks(project_id)
    if phase == 'all':
        pending = [t for t in all_tasks if t['status'] == 'PENDING']
    elif phase in PHASE_GROUPS:
        target_phases = PHASE_GROUPS[phase]
        pending = [t for t in all_tasks
                   if t['phase'] in target_phases and t['status'] == 'PENDING']
        ok(f"Phase group '{phase}' = {' + '.join(target_phases)}")
    else:
        pending = [t for t in all_tasks
                   if t['phase'] == phase and t['status'] == 'PENDING']

    # Filter by site if specified
    if args.site:
        pending = [t for t in pending if t['site_name'] == args.site]

    if not pending:
        ok(f"No pending tasks for phase '{phase}'!")
        print_summary(project_id, config, sites, compact=True)
        return

    info(f"{len(pending)} tasks pending")

    # Check recipe availability
    from db import get_recipe_from_db
    no_recipe = []
    has_recipe = []
    for t in pending:
        recipe = get_recipe_from_db(t['site_name'])
        if recipe and recipe.get('recipe_json'):
            has_recipe.append(t)
        else:
            no_recipe.append(t)
            update_task_status(t['id'], 'HUMAN_NEEDED',
                               human_reason='no_recipe — run /scout first')

    if no_recipe:
        warn(f"{len(no_recipe)} sites have no recipe — marked HUMAN_NEEDED")
        for t in no_recipe:
            print(f"     → {t['site_name']} — needs /scout")

    if not has_recipe:
        err("No executable tasks. Run /scout first for these sites.")
        return

    # Cookie reuse check
    cookie_sites = []
    for t in has_recipe:
        cookie = get_cookie(t['site_name'], project_id)
        if cookie and t['phase'] in ('login', 'profile', 'post', 'interact', 'comment'):
            cookie_sites.append(t['site_name'])
    if cookie_sites:
        ok(f"Cookie reuse: {len(cookie_sites)} sites have saved cookies")

    # Dry run
    if args.dry_run:
        header("DRY RUN (V2)", "🔍")
        for i, t in enumerate(has_recipe, 1):
            recipe = get_recipe_from_db(t['site_name'])
            has_cookie = "🍪" if t['site_name'] in cookie_sites else "  "
            progress(i, len(has_recipe), f"{t['site_name']} [{t['phase']}]")
            print(f"  {has_cookie} Recipe: {recipe['category']} | "
                  f"Phase: {t['phase']} | Status: {t['status']}")
        print_summary(project_id, config, sites, compact=True)
        return

    # Execute with WorkerPool
    from worker_pool import WorkerPool

    pool_config = {
        'worker_pool': {
            'max_concurrent': max_workers,
            'max_per_domain': 1,
            'delay_between_tasks': 3,
            'headless': headless,
            'captcha_provider': config.get('captcha_provider', 'gemini'),
        }
    }

    pool = WorkerPool.from_config(pool_config)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        results = loop.run_until_complete(
            pool.run(
                tasks=has_recipe,
                config=config,
                generated_data=generated,
                nap_data=nap_data,
                link_plan=link_plan,
                project_id=project_id,
            )
        )
    finally:
        loop.close()

    # Report
    print_summary(project_id, config, sites)

    # Show HUMAN_NEEDED
    human_tasks = get_human_needed_tasks(project_id)
    if human_tasks:
        header("CẦN XỬ LÝ TAY", "⚠️")
        print(f"  {len(human_tasks)} site(s) cần xử lý:")
        for t in human_tasks:
            reason = t.get('human_reason', 'Unknown')
            print(f"  → {t['site_name']} [{t['phase']}]: {reason}")
        print(f"\n  💡 python run.py {args.project} --human")

    # Stale recipe alert
    stale = get_stale_recipes()
    if stale:
        warn(f"{len(stale)} recipes need re-scouting:")
        for r in stale:
            print(f"  → /scout {r['site_name']}")


# ============================================================
# V2 DATA EXPORT
# ============================================================

def export_data(project_name, project_id, export_type):
    """Export data to CSV."""
    import csv

    header(f"EXPORT — {export_type.upper()}", "📤")

    out_dir = os.path.join(SCRIPT_DIR, 'projects', project_name)
    out_file = os.path.join(out_dir, f'{export_type}.csv')

    if export_type == 'accounts':
        from db import get_connection
        conn = get_connection()
        rows = conn.execute(
            'SELECT a.*, t.phase, t.status as task_status '
            'FROM accounts a '
            'LEFT JOIN tasks t ON a.project_id = t.project_id AND a.site_name = t.site_name '
            'WHERE a.project_id=?',
            (project_id,)
        ).fetchall()
        conn.close()

        with open(out_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['site', 'username', 'email', 'profile_url', 'status', 'created'])
            for r in rows:
                writer.writerow([r['site_name'], r['username'], r['email'],
                                r['profile_url'], r['status'], r['created_at']])

    elif export_type == 'timeline':
        from db import get_timeline
        rows = get_timeline(project_id)

        with open(out_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['site', 'registered', 'last_login', 'last_activity', 'activity_count'])
            for r in rows:
                writer.writerow([r['site_name'], r['registered_at'],
                                r.get('last_login_at', ''), r.get('last_activity_at', ''),
                                r.get('activity_count', 0)])

    elif export_type == 'activity':
        from db import get_connection
        conn = get_connection()
        rows = conn.execute(
            'SELECT oa.*, a.site_name '
            'FROM organic_activities oa '
            'JOIN accounts a ON oa.account_id = a.id '
            'WHERE a.project_id=? '
            'ORDER BY oa.performed_at DESC',
            (project_id,)
        ).fetchall()
        conn.close()

        with open(out_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['site', 'type', 'target_url', 'context', 'performed_at'])
            for r in rows:
                writer.writerow([r['site_name'], r['activity_type'],
                                r.get('target_url', ''), r.get('context', ''),
                                r['performed_at']])

    elif export_type == 'content':
        from db import get_generated_content
        rows = get_generated_content(project_id)

        with open(out_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['site', 'type', 'content', 'platform', 'anchor', 'used', 'created'])
            for r in rows:
                writer.writerow([r['site_name'], r['content_type'],
                                r['content_text'][:200], r.get('platform_type', ''),
                                r.get('anchor_text', ''),
                                'yes' if r.get('used_at') else 'no',
                                r['created_at']])

    ok(f"Exported to: {out_file}")
    info(f"{export_type}: {len(rows) if 'rows' in dir() else 0} records")


if __name__ == "__main__":
    main()

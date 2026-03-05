"""
Session Manager — Track & Resume Entity Builder Sessions
=========================================================
Giải quyết vấn đề: Khi Antigravity bị tắt giữa chừng,
session tiếp theo có thể resume từ đúng bước bị dừng.

Session States:
  - STARTED:    Session mới bắt đầu
  - BIO_REVIEW: Đang chờ user review bio
  - BIO_DONE:   Bio đã được confirm
  - GMAIL_AUTH: Đang login Gmail
  - GMAIL_DONE: Gmail đã login thành công
  - SITE_LOOP:  Đang chạy loop register sites
  - COMPLETED:  Tất cả sites đã xong
  - INTERRUPTED: Bị tắt giữa chừng (detected on resume)
"""
import os
import json
from datetime import datetime


PROJECTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'projects'
)


def _session_path(project_name):
    """Get path to session.json for a project."""
    return os.path.join(PROJECTS_DIR, project_name, 'session.json')


def _history_path(project_name):
    """Get path to session_history.json for a project."""
    return os.path.join(PROJECTS_DIR, project_name, 'session_history.json')


def load_session(project_name):
    """Load current session state. Returns None if no session exists."""
    path = _session_path(project_name)
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def save_session(project_name, session_data):
    """Save session state to disk."""
    path = _session_path(project_name)
    session_data['updated_at'] = datetime.now().isoformat()
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(session_data, f, indent=2, ensure_ascii=False)
    return path


def create_session(project_name):
    """Create a new session, archiving any previous one."""
    # Archive previous session if exists
    previous = load_session(project_name)
    if previous:
        _archive_session(project_name, previous)

    session = {
        'session_id': datetime.now().strftime('%Y%m%d_%H%M%S'),
        'project': project_name,
        'state': 'STARTED',
        'current_step': 'validate',
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat(),
        'steps_completed': [],
        'current_site': None,
        'sites_done': [],
        'sites_failed': [],
        'sites_human_needed': [],
        'gmail_logged_in': False,
        'bio_confirmed': False,
        'notes': ''
    }
    save_session(project_name, session)
    return session


def update_state(project_name, state, **kwargs):
    """Update session state and optional fields."""
    session = load_session(project_name)
    if not session:
        session = create_session(project_name)

    session['state'] = state

    # Update any extra fields
    for key, value in kwargs.items():
        if key in session:
            session[key] = value
        else:
            session[key] = value

    # Track step transitions
    step_entry = {
        'state': state,
        'timestamp': datetime.now().isoformat()
    }
    if kwargs:
        step_entry['details'] = {k: v for k, v in kwargs.items() if k != 'steps_completed'}
    session['steps_completed'].append(step_entry)

    save_session(project_name, session)
    return session


def mark_site_done(project_name, site_name, status='SUCCESS', profile_url=None, error=None):
    """Mark a site as completed (success, failed, or human_needed)."""
    session = load_session(project_name)
    if not session:
        return None

    site_record = {
        'site': site_name,
        'status': status,
        'timestamp': datetime.now().isoformat()
    }
    if profile_url:
        site_record['profile_url'] = profile_url
    if error:
        site_record['error'] = error

    if status == 'SUCCESS':
        session['sites_done'].append(site_record)
    elif status in ('HUMAN_NEEDED', 'CAPTCHA_BLOCKED', '2FA_REQUIRED'):
        session['sites_human_needed'].append(site_record)
    else:
        session['sites_failed'].append(site_record)

    session['current_site'] = None
    save_session(project_name, session)
    return session


def mark_site_started(project_name, site_name):
    """Mark that we're currently working on a site."""
    session = load_session(project_name)
    if not session:
        return None
    session['current_site'] = site_name
    save_session(project_name, session)
    return session


def complete_session(project_name):
    """Mark session as completed."""
    session = load_session(project_name)
    if session:
        session['state'] = 'COMPLETED'
        session['completed_at'] = datetime.now().isoformat()
        save_session(project_name, session)
        _archive_session(project_name, session)
    return session


def get_resume_info(project_name):
    """
    Check if there's a session to resume.
    Returns a dict with resume instructions, or None if fresh start.
    """
    session = load_session(project_name)
    if not session:
        return None

    state = session.get('state', 'STARTED')

    # If completed, no need to resume
    if state == 'COMPLETED':
        return None

    # Calculate what's been done
    sites_done_names = [s['site'] for s in session.get('sites_done', [])]
    sites_failed_names = [s['site'] for s in session.get('sites_failed', [])]
    sites_human_names = [s['site'] for s in session.get('sites_human_needed', [])]
    all_processed = set(sites_done_names + sites_failed_names + sites_human_names)

    resume = {
        'has_previous_session': True,
        'session_id': session.get('session_id'),
        'last_state': state,
        'last_updated': session.get('updated_at'),
        'bio_confirmed': session.get('bio_confirmed', False),
        'gmail_logged_in': session.get('gmail_logged_in', False),
        'current_site': session.get('current_site'),
        'sites_done': sites_done_names,
        'sites_failed': sites_failed_names,
        'sites_human_needed': sites_human_names,
        'sites_processed': list(all_processed),
        'resume_from': _determine_resume_point(session),
        'summary': _build_resume_summary(session)
    }
    return resume


def _determine_resume_point(session):
    """Determine where to resume from based on session state."""
    state = session.get('state', 'STARTED')

    state_to_step = {
        'STARTED': 'validate',
        'BIO_REVIEW': 'bio_generation',
        'BIO_DONE': 'gmail_login',
        'GMAIL_AUTH': 'gmail_login',
        'GMAIL_DONE': 'site_loop',
        'SITE_LOOP': 'site_loop',
        'INTERRUPTED': _detect_interrupt_resume(session),
    }

    return state_to_step.get(state, 'validate')


def _detect_interrupt_resume(session):
    """For interrupted sessions, figure out the best resume point."""
    if not session.get('bio_confirmed', False):
        return 'bio_generation'
    if not session.get('gmail_logged_in', False):
        return 'gmail_login'
    return 'site_loop'


def _build_resume_summary(session):
    """Build human-readable resume summary."""
    state = session.get('state', 'STARTED')
    lines = []

    lines.append(f"Session ID: {session.get('session_id', 'unknown')}")
    lines.append(f"Trạng thái cuối: {state}")
    lines.append(f"Cập nhật lần cuối: {session.get('updated_at', 'unknown')}")

    done = len(session.get('sites_done', []))
    failed = len(session.get('sites_failed', []))
    human = len(session.get('sites_human_needed', []))

    if done + failed + human > 0:
        lines.append(f"Đã xử lý: ✅ {done} | ❌ {failed} | ⚠️ {human}")

    current = session.get('current_site')
    if current:
        lines.append(f"⚡ Đang làm dở: {current}")

    resume_point = _determine_resume_point(session)
    step_labels = {
        'validate': '🔍 Kiểm tra config',
        'bio_generation': '🤖 Tạo bio/keywords',
        'gmail_login': '📧 Đăng nhập Gmail',
        'site_loop': '🔄 Đăng ký sites'
    }
    lines.append(f"▶️  Resume từ: {step_labels.get(resume_point, resume_point)}")

    return '\n'.join(lines)


def _archive_session(project_name, session):
    """Archive a session to history file."""
    history_path = _history_path(project_name)
    history = []

    if os.path.exists(history_path):
        with open(history_path, 'r', encoding='utf-8') as f:
            try:
                history = json.load(f)
            except json.JSONDecodeError:
                history = []

    # Keep last 20 sessions
    history.append(session)
    if len(history) > 20:
        history = history[-20:]

    with open(history_path, 'w', encoding='utf-8') as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def print_resume_prompt(resume_info):
    """Print resume information for the Antigravity agent."""
    print(f"\n{'─'*50}")
    print(f"  🔄  PREVIOUS SESSION DETECTED")
    print(f"{'─'*50}")
    print(f"\n{resume_info['summary']}")
    print(f"\n{'─'*50}")

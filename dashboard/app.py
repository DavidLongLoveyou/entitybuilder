"""
Entity Builder V2 — Kanban Dashboard
======================================
Flask local server for project monitoring.
Run: python dashboard/app.py
Open: http://localhost:5000
"""
import os
import sys
import json

# Add parent dirs to path
DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(DASHBOARD_DIR)
sys.path.insert(0, os.path.join(ROOT_DIR, 'scripts'))

from flask import Flask, render_template, jsonify, request

from db import (
    init_db, get_connection,
    get_project_by_name, get_all_tasks, get_task_summary,
    get_human_needed_tasks, get_pending_tasks,
    get_timeline, get_aged_accounts,
    get_stale_recipes, get_generated_content,
)
from scout_utils import get_scout_summary
from link_wheel import suggest_wheels

app = Flask(__name__)

# Config file for dashboard settings
CONFIG_PATH = os.path.join(ROOT_DIR, 'dashboard_config.json')


def load_dashboard_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r') as f:
            return json.load(f)
    return {'max_workers': 5, 'default_project': None}


def save_dashboard_config(cfg):
    with open(CONFIG_PATH, 'w') as f:
        json.dump(cfg, f, indent=2)


def list_projects():
    projects_dir = os.path.join(ROOT_DIR, 'projects')
    if not os.path.exists(projects_dir):
        return []
    result = []
    for d in os.listdir(projects_dir):
        config_path = os.path.join(projects_dir, d, 'config.json')
        if os.path.isdir(os.path.join(projects_dir, d)) and os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            result.append({
                'name': d,
                'brand': cfg.get('brand_name', d),
                'niche': cfg.get('niche', ''),
                'money_site': cfg.get('money_site', ''),
            })
    return result


# ============================================================
# ROUTES
# ============================================================

@app.route('/')
def index():
    init_db()
    projects = list_projects()
    dash_config = load_dashboard_config()
    return render_template('index.html',
                           projects=projects,
                           config=dash_config)


@app.route('/api/projects')
def api_projects():
    return jsonify(list_projects())


@app.route('/api/tasks/<project_name>')
def api_tasks(project_name):
    init_db()
    project = get_project_by_name(project_name)
    if not project:
        return jsonify({'error': 'Project not found'}), 404

    tasks = get_all_tasks(project['id'])
    summary = get_task_summary(project['id'])
    human = get_human_needed_tasks(project['id'])

    # Group tasks by phase for Kanban
    phases = ['register', 'login', 'profile', 'post', 'interact', 'comment']
    kanban = {}
    for phase in phases:
        phase_tasks = [t for t in tasks if t['phase'] == phase]
        kanban[phase] = {
            'total': len(phase_tasks),
            'success': len([t for t in phase_tasks if t['status'] == 'SUCCESS']),
            'pending': len([t for t in phase_tasks if t['status'] == 'PENDING']),
            'failed': len([t for t in phase_tasks if t['status'] == 'FAILED']),
            'human': len([t for t in phase_tasks if t['status'] == 'HUMAN_NEEDED']),
            'tasks': phase_tasks,
        }

    return jsonify({
        'project': project,
        'kanban': kanban,
        'summary': summary,
        'human_needed': human,
        'total_tasks': len(tasks),
    })


@app.route('/api/timeline/<project_name>')
def api_timeline(project_name):
    init_db()
    project = get_project_by_name(project_name)
    if not project:
        return jsonify({'error': 'Project not found'}), 404

    timeline = get_timeline(project['id'])
    aged = get_aged_accounts(project['id'], min_days=7)

    return jsonify({
        'timeline': timeline,
        'aged_accounts': aged,
        'total_accounts': len(timeline),
        'ready_for_seeding': len(aged),
    })


@app.route('/api/wheels/<project_name>')
def api_wheels(project_name):
    # Load sites from project
    sites_path = os.path.join(ROOT_DIR, 'projects', project_name, 'sites.txt')
    config_path = os.path.join(ROOT_DIR, 'projects', project_name, 'config.json')

    if not os.path.exists(sites_path) or not os.path.exists(config_path):
        return jsonify({'error': 'Project files not found'}), 404

    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    # Inline parse to avoid importing setup.py from root
    with open(sites_path, 'r', encoding='utf-8') as sf:
        sites = [l.strip() for l in sf.readlines()
                 if l.strip() and not l.strip().startswith('#')]
    money_site = config.get('money_site', '')

    suggestions = suggest_wheels(sites, money_site)
    return jsonify(suggestions)


@app.route('/api/scout/status')
def api_scout_status():
    init_db()
    summary = get_scout_summary()
    stale = get_stale_recipes()
    return jsonify({
        'summary': summary,
        'stale_recipes': stale,
    })


@app.route('/api/content/<project_name>')
def api_content(project_name):
    init_db()
    project = get_project_by_name(project_name)
    if not project:
        return jsonify({'error': 'Project not found'}), 404

    content = get_generated_content(project['id'])
    # Group by type
    by_type = {}
    for c in content:
        ct = c['content_type']
        if ct not in by_type:
            by_type[ct] = []
        by_type[ct].append(c)

    return jsonify({
        'content': content,
        'by_type': {k: len(v) for k, v in by_type.items()},
        'total': len(content),
        'unused': len([c for c in content if not c.get('used_at')]),
    })


@app.route('/api/config', methods=['GET', 'POST'])
def api_config():
    if request.method == 'POST':
        data = request.json
        cfg = load_dashboard_config()
        if 'max_workers' in data:
            cfg['max_workers'] = int(data['max_workers'])
        if 'default_project' in data:
            cfg['default_project'] = data['default_project']
        save_dashboard_config(cfg)
        return jsonify(cfg)
    return jsonify(load_dashboard_config())


@app.route('/api/alerts/<project_name>')
def api_alerts(project_name):
    init_db()
    project = get_project_by_name(project_name)
    if not project:
        return jsonify({'error': 'Project not found'}), 404

    alerts = []

    # Stale recipes
    stale = get_stale_recipes()
    for r in stale:
        alerts.append({
            'type': 'warning',
            'icon': '⚠️',
            'title': f"Recipe stale: {r['site_name']}",
            'detail': f"Failed {r['fail_count']}x — needs re-scouting",
            'action': f"/scout {r['site_name']}",
        })

    # Aged accounts ready for seeding
    aged = get_aged_accounts(project['id'], min_days=7)
    if aged:
        alerts.append({
            'type': 'success',
            'icon': '🌱',
            'title': f"{len(aged)} accounts ready for seeding",
            'detail': 'Aged 7+ days — ready for link placement',
            'action': f"python run.py {project_name} --phase post --exec",
        })

    # Human needed tasks
    human = get_human_needed_tasks(project['id'])
    if human:
        alerts.append({
            'type': 'danger',
            'icon': '🖐️',
            'title': f"{len(human)} tasks need manual action",
            'detail': ', '.join(set(t.get('human_reason', 'unknown') for t in human)),
            'action': f"python run.py {project_name} --human",
        })

    # Content status
    content = get_generated_content(project['id'])
    unused = [c for c in content if not c.get('used_at')]
    if unused:
        alerts.append({
            'type': 'info',
            'icon': '📝',
            'title': f"{len(unused)} pre-generated content ready",
            'detail': 'Bio, blog posts, comments available for use',
            'action': '',
        })

    return jsonify({'alerts': alerts})


# ============================================================
# CONTROL CENTER APIs
# ============================================================

@app.route('/api/projects/create', methods=['POST'])
def api_create_project():
    """Create a new project from dashboard."""
    data = request.json
    name = data.get('name', '').strip().lower().replace(' ', '-')
    if not name:
        return jsonify({'error': 'Project name required'}), 400

    project_dir = os.path.join(ROOT_DIR, 'projects', name)
    if os.path.exists(project_dir):
        return jsonify({'error': f'Project "{name}" already exists'}), 400

    os.makedirs(project_dir, exist_ok=True)

    # Config
    config = {
        'brand_name': data.get('brand_name', name),
        'tagline': data.get('tagline', ''),
        'niche': data.get('niche', ''),
        'money_site': data.get('money_site', ''),
        'nap': {
            'name': data.get('nap_name', data.get('brand_name', name)),
            'address': data.get('nap_address', ''),
            'phone': data.get('nap_phone', ''),
            'email': data.get('nap_email', ''),
        },
        'gmail': {
            'address': data.get('gmail_address', ''),
            'password': data.get('gmail_password', ''),
        },
        'bio_mode': 'ai',
        'captcha_provider': 'gemini',
    }

    with open(os.path.join(project_dir, 'config.json'), 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    # Sites
    sites_text = data.get('sites', '')
    with open(os.path.join(project_dir, 'sites.txt'), 'w', encoding='utf-8') as f:
        f.write(sites_text or '# Add sites here, one per line\n# quora.com\n# blogger.com\n')

    # Init in DB
    init_db()
    from db import create_project as db_create_project
    db_create_project(name, config['brand_name'], config['niche'],
                     config['money_site'], project_dir)

    return jsonify({'success': True, 'project': name})


@app.route('/api/projects/<name>/config', methods=['GET', 'PUT'])
def api_project_config(name):
    """Get or update project config."""
    config_path = os.path.join(ROOT_DIR, 'projects', name, 'config.json')

    if not os.path.exists(config_path):
        return jsonify({'error': 'Project not found'}), 404

    if request.method == 'GET':
        with open(config_path, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))

    # PUT — update
    data = request.json
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    # Deep merge
    for key, val in data.items():
        if isinstance(val, dict) and key in config and isinstance(config[key], dict):
            config[key].update(val)
        else:
            config[key] = val

    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    return jsonify({'success': True, 'config': config})


@app.route('/api/projects/<name>/sites', methods=['GET', 'PUT'])
def api_project_sites(name):
    """Get or update sites list."""
    sites_path = os.path.join(ROOT_DIR, 'projects', name, 'sites.txt')

    if request.method == 'GET':
        if not os.path.exists(sites_path):
            return jsonify({'sites': '', 'count': 0})
        with open(sites_path, 'r', encoding='utf-8') as f:
            text = f.read()
        active = [l.strip() for l in text.split('\n')
                  if l.strip() and not l.strip().startswith('#')]
        return jsonify({'sites': text, 'count': len(active), 'active': active})

    # PUT
    data = request.json
    sites_text = data.get('sites', '')
    with open(sites_path, 'w', encoding='utf-8') as f:
        f.write(sites_text)

    active = [l.strip() for l in sites_text.split('\n')
              if l.strip() and not l.strip().startswith('#')]
    return jsonify({'success': True, 'count': len(active), 'active': active})


@app.route('/api/exec/<project>/<phase>', methods=['POST'])
def api_exec(project, phase):
    """Trigger execution as a subprocess."""
    import subprocess

    data = request.json or {}
    workers = data.get('workers', 5)
    headless = data.get('headless', True)
    dry_run = data.get('dry_run', False)

    cmd = [sys.executable, os.path.join(ROOT_DIR, 'run.py'),
           project, '--phase', phase, '--exec',
           '--workers', str(workers)]
    if headless:
        cmd.append('--headless')
    if dry_run:
        cmd.append('--dry-run')

    try:
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        result = subprocess.run(cmd, capture_output=True, text=True,
                                encoding='utf-8', errors='replace',
                                timeout=300, cwd=ROOT_DIR, env=env)
        return jsonify({
            'success': result.returncode == 0,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'command': ' '.join(cmd),
        })
    except subprocess.TimeoutExpired:
        return jsonify({'success': False, 'error': 'Execution timed out (5min)'}), 408
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    init_db()
    print("┌─────────────────────────────────────────┐")
    print("│  Entity Builder V2 — Kanban Dashboard   │")
    print("│  http://localhost:5000                   │")
    print("└─────────────────────────────────────────┘")
    app.run(debug=True, port=5000, host='127.0.0.1')


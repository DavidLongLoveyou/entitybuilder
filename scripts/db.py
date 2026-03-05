import sqlite3
import os
import uuid
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'db', 'entity_builder.db')


def get_connection():
    """Get a database connection with Row factory enabled."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize all database tables."""
    conn = get_connection()
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            project_name TEXT UNIQUE NOT NULL,
            brand_name TEXT,
            niche TEXT,
            money_site_url TEXT,
            folder_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS accounts (
            id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            site_name TEXT NOT NULL,
            username TEXT,
            password TEXT,
            email TEXT,
            profile_url TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(project_id) REFERENCES projects(id)
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS recipes (
            id TEXT PRIMARY KEY,
            site_name TEXT UNIQUE NOT NULL,
            category TEXT,
            capabilities TEXT,
            recipe_json TEXT,
            success_count INTEGER DEFAULT 0,
            fail_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            account_id TEXT,
            site_name TEXT NOT NULL,
            phase TEXT NOT NULL,
            status TEXT DEFAULT 'PENDING',
            retry_count INTEGER DEFAULT 0,
            human_reason TEXT,
            post_url TEXT,
            recipe_id TEXT,
            error_log TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(project_id) REFERENCES projects(id),
            FOREIGN KEY(account_id) REFERENCES accounts(id),
            FOREIGN KEY(recipe_id) REFERENCES recipes(id)
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS links (
            id TEXT PRIMARY KEY,
            task_id TEXT NOT NULL,
            anchor_text TEXT,
            anchor_type TEXT,
            target_url TEXT,
            source_url TEXT,
            placement TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(task_id) REFERENCES tasks(id)
        )
    ''')

    # --- V2 TABLES ---

    c.execute('''
        CREATE TABLE IF NOT EXISTS cookies (
            id TEXT PRIMARY KEY,
            site_name TEXT NOT NULL,
            project_id TEXT NOT NULL,
            cookie_data TEXT NOT NULL,
            saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(site_name, project_id),
            FOREIGN KEY(project_id) REFERENCES projects(id)
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS account_timeline (
            id TEXT PRIMARY KEY,
            account_id TEXT NOT NULL,
            site_name TEXT NOT NULL,
            project_id TEXT NOT NULL,
            registered_at TIMESTAMP,
            last_login_at TIMESTAMP,
            last_activity_at TIMESTAMP,
            activity_count INTEGER DEFAULT 0,
            FOREIGN KEY(account_id) REFERENCES accounts(id),
            FOREIGN KEY(project_id) REFERENCES projects(id)
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS organic_activities (
            id TEXT PRIMARY KEY,
            account_id TEXT NOT NULL,
            site_name TEXT NOT NULL,
            activity_type TEXT NOT NULL,
            target_url TEXT,
            context TEXT,
            performed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(account_id) REFERENCES accounts(id)
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS generated_content (
            id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            site_name TEXT NOT NULL,
            content_type TEXT NOT NULL,
            content_text TEXT NOT NULL,
            context_notes TEXT,
            platform_type TEXT,
            anchor_text TEXT,
            anchor_type TEXT,
            used_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(project_id) REFERENCES projects(id)
        )
    ''')

    # V2 schema upgrades for existing tables (safe to run multiple times)
    try:
        c.execute('ALTER TABLE recipes ADD COLUMN version INTEGER DEFAULT 1')
    except sqlite3.OperationalError:
        pass  # Column already exists
    try:
        c.execute("ALTER TABLE recipes ADD COLUMN status TEXT DEFAULT 'active'")
    except sqlite3.OperationalError:
        pass

    conn.commit()
    conn.close()
    return True


# --- PROJECT QUERIES ---

def create_project(project_name, brand_name, niche, money_site_url, folder_path):
    conn = get_connection()
    project_id = str(uuid.uuid4())
    try:
        conn.execute(
            'INSERT INTO projects (id, project_name, brand_name, niche, money_site_url, folder_path) VALUES (?, ?, ?, ?, ?, ?)',
            (project_id, project_name, brand_name, niche, money_site_url, folder_path)
        )
        conn.commit()
        return project_id
    except sqlite3.IntegrityError:
        row = conn.execute("SELECT id FROM projects WHERE project_name=?", (project_name,)).fetchone()
        return row['id'] if row else None
    finally:
        conn.close()


def get_project_by_name(project_name):
    conn = get_connection()
    row = conn.execute("SELECT * FROM projects WHERE project_name=?", (project_name,)).fetchone()
    conn.close()
    return dict(row) if row else None


# --- ACCOUNT QUERIES ---

def save_account(project_id, site_name, username, password, email=None, profile_url=None):
    conn = get_connection()
    account_id = str(uuid.uuid4())
    conn.execute(
        'INSERT INTO accounts (id, project_id, site_name, username, password, email, profile_url) VALUES (?, ?, ?, ?, ?, ?, ?)',
        (account_id, project_id, site_name, username, password, email, profile_url)
    )
    conn.commit()
    conn.close()
    return account_id


def get_account(project_id, site_name):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM accounts WHERE project_id=? AND site_name=?",
        (project_id, site_name)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


# --- RECIPE QUERIES ---

def save_recipe_to_db(site_name, category, capabilities, recipe_json_str):
    conn = get_connection()
    recipe_id = str(uuid.uuid4())
    try:
        conn.execute(
            'INSERT INTO recipes (id, site_name, category, capabilities, recipe_json) VALUES (?, ?, ?, ?, ?)',
            (recipe_id, site_name, category, json.dumps(capabilities) if isinstance(capabilities, list) else capabilities, recipe_json_str)
        )
        conn.commit()
        return recipe_id
    except sqlite3.IntegrityError:
        conn.execute(
            'UPDATE recipes SET recipe_json=?, capabilities=?, updated_at=CURRENT_TIMESTAMP WHERE site_name=?',
            (recipe_json_str, json.dumps(capabilities) if isinstance(capabilities, list) else capabilities, site_name)
        )
        conn.commit()
        row = conn.execute("SELECT id FROM recipes WHERE site_name=?", (site_name,)).fetchone()
        return row['id'] if row else None
    finally:
        conn.close()


def get_recipe_from_db(site_name):
    conn = get_connection()
    row = conn.execute("SELECT * FROM recipes WHERE site_name=?", (site_name,)).fetchone()
    conn.close()
    return dict(row) if row else None


def increment_recipe_success(site_name):
    conn = get_connection()
    conn.execute("UPDATE recipes SET success_count = success_count + 1 WHERE site_name=?", (site_name,))
    conn.commit()
    conn.close()


# --- TASK QUERIES ---

def add_task(project_id, site_name, phase):
    conn = get_connection()
    task_id = str(uuid.uuid4())
    conn.execute(
        'INSERT INTO tasks (id, project_id, site_name, phase, status) VALUES (?, ?, ?, ?, ?)',
        (task_id, project_id, site_name, phase, 'PENDING')
    )
    conn.commit()
    conn.close()
    return task_id


def update_task_status(task_id, status, **kwargs):
    conn = get_connection()
    sets = ['status = ?', 'updated_at = CURRENT_TIMESTAMP']
    params = [status]

    for field in ('human_reason', 'post_url', 'recipe_id', 'account_id', 'error_log'):
        if field in kwargs and kwargs[field] is not None:
            sets.append(f'{field} = ?')
            params.append(kwargs[field])

    params.append(task_id)
    conn.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE id = ?", params)
    conn.commit()
    conn.close()


def get_pending_tasks(project_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM tasks WHERE project_id=? AND status='PENDING' ORDER BY created_at ASC",
        (project_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_tasks(project_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM tasks WHERE project_id=? ORDER BY created_at ASC",
        (project_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_human_needed_tasks(project_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM tasks WHERE project_id=? AND status='HUMAN_NEEDED'",
        (project_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_task_summary(project_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT status, COUNT(*) as count FROM tasks WHERE project_id=? GROUP BY status",
        (project_id,)
    ).fetchall()
    conn.close()
    return {r['status']: r['count'] for r in rows}


# --- LINK QUERIES ---

def save_link(task_id, anchor_text, anchor_type, target_url, source_url=None, placement=None):
    conn = get_connection()
    link_id = str(uuid.uuid4())
    conn.execute(
        'INSERT INTO links (id, task_id, anchor_text, anchor_type, target_url, source_url, placement) VALUES (?, ?, ?, ?, ?, ?, ?)',
        (link_id, task_id, anchor_text, anchor_type, target_url, source_url, placement)
    )
    conn.commit()
    conn.close()
    return link_id


# --- COOKIE QUERIES ---

def save_cookie(site_name, project_id, cookie_data):
    """Save or update cookies for a site+project combo."""
    conn = get_connection()
    cookie_id = str(uuid.uuid4())
    data_str = json.dumps(cookie_data) if isinstance(cookie_data, (list, dict)) else cookie_data
    try:
        conn.execute(
            'INSERT INTO cookies (id, site_name, project_id, cookie_data) VALUES (?, ?, ?, ?)',
            (cookie_id, site_name, project_id, data_str)
        )
        conn.commit()
        return cookie_id
    except sqlite3.IntegrityError:
        conn.execute(
            'UPDATE cookies SET cookie_data=?, saved_at=CURRENT_TIMESTAMP WHERE site_name=? AND project_id=?',
            (data_str, site_name, project_id)
        )
        conn.commit()
        row = conn.execute(
            'SELECT id FROM cookies WHERE site_name=? AND project_id=?',
            (site_name, project_id)
        ).fetchone()
        return row['id'] if row else None
    finally:
        conn.close()


def get_cookie(site_name, project_id):
    """Get cookies for a site+project combo."""
    conn = get_connection()
    row = conn.execute(
        'SELECT * FROM cookies WHERE site_name=? AND project_id=?',
        (site_name, project_id)
    ).fetchone()
    conn.close()
    if row:
        result = dict(row)
        try:
            result['cookie_data'] = json.loads(result['cookie_data'])
        except (json.JSONDecodeError, TypeError):
            pass
        return result
    return None


def delete_cookie(site_name, project_id):
    """Delete cookies for a site+project combo."""
    conn = get_connection()
    conn.execute(
        'DELETE FROM cookies WHERE site_name=? AND project_id=?',
        (site_name, project_id)
    )
    conn.commit()
    conn.close()


# --- ACCOUNT TIMELINE QUERIES ---

def save_timeline(account_id, site_name, project_id, registered_at=None):
    """Create or update account timeline entry."""
    conn = get_connection()
    timeline_id = str(uuid.uuid4())
    reg_time = registered_at or datetime.utcnow().isoformat()
    try:
        conn.execute(
            'INSERT INTO account_timeline (id, account_id, site_name, project_id, registered_at, last_activity_at) VALUES (?, ?, ?, ?, ?, ?)',
            (timeline_id, account_id, site_name, project_id, reg_time, reg_time)
        )
        conn.commit()
        return timeline_id
    except sqlite3.IntegrityError:
        conn.close()
        return None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def get_timeline(project_id, site_name=None):
    """Get timeline entries for a project, optionally filtered by site."""
    conn = get_connection()
    if site_name:
        rows = conn.execute(
            'SELECT * FROM account_timeline WHERE project_id=? AND site_name=?',
            (project_id, site_name)
        ).fetchall()
    else:
        rows = conn.execute(
            'SELECT * FROM account_timeline WHERE project_id=? ORDER BY registered_at ASC',
            (project_id,)
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_aged_accounts(project_id, min_days=7):
    """Get accounts aged at least min_days since registration."""
    conn = get_connection()
    rows = conn.execute(
        '''SELECT at.*, a.username, a.profile_url
           FROM account_timeline at
           JOIN accounts a ON at.account_id = a.id
           WHERE at.project_id=?
             AND julianday('now') - julianday(at.registered_at) >= ?
           ORDER BY at.registered_at ASC''',
        (project_id, min_days)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_timeline_activity(account_id, site_name):
    """Update last_activity_at and increment activity_count."""
    conn = get_connection()
    conn.execute(
        '''UPDATE account_timeline
           SET last_activity_at=CURRENT_TIMESTAMP, activity_count=activity_count+1
           WHERE account_id=? AND site_name=?''',
        (account_id, site_name)
    )
    conn.commit()
    conn.close()


# --- ORGANIC ACTIVITY QUERIES ---

def save_organic_activity(account_id, site_name, activity_type, target_url=None, context=None):
    """Log an organic activity (upvote, follow, share, etc.)."""
    conn = get_connection()
    activity_id = str(uuid.uuid4())
    conn.execute(
        'INSERT INTO organic_activities (id, account_id, site_name, activity_type, target_url, context) VALUES (?, ?, ?, ?, ?, ?)',
        (activity_id, account_id, site_name, activity_type, target_url, context)
    )
    conn.commit()
    conn.close()
    # Also update timeline
    update_timeline_activity(account_id, site_name)
    return activity_id


def get_organic_activities(account_id, site_name=None, limit=50):
    """Get organic activity history."""
    conn = get_connection()
    if site_name:
        rows = conn.execute(
            'SELECT * FROM organic_activities WHERE account_id=? AND site_name=? ORDER BY performed_at DESC LIMIT ?',
            (account_id, site_name, limit)
        ).fetchall()
    else:
        rows = conn.execute(
            'SELECT * FROM organic_activities WHERE account_id=? ORDER BY performed_at DESC LIMIT ?',
            (account_id, limit)
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# --- GENERATED CONTENT QUERIES ---

def save_generated_content(project_id, site_name, content_type, content_text,
                           context_notes=None, platform_type=None,
                           anchor_text=None, anchor_type=None):
    """Save pre-generated content (bio, blog post, comment, etc.)."""
    conn = get_connection()
    content_id = str(uuid.uuid4())
    conn.execute(
        '''INSERT INTO generated_content
           (id, project_id, site_name, content_type, content_text,
            context_notes, platform_type, anchor_text, anchor_type)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (content_id, project_id, site_name, content_type, content_text,
         context_notes, platform_type, anchor_text, anchor_type)
    )
    conn.commit()
    conn.close()
    return content_id


def get_generated_content(project_id, site_name=None, content_type=None, unused_only=False):
    """Get pre-generated content, optionally filtered."""
    conn = get_connection()
    query = 'SELECT * FROM generated_content WHERE project_id=?'
    params = [project_id]

    if site_name:
        query += ' AND site_name=?'
        params.append(site_name)
    if content_type:
        query += ' AND content_type=?'
        params.append(content_type)
    if unused_only:
        query += ' AND used_at IS NULL'

    query += ' ORDER BY created_at DESC'
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_content_used(content_id):
    """Mark a generated content as used."""
    conn = get_connection()
    conn.execute(
        'UPDATE generated_content SET used_at=CURRENT_TIMESTAMP WHERE id=?',
        (content_id,)
    )
    conn.commit()
    conn.close()


# --- RECIPE STATUS QUERIES ---

def increment_recipe_fail(site_name):
    """Increment fail count. Mark as STALE if fail_count >= 3."""
    conn = get_connection()
    conn.execute(
        "UPDATE recipes SET fail_count = fail_count + 1, updated_at=CURRENT_TIMESTAMP WHERE site_name=?",
        (site_name,)
    )
    conn.execute(
        "UPDATE recipes SET status='stale' WHERE site_name=? AND fail_count >= 3",
        (site_name,)
    )
    conn.commit()
    conn.close()


def get_stale_recipes():
    """Get recipes that need re-scouting (fail_count >= 3)."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM recipes WHERE status='stale' OR fail_count >= 3"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def reset_recipe_status(site_name):
    """Reset recipe status after re-scouting."""
    conn = get_connection()
    conn.execute(
        "UPDATE recipes SET status='active', fail_count=0, updated_at=CURRENT_TIMESTAMP WHERE site_name=?",
        (site_name,)
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "reset":
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)
            print("Old database removed.")
    init_db()
    print(f"Database initialized at: {DB_PATH}")
    # Print table count for verification
    conn = get_connection()
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    print(f"Tables ({len(tables)}): {', '.join(t['name'] for t in tables)}")
    conn.close()


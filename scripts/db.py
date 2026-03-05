import sqlite3
import os
import uuid
import json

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


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "reset":
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)
            print("Old database removed.")
    init_db()
    print(f"Database initialized at: {DB_PATH}")

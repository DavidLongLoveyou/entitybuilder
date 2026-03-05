"""
DB Migration — Upgrade Entity Builder DB from V1 to V2
========================================================
Safe to run multiple times (idempotent).
Adds new tables and columns without losing existing data.
"""
import sqlite3
import os
import sys
import json

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from db import DB_PATH, get_connection, init_db


def get_existing_tables(conn):
    """Get list of existing table names."""
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    return [r['name'] for r in rows]


def get_table_columns(conn, table_name):
    """Get column names for a table."""
    rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return [r['name'] for r in rows]


def migrate():
    """Run all migrations. Safe to run multiple times."""
    if not os.path.exists(DB_PATH):
        print("  📦 No existing DB found. Creating fresh...")
        init_db()
        print("  ✅ Fresh DB created with V2 schema.")
        return True

    conn = get_connection()
    existing_tables = get_existing_tables(conn)
    print(f"  📊 Existing tables: {', '.join(existing_tables)}")

    migrations_run = 0

    # --- Migration 1: Add V2 tables ---
    v2_tables = {
        'cookies': '''
            CREATE TABLE IF NOT EXISTS cookies (
                id TEXT PRIMARY KEY,
                site_name TEXT NOT NULL,
                project_id TEXT NOT NULL,
                cookie_data TEXT NOT NULL,
                saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(site_name, project_id),
                FOREIGN KEY(project_id) REFERENCES projects(id)
            )
        ''',
        'account_timeline': '''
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
        ''',
        'organic_activities': '''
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
        ''',
        'generated_content': '''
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
        ''',
    }

    for table_name, create_sql in v2_tables.items():
        if table_name not in existing_tables:
            conn.execute(create_sql)
            print(f"  ✅ Created table: {table_name}")
            migrations_run += 1
        else:
            print(f"  ⏭️  Table exists: {table_name}")

    # --- Migration 2: Add new columns to recipes ---
    recipe_columns = get_table_columns(conn, 'recipes')

    if 'version' not in recipe_columns:
        conn.execute('ALTER TABLE recipes ADD COLUMN version INTEGER DEFAULT 1')
        print("  ✅ Added column: recipes.version")
        migrations_run += 1

    if 'status' not in recipe_columns:
        conn.execute("ALTER TABLE recipes ADD COLUMN status TEXT DEFAULT 'active'")
        print("  ✅ Added column: recipes.status")
        migrations_run += 1

    conn.commit()
    conn.close()

    if migrations_run == 0:
        print("  ✅ Database is already up to date (V2 schema).")
    else:
        print(f"  ✅ Migration complete: {migrations_run} changes applied.")

    return True


def migrate_recipe_files(recipes_dir=None):
    """Migrate recipe JSON files from filesystem to DB."""
    if recipes_dir is None:
        recipes_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'recipes'
        )

    if not os.path.exists(recipes_dir):
        print("  ⏭️  No recipes/ directory found — nothing to migrate.")
        return 0

    from db import save_recipe_to_db

    json_files = [f for f in os.listdir(recipes_dir) if f.endswith('.json')]
    if not json_files:
        print("  ⏭️  No recipe JSON files found.")
        return 0

    migrated = 0
    for fname in json_files:
        fpath = os.path.join(recipes_dir, fname)
        try:
            with open(fpath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            site_name = data.get('site', fname.replace('.json', ''))
            category = data.get('platform_type', data.get('category', 'unknown'))
            capabilities = data.get('capabilities', [])

            save_recipe_to_db(site_name, category, capabilities, json.dumps(data))
            print(f"  ✅ Migrated: {fname} → DB")
            migrated += 1
        except Exception as e:
            print(f"  ❌ Failed to migrate {fname}: {e}")

    print(f"  📊 Migrated {migrated}/{len(json_files)} recipe files.")
    return migrated


if __name__ == "__main__":
    print("┌─────────────────────────────────────────┐")
    print("│  Entity Builder — DB Migration V1 → V2  │")
    print("└─────────────────────────────────────────┘")
    print()

    # Step 1: Schema migration
    print("Step 1: Schema migration...")
    migrate()
    print()

    # Step 2: Recipe file migration
    print("Step 2: Recipe file migration...")
    migrate_recipe_files()
    print()

    # Summary
    conn = get_connection()
    tables = get_existing_tables(conn)
    print(f"Final DB: {len(tables)} tables — {', '.join(tables)}")
    conn.close()

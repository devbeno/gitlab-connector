"""
Database module for GitLab Connector.
Handles SQLite database schema creation and operations.
"""

import sqlite3
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class Database:
    """SQLite database handler for GitLab data storage."""

    def __init__(self, db_path: str):
        """Initialize database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.create_schema()
        logger.info(f"Database initialized at {db_path}")

    def create_schema(self):
        """Create database schema for normalized GitLab data."""
        cursor = self.conn.cursor()

        # Groups table - stores GitLab groups/organizations
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                path TEXT NOT NULL,
                full_path TEXT UNIQUE NOT NULL,
                description TEXT,
                visibility TEXT,
                parent_id INTEGER,
                web_url TEXT,
                created_at TIMESTAMP,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                raw_data TEXT,
                FOREIGN KEY (parent_id) REFERENCES groups(id)
            )
        """)

        # Projects table - stores GitLab projects/repositories
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                path TEXT NOT NULL,
                full_path TEXT UNIQUE NOT NULL,
                description TEXT,
                visibility TEXT,
                namespace_id INTEGER,
                default_branch TEXT,
                web_url TEXT,
                created_at TIMESTAMP,
                last_activity_at TIMESTAMP,

                -- Project settings
                issues_enabled BOOLEAN,
                merge_requests_enabled BOOLEAN,
                wiki_enabled BOOLEAN,
                snippets_enabled BOOLEAN,
                ci_enabled BOOLEAN,

                -- Security settings
                only_allow_merge_if_pipeline_succeeds BOOLEAN,
                only_allow_merge_if_all_discussions_resolved BOOLEAN,
                approvals_before_merge INTEGER,

                -- Statistics
                star_count INTEGER,
                forks_count INTEGER,
                open_issues_count INTEGER,

                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                raw_data TEXT,
                FOREIGN KEY (namespace_id) REFERENCES groups(id)
            )
        """)

        # Users table - stores GitLab users
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                name TEXT,
                email TEXT,
                state TEXT,
                is_admin BOOLEAN,
                two_factor_enabled BOOLEAN,
                created_at TIMESTAMP,
                last_sign_in_at TIMESTAMP,
                web_url TEXT,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                raw_data TEXT
            )
        """)

        # Group members table - stores group membership and roles
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS group_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                access_level INTEGER NOT NULL,
                access_level_name TEXT NOT NULL,
                expires_at TIMESTAMP,
                created_at TIMESTAMP,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (group_id) REFERENCES groups(id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE(group_id, user_id)
            )
        """)

        # Project members table - stores project membership and roles
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS project_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                access_level INTEGER NOT NULL,
                access_level_name TEXT NOT NULL,
                expires_at TIMESTAMP,
                created_at TIMESTAMP,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE(project_id, user_id)
            )
        """)

        # Protected branches table - stores branch protection rules
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS protected_branches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                push_access_levels TEXT,
                merge_access_levels TEXT,
                allow_force_push BOOLEAN,
                code_owner_approval_required BOOLEAN,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                raw_data TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(id),
                UNIQUE(project_id, name)
            )
        """)

        # Metadata table - stores fetch metadata and snapshots
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fetch_metadata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fetch_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                gitlab_url TEXT,
                groups_fetched INTEGER,
                projects_fetched INTEGER,
                users_fetched INTEGER,
                duration_seconds REAL,
                status TEXT,
                error_message TEXT
            )
        """)

        # App users table - stores application users for authentication
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login_at TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        """)

        # User GitLab credentials table - stores GitLab credentials per user
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_gitlab_credentials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                gitlab_url TEXT NOT NULL DEFAULT 'https://gitlab.com',
                gitlab_token TEXT NOT NULL,
                gitlab_groups TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES app_users(id) ON DELETE CASCADE,
                UNIQUE(user_id)
            )
        """)

        # Sessions table - stores user authentication sessions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                FOREIGN KEY (user_id) REFERENCES app_users(id) ON DELETE CASCADE
            )
        """)

        self.conn.commit()
        logger.info("Database schema created successfully")

    def insert_group(self, group_data: Dict[str, Any]) -> int:
        """Insert or update a group."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO groups (
                id, name, path, full_path, description, visibility,
                parent_id, web_url, created_at, raw_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            group_data['id'],
            group_data['name'],
            group_data['path'],
            group_data['full_path'],
            group_data.get('description'),
            group_data.get('visibility'),
            group_data.get('parent_id'),
            group_data.get('web_url'),
            group_data.get('created_at'),
            json.dumps(group_data)
        ))
        self.conn.commit()
        return cursor.lastrowid

    def insert_project(self, project_data: Dict[str, Any]) -> int:
        """Insert or update a project."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO projects (
                id, name, path, full_path, description, visibility,
                namespace_id, default_branch, web_url, created_at, last_activity_at,
                issues_enabled, merge_requests_enabled, wiki_enabled,
                snippets_enabled, ci_enabled,
                only_allow_merge_if_pipeline_succeeds,
                only_allow_merge_if_all_discussions_resolved,
                approvals_before_merge,
                star_count, forks_count, open_issues_count,
                raw_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            project_data['id'],
            project_data['name'],
            project_data['path'],
            project_data['path_with_namespace'],
            project_data.get('description'),
            project_data.get('visibility'),
            project_data.get('namespace', {}).get('id'),
            project_data.get('default_branch'),
            project_data.get('web_url'),
            project_data.get('created_at'),
            project_data.get('last_activity_at'),
            project_data.get('issues_enabled', False),
            project_data.get('merge_requests_enabled', False),
            project_data.get('wiki_enabled', False),
            project_data.get('snippets_enabled', False),
            project_data.get('jobs_enabled', False),
            project_data.get('only_allow_merge_if_pipeline_succeeds', False),
            project_data.get('only_allow_merge_if_all_discussions_resolved', False),
            project_data.get('approvals_before_merge', 0),
            project_data.get('star_count', 0),
            project_data.get('forks_count', 0),
            project_data.get('open_issues_count', 0),
            json.dumps(project_data)
        ))
        self.conn.commit()
        return cursor.lastrowid

    def insert_user(self, user_data: Dict[str, Any]) -> int:
        """Insert or update a user."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO users (
                id, username, name, email, state, is_admin, two_factor_enabled,
                created_at, last_sign_in_at, web_url, raw_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_data['id'],
            user_data['username'],
            user_data.get('name'),
            user_data.get('email'),
            user_data.get('state'),
            user_data.get('is_admin', False),
            user_data.get('two_factor_enabled', False),
            user_data.get('created_at'),
            user_data.get('last_sign_in_at'),
            user_data.get('web_url'),
            json.dumps(user_data)
        ))
        self.conn.commit()
        return cursor.lastrowid

    def insert_group_member(self, group_id: int, member_data: Dict[str, Any]):
        """Insert or update a group member."""
        access_levels = {
            10: 'Guest',
            20: 'Reporter',
            30: 'Developer',
            40: 'Maintainer',
            50: 'Owner'
        }
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO group_members (
                group_id, user_id, access_level, access_level_name,
                expires_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            group_id,
            member_data['id'],
            member_data['access_level'],
            access_levels.get(member_data['access_level'], 'Unknown'),
            member_data.get('expires_at'),
            member_data.get('created_at')
        ))
        self.conn.commit()

    def insert_project_member(self, project_id: int, member_data: Dict[str, Any]):
        """Insert or update a project member."""
        access_levels = {
            10: 'Guest',
            20: 'Reporter',
            30: 'Developer',
            40: 'Maintainer',
            50: 'Owner'
        }
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO project_members (
                project_id, user_id, access_level, access_level_name,
                expires_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            project_id,
            member_data['id'],
            member_data['access_level'],
            access_levels.get(member_data['access_level'], 'Unknown'),
            member_data.get('expires_at'),
            member_data.get('created_at')
        ))
        self.conn.commit()

    def insert_protected_branch(self, project_id: int, branch_data: Dict[str, Any]):
        """Insert or update a protected branch."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO protected_branches (
                project_id, name, push_access_levels, merge_access_levels,
                allow_force_push, code_owner_approval_required, raw_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            project_id,
            branch_data['name'],
            json.dumps(branch_data.get('push_access_levels', [])),
            json.dumps(branch_data.get('merge_access_levels', [])),
            branch_data.get('allow_force_push', False),
            branch_data.get('code_owner_approval_required', False),
            json.dumps(branch_data)
        ))
        self.conn.commit()

    def record_fetch_metadata(self, metadata: Dict[str, Any]):
        """Record metadata about a fetch operation."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO fetch_metadata (
                gitlab_url, groups_fetched, projects_fetched, users_fetched,
                duration_seconds, status, error_message
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            metadata.get('gitlab_url'),
            metadata.get('groups_fetched', 0),
            metadata.get('projects_fetched', 0),
            metadata.get('users_fetched', 0),
            metadata.get('duration_seconds', 0),
            metadata.get('status', 'success'),
            metadata.get('error_message')
        ))
        self.conn.commit()

    def get_snapshot(self) -> Dict[str, Any]:
        """Get a complete snapshot of all stored data."""
        cursor = self.conn.cursor()

        snapshot = {
            'snapshot_time': datetime.now().isoformat(),
            'groups': [],
            'projects': [],
            'users': [],
            'group_members': [],
            'project_members': [],
            'protected_branches': [],
            'statistics': {}
        }

        # Fetch all data
        cursor.execute("SELECT * FROM groups ORDER BY full_path")
        snapshot['groups'] = [dict(row) for row in cursor.fetchall()]

        cursor.execute("SELECT * FROM projects ORDER BY full_path")
        snapshot['projects'] = [dict(row) for row in cursor.fetchall()]

        cursor.execute("SELECT * FROM users ORDER BY username")
        snapshot['users'] = [dict(row) for row in cursor.fetchall()]

        cursor.execute("SELECT * FROM group_members ORDER BY group_id, access_level DESC")
        snapshot['group_members'] = [dict(row) for row in cursor.fetchall()]

        cursor.execute("SELECT * FROM project_members ORDER BY project_id, access_level DESC")
        snapshot['project_members'] = [dict(row) for row in cursor.fetchall()]

        cursor.execute("SELECT * FROM protected_branches ORDER BY project_id, name")
        snapshot['protected_branches'] = [dict(row) for row in cursor.fetchall()]

        # Calculate statistics
        snapshot['statistics'] = {
            'total_groups': len(snapshot['groups']),
            'total_projects': len(snapshot['projects']),
            'total_users': len(snapshot['users']),
            'total_group_members': len(snapshot['group_members']),
            'total_project_members': len(snapshot['project_members']),
            'users_with_2fa': sum(1 for u in snapshot['users'] if u.get('two_factor_enabled')),
            'protected_branches': len(snapshot['protected_branches'])
        }

        return snapshot

    def close(self):
        """Close database connection."""
        self.conn.close()
        logger.info("Database connection closed")

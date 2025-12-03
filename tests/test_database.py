"""
Tests for database module.
"""

import pytest
from src.database import Database


class TestDatabase:
    """Test Database class."""

    def test_database_initialization(self, temp_db):
        """Test database initialization creates schema."""
        db = Database(temp_db)
        cursor = db.conn.cursor()

        # Check that all tables exist
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]

        expected_tables = [
            'groups', 'projects', 'users', 'group_members',
            'project_members', 'protected_branches', 'fetch_metadata'
        ]

        for table in expected_tables:
            assert table in tables, f"Table {table} not found in database"

        db.close()

    def test_insert_group(self, temp_db, sample_group_data):
        """Test inserting a group."""
        db = Database(temp_db)
        group_id = db.insert_group(sample_group_data)

        assert group_id is not None

        # Verify data was inserted
        cursor = db.conn.cursor()
        cursor.execute("SELECT * FROM groups WHERE id = ?", (sample_group_data['id'],))
        row = cursor.fetchone()

        assert row is not None
        assert row['name'] == sample_group_data['name']
        assert row['full_path'] == sample_group_data['full_path']
        assert row['visibility'] == sample_group_data['visibility']

        db.close()

    def test_insert_project(self, temp_db, sample_project_data):
        """Test inserting a project."""
        db = Database(temp_db)
        project_id = db.insert_project(sample_project_data)

        assert project_id is not None

        # Verify data was inserted
        cursor = db.conn.cursor()
        cursor.execute("SELECT * FROM projects WHERE id = ?", (sample_project_data['id'],))
        row = cursor.fetchone()

        assert row is not None
        assert row['name'] == sample_project_data['name']
        assert row['full_path'] == sample_project_data['path_with_namespace']
        assert row['visibility'] == sample_project_data['visibility']
        assert row['approvals_before_merge'] == 2
        assert row['only_allow_merge_if_pipeline_succeeds'] == 1  # Boolean stored as integer

        db.close()

    def test_insert_user(self, temp_db, sample_user_data):
        """Test inserting a user."""
        db = Database(temp_db)
        user_id = db.insert_user(sample_user_data)

        assert user_id is not None

        # Verify data was inserted
        cursor = db.conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (sample_user_data['id'],))
        row = cursor.fetchone()

        assert row is not None
        assert row['username'] == sample_user_data['username']
        assert row['email'] == sample_user_data['email']
        assert row['two_factor_enabled'] == 1  # True as integer

        db.close()

    def test_insert_group_member(self, temp_db, sample_group_data, sample_member_data):
        """Test inserting a group member."""
        db = Database(temp_db)

        # First insert the group and user
        db.insert_group(sample_group_data)
        db.insert_user(sample_member_data)

        # Then insert the membership
        db.insert_group_member(sample_group_data['id'], sample_member_data)

        # Verify
        cursor = db.conn.cursor()
        cursor.execute(
            "SELECT * FROM group_members WHERE group_id = ? AND user_id = ?",
            (sample_group_data['id'], sample_member_data['id'])
        )
        row = cursor.fetchone()

        assert row is not None
        assert row['access_level'] == 50
        assert row['access_level_name'] == 'Owner'

        db.close()

    def test_insert_project_member(self, temp_db, sample_project_data, sample_member_data):
        """Test inserting a project member."""
        db = Database(temp_db)

        # First insert the project and user
        db.insert_project(sample_project_data)
        db.insert_user(sample_member_data)

        # Then insert the membership
        db.insert_project_member(sample_project_data['id'], sample_member_data)

        # Verify
        cursor = db.conn.cursor()
        cursor.execute(
            "SELECT * FROM project_members WHERE project_id = ? AND user_id = ?",
            (sample_project_data['id'], sample_member_data['id'])
        )
        row = cursor.fetchone()

        assert row is not None
        assert row['access_level'] == 50
        assert row['access_level_name'] == 'Owner'

        db.close()

    def test_insert_protected_branch(self, temp_db, sample_project_data, sample_protected_branch_data):
        """Test inserting a protected branch."""
        db = Database(temp_db)

        # First insert the project
        db.insert_project(sample_project_data)

        # Then insert the protected branch
        db.insert_protected_branch(sample_project_data['id'], sample_protected_branch_data)

        # Verify
        cursor = db.conn.cursor()
        cursor.execute(
            "SELECT * FROM protected_branches WHERE project_id = ? AND name = ?",
            (sample_project_data['id'], sample_protected_branch_data['name'])
        )
        row = cursor.fetchone()

        assert row is not None
        assert row['name'] == 'main'
        assert row['code_owner_approval_required'] == 1  # True as integer

        db.close()

    def test_record_fetch_metadata(self, temp_db):
        """Test recording fetch metadata."""
        db = Database(temp_db)

        metadata = {
            'gitlab_url': 'https://gitlab.com',
            'groups_fetched': 5,
            'projects_fetched': 20,
            'users_fetched': 10,
            'duration_seconds': 15.5,
            'status': 'success',
            'error_message': None
        }

        db.record_fetch_metadata(metadata)

        # Verify
        cursor = db.conn.cursor()
        cursor.execute("SELECT * FROM fetch_metadata ORDER BY id DESC LIMIT 1")
        row = cursor.fetchone()

        assert row is not None
        assert row['groups_fetched'] == 5
        assert row['projects_fetched'] == 20
        assert row['status'] == 'success'

        db.close()

    def test_get_snapshot(self, temp_db, sample_group_data, sample_project_data, sample_user_data):
        """Test getting a complete snapshot."""
        db = Database(temp_db)

        # Insert some data
        db.insert_group(sample_group_data)
        db.insert_project(sample_project_data)
        db.insert_user(sample_user_data)

        # Get snapshot
        snapshot = db.get_snapshot()

        assert 'snapshot_time' in snapshot
        assert 'groups' in snapshot
        assert 'projects' in snapshot
        assert 'users' in snapshot
        assert 'statistics' in snapshot

        assert len(snapshot['groups']) == 1
        assert len(snapshot['projects']) == 1
        assert len(snapshot['users']) == 1

        stats = snapshot['statistics']
        assert stats['total_groups'] == 1
        assert stats['total_projects'] == 1
        assert stats['total_users'] == 1
        assert stats['users_with_2fa'] == 1  # Our sample user has 2FA enabled

        db.close()

    def test_access_level_mapping(self, temp_db, sample_group_data):
        """Test that access levels are correctly mapped to names."""
        db = Database(temp_db)
        db.insert_group(sample_group_data)

        # Test different access levels
        access_levels = [
            (10, 'Guest'),
            (20, 'Reporter'),
            (30, 'Developer'),
            (40, 'Maintainer'),
            (50, 'Owner')
        ]

        for level, name in access_levels:
            member_data = {
                'id': 100 + level,
                'username': f'user_{level}',
                'name': f'User {name}',
                'access_level': level,
                'expires_at': None,
                'created_at': '2023-01-01T00:00:00.000Z'
            }
            db.insert_user(member_data)
            db.insert_group_member(sample_group_data['id'], member_data)

        # Verify all access levels
        cursor = db.conn.cursor()
        cursor.execute("SELECT access_level, access_level_name FROM group_members ORDER BY access_level")
        rows = cursor.fetchall()

        assert len(rows) == 5
        for i, (level, expected_name) in enumerate(access_levels):
            assert rows[i]['access_level'] == level
            assert rows[i]['access_level_name'] == expected_name

        db.close()

    def test_unique_constraints(self, temp_db, sample_group_data):
        """Test that unique constraints are enforced."""
        db = Database(temp_db)

        # Insert group once
        db.insert_group(sample_group_data)

        # Try to insert same group again (should replace due to INSERT OR REPLACE)
        db.insert_group(sample_group_data)

        # Verify only one entry exists
        cursor = db.conn.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM groups WHERE id = ?", (sample_group_data['id'],))
        count = cursor.fetchone()['count']

        assert count == 1  # Should not duplicate

        db.close()

"""
Pytest configuration and shared fixtures.
"""

import pytest
import tempfile
import os
from pathlib import Path


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name

    yield db_path

    # Cleanup
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def sample_group_data():
    """Sample GitLab group data."""
    return {
        'id': 12345,
        'name': 'Test Group',
        'path': 'test-group',
        'full_path': 'test-group',
        'description': 'A test group',
        'visibility': 'private',
        'parent_id': None,
        'web_url': 'https://gitlab.com/test-group',
        'created_at': '2023-01-01T00:00:00.000Z'
    }


@pytest.fixture
def sample_project_data():
    """Sample GitLab project data."""
    return {
        'id': 67890,
        'name': 'Test Project',
        'path': 'test-project',
        'path_with_namespace': 'test-group/test-project',
        'description': 'A test project',
        'visibility': 'private',
        'namespace': {'id': 12345},
        'default_branch': 'main',
        'web_url': 'https://gitlab.com/test-group/test-project',
        'created_at': '2023-01-01T00:00:00.000Z',
        'last_activity_at': '2023-06-01T00:00:00.000Z',
        'issues_enabled': True,
        'merge_requests_enabled': True,
        'wiki_enabled': True,
        'snippets_enabled': True,
        'jobs_enabled': True,
        'only_allow_merge_if_pipeline_succeeds': True,
        'only_allow_merge_if_all_discussions_resolved': True,
        'approvals_before_merge': 2,
        'star_count': 10,
        'forks_count': 2,
        'open_issues_count': 5
    }


@pytest.fixture
def sample_user_data():
    """Sample GitLab user data."""
    return {
        'id': 111,
        'username': 'testuser',
        'name': 'Test User',
        'email': 'test@example.com',
        'state': 'active',
        'is_admin': False,
        'two_factor_enabled': True,
        'created_at': '2023-01-01T00:00:00.000Z',
        'last_sign_in_at': '2023-06-01T00:00:00.000Z',
        'web_url': 'https://gitlab.com/testuser'
    }


@pytest.fixture
def sample_member_data():
    """Sample GitLab member data."""
    return {
        'id': 111,
        'username': 'testuser',
        'name': 'Test User',
        'access_level': 50,  # Owner
        'expires_at': None,
        'created_at': '2023-01-01T00:00:00.000Z'
    }


@pytest.fixture
def sample_protected_branch_data():
    """Sample protected branch data."""
    return {
        'name': 'main',
        'push_access_levels': [{'access_level': 40}],
        'merge_access_levels': [{'access_level': 40}],
        'allow_force_push': False,
        'code_owner_approval_required': True
    }


@pytest.fixture
def mock_env(monkeypatch):
    """Mock environment variables for testing."""
    monkeypatch.setenv('GITLAB_TOKEN', 'glpat-test-token')
    monkeypatch.setenv('GITLAB_URL', 'https://gitlab.com')
    monkeypatch.setenv('GITLAB_GROUPS', 'test-group')
    monkeypatch.setenv('GITLAB_FETCH_ALL_GROUPS', 'false')
    monkeypatch.setenv('DATABASE_PATH', './test_data/test.db')
    monkeypatch.setenv('LOG_LEVEL', 'INFO')
